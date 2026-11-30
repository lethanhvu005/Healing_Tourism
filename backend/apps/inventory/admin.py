from django.contrib import admin
from apps.inventory.models import TourDeparture, MaintenanceHeartbeat, PackageQuota


@admin.register(PackageQuota)
class PackageQuotaAdmin(admin.ModelAdmin):
    list_display = ("departure", "package", "capacity")
    list_select_related = ("departure", "package")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TourDeparture)
class TourDepartureAdmin(admin.ModelAdmin):
    list_display = ("tour", "start_date", "status", "max_capacity", "confirmed_seats", "active_hold_seats", "booking_cutoff_at")
    readonly_fields = ("confirmed_seats", "active_hold_seats")
    list_filter = ("status",)
    search_fields = ("tour__title",)


@admin.register(MaintenanceHeartbeat)
class MaintenanceHeartbeatAdmin(admin.ModelAdmin):
    list_display = ("name", "last_started_at", "last_finished_at", "last_error", "released_count")
    readonly_fields = ("name", "last_started_at", "last_finished_at", "last_error", "released_count")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
