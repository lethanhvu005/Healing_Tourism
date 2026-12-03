from rest_framework import serializers as s
from config.schema_helpers import shape, listing, Text, Integer, Boolean

Block = shape('ContentBlock', type=Text(), text=Text(), url=Text(required=False))
Entry = shape('ContentEntryResponse', id=s.UUIDField(), kind=Text(), slug=Text(), title=Text(), summary=Text(), blocks=Block(many=True),
    category=Text(allow_null=True), imageUrl=Text(), seoTitle=Text(), seoDescription=Text(), updatedAt=s.DateTimeField())
Entries = listing('ContentEntriesPage', Entry, paged=True)
Category = shape('ContentCategoryResponse', slug=Text(), name=Text())
Categories = listing('ContentCategoriesPage', Category, paged=True)
Review = shape('ReviewResponse', id=s.UUIDField(), rating=Integer(min_value=1, max_value=5), comment=Text(), verifiedParticipant=Boolean(), providerReply=Text(),
    createdAt=s.DateTimeField(), canReply=Boolean(), images=s.ListField(child=Text()))
Reviews = listing('ReviewsPage', Review, paged=True)
Notice = shape('InboxNotice', id=s.UUIDField(), event=Text(), read=Boolean(), emailStatus=Text(), createdAt=s.DateTimeField(),
    bookingId=s.UUIDField(allow_null=True), ticketId=s.UUIDField(allow_null=True))
Inbox = listing('InboxPage', Notice, paged=True)
Newsletter = shape('NewsletterRequestResponse', status=Text(), detail=Text())
ReviewUpload = shape('ReviewUpload', bookingId=s.UUIDField(), rating=Integer(min_value=1, max_value=5), comment=s.CharField(min_length=3, max_length=5000),
    images=s.ListField(child=s.FileField(), max_length=3, required=False))
