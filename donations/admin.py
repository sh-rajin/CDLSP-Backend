from django.contrib import admin
from django.db.models import Sum

from .models import Donation


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):

    list_display = (
        "transaction_id",
        "full_name",
        "email",
        "amount",
        "net_amount",
        "payment_method",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "payment_method",
        "created_at",
    )

    search_fields = (
        "full_name",
        "email",
        "phone",
        "transaction_id",
        "bank_transaction_id",
    )

    date_hierarchy = "created_at"

    list_per_page = 25

    exclude = (
        "receipt_token",
        "request_id",
        "gateway_url",
        "session_key",
    )

    readonly_fields = [
        field.name
        for field in Donation._meta.fields
        if field.name not in (
            "receipt_token",
            "request_id",
            "gateway_url",
            "session_key",
        )
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(
        self, request, extra_context=None
    ):

        total = Donation.objects.filter(
            status=Donation.Status.PAID
        ).aggregate(
            total=Sum("amount")
        )["total"] or 0

        extra_context = extra_context or {}

        extra_context["title"] = (
            f"Donations | Total Paid: BDT {total:,.2f}"
        )

        return super().changelist_view(
            request,
            extra_context=extra_context
        )