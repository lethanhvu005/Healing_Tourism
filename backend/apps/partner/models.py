import uuid
from typing import Any

from django.conf import settings
from django.db import models
from django.utils.text import slugify


class PartnerVerificationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    VERIFIED = "VERIFIED", "Verified"
    SUSPENDED = "SUSPENDED", "Suspended"


class SettlementStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PENDING_APPROVAL = "PENDING_APPROVAL", "Pending Approval"
    APPROVED = "APPROVED", "Approved"
    PAID = "PAID", "Paid"


class Partner(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="partner",
    )
    company_name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    tax_code = models.CharField(max_length=50, unique=True)
    legal_registration_number = models.CharField(max_length=100, default="")
    verification_status = models.CharField(
        max_length=32,
        choices=PartnerVerificationStatus.choices,
        default=PartnerVerificationStatus.PENDING,
        db_index=True,
    )
    commission_rate_bps = models.IntegerField(default=1200)
    is_demo_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "partners"
        ordering = ["company_name"]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        if "legal_Registration_number" in kwargs:
            kwargs["legal_registration_number"] = kwargs.pop("legal_Registration_number")
        super().__init__(*args, **kwargs)

    @property
    def legal_Registration_number(self) -> str:
        return self.legal_registration_number

    @legal_Registration_number.setter
    def legal_Registration_number(self, value: str) -> None:
        self.legal_registration_number = value

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.slug:
            base_slug = slugify(self.company_name) or f"partner-{uuid.uuid4().hex[:8]}"
            self.slug = f"{base_slug}-{str(self.id)[:6]}"
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.company_name} ({self.verification_status})"


class PartnerSettlement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partner = models.ForeignKey(Partner, on_delete=models.RESTRICT, related_name="settlements")
    period_start = models.DateField()
    period_end = models.DateField()
    gross_amount_vnd = models.BigIntegerField(default=0)
    refund_amount_vnd = models.BigIntegerField(default=0)
    commission_amount_vnd = models.BigIntegerField(default=0)
    net_amount_vnd = models.BigIntegerField(default=0)
    status = models.CharField(
        max_length=32,
        choices=SettlementStatus.choices,
        default=SettlementStatus.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "partner_settlements"
        ordering = ["-period_end"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(gross_amount_vnd__gte=0)
                & models.Q(refund_amount_vnd__gte=0)
                & models.Q(commission_amount_vnd__gte=0),
                name="chk_settlement_amounts_non_negative",
            )
        ]
