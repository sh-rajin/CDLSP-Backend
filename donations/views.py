import requests

from django.conf import settings
from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import Donation

from .serializers import (
    DonationCreateSerializer,
    DonationStatusSerializer,
)

from .services import (
    create_donation_payment,
    verify_payment,
)

from .gateways.sslcommerz import GatewayError



class DonationCreateView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "donation_checkout"

    def post(self, request):

        serializer = DonationCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        data = dict(serializer.validated_data)

        request_id = data.pop("request_id")

        data.setdefault("anonymous", False)

        donation, created = (
            Donation.objects.get_or_create(
                request_id=request_id,
                defaults=data
            )
        )

        if not created:

            if any(
                getattr(donation, key) != value
                for key, value in data.items()
            ):
                return Response(
                    {
                        "error": "Request ID already used"
                    },
                    status=409
                )

        if created:

            try:
                create_donation_payment(donation)

            except (
                requests.RequestException,
                GatewayError,
                ValueError
            ):
                response = Response(
                    {
                        "error": "Payment session unavailable",
                        "transaction_id": donation.transaction_id,
                        "receipt_token": donation.receipt_token,
                        "status": "PENDING",
                    },
                    status=502
                )

                response["Cache-Control"] = "no-store"
                return response

        donation.refresh_from_db()

        payment_url = (
            donation.gateway_url
            if donation.status == Donation.Status.PENDING
            else ""
        )

        response = Response(
            {
                "transaction_id": donation.transaction_id,
                "receipt_token": donation.receipt_token,
                "amount": str(donation.amount),
                "currency": donation.currency,
                "status": donation.status,
                "payment_url": payment_url or None,
            },
            status=201 if created else 200
        )

        response["Cache-Control"] = "no-store"

        return response



class DonationStatusView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "donation_status"

    def get(self, request):

        auth = request.headers.get(
            "Authorization", ""
        )

        if not auth.startswith("Bearer "):
            return Response(
                {"error": "Receipt token required"},
                status=401
            )

        token = auth.removeprefix("Bearer ").strip()

        if not token or len(token) > 64:
            return Response(
                {"error": "Invalid receipt token"},
                status=404
            )

        donation = Donation.objects.filter(
            receipt_token=token
        ).first()

        if donation is None:
            return Response(
                {"error": "Donation not found"},
                status=404
            )

        serializer = DonationStatusSerializer(
            donation
        )

        response = Response(serializer.data)

        response["Cache-Control"] = "no-store"
        response["Referrer-Policy"] = "no-referrer"

        return response




@csrf_exempt
@require_POST
def payment_success(request):

    try:

        verify_payment(
            request.POST.get("tran_id"),
            request.POST.get("val_id")
        )

    except (
        requests.RequestException,
        GatewayError,
        ValueError,
        IntegrityError
    ):
        # IPN or reconciliation can verify later.
        pass

    return redirect(
        settings.FRONTEND_URL
    )



@csrf_exempt
@require_POST
def payment_fail(request):

    return redirect(
        settings.FRONTEND_URL
    )




@csrf_exempt
@require_POST
def payment_cancel(request):

    return redirect(
        settings.FRONTEND_URL
    )




@csrf_exempt
@require_POST
def payment_ipn(request):

    try:

        verified = verify_payment(
            request.POST.get("tran_id"),
            request.POST.get("val_id")
        )

    except (
        requests.RequestException,
        GatewayError,
        ValueError,
        IntegrityError
    ):
        return JsonResponse(
            {"error": "Verification unavailable"},
            status=503
        )

    if not verified:
        return JsonResponse(
            {"error": "Invalid transaction"},
            status=400
        )

    return JsonResponse(
        {"status": "OK"},
        status=200
    )