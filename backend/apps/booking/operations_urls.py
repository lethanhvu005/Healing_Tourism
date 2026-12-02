from django.urls import path
from apps.booking.operations_views import (
    OperationsDashboardView, OperationsBookingsView, OperationsBookingView,
    OperationsCustomersView, OperationsCustomerView, OperationsAuditView, OperationsReportView,
)

urlpatterns = [
    path('dashboard/', OperationsDashboardView.as_view()),
    path('bookings/', OperationsBookingsView.as_view()),
    path('bookings/<uuid:pk>/', OperationsBookingView.as_view()),
    path('customers/', OperationsCustomersView.as_view()),
    path('customers/<uuid:pk>/', OperationsCustomerView.as_view()),
    path('audit/', OperationsAuditView.as_view()),
    path('reports/', OperationsReportView.as_view()),
]
