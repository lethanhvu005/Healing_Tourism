from drf_spectacular.utils import OpenApiParameter

IDEMPOTENCY = OpenApiParameter('Idempotency-Key', str, OpenApiParameter.HEADER, required=True,
    description='Stable key for one attempt. A replay returns the original resource; conflicting payloads return 409. X-Idempotency-Key is accepted by hold/payment initiation as a legacy alias.')
PAYMENT_SIGNATURE = OpenApiParameter('X-Payment-Signature', str, OpenApiParameter.HEADER, required=True, description='HMAC of the exact request body. Internal test adapter only.')
PAGES = [OpenApiParameter('page', int, description='One-based page number.'), OpenApiParameter('pageSize', int, description='Default 12, maximum 50. page_size is a legacy alias.')]
CONTENT_PARAMETERS = [*PAGES, OpenApiParameter('kind', str, enum=['POST', 'PAGE', 'BANNER', 'CONFIG'], description='Default POST.'), OpenApiParameter('category', str)]
TICKET_PARAMETERS = [*PAGES, OpenApiParameter('status', str, enum=['OPEN', 'IN_PROGRESS', 'CLOSED'])]
VNPAY_PARAMETERS = [OpenApiParameter(name, str, required=name not in ('vnp_BankCode', 'vnp_CardType', 'vnp_OrderInfo', 'vnp_PayDate'), description='Provider-signed callback value; browser return never confirms a payment.')
    for name in ['vnp_TmnCode', 'vnp_TxnRef', 'vnp_Amount', 'vnp_ResponseCode', 'vnp_TransactionStatus', 'vnp_TransactionNo', 'vnp_SecureHash', 'vnp_BankCode', 'vnp_CardType', 'vnp_OrderInfo', 'vnp_PayDate']]
