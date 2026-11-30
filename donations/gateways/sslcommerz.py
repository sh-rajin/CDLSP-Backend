import requests

from urllib.parse import urlparse
from django.conf import settings


class GatewayError(Exception):
    pass


def credentials():
    return {
        "store_id": settings.SSLCOMMERZ_STORE_ID,
        "store_passwd": (
            settings.SSLCOMMERZ_STORE_PASSWORD
        ),
    }


def read_response(response):

    if response.status_code != 200:
        raise GatewayError("Gateway HTTP error")

    result = response.json()

    if not isinstance(result, dict):
        raise GatewayError("Invalid gateway response")

    return result


def initiate_session(donation):

    callback = (
        settings.BACKEND_URL
        + "/api/v1/donations"
    )

    payload = {
        **credentials(),

        "total_amount": str(donation.amount),
        "currency": donation.currency,
        "tran_id": donation.transaction_id,

        "success_url": f"{callback}/success/",
        "fail_url": f"{callback}/fail/",
        "cancel_url": f"{callback}/cancel/",
        "ipn_url": f"{callback}/ipn/",

        "cus_name": donation.full_name,
        "cus_email": donation.email,
        "cus_phone": donation.phone,
        "cus_add1": donation.address,
        "cus_country": "Bangladesh",

        "shipping_method": "NO",
        "num_of_item": 1,

        "product_name": "CDLSP Donation",
        "product_category": "Donation",
        "product_profile": "non-physical-goods",

        "emi_option": 0,
    }

    url = (
        settings.SSLCOMMERZ_BASE_URL
        + "/gwprocess/v4/api.php"
    )

    response = requests.post(
        url,
        data=payload,
        timeout=(5, 30),
        allow_redirects=False
    )

    result = read_response(response)

    if result.get("status") != "SUCCESS":
        raise GatewayError(
            "Payment session creation failed"
        )

    gateway_url = result.get("GatewayPageURL", "")

    parsed = urlparse(gateway_url)

    expected_host = urlparse(
        settings.SSLCOMMERZ_BASE_URL
    ).hostname

    if (
        parsed.scheme != "https"
        or parsed.hostname != expected_host
        or parsed.username
        or parsed.password
    ):
        raise GatewayError("Invalid gateway URL")

    return result


def validate_transaction(validation_id):

    url = (
        settings.SSLCOMMERZ_BASE_URL
        + "/validator/api/validationserverAPI.php"
    )

    response = requests.get(
        url,
        params={
            **credentials(),
            "val_id": validation_id,
            "format": "json",
            "v": 1,
        },
        timeout=(5, 30),
        allow_redirects=False
    )

    return read_response(response)


def query_transaction(transaction_id):

    url = (
        settings.SSLCOMMERZ_BASE_URL
        + "/validator/api/merchantTransIDvalidationAPI.php"
    )

    response = requests.get(
        url,
        params={
            **credentials(),
            "tran_id": transaction_id,
            "format": "json",
        },
        timeout=(5, 30),
        allow_redirects=False
    )

    return read_response(response)