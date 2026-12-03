from apps.booking import schemas as api_schemas
from config.schema_parameters import PAGES
import csv
import io
from datetime import datetime, time, timedelta

from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking, BookingStatus
from apps.booking.operations import transition_order, set_customer_active
from apps.booking.views import _serialize_booking
from apps.catalog.models import Tour
from apps.identity.models import User, AuditLog
from apps.identity.permissions import IsAdminOrSuperAdminUser, record_security_audit
from apps.identity.operations_permissions import IsOperationsUser
from apps.partner.models import Partner
from apps.payment.models import Payment, PaymentTransaction, Refund
from config.pagination import BoundedPageNumberPagination
from config.exceptions import DomainError


class OperationFilters(serializers.Serializer):
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)
    q = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    status = serializers.ChoiceField(choices=BookingStatus.values, required=False)
    report = serializers.ChoiceField(choices=['bookings', 'receipts', 'refunds', 'customers'], default='bookings')

    def validate(self, data):
        data.setdefault('end', timezone.localdate())
        if not 1970 <= data['end'].year <= 2100:
            raise serializers.ValidationError('Chọn năm trong khoảng 1970–2100.')
        data.setdefault('start', data['end'] - timedelta(days=29))
        if not 1970 <= data['start'].year <= data['end'].year <= 2100 or not 0 <= (data['end'] - data['start']).days <= 365:
            raise serializers.ValidationError('Chọn khoảng ngày hợp lệ, tối đa 366 ngày.')
        return data


def filters(request):
    form = OperationFilters(data=request.query_params)
    form.is_valid(raise_exception=True)
    return form.validated_data


def during(qs, p, field='created_at'):
    start = timezone.make_aware(datetime.combine(p['start'], time.min))
    end = timezone.make_aware(datetime.combine(p['end'] + timedelta(days=1), time.min))
    return qs.filter(**{field+'__gte': start, field+'__lt': end})


def total(qs, field):
    return qs.aggregate(amount=Sum(field))['amount'] or 0


def orders(p):
    qs = during(Booking.objects.all(), p)
    if p.get('status'):
        qs = qs.filter(status=p['status'])
    if p['q']:
        qs = qs.filter(Q(booking_code__icontains=p['q']) | Q(contact_name__icontains=p['q']) | Q(contact_email__icontains=p['q']))
    return qs


def order_row(booking):
    return {'id': str(booking.pk), 'bookingCode': booking.booking_code, 'status': booking.status,
        'tourTitle': booking.price_snapshot_jsonb.get('tourTitle', ''), 'guestCount': booking.guest_count,
        'finalAmountVnd': booking.final_amount_vnd, 'createdAt': booking.created_at.isoformat()}


class DashboardSerializer(serializers.Serializer):
    start = serializers.DateField()
    end = serializers.DateField()
    orderCount = serializers.IntegerField()
    confirmedOrderValueVnd = serializers.IntegerField()
    receivedVnd = serializers.IntegerField()
    refundedVnd = serializers.IntegerField()
    netReceivedVnd = serializers.IntegerField()
    pendingRefundVnd = serializers.IntegerField()
    reconciliationVnd = serializers.IntegerField()
    cancellationRate = serializers.FloatField()
    customerCount = serializers.IntegerField()
    tourCount = serializers.IntegerField()
    partnerCount = serializers.IntegerField()
    bestsellers = api_schemas.Bestseller(many=True)


