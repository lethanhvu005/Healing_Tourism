from datetime import datetime, timezone
from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied as DRFPermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

from config.middleware import get_correlation_id


class DomainError(APIException):
    """Standardized domain business rule exception producing RFC 7807 Problem Details."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Yêu cầu không hợp lệ."
    default_code = "DOMAIN_ERROR"

    def __init__(
        self,
        detail: str | None = None,
        code: str | None = None,
        status_code: int | None = None,
        title: str | None = None,
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        if status_code is not None:
            self.status_code = status_code
        self.error_code = code or self.default_code
        self.title = title or detail or self.default_detail
        self.field_errors = errors or []
        super().__init__(detail=detail or self.default_detail, code=self.error_code)


def _flatten_validation_errors(detail: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if isinstance(detail, dict):
        for field, messages in detail.items():
            if isinstance(messages, list):
                for msg in messages:
                    errors.append(
                        {
                            "field": str(field),
                            "message": str(msg),
                            "code": getattr(msg, "code", "invalid"),
                        }
                    )
            else:
                errors.append(
                    {
                        "field": str(field),
                        "message": str(messages),
                        "code": getattr(messages, "code", "invalid"),
                    }
                )
    elif isinstance(detail, list):
        for msg in detail:
            errors.append(
                {
                    "field": "non_field_errors",
                    "message": str(msg),
                    "code": getattr(msg, "code", "invalid"),
                }
            )
    return errors


def rfc7807_exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    """RFC 7807 Problem Details exception handler without stack trace leakage."""
    request = context.get("request")
    correlation_id = getattr(request, "correlation_id", None) or get_correlation_id()
    instance = request.path if request else "/api/v1"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if isinstance(exc, DomainError):
        slug = exc.error_code.lower().replace("_", "-")
        payload = {
            "type": f"https://healingtourism.vn/problems/{slug}",
            "title": exc.title,
            "status": exc.status_code,
            "detail": str(exc.detail),
            "code": exc.error_code,
            "errorCode": exc.error_code,
            "correlation_id": correlation_id,
            "correlationId": correlation_id,
            "instance": instance,
            "timestamp": now_iso,
            "errors": exc.field_errors,
            "fieldErrors": exc.field_errors,
        }
        return Response(payload, status=exc.status_code)

    if isinstance(exc, DjangoValidationError):
        errors = [
            {"field": k, "message": v[0] if isinstance(v, list) else str(v), "code": "invalid"}
            for k, v in (exc.message_dict.items() if hasattr(exc, "message_dict") else [("detail", exc.messages)])
        ]
        detail_msg = errors[0]["message"] if errors else str(exc)
        payload = {
            "type": "https://healingtourism.vn/problems/validation-error",
            "title": "Dữ liệu đầu vào không hợp lệ",
            "status": status.HTTP_400_BAD_REQUEST,
            "detail": detail_msg,
            "code": "VALIDATION_ERROR",
            "errorCode": "VALIDATION_ERROR",
            "correlation_id": correlation_id,
            "correlationId": correlation_id,
            "instance": instance,
            "timestamp": now_iso,
            "errors": errors,
            "fieldErrors": errors,
        }
        return Response(payload, status=status.HTTP_400_BAD_REQUEST)

    response = exception_handler(exc, context)
    if response is None:
        payload = {
            "type": "https://healingtourism.vn/problems/internal-server-error",
            "title": "Lỗi hệ thống nội bộ",
            "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "detail": "Đã xảy ra lỗi hệ thống nội bộ. Vui lòng cung cấp correlation_id cho bộ phận hỗ trợ.",
            "code": "INTERNAL_SERVER_ERROR",
            "errorCode": "INTERNAL_SERVER_ERROR",
            "correlation_id": correlation_id,
            "correlationId": correlation_id,
            "instance": instance,
            "timestamp": now_iso,
            "errors": [],
            "fieldErrors": [],
        }
        return Response(payload, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    status_code = response.status_code
    error_code = "VALIDATION_ERROR"
    title = "Yêu cầu không hợp lệ"
    detail_str = "Yêu cầu không thể xử lý."
    field_errors: list[dict[str, Any]] = []

    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        status_code = status.HTTP_401_UNAUTHORIZED
        error_code = getattr(exc, "default_code", "UNAUTHENTICATED").upper()
        if error_code in ("NOT_AUTHENTICATED", "AUTHENTICATION_FAILED"):
            error_code = "UNAUTHENTICATED"
        title = "Chưa xác thực người dùng"
        detail_str = str(exc.detail)
    elif isinstance(exc, (DRFPermissionDenied, PermissionDenied)):
        status_code = status.HTTP_403_FORBIDDEN
        custom_code = getattr(exc.detail, "code", None) if hasattr(exc, "detail") else None
        error_code = str(custom_code).upper() if custom_code and custom_code != "permission_denied" else "FORBIDDEN_ROLE"
        title = "Không có quyền truy cập"
        detail_str = str(getattr(exc, "detail", "Bạn không có quyền thực hiện thao tác này."))
    elif isinstance(exc, (NotFound, Http404)):
        status_code = status.HTTP_404_NOT_FOUND
        error_code = "RESOURCE_NOT_FOUND"
        title = "Không tìm thấy tài nguyên"
        detail_str = str(getattr(exc, "detail", "Tài nguyên yêu cầu không tồn tại."))
    elif isinstance(exc, Throttled):
        status_code = status.HTTP_429_TOO_MANY_REQUESTS
        error_code = "RATE_LIMIT_EXCEEDED"
        title = "Vượt quá giới hạn tần suất"
        detail_str = str(exc.detail)
    elif isinstance(exc, ValidationError):
        field_errors = _flatten_validation_errors(exc.detail)
        first_code = field_errors[0]["code"] if field_errors else "VALIDATION_ERROR"
        if str(first_code).isupper():
            error_code = str(first_code)
        detail_str = field_errors[0]["message"] if field_errors else "Dữ liệu đầu vào không hợp lệ."
    else:
        detail_str = str(getattr(exc, "detail", detail_str))
        raw_code = getattr(exc, "default_code", "ERROR")
        error_code = str(raw_code).upper()

    slug = error_code.lower().replace("_", "-")
    payload = {
        "type": f"https://healingtourism.vn/problems/{slug}",
        "title": title,
        "status": status_code,
        "detail": detail_str,
        "code": error_code,
        "errorCode": error_code,
        "correlation_id": correlation_id,
        "correlationId": correlation_id,
        "instance": instance,
        "timestamp": now_iso,
        "errors": field_errors,
        "fieldErrors": field_errors,
    }
    return Response(payload, status=status_code)
