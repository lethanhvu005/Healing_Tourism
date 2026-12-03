"""Reusable response contracts for the existing dual-envelope API."""
from functools import partial
from rest_framework import serializers as s

Text = partial(s.CharField, allow_blank=True)
Integer = s.IntegerField
Boolean = s.BooleanField


def shape(component_name, **fields):
    return type(component_name, (s.Serializer,), fields)


def dual(name, payload):
    fields = {'data': payload()}
    if hasattr(payload, 'Meta') and hasattr(payload.Meta, 'fields'):
        fields['Meta'] = type('Meta', (payload.Meta,), {'fields': [*payload.Meta.fields, 'data']})
    return type(name, (payload,), fields)


PageMeta = shape('PageMeta', page=Integer(), pageSize=Integer(), totalItems=Integer(), totalPages=Integer(),
    hasNextPage=Boolean(), hasPreviousPage=Boolean(), correlationId=Text())


def listing(name, row, *, paged=False, count=False):
    fields = {'data': row(many=True), 'results': row(many=True)}
    if paged or count:
        fields['count'] = Integer()
    if paged:
        fields['meta'] = PageMeta()
    return shape(name, **fields)


StatusResponse = shape('StatusResponse', status=Text())
DetailResponse = shape('DetailResponse', detail=Text())
IdStatusResponse = shape('IdStatusResponse', id=s.UUIDField(), status=Text())
