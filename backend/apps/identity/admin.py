from django.contrib import admin
from apps.identity.admin_access import CatalogAdminAccess
from apps.identity.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ('created_at', 'action', 'actor_id', 'target_type', 'target_id', 'correlation_id')
    list_filter = ('action', 'target_type')
    search_fields = ('target_id', 'correlation_id')
    fields = ('created_at', 'action', 'actor_id', 'target_type', 'target_id', 'correlation_id')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
