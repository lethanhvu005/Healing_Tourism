from django.contrib import admin
from apps.booking.models import Voucher, VoucherRedemption
from apps.identity.admin_access import CatalogAdminAccess


@admin.register(Voucher)
class VoucherAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ("code", "kind", "value", "starts_at", "ends_at", "is_active", "total_limit", "per_user_limit")
    list_filter = ("kind", "is_active")
    search_fields = ("code",)


@admin.register(VoucherRedemption)
class VoucherRedemptionAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ("voucher", "booking", "user", "status", "discount_vnd", "created_at")
    list_filter = ("status",)
    readonly_fields = ("voucher", "booking", "user", "status", "discount_vnd", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