class OperationsDashboardView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(parameters=[OperationFilters], responses=DashboardSerializer)
    def get(self, request):
        p = filters(request)
        if p['q'] or p.get('status'):
            raise serializers.ValidationError('Dashboard chỉ lọc khoảng ngày; tìm kiếm và trạng thái dùng trong danh sách đơn.')
        bookings = orders(p)
        confirmed = bookings.filter(status__in=['CONFIRMED', 'IN_PROGRESS', 'COMPLETED'])
        receipts = during(PaymentTransaction.objects.filter(outcome='CONFIRMED', event_type='PAYMENT_SUCCEEDED', currency='VND'), p)
        refunded = during(Refund.objects.filter(status='COMPLETED').exclude(provider_refund_ref=''), p, 'updated_at')
        received_amount, refund_amount = total(receipts, 'amount_vnd'), total(refunded, 'amount_vnd')
        order_count = bookings.count()
        bestsellers = confirmed.values('departure__tour_id', 'price_snapshot_jsonb__tourTitle').annotate(orders=Count('pk'), guests=Sum('guest_count')).order_by('-orders', 'departure__tour_id')[:10]
        return Response({'start': p['start'], 'end': p['end'], 'orderCount': order_count,
            'confirmedOrderValueVnd': total(confirmed, 'final_amount_vnd'), 'receivedVnd': received_amount,
            'refundedVnd': refund_amount, 'netReceivedVnd': received_amount-refund_amount,
            'pendingRefundVnd': total(during(Refund.objects.exclude(status__in=['COMPLETED', 'REJECTED']), p), 'amount_vnd'),
            'reconciliationVnd': total(during(Payment.objects.filter(status='RECONCILE_REQUIRED'), p), 'amount_paid_vnd'),
            'cancellationRate': round(bookings.filter(status='CANCELLED').count() / order_count * 100, 2) if order_count else 0,
            'customerCount': during(User.objects.filter(role='CUSTOMER', is_deleted=False), p).count(),
            'tourCount': during(Tour.objects.all(), p).count(), 'partnerCount': during(Partner.objects.all(), p).count(),
            'bestsellers': [{'tourId': str(row['departure__tour_id'] or ''), 'title': row['price_snapshot_jsonb__tourTitle'] or '', 'orders': row['orders'], 'guests': row['guests']} for row in bestsellers]})


class OperationActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['CONFIRM', 'CANCEL', 'START', 'COMPLETE'])
    expectedStatus = serializers.ChoiceField(choices=BookingStatus.values)
    reason = serializers.CharField(min_length=3, max_length=500)


class OperationsBookingsView(APIView):
    permission_classes = [IsOperationsUser]

    @extend_schema(operation_id='operations_bookings_list', parameters=[OperationFilters, *PAGES], responses=api_schemas.OrderPage)
    def get(self, request):
        page = BoundedPageNumberPagination()
        rows = page.paginate_queryset(orders(filters(request)).order_by('-created_at', 'id'), request)
        return page.get_paginated_response([order_row(b) for b in rows])


class OperationsBookingView(APIView):
    permission_classes = [IsOperationsUser]

    @extend_schema(responses=api_schemas.Booking)
    def get(self, request, pk):
        booking = Booking.objects.select_related('hold').prefetch_related('guests', 'status_history', 'payments', 'refunds').filter(pk=pk).first()
        if not booking:
            raise DomainError(detail='Không tìm thấy đơn.', code='NOT_FOUND', status_code=404)
        data = _serialize_booking(booking)
        # Operational staff need contacts/guest names, never payment provider references or private medical notes.
        if request.user.role == 'STAFF':
            data.pop('payments', None)
            data.pop('refunds', None)
        record_security_audit(request, 'OPERATIONS_BOOKING_VIEWED', 'Booking', str(pk))
        return Response(data)

    @extend_schema(request=OperationActionSerializer, responses=api_schemas.OrderRow)
    def post(self, request, pk):
        form = OperationActionSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        p = form.validated_data
        booking = transition_order(request, pk, p['action'], p['expectedStatus'], p['reason'])
        return Response(order_row(booking))


def customer_row(user):
    # Name/email only in the restricted customer view. No health/emergency/avatar export.
    profile = getattr(user, 'profile', None)
    return {'id': str(user.pk), 'name': profile.full_name if profile else '', 'email': user.email,
        'active': user.is_active, 'deleted': user.is_deleted, 'createdAt': user.created_at.isoformat()}


class CustomerAccessSerializer(serializers.Serializer):
    active = serializers.BooleanField()
    expectedActive = serializers.BooleanField()


class OperationsCustomersView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(operation_id='operations_customers_list', parameters=[OperationFilters, *PAGES], responses=api_schemas.CustomerPage)
    def get(self, request):
        p = filters(request)
        qs = during(User.objects.filter(role='CUSTOMER').select_related('profile'), p)
        if p['q']:
            qs = qs.filter(Q(email__icontains=p['q']) | Q(profile__full_name__icontains=p['q']))
        page = BoundedPageNumberPagination()
        rows = page.paginate_queryset(qs.order_by('-created_at', 'id'), request)
        return page.get_paginated_response([customer_row(u) for u in rows])


