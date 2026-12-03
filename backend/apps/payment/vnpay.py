"""VNPay PAY v2.1.0 sandbox adapter; no card data enters this application.

Protocol: https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html
"""
import hashlib
import hmac
import json
import urllib.request
import uuid
from urllib.parse import urlencode, urlparse, parse_qs
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone

from config.exceptions import DomainError


VNPAY_API_URL = "https://sandbox.vnpayment.vn/merchant_webapi/api/transaction"

# VNPay querydr/refund response checksum order differs from the PAY redirect API.
# https://sandbox.vnpayment.vn/apis/docs/truy-van-hoan-tien/querydr&refund.html
API_RESPONSE_FIELDS = (
    'vnp_ResponseId', 'vnp_Command', 'vnp_ResponseCode', 'vnp_Message',
    'vnp_TmnCode', 'vnp_TxnRef', 'vnp_Amount', 'vnp_BankCode', 'vnp_PayDate',
    'vnp_TransactionNo', 'vnp_TransactionType', 'vnp_TransactionStatus', 'vnp_OrderInfo',
)


def verify_api_response(response, request):
    fields = API_RESPONSE_FIELDS
    if request['vnp_Command'] == 'querydr':
        fields += ('vnp_PromotionCode', 'vnp_PromotionAmount')
    if not isinstance(response, dict) or any(
        not isinstance(response.get(key, ''), (str, int)) for key in (*fields, 'vnp_SecureHash')
    ):
        raise DomainError(detail='Invalid VNPay response.', code='INVALID_PROVIDER_RESPONSE', status_code=502)
    signature = _sign_api_data('|'.join(str(response.get(key, '')) for key in fields))
    supplied = str(response.get('vnp_SecureHash', ''))
    if not supplied.isascii() or not hmac.compare_digest(signature, supplied):
        raise DomainError(detail='Invalid VNPay signature.', code='INVALID_PROVIDER_SIGNATURE', status_code=502)
    expected = {key: request[key] for key in ('vnp_Command', 'vnp_TmnCode', 'vnp_TxnRef')}
    if str(response.get('vnp_ResponseCode')) == '00':
        expected['vnp_Amount'] = request.get('vnp_Amount', '')
        if request['vnp_Command'] == 'refund':
            expected.update({key: request[key] for key in ('vnp_TransactionType', 'vnp_OrderInfo')})
        else:
            expected['vnp_TransactionType'] = '01'
        txn_no = str(response.get('vnp_TransactionNo', ''))
        if not txn_no.isascii() or not txn_no.isdigit() or len(txn_no) > 15:
            raise DomainError(detail='Invalid VNPay transaction.', code='INVALID_PROVIDER_RESPONSE', status_code=502)
    if any(str(response.get(key, '')) != str(value) for key, value in expected.items()):
        raise DomainError(detail='VNPay response does not match request.', code='PROVIDER_RESPONSE_MISMATCH', status_code=502)
    return response


def configured():
    return bool(settings.VNPAY_TMN_CODE and settings.VNPAY_HASH_SECRET and settings.VNPAY_RETURN_URL)


def sign(params):
    query = urlencode(
        sorted(
            (k, str(v))
            for k, v in params.items()
            if k.startswith("vnp_") and k not in ("vnp_SecureHash", "vnp_SecureHashType") and v != ""
        )
    )
    return hmac.new(settings.VNPAY_HASH_SECRET.encode(), query.encode(), hashlib.sha512).hexdigest()


def _sign_api_data(raw_string: str) -> str:
    return hmac.new(settings.VNPAY_HASH_SECRET.encode(), raw_string.encode(), hashlib.sha512).hexdigest()


