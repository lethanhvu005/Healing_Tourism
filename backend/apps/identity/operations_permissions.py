from apps.identity.permissions import IsStaffOrAdminUser, IsAdminOrSuperAdminUser


class IsOperationsUser(IsStaffOrAdminUser):
    """Staff may operate orders; administrators must also verify their MFA session."""
    def has_permission(self, request, view):
        super().has_permission(request, view)
        if request.user.role in ('ADMIN', 'SUPER_ADMIN'):
            return IsAdminOrSuperAdminUser().has_permission(request, view)
        return True
