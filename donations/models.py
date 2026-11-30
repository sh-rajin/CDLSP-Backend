import secrets

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator


def generate_transaction_id():
    return "CDLSP" + secrets.token_hex(12)


def generate_receipt_token():
    return secrets.token_urlsafe(32)


class Donation(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"
        REVIEW = "REVIEW", "Under Review"
        REFUNDED = "REFUNDED", "Refunded"

    request_id = models.UUIDField(
        unique=True,
        editable=False
    )

    transaction_id = models.CharField(
        max_length=30,
        unique=True,
        default=generate_transaction_id,
        editable=False
    )

    receipt_token = models.CharField(
        max_length=64,
        unique=True,
        default=generate_receipt_token,
        editable=False
    )

    full_name = models.CharField(max_length=50)

    email = models.EmailField(max_length=50)

    phone = models.CharField(max_length=20)

    address = models.CharField(max_length=50)

    anonymous = models.BooleanField(default=False)

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("10.00"))
        ]
    )

    currency = models.CharField(
        max_length=3,
        default="BDT"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True
    )

    session_key = models.CharField(
        max_length=100,
        blank=True
    )

    gateway_url = models.URLField(
        max_length=2000,
        blank=True
    )

    validation_id = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )

    bank_transaction_id = models.CharField(
        max_length=80,
        blank=True
    )

    payment_method = models.CharField(
        max_length=100,
        blank=True
    )

    net_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    risk_level = models.CharField(
        max_length=10,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=10),
                name="donation_minimum_amount"
            )
        ]

    def __str__(self):
        return f"{self.transaction_id} - {self.status}"