def _post_json(url: str, payload: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read(65537)
        if len(body) > 65536:
            raise ValueError('VNPay response exceeds size limit')
        return json.loads(body.decode("utf-8"))


def _payment_transaction_date(payment):
    # VNPay expects the original checkout CreateDate, not the later query time.
    original = parse_qs(urlparse(payment.checkout_url).query).get('vnp_CreateDate', [''])[0]
    if original.isascii() and original.isdigit() and len(original) == 14:
        return original
    return payment.created_at.astimezone(ZoneInfo('Asia/Ho_Chi_Minh')).strftime('%Y%m%d%H%M%S')


def checkout_url(payment, expiry, ip_address):
    if not configured():
        raise DomainError(detail="Chưa cấu hình VNPay sandbox.", code="PAYMENT_NOT_CONFIGURED", status_code=503)
    if payment.amount_due_vnd * 100 >= 10**12:
        raise DomainError(detail="Số tiền vượt giới hạn cổng thanh toán.", code="INVALID_PAYMENT_AMOUNT", status_code=422)
    local = ZoneInfo("Asia/Ho_Chi_Minh")
    params = {
        "vnp_Version": "2.1.0",
        "vnp_Command": "pay",
        "vnp_TmnCode": settings.VNPAY_TMN_CODE,
        "vnp_Amount": payment.amount_due_vnd * 100,
        "vnp_CurrCode": "VND",
        "vnp_TxnRef": payment.payment_code,
        "vnp_OrderInfo": payment.booking.booking_code,
        "vnp_OrderType": "other",
        "vnp_Locale": "vn",
        "vnp_ReturnUrl": settings.VNPAY_RETURN_URL,
        "vnp_IpAddr": ip_address,
        "vnp_CreateDate": timezone.now().astimezone(local).strftime("%Y%m%d%H%M%S"),
        "vnp_ExpireDate": expiry.astimezone(local).strftime("%Y%m%d%H%M%S"),
    }
    params["vnp_SecureHash"] = sign(params)
    return "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?" + urlencode(sorted(params.items()))


def verify(params):
    if not configured() or not params.get("vnp_SecureHash") or not hmac.compare_digest(sign(params), params["vnp_SecureHash"]):
        raise DomainError(detail="Chữ ký VNPay không hợp lệ.", code="INVALID_WEBHOOK_SIGNATURE", status_code=401)
    required = ["vnp_TmnCode", "vnp_TxnRef", "vnp_OrderInfo", "vnp_Amount", "vnp_ResponseCode", "vnp_TransactionStatus", "vnp_TransactionNo"]
    if any(not params.get(k) for k in required) or not params["vnp_Amount"].isdigit() or len(params["vnp_Amount"]) > 12 or int(params["vnp_Amount"]) % 100:
        raise DomainError(detail="Phản hồi VNPay thiếu hoặc sai trường.", code="INVALID_WEBHOOK_PAYLOAD", status_code=400)
    return params


def handle_ipn(params):
    from apps.payment.services import record_payment_event

    data = verify(params)
    event = hashlib.sha256(
        "|".join(data[k] for k in ["vnp_TxnRef", "vnp_TransactionNo", "vnp_ResponseCode", "vnp_TransactionStatus"]).encode()
    ).hexdigest()
    return record_payment_event(
        {
            "event_id": event,
            "payment_code": data["vnp_TxnRef"],
            "booking_code": data["vnp_OrderInfo"],
            "merchant_id": data["vnp_TmnCode"],
            "amount_vnd": int(data["vnp_Amount"]) // 100,
            "currency": data.get("vnp_CurrCode", "VND"),
            "provider_txn_ref": data["vnp_TransactionNo"],
            "event_type": "PAYMENT_SUCCEEDED" if data["vnp_ResponseCode"] == data["vnp_TransactionStatus"] == "00" else "PAYMENT_FAILED",
        },
        provider="VNPAY_SANDBOX",
    )


def query_dr(payment, *, ip_address="127.0.0.1", transport=None):
    if not configured():
        raise DomainError(detail="Chưa cấu hình VNPay sandbox.", code="PAYMENT_NOT_CONFIGURED", status_code=503)
    local = ZoneInfo("Asia/Ho_Chi_Minh")
    req_id = uuid.uuid4().hex[:16]
    create_date = timezone.now().astimezone(local).strftime("%Y%m%d%H%M%S")
    txn_date = _payment_transaction_date(payment)
    order_info = f"Query {payment.booking.booking_code}"
    raw_hash = "|".join(
        [
            req_id,
            "2.1.0",
            "querydr",
            settings.VNPAY_TMN_CODE,
            payment.payment_code,
            txn_date,
            create_date,
            ip_address,
            order_info,
        ]
    )
    payload = {
        "vnp_RequestId": req_id,
        "vnp_Version": "2.1.0",
        "vnp_Command": "querydr",
        "vnp_TmnCode": settings.VNPAY_TMN_CODE,
        "vnp_TxnRef": payment.payment_code,
        "vnp_OrderInfo": order_info,
        "vnp_TransactionDate": txn_date,
        "vnp_CreateDate": create_date,
        "vnp_IpAddr": ip_address,
        "vnp_SecureHash": _sign_api_data(raw_hash),
    }
    sender = transport or _post_json
    response = sender(VNPAY_API_URL, payload)
    return verify_api_response(response, {**payload, 'vnp_Amount': str(payment.amount_due_vnd * 100)})


def refund_transaction(refund, payment, *, ip_address="127.0.0.1", actor_email="ops@healing.local", transport=None):
    if not configured():
        raise DomainError(detail="Chưa cấu hình VNPay sandbox.", code="PAYMENT_NOT_CONFIGURED", status_code=503)
    local = ZoneInfo("Asia/Ho_Chi_Minh")
    req_id = refund.pk.hex
    create_date = refund.provider_requested_at.astimezone(local).strftime("%Y%m%d%H%M%S")
    txn_date = _payment_transaction_date(payment)
    txn_type = "02" if refund.amount_vnd == payment.amount_paid_vnd else "03"
    vnp_amount = str(refund.amount_vnd * 100)
    txn_no = (
        payment.transactions.filter(outcome__in=['CONFIRMED', 'EXCEPTION_RECONCILE'],
            event_type="PAYMENT_SUCCEEDED", amount_vnd=payment.amount_paid_vnd, currency=payment.currency)
        .values_list("provider_txn_ref", flat=True)
        .first()
        or ""
    )
    order_info = f"Refund {refund.pk.hex}"
    raw_hash = "|".join(
        [
            req_id,
            "2.1.0",
            "refund",
            settings.VNPAY_TMN_CODE,
            txn_type,
            payment.payment_code,
            vnp_amount,
            txn_no,
            txn_date,
            actor_email,
            create_date,
            ip_address,
            order_info,
        ]
    )
    payload = {
        "vnp_RequestId": req_id,
        "vnp_Version": "2.1.0",
        "vnp_Command": "refund",
        "vnp_TmnCode": settings.VNPAY_TMN_CODE,
        "vnp_TransactionType": txn_type,
        "vnp_TxnRef": payment.payment_code,
        "vnp_Amount": vnp_amount,
        "vnp_OrderInfo": order_info,
        "vnp_TransactionNo": txn_no,
        "vnp_TransactionDate": txn_date,
        "vnp_CreateDate": create_date,
        "vnp_CreateBy": actor_email,
        "vnp_IpAddr": ip_address,
        "vnp_SecureHash": _sign_api_data(raw_hash),
    }
    sender = transport or _post_json
    return verify_api_response(sender(VNPAY_API_URL, payload), payload)
