from decimal import Decimal
from rest_framework import serializers

from .models import Donation


class DonationCreateSerializer(
    serializers.ModelSerializer
):

    request_id = serializers.UUIDField()

    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("10.00"),
        max_value=Decimal("100000.00")
    )

    phone = serializers.RegexField(
        regex=r"^(?:\+880|880|0)1[3-9]\d{8}$"
    )

    class Meta:
        model = Donation

        fields = [
            "request_id",
            "full_name",
            "email",
            "phone",
            "address",
            "anonymous",
            "amount",
        ]

        validators = []

    def validate_request_id(self, value):

        if value.version != 4:
            raise serializers.ValidationError(
                "A random UUID v4 is required."
            )

        return value


class DonationStatusSerializer(
    serializers.ModelSerializer
):

    class Meta:
        model = Donation

        fields = [
            "transaction_id",
            "amount",
            "currency",
            "status",
            "payment_method",
            "created_at",
            "paid_at",
        ]