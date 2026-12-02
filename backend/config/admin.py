from django.contrib.admin import AdminSite
from django.contrib.admin.apps import AdminConfig
from django.http import HttpResponseRedirect


class OperationsAdminSite(AdminSite):
    site_header = 'Healing Tourism — Dữ liệu nghiệp vụ'
    site_url = '/management/catalog'

    def has_permission(self, request):
        user = request.user
        return bool(user.is_authenticated and user.is_active and not user.is_deleted
            and user.role in ('ADMIN', 'SUPER_ADMIN') and request.session.get('mfa_verified') is True)

    def login(self, request, extra_context=None):
        # The React login flow supports the same session's TOTP challenge.
        return HttpResponseRedirect('/login?next=/management/catalog')


class OperationsAdminConfig(AdminConfig):
    default_site = 'config.admin.OperationsAdminSite'
