from django.contrib import admin
from django import forms
from django.db import transaction
from apps.inventory.models import TourDeparture, MaintenanceHeartbeat, PackageQuota
from apps.identity.admin_access import CatalogAdminAccess
from apps.identity.permissions import record_security_audit


@admin.register(PackageQuota)
class PackageQuotaAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ("departure", "package", "capacity")
    list_select_related = ("departure", "package")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TourDeparture)
class TourDepartureAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ("tour", "start_date", "status", "max_capacity", "confirmed_seats", "active_hold_seats", "booking_cutoff_at")
    readonly_fields = ("confirmed_seats", "active_hold_seats")
    list_filter = ("status",)
    search_fields = ("tour__title",)

    def get_form(self, request, obj=None, **kwargs):
        parent = super().get_form(request, obj, **kwargs)
        class DepartureForm(parent):
            def clean(self):
                data = super().clean()
                if self.instance.pk and not self.instance._state.adding:
                    current = TourDeparture.objects.select_for_update().get(pk=self.instance.pk)
                    used = current.active_hold_seats + current.confirmed_seats
                    if data.get('max_capacity', 0) < used:
                        self.add_error('max_capacity', 'Không được giảm dưới số chỗ đang giữ và đã xác nhận.')
                    if used and any(data.get(field) != getattr(current, field) for field in ('tour', 'start_date', 'end_date')):
                        raise forms.ValidationError('Lịch có khách phải đi qua quy trình đổi lịch, giữ nguyên snapshot đơn.')
                    if used and data.get('status') in ('CANCELLED', 'COMPLETED') and data['status'] != current.status:
                        raise forms.ValidationError('Không đổi trạng thái trực tiếp khi còn chỗ đã giữ/xác nhận; dùng quy trình xử lý đơn.')
                    self.instance.confirmed_seats = current.confirmed_seats
                    self.instance.active_hold_seats = current.active_hold_seats
                return data
        return DepartureForm

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        old = TourDeparture.objects.select_for_update().filter(pk=obj.pk).first()
        if old:
            obj.confirmed_seats, obj.active_hold_seats = old.confirmed_seats, old.active_hold_seats
        obj.full_clean()
        obj.save()
        record_security_audit(request, 'DEPARTURE_UPDATED', 'TourDeparture', str(obj.pk), {
            'from': old.status if old else None, 'to': obj.status,
            'oldCapacity': old.max_capacity if old else None, 'newCapacity': obj.max_capacity})


@admin.register(MaintenanceHeartbeat)
class MaintenanceHeartbeatAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ("name", "last_started_at", "last_finished_at", "last_error", "released_count")
    readonly_fields = ("name", "last_started_at", "last_finished_at", "last_error", "released_count")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
