"""Independent fixtures for the documented pipe-delimited querydr protocol."""
import hashlib
import hmac
from types import SimpleNamespace

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.payment.vnpay import query_dr
from config.exceptions import DomainError


@pytest.mark.parametrize('change', ['none', 'signature', 'merchant', 'amount', 'type', 'promotion'])
@override_settings(VNPAY_TMN_CODE='TESTTMN', VNPAY_HASH_SECRET='A' * 32, VNPAY_RETURN_URL='https://example.test/ret')
def test_query_response_is_authenticated_and_bound_to_original_payment(change):
    payment = SimpleNamespace(payment_code='payment-original', amount_due_vnd=2000000,
        created_at=timezone.now(), booking=SimpleNamespace(booking_code='HT-TEST'),
        checkout_url='https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?vnp_CreateDate=20261201123456')

    def transport(url, payload):
        assert payload['vnp_TransactionDate'] == '20261201123456'
        response = dict(zip(
            ('vnp_ResponseId', 'vnp_Command', 'vnp_ResponseCode', 'vnp_Message',
             'vnp_TmnCode', 'vnp_TxnRef', 'vnp_Amount', 'vnp_BankCode', 'vnp_PayDate',
             'vnp_TransactionNo', 'vnp_TransactionType', 'vnp_TransactionStatus', 'vnp_OrderInfo',
             'vnp_PromotionCode', 'vnp_PromotionAmount'),
            ('response-1', 'querydr', '00', 'Success', 'TESTTMN', 'payment-original',
             '200000000', 'NCB', '20261201123459', '123456', '01', '00', 'Test order', '', ''),
        ))
        if change == 'merchant':
            response['vnp_TmnCode'] = 'OTHER'
        if change == 'amount':
            response['vnp_Amount'] = '100'
        if change == 'type':
            response['vnp_TransactionType'] = '03'
        # Dict insertion order is the independent protocol order above.
        raw = '|'.join(response.values())
        response['vnp_SecureHash'] = hmac.new(b'A' * 32, raw.encode(), hashlib.sha512).hexdigest()
        if change == 'signature':
            response['vnp_SecureHash'] = 'untrusted'
        if change == 'promotion':
            response['vnp_PromotionAmount'] = '100000'
        return response

    if change == 'none':
        assert query_dr(payment, transport=transport)['vnp_TransactionStatus'] == '00'
    else:
        with pytest.raises(DomainError):
            query_dr(payment, transport=transport)
