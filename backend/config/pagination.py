import math
from typing import Any

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from config.middleware import get_correlation_id


class BoundedPageNumberPagination(PageNumberPagination):
    """Bounded pagination (max 50 for public endpoints, 100 for admin) with dual envelope support."""

    page_size = 12
    page_size_query_param = "pageSize"
    max_page_size = 50

    def get_page_size(self, request: Any) -> int:
        # Support both pageSize and page_size query params
        raw_size = request.query_params.get("pageSize") or request.query_params.get("page_size")
        max_allowed = 100 if request.path.startswith("/api/v1/admin") else self.max_page_size
        if raw_size:
            try:
                val = int(raw_size)
                if val > 0:
                    return min(val, max_allowed)
            except (TypeError, ValueError):
                pass
        return self.page_size

    def get_paginated_response(self, data: list[Any]) -> Response:
        total_items = self.page.paginator.count if self.page else len(data)
        page_size = self.get_page_size(self.request) or self.page_size
        current_page = self.page.number if self.page else 1
        total_pages = max(1, math.ceil(total_items / page_size)) if total_items > 0 else 0
        has_next = self.page.has_next() if self.page else False
        has_prev = self.page.has_previous() if self.page else False
        cid = getattr(self.request, "correlation_id", None) or get_correlation_id()

        return Response(
            {
                "data": data,
                "results": data,
                "count": total_items,
                "meta": {
                    "page": current_page,
                    "pageSize": page_size,
                    "totalItems": total_items,
                    "totalPages": total_pages,
                    "hasNextPage": has_next,
                    "hasPreviousPage": has_prev,
                    "correlationId": cid,
                },
            }
        )

    def get_paginated_response_schema(self, schema: dict[str, Any]) -> dict[str, Any]:
        return {
            "type": "object",
            "required": ["data", "meta"],
            "properties": {
                "data": schema,
                "results": schema,
                "count": {"type": "integer"},
                "meta": {
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer"},
                        "pageSize": {"type": "integer"},
                        "totalItems": {"type": "integer"},
                        "totalPages": {"type": "integer"},
                        "hasNextPage": {"type": "boolean"},
                        "hasPreviousPage": {"type": "boolean"},
                        "correlationId": {"type": "string"},
                    },
                },
            },
        }
