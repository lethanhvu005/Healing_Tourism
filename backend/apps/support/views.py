from apps.support import schemas as api_schemas
from config.schema_parameters import PAGES, TICKET_PARAMETERS
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.booking.models import Booking
from apps.content.services import emit_event
from apps.identity.permissions import IsAuthenticatedUser, IsAdminOrSuperAdminUser, record_security_audit
from apps.support.models import SupportTicket, TicketMessage
from config.exceptions import DomainError
from config.pagination import BoundedPageNumberPagination


class TicketInput(serializers.Serializer):
    subject = serializers.CharField(min_length=3, max_length=200)
    message = serializers.CharField(min_length=3, max_length=5000)
    email = serializers.EmailField(required=False)
    bookingId = serializers.UUIDField(required=False)


class ReplyInput(serializers.Serializer):
    message = serializers.CharField(min_length=3, max_length=5000)
    expectedStatus = serializers.ChoiceField(choices=['OPEN', 'IN_PROGRESS', 'CLOSED'])
    status = serializers.ChoiceField(choices=['OPEN', 'IN_PROGRESS', 'CLOSED'], required=False)


def scope(request):
    IsAuthenticatedUser().has_permission(request, None)
    if request.user.role in ('ADMIN', 'SUPER_ADMIN'):
        IsAdminOrSuperAdminUser().has_permission(request, None)
    if request.user.role in ('STAFF', 'ADMIN', 'SUPER_ADMIN'):
        return SupportTicket.objects.all()
    return SupportTicket.objects.filter(user=request.user)


def summary(ticket):
    return {'id': str(ticket.pk), 'subject': ticket.subject, 'status': ticket.status, 'createdAt': ticket.created_at.isoformat()}


@method_decorator(csrf_protect, name='dispatch')
class TicketListView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'
    def get_throttles(self):
        return super().get_throttles() if self.request.method == 'POST' else []
    @extend_schema(responses=api_schemas.Tickets, parameters=TICKET_PARAMETERS)
    def get(self, request):
        qs = scope(request).order_by('-created_at', 'id')
        status = request.query_params.get('status')
        if status:
            if status not in ('OPEN', 'IN_PROGRESS', 'CLOSED'):
                raise serializers.ValidationError('Trạng thái không hợp lệ.')
            qs = qs.filter(status=status)
        pager = BoundedPageNumberPagination()
        return pager.get_paginated_response([summary(t) for t in pager.paginate_queryset(qs, request)])
    @extend_schema(request=TicketInput, responses={201: api_schemas.Ticket})
    @transaction.atomic
    def post(self, request):
        form = TicketInput(data=request.data); form.is_valid(raise_exception=True)
        p = form.validated_data
        user = request.user if request.user.is_authenticated else None
        booking = None
        if p.get('bookingId'):
            booking = Booking.objects.filter(pk=p['bookingId'], user=user).first() if user else None
            if not booking:
                raise DomainError(detail='Không tìm thấy đơn của bạn.', code='NOT_FOUND', status_code=404)
        email = user.email if user else p.get('email')
        if not email:
            raise serializers.ValidationError('Cần email liên hệ.')
        ticket = SupportTicket.objects.create(user=user, contact_email=email, booking=booking, subject=p['subject'])
        message = TicketMessage.objects.create(ticket=ticket, actor=user, body=p['message'], to_status='OPEN')
        emit_event(key=f'support:{message.pk}', event='SUPPORT_RECEIVED', user=user, email=email, payload={'ticketId': str(ticket.pk), 'messageId': str(message.pk)})
        return Response(summary(ticket), status=201)


class TicketDetailView(APIView):
    permission_classes = [IsAuthenticatedUser]
    @extend_schema(operation_id='support_ticket_detail', responses=api_schemas.TicketDetail, parameters=PAGES)
    def get(self, request, pk):
        ticket = scope(request).filter(pk=pk).first()
        if not ticket:
            raise DomainError(detail='Không tìm thấy yêu cầu.', code='NOT_FOUND', status_code=404)
        pager = BoundedPageNumberPagination()
        rows = pager.paginate_queryset(ticket.messages.select_related('actor').order_by('created_at', 'id'), request)
        messages = pager.get_paginated_response([{'id': str(m.pk), 'message': m.body, 'role': m.actor.role if m.actor else 'GUEST',
            'fromStatus': m.from_status, 'toStatus': m.to_status, 'createdAt': m.created_at.isoformat()} for m in rows]).data
        return Response({**summary(ticket), 'messages': messages})
    @extend_schema(operation_id='support_ticket_reply', request=ReplyInput, responses=api_schemas.Ticket)
    @transaction.atomic
    def post(self, request, pk):
        form = ReplyInput(data=request.data); form.is_valid(raise_exception=True)
        ticket = scope(request).select_for_update().filter(pk=pk).first()
        if not ticket:
            raise DomainError(detail='Không tìm thấy yêu cầu.', code='NOT_FOUND', status_code=404)
        p = form.validated_data
        if ticket.status != p['expectedStatus']:
            raise DomainError(detail='Yêu cầu đã thay đổi. Tải lại trước khi trả lời.', code='STALE_TICKET', status_code=409)
        staff = request.user.role in ('STAFF', 'ADMIN', 'SUPER_ADMIN')
        if not staff and (ticket.status == 'CLOSED' or p.get('status', ticket.status) != ticket.status):
            raise DomainError(detail='Bạn không có quyền đổi trạng thái yêu cầu.', code='FORBIDDEN_ROLE', status_code=403)
        previous = ticket.status
        ticket.status = p.get('status', ticket.status)
        ticket.save(update_fields=['status'])
        message = TicketMessage.objects.create(ticket=ticket, actor=request.user, body=p['message'], from_status=previous, to_status=ticket.status)
        record_security_audit(request, 'SUPPORT_REPLIED', 'SupportTicket', str(pk), {'from': previous, 'to': ticket.status})
        emit_event(key=f'support:{message.pk}', event='SUPPORT_UPDATED', user=ticket.user, email=ticket.contact_email, payload={'ticketId': str(pk), 'messageId': str(message.pk)})
        return Response(summary(ticket))
