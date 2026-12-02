from typing import Any

from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.identity.models import AuditLog, UserRole
from config.exceptions import DomainError
from config.middleware import get_correlation_id


def record_security_audit(
    request: Request,
    action: str,
    target_type: str,
    target_id: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    actor = request.user if getattr(request, "user", None) and request.user.is_authenticated else None
    AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        correlation_id=getattr(request, "correlation_id", None) or get_correlation_id(),
        ip_address=request.META.get("REMOTE_ADDR", "") or "",
        metadata_jsonb=metadata or {},
    )


def require_authenticated(request: Request) -> None:
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated or not user.is_active or getattr(user, "is_deleted", False):
        raise DomainError(
            detail="Vui lòng đăng nhập để thực hiện thao tác này.",
            code="UNAUTHENTICATED",
            status_code=status.HTTP_401_UNAUTHORIZED,
            title="Chưa đăng nhập",
        )


class IsAuthenticatedUser(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        require_authenticated(request)
        return True


class IsPartnerUser(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        require_authenticated(request)
        if request.user.role not in (UserRole.PARTNER, UserRole.ADMIN, UserRole.SUPER_ADMIN):
            record_security_audit(
                request,
                action="RBAC_DENIED_PARTNER_ROUTE",
                target_type="ENDPOINT",
                target_id=request.path,
                metadata={"role": request.user.role},
            )
            raise DomainError(
                detail="Chỉ tài khoản Đối tác (PARTNER) mới được phép truy cập.",
                code="FORBIDDEN_ROLE",
                status_code=status.HTTP_403_FORBIDDEN,
                title="Không đủ thẩm quyền vai trò",
            )
        return True


class IsStaffOrAdminUser(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        require_authenticated(request)
        if request.user.role not in (UserRole.STAFF, UserRole.ADMIN, UserRole.SUPER_ADMIN):
            record_security_audit(
                request,
                action="RBAC_DENIED_STAFF_ADMIN_ROUTE",
                target_type="ENDPOINT",
                target_id=request.path,
                metadata={"role": request.user.role},
            )
            raise DomainError(
                detail="Bạn không có quyền truy cập khu vực vận hành quản trị.",
                code="FORBIDDEN_ROLE",
                status_code=status.HTTP_403_FORBIDDEN,
                title="Truy cập quản trị bị từ chối",
            )
        return True


class IsAdminOrSuperAdminUser(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        require_authenticated(request)
        if request.user.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
            record_security_audit(
                request,
                action="RBAC_DENIED_ADMIN_ROUTE",
                target_type="ENDPOINT",
                target_id=request.path,
                metadata={"role": request.user.role},
            )
            raise DomainError(
                detail="Thao tác này yêu cầu quyền ADMIN hoặc SUPER_ADMIN.",
                code="FORBIDDEN_ROLE",
                status_code=status.HTTP_403_FORBIDDEN,
                title="Truy cập quản trị cấp cao bị từ chối",
            )
        session = getattr(request, "session", None)
        if not session or session.get("mfa_verified") is not True:
            record_security_audit(
                request,
                action="MFA_REQUIRED_DENIED",
                target_type="ENDPOINT",
                target_id=request.path,
                metadata={"role": request.user.role},
            )
            raise DomainError(
                detail="Tài khoản quản trị phải hoàn tất xác thực MFA trước khi thực hiện thao tác này.",
                code="MFA_REQUIRED",
                status_code=status.HTTP_403_FORBIDDEN,
                title="Yêu cầu xác thực MFA",
            )
        return True
