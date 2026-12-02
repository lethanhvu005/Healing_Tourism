from apps.identity.permissions import record_security_audit


class CatalogAdminAccess:
    """Role grants for catalog models only; financial/user/role models are not editable."""
    def has_module_permission(self, request):
        return self.admin_site.has_permission(request)

    def has_view_permission(self, request, obj=None):
        return self.admin_site.has_permission(request)

    def has_add_permission(self, request, obj=None):
        return self.admin_site.has_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.admin_site.has_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False  # Hide/archive or deactivate instead of deleting history.

    def log_change(self, request, obj, message):
        record_security_audit(request, 'CATALOG_ADMIN_CHANGED', type(obj).__name__, str(obj.pk))
        return super().log_change(request, obj, message)

    def log_addition(self, request, obj, message):
        record_security_audit(request, 'CATALOG_ADMIN_CREATED', type(obj).__name__, str(obj.pk))
        return super().log_addition(request, obj, message)
