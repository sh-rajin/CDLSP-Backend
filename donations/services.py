import logging

from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from .models import Donation

from .gateways.sslcommerz import (
    initiate_session,
    validate_transaction,
    query_transaction,
    GatewayError,
)


logger = logging.getLogger(__name__)


def create_donation_payment(donation):

    result = initiate_session(donation)

    donation.session_key = result.get(
        "sessionkey", ""
    )

    donation.gateway_url = result["GatewayPageURL"]

    donation.save(
        update_fields=[
            "session_key",
            "gateway_url",
        ]
    )

    return donation


def verify_payment(tran_id, val_id):

    if not tran_id or not val_id:
        return False

    if len(tran_id) > 30 or len(val_id) > 50:
        return False

    if not Donation.objects.filter(
        transaction_id=tran_id
    ).exists():
        return False

    result = validate_transaction(val_id)

    if result.get("status") not in [
        "VALID",
        "VALIDATED",
    ]:
        return False

    if result.get("tran_id") != tran_id:
        return False

    if result.get("val_id") != val_id:
        return False

    try:
        verified_amount = Decimal(
            str(result["amount"])
        )

        original_amount = Decimal(
            str(result["currency_amount"])
        )

        net_amount = Decimal(
            str(result["store_amount"])
        )

        if not all(
            value.is_finite()
            for value in [
                verified_amount,
                original_amount,
                net_amount,
            ]
        ):
            return False

    except (
        InvalidOperation,
        KeyError,
        ValueError
    ):
        return False

    with transaction.atomic():

        donation = (
            Donation.objects
            .select_for_update()
            .get(transaction_id=tran_id)
        )

        if verified_amount != donation.amount:
            return False

        if original_amount != donation.amount:
            return False

        if result.get("currency") != donation.currency:
            return False

        if (
            result.get("currency_type")
            != donation.currency
        ):
            return False

        if not Decimal("0") <= net_amount <= donation.amount:
            return False

        if donation.validation_id and (
            donation.validation_id != val_id
        ):
            logger.error(
                "Conflicting validation ID: %s",
                tran_id
            )
            return False

        if donation.status == Donation.Status.REFUNDED:
            return False

        if donation.status == Donation.Status.PAID:
            return True

        # Previously held donations require manual review.
        if donation.status == Donation.Status.REVIEW:
            return True

        donation.validation_id = val_id

        donation.bank_transaction_id = result.get(
            "bank_tran_id", ""
        )

        donation.payment_method = result.get(
            "card_type", ""
        )

        donation.net_amount = net_amount

        donation.risk_level = str(
            result.get("risk_level", "")
        )

        if donation.risk_level != "0":

            donation.status = Donation.Status.REVIEW

        else:

            donation.status = Donation.Status.PAID
            donation.paid_at = timezone.now()

        donation.save()

    return True