class OperationsCustomerView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(responses=api_schemas.CustomerDetail, parameters=PAGES)
    def get(self, request, pk):
        user = User.objects.filter(pk=pk, role='CUSTOMER').select_related('profile').first()
        if not user:
            raise DomainError(detail='Không tìm thấy khách hàng.', code='NOT_FOUND', status_code=404)
        page = BoundedPageNumberPagination()
        rows = page.paginate_queryset(Booking.objects.filter(user=user).order_by('-created_at', 'id'), request)
        data = page.get_paginated_response([order_row(b) for b in rows]).data
        record_security_audit(request, 'CUSTOMER_HISTORY_VIEWED', 'User', str(pk))
        return Response({'customer': customer_row(user), 'bookings': data})

    @extend_schema(request=CustomerAccessSerializer, responses=api_schemas.CustomerRow)
    def patch(self, request, pk):
        form = CustomerAccessSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        p = form.validated_data
        return Response(customer_row(set_customer_active(request, pk, p['active'], p['expectedActive'])))


class OperationsAuditView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(parameters=[OperationFilters, *PAGES], responses=api_schemas.AuditPage)
    def get(self, request):
        p = filters(request)
        qs = during(AuditLog.objects.all(), p)
        if p['q']:
            qs = qs.filter(Q(action__icontains=p['q']) | Q(target_id__icontains=p['q']) | Q(correlation_id__icontains=p['q']))
        page = BoundedPageNumberPagination()
        rows = page.paginate_queryset(qs.order_by('-created_at', 'id'), request)
        # Historical metadata can contain legacy free text: expose only an explicit safe subset.
        allowed = {'from', 'to', 'amountVnd', 'status', 'role', 'fromActive', 'toActive', 'old_price_vnd', 'new_price_vnd', 'reasonProvided', 'provider'}
        return page.get_paginated_response([{'id': str(a.pk), 'actorId': str(a.actor_id or ''), 'action': a.action,
            'targetType': a.target_type, 'targetId': a.target_id, 'correlationId': a.correlation_id, 'createdAt': a.created_at.isoformat(),
            'changes': {k: v for k, v in a.metadata_jsonb.items() if k in allowed}} for a in rows])


def csv_cell(value):
    value = str(value if value is not None else '')
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')) or value.startswith(('\t', '\r', '\n')) else value


class OperationsReportView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(parameters=[OperationFilters], responses={(200, 'text/csv'): str})
    def get(self, request):
        p = filters(request)
        if p['report'] != 'bookings' and (p['q'] or p.get('status')):
            raise serializers.ValidationError('Bộ lọc tìm kiếm/trạng thái chỉ áp dụng cho báo cáo đơn.')
        if p['report'] == 'bookings':
            qs = orders(p).order_by('created_at', 'id')
            headings = ['booking_code', 'status', 'guest_count', 'final_amount_vnd', 'created_at']
        elif p['report'] == 'receipts':
            qs = during(PaymentTransaction.objects.filter(outcome='CONFIRMED', event_type='PAYMENT_SUCCEEDED', currency='VND'), p).order_by('created_at', 'id')
            headings = ['id', 'booking__booking_code', 'amount_vnd', 'currency', 'created_at']
        elif p['report'] == 'refunds':
            qs = during(Refund.objects.filter(status='COMPLETED').exclude(provider_refund_ref=''), p, 'updated_at').order_by('updated_at', 'id')
            headings = ['id', 'booking__booking_code', 'amount_vnd', 'status', 'updated_at']
        else:
            qs = during(User.objects.filter(role='CUSTOMER', is_deleted=False), p).order_by('created_at', 'id')
            headings = ['id', 'is_active', 'created_at']
        # Cap before serialization and never dump unrestricted PII or provider payloads.
        rows = list(qs.values_list(*headings)[:5001])
        if len(rows) > 5000:
            raise DomainError(detail='Báo cáo vượt 5.000 dòng. Thu hẹp khoảng ngày.', code='REPORT_TOO_LARGE', status_code=422)
        stream = io.StringIO()
        stream.write('\ufeff')
        writer = csv.writer(stream)
        writer.writerow(headings)
        writer.writerows([[csv_cell(v) for v in row] for row in rows])
        record_security_audit(request, 'REPORT_EXPORTED', 'Report', p['report'], {'rowCount': len(rows), 'start': str(p['start']), 'end': str(p['end'])})
        response = HttpResponse(stream.getvalue(), content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{p["report"]}-{p["start"]}-{p["end"]}.csv"'
        return response
