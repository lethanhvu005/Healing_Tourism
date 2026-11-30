"""One integer-VND pricing path for catalog display, quote and atomic booking."""
from django.db.models import Sum
from django.utils import timezone
from apps.booking.models import Voucher, VoucherRedemption
from apps.inventory.models import InventoryHold, HoldStatus, PackageQuota
from config.exceptions import DomainError


def unit_prices(tour, package=None, modifier=0):
    adult = int(tour.base_price_vnd) + int(modifier) + (int(package.price_delta_vnd) if package else 0)
    if adult < 0 or not 0 <= tour.child_price_percent <= 100 or not 0 <= tour.child_max_age <= 17:
        raise DomainError(detail="Cấu hình giá chưa hợp lệ.", code="INVALID_PRICE", status_code=422)
    return adult, adult * tour.child_price_percent // 100


def validate_package(departure, package, guests):
    if not package:
        return None
    if not package.is_active or package.tour_id != departure.tour_id:
        raise DomainError(detail="Gói dịch vụ không hợp lệ.", code="INVALID_PACKAGE", status_code=422)
    if not package.min_party_size <= len(guests) <= package.max_party_size or any(g["age"] < package.min_age for g in guests):
        raise DomainError(detail="Danh sách khách không đáp ứng điều kiện gói dịch vụ.", code="PACKAGE_CONDITIONS", status_code=422)
    # The caller holds the departure lock, also taken by quota administration and expiry.
    quota = PackageQuota.objects.filter(departure=departure, package=package).first()
    if not quota:
        return None
    used = InventoryHold.objects.filter(departure=departure, package=package,
        status__in=[HoldStatus.ACTIVE, HoldStatus.CONVERTED]).aggregate(total=Sum("seats"))["total"] or 0
    if used + len(guests) > quota.capacity:
        raise DomainError(detail="Gói dịch vụ đã hết hạn mức chỗ cho lịch này.", code="PACKAGE_SOLD_OUT", status_code=409)
    return quota.capacity


def _voucher_discount(code, tour, user, total):
    if not code:
        return 0, None
    if not user or not user.is_authenticated:
        raise DomainError(detail="Đăng nhập để sử dụng voucher.", code="VOUCHER_LOGIN_REQUIRED", status_code=401)
    # Both quote and hold run in a transaction; hold retains this lock until reservation is stored.
    voucher = Voucher.objects.select_for_update().filter(code=code.strip().upper()).first()
    now = timezone.now()
    if not voucher or not voucher.is_active or not voucher.starts_at <= now < voucher.ends_at:
        raise DomainError(detail="Voucher không hợp lệ hoặc đã hết hạn.", code="INVALID_VOUCHER", status_code=422)
    if voucher.tour_id and voucher.tour_id != tour.pk or total < voucher.min_amount_vnd:
        raise DomainError(detail="Đơn đặt tour chưa đáp ứng điều kiện voucher.", code="VOUCHER_CONDITIONS", status_code=422)
    active = voucher.redemptions.exclude(status="RELEASED")
    if active.count() >= voucher.total_limit or active.filter(user=user).count() >= voucher.per_user_limit:
        raise DomainError(detail="Voucher đã hết lượt sử dụng.", code="VOUCHER_LIMIT", status_code=409)
    discount = total * voucher.value // 100 if voucher.kind == "PERCENT" else voucher.value
    discount = min(total, discount, voucher.max_discount_vnd if voucher.max_discount_vnd is not None else total)
    return discount, {"id": voucher.pk, "code": voucher.code, "kind": voucher.kind, "value": voucher.value,
        "minAmountVnd": voucher.min_amount_vnd, "maxDiscountVnd": voucher.max_discount_vnd,
        "startsAt": voucher.starts_at.isoformat(), "endsAt": voucher.ends_at.isoformat(),
        "totalLimit": voucher.total_limit, "perUserLimit": voucher.per_user_limit}


def calculate_server_quote(*, departure, package, guests, user=None, voucher_code=""):
    tour = departure.tour
    adult, child = unit_prices(tour, package, departure.price_modifier_vnd)
    if not 0 <= tour.tax_basis_points <= 10000 or not 0 <= tour.deposit_basis_points <= 10000 or tour.surcharge_vnd < 0:
        raise DomainError(detail="Cấu hình phí chưa hợp lệ.", code="INVALID_PRICE", status_code=422)
    quota = validate_package(departure, package, guests)
    children = sum(g["age"] <= tour.child_max_age for g in guests)
    adults = len(guests) - children
    subtotal = adults * adult + children * child
    taxable = subtotal + tour.surcharge_vnd
    tax = (taxable * tour.tax_basis_points + 5000) // 10000
    total = taxable + tax
    discount, voucher = _voucher_discount(voucher_code, tour, user, total)
    final = total - discount
    return {"currency": "VND", "adultUnitVnd": adult, "childUnitVnd": child,
        "adultCount": adults, "childCount": children, "guestCount": len(guests),
        "subtotalAmountVnd": subtotal, "surchargeVnd": tour.surcharge_vnd, "taxAmountVnd": tax,
        "totalAmountVnd": total, "discountAmountVnd": discount, "finalAmountVnd": final,
        "depositAmountVnd": (final * tour.deposit_basis_points + 9999) // 10000,
        "pricingRules": {"basePriceVnd": tour.base_price_vnd, "departureModifierVnd": departure.price_modifier_vnd,
            "packageDeltaVnd": package.price_delta_vnd if package else 0, "childMaxAge": tour.child_max_age,
            "childPricePercent": tour.child_price_percent, "taxBasisPoints": tour.tax_basis_points,
            "depositBasisPoints": tour.deposit_basis_points, "rounding": "VND: child floor, tax half-up, deposit ceil"},
        "packageConditions": {"text": package.conditions, "minPartySize": package.min_party_size,
            "maxPartySize": package.max_party_size, "minAge": package.min_age, "quota": quota} if package else None,
        "voucher": voucher}


def transition_voucher(booking_id, status):
    reference = VoucherRedemption.objects.filter(booking_id=booking_id).values("voucher_id").first()
    if reference:
        Voucher.objects.select_for_update().get(pk=reference["voucher_id"])
        VoucherRedemption.objects.filter(booking_id=booking_id, status="RESERVED").update(status=status, updated_at=timezone.now())
