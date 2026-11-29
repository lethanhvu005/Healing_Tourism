from rest_framework import serializers

from apps.partner.models import Partner, PartnerSettlement


class PartnerSerializer(serializers.ModelSerializer):
    companyName = serializers.CharField(source="company_name", read_only=True)
    taxCode = serializers.CharField(source="tax_code", read_only=True)
    travelLicenseNo = serializers.CharField(source="legal_registration_number", read_only=True)
    verificationStatus = serializers.CharField(source="verification_status", read_only=True)
    commissionRateBps = serializers.IntegerField(source="commission_rate_bps", read_only=True)

    class Meta:
        model = Partner
        fields = [
            "id",
            "user",
            "company_name",
            "companyName",
            "slug",
            "tax_code",
            "taxCode",
            "legal_registration_number",
            "travelLicenseNo",
            "verification_status",
            "verificationStatus",
            "commission_rate_bps",
            "commissionRateBps",
            "is_demo_data",
            "created_at",
        ]
        read_only_fields = ["id", "user", "verification_status", "commission_rate_bps", "created_at"]


class PartnerSettlementSerializer(serializers.ModelSerializer):
    grossAmountVnd = serializers.IntegerField(source="gross_amount_vnd", read_only=True)
    refundAmountVnd = serializers.IntegerField(source="refund_amount_vnd", read_only=True)
    commissionAmountVnd = serializers.IntegerField(source="commission_amount_vnd", read_only=True)
    netAmountVnd = serializers.IntegerField(source="net_amount_vnd", read_only=True)

    class Meta:
        model = PartnerSettlement
        fields = [
            "id",
            "partner",
            "period_start",
            "period_end",
            "gross_amount_vnd",
            "grossAmountVnd",
            "refund_amount_vnd",
            "refundAmountVnd",
            "commission_amount_vnd",
            "commissionAmountVnd",
            "net_amount_vnd",
            "netAmountVnd",
            "status",
            "created_at",
        ]
