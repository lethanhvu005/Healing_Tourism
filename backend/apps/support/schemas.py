from rest_framework import serializers as s
from config.schema_helpers import shape, listing, Text

Ticket = shape('SupportTicketResponse', id=s.UUIDField(), subject=Text(), status=Text(), createdAt=s.DateTimeField())
Tickets = listing('SupportTicketsPage', Ticket, paged=True)
Message = shape('TicketMessageResponse', id=s.UUIDField(), message=Text(), role=Text(), fromStatus=Text(), toStatus=Text(), createdAt=s.DateTimeField())
Messages = listing('TicketMessagesPage', Message, paged=True)
TicketDetail = type('SupportTicketDetail', (Ticket,), {'messages': Messages()})
