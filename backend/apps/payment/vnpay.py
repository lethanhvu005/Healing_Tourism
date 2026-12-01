"""VNPay PAY v2.1.0 sandbox adapter; no card data enters this application.

Protocol: https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html
"""
import hashlib
import hmac
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
from django.conf import settings
from django.utils import timezone
from config.exceptions import DomainError


def configured():
    return bool(settings.VNPAY_TMN_CODE and settings.VNPAY_HASH_SECRET and settings.VNPAY_RETURN_URL)


def sign(params):
    query = urlencode(sorted((k, str(v)) for k, v in params.items() if k.startswith('vnp_') and k not in ('vnp_SecureHash', 'vnp_SecureHashType') and v != ''))
    return hmac.new(settings.VNPAY_HASH_SECRET.encode(), query.encode(), hashlib.sha512).hexdigest()


def checkout_url(payment, expiry, ip_address):
    if not configured():
        raise DomainError(detail='Chưa cấu hình VNPay sandbox.', code='PAYMENT_NOT_CONFIGURED', status_code=503)
    if payment.amount_due_vnd * 100 >= 10**12:
        raise DomainError(detail='Số tiền vượt giới hạn cổng thanh toán.', code='INVALID_PAYMENT_AMOUNT', status_code=422)
    local = ZoneInfo('Asia/Ho_Chi_Minh')
    params = {'vnp_Version': '2.1.0', 'vnp_Command': 'pay', 'vnp_TmnCode': settings.VNPAY_TMN_CODE,
        'vnp_Amount': payment.amount_due_vnd * 100, 'vnp_CurrCode': 'VND', 'vnp_TxnRef': payment.payment_code,
        'vnp_OrderInfo': payment.booking.booking_code, 'vnp_OrderType': 'other', 'vnp_Locale': 'vn',
        'vnp_ReturnUrl': settings.VNPAY_RETURN_URL, 'vnp_IpAddr': ip_address,
        'vnp_CreateDate': timezone.now().astimezone(local).strftime('%Y%m%d%H%M%S'),
        'vnp_ExpireDate': expiry.astimezone(local).strftime('%Y%m%d%H%M%S')}
    params['vnp_SecureHash'] = sign(params)
    return 'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?' + urlencode(sorted(params.items()))


def verify(params):
    if not configured() or not params.get('vnp_SecureHash') or not hmac.compare_digest(sign(params), params['vnp_SecureHash']):
        raise DomainError(detail='Chữ ký VNPay không hợp lệ.', code='INVALID_WEBHOOK_SIGNATURE', status_code=401)
    required = ['vnp_TmnCode', 'vnp_TxnRef', 'vnp_OrderInfo', 'vnp_Amount', 'vnp_ResponseCode', 'vnp_TransactionStatus', 'vnp_TransactionNo']
    if any(not params.get(k) for k in required) or not params['vnp_Amount'].isdigit() or len(params['vnp_Amount']) > 12 or int(params['vnp_Amount']) % 100:
        raise DomainError(detail='Phản hồi VNPay thiếu hoặc sai trường.', code='INVALID_WEBHOOK_PAYLOAD', status_code=400)
    return params


def handle_ipn(params):
    from apps.payment.services import record_payment_event
    data = verify(params)
    event = hashlib.sha256('|'.join(data[k] for k in ['vnp_TxnRef', 'vnp_TransactionNo', 'vnp_ResponseCode', 'vnp_TransactionStatus']).encode()).hexdigest()
    return record_payment_event({'event_id': event, 'payment_code': data['vnp_TxnRef'], 'booking_code': data['vnp_OrderInfo'],
        'merchant_id': data['vnp_TmnCode'], 'amount_vnd': int(data['vnp_Amount']) // 100,
        'currency': data.get('vnp_CurrCode', 'VND'), 'provider_txn_ref': data['vnp_TransactionNo'],
        'event_type': 'PAYMENT_SUCCEEDED' if data['vnp_ResponseCode'] == data['vnp_TransactionStatus'] == '00' else 'PAYMENT_FAILED'}, provider='VNPAY_SANDBOX')
