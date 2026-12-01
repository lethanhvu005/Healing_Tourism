import { useRef, useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ApiError, createBookingHold, fetchQuote, type AuthUser, type BookingQuote, type HoldPayload } from '../../../services/api/authBookingApi';
import { privateQueryKeys, useAuthSession } from '../../../services/api/queryKeys';
import { fetchTour, type Tour, type TourDeparture } from '../../../services/api/catalogApi';
import { formatVnd } from '../../../utils/format';
import QueryState from '../../../components/ui/QueryState';
import '../styles/booking.css';

type GuestForm = { fullName: string; age: string; guardianName: string; guardianConsentConfirmed: boolean };
const blankGuest = (): GuestForm => ({ fullName: '', age: '', guardianName: '', guardianConsentConfirmed: false });
const openDeparture = (departure: TourDeparture) => departure.status === 'OPEN'
  && departure.startDate > new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Ho_Chi_Minh' }).format(new Date())
  && (!departure.bookingCutoffAt || Date.parse(departure.bookingCutoffAt) > Date.now());

export default function CheckoutPage() {
  const [params] = useSearchParams();
  const tourSlug = params.get('tour') || '';
  const session = useAuthSession();
  const tourQuery = useQuery({ queryKey: ['tour', tourSlug], queryFn: ({ signal }) => fetchTour(tourSlug, signal), enabled: Boolean(tourSlug) });
  if (session.isLoading) return <main className="content page">Đang xác minh phiên đăng nhập…</main>;
  if (!session.data) return <Navigate to="/login" replace />;
  if (tourQuery.isLoading) return <main className="content page">Đang tải lịch và gói dịch vụ…</main>;
  if (!tourQuery.data) return <main className="content page"><QueryState error={tourQuery.error as Error} onRetry={() => void tourQuery.refetch()} /><Link to="/tours">Chọn tour</Link></main>;
  return <CheckoutForm key={session.data.id + tourSlug} user={session.data} tour={tourQuery.data} initialDeparture={params.get('departureId') || ''} initialPackage={params.get('packageId') || ''} />;
}

function CheckoutForm({ user, tour, initialDeparture, initialPackage }: { user: AuthUser; tour: Tour; initialDeparture: string; initialPackage: string }) {
  const navigate = useNavigate();
  const cache = useQueryClient();
  const departures = tour.departures ?? [];
  const [departureId, setDepartureId] = useState(departures.some(d => d.departureId === initialDeparture) ? initialDeparture : departures.find(openDeparture)?.departureId || '');
  const [packageId, setPackageId] = useState(tour.packages?.some(p => p.id === initialPackage && p.is_active) ? initialPackage : '');
  const [voucherCode, setVoucherCode] = useState('');
  const [guests, setGuests] = useState<GuestForm[]>([blankGuest()]);
  const [contactName, setContactName] = useState(user.fullName || '');
  const [contactEmail, setContactEmail] = useState(user.email);
  const [contactPhone, setContactPhone] = useState(user.phone || '');
  const [termsAccepted, setTermsAccepted] = useState(false);
  const [quote, setQuote] = useState<BookingQuote | null>(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState<{ key: string; payload: HoldPayload } | null>(null);
  const attemptRef = useRef<typeof attempt>(null);
  const [uncertain, setUncertain] = useState(false);
  const currentDeparture = departures.find(d => d.departureId === departureId);
  const safetyReady = tour.safetyRequirements?.verifiedOrganizer && !tour.safetyRequirements?.weatherAlertActive;
  const guestsValid = guests.every(g => g.fullName.trim() && g.age !== '' && Number.isInteger(Number(g.age))
    && Number(g.age) >= 0 && Number(g.age) <= 120
    && (Number(g.age) >= 18 || Boolean(g.guardianName.trim() && g.guardianConsentConfirmed)));
  const canQuote = Boolean(safetyReady && currentDeparture && openDeparture(currentDeparture) && currentDeparture.remainingSeats >= guests.length && guestsValid);
  const payloadGuests = guests.map(g => ({ ...g, age: Number(g.age) }));
  const quoteMutation = useMutation({
    mutationFn: () => fetchQuote(departureId, payloadGuests, packageId, voucherCode),
    onSuccess: result => { setQuote(result); setError(''); },
    onError: (err: Error) => { setQuote(null); setError(err.message); },
  });
  const holdMutation = useMutation({
    mutationFn: (pending: { key: string; payload: HoldPayload }) => createBookingHold(pending.payload, pending.key),
    onSuccess: booking => {
      void cache.invalidateQueries({ queryKey: privateQueryKeys.myBookings(user.id) });
      navigate(`/my-bookings/${booking.id}`);
    },
    onError: (err: Error) => {
      const rejected = err instanceof ApiError && err.status < 500 && err.code !== 'IDEMPOTENCY_CONFLICT';
      if (rejected) { attemptRef.current = null; setAttempt(null); setUncertain(false); setQuote(null); setError(err.message); }
      else { setUncertain(true); setError('Chưa nhận được kết quả giữ chỗ. Thử lại cùng yêu cầu để kiểm tra kết quả; thông tin đã nhập vẫn được giữ nguyên.'); }
    },
    retry: false,
  });

  function changeGuest(index: number, update: Partial<GuestForm>) {
    setGuests(values => values.map((guest, i) => i === index ? { ...guest, ...update } : guest));
    setQuote(null);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (holdMutation.isPending) return;
    if (attemptRef.current) { setError(''); holdMutation.mutate(attemptRef.current); return; }
    if (!quote || !canQuote || !termsAccepted) return;
    const pending = { key: crypto.randomUUID(), payload: {
      departureId, packageId: packageId || null, guests: payloadGuests, contactName, contactEmail, contactPhone,
      termsAccepted, expectedAmountVnd: quote.finalAmountVnd, voucherCode,
    } };
    attemptRef.current = pending;
    setAttempt(pending);
    setError('');
    holdMutation.mutate(pending);
  }

  return <main className="content page checkout-page">
    <Link to={`/tours/${tour.slug}`}>← Chi tiết hành trình</Link>
    <h1>Đặt tour</h1><p className="lead">{tour.title}</p>
    {!safetyReady && <p className="state" role="status">Tour chưa đủ điều kiện an toàn để mở đặt chỗ.</p>}
    <form className="checkout-layout" onSubmit={submit}>
      <div>
        {error && <p className="state error-state" role="alert">{error}</p>}
        <fieldset disabled={Boolean(attempt) || quoteMutation.isPending} className="checkout-fields">
          <legend>Lịch khởi hành và khách tham gia</legend>
          <label htmlFor="checkout-departure">Lịch khởi hành</label>
          <select id="checkout-departure" required value={departureId} onChange={e => { setDepartureId(e.target.value); setQuote(null); }}>
            <option value="">Chọn lịch khởi hành</option>
            {departures.map(d => <option key={d.departureId} value={d.departureId} disabled={!openDeparture(d) || d.remainingSeats < guests.length}>
              {d.startDate} → {d.endDate} · {d.remainingSeats} chỗ {openDeparture(d) ? '' : '· Đã đóng'}
            </option>)}
          </select>
          <label htmlFor="checkout-package">Gói dịch vụ</label>
          <select id="checkout-package" value={packageId} onChange={e => { setPackageId(e.target.value); setQuote(null); }}>
            <option value="">Gói cơ bản</option>
            {(tour.packages ?? []).filter(p => p.is_active !== false).map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          {packageId && <p>{(tour.packages ?? []).find(p => p.id === packageId)?.conditions}</p>}
          <label htmlFor="checkout-voucher">Mã ưu đãi (nếu có)</label>
          <input id="checkout-voucher" maxLength={50} value={voucherCode} onChange={e => { setVoucherCode(e.target.value); setQuote(null); }} />
          <label htmlFor="checkout-count">Số khách</label>
          <input id="checkout-count" type="number" min={1} max={tour.max_group_size || 16} value={guests.length} onChange={e => {
            const count = Math.max(1, Math.min(tour.max_group_size || 16, Number(e.target.value) || 1));
            setGuests(values => Array.from({ length: count }, (_, i) => values[i] || blankGuest())); setQuote(null);
          }} />
          {guests.map((guest, index) => <fieldset key={index} className="checkout-guest">
            <legend>Khách {index + 1}</legend>
            <label htmlFor={`guest-name-${index}`}>Họ tên khách {index + 1}</label>
            <input id={`guest-name-${index}`} required maxLength={150} value={guest.fullName} onChange={e => changeGuest(index, { fullName: e.target.value })} />
            <label htmlFor={`guest-age-${index}`}>Tuổi khách {index + 1}</label>
            <input id={`guest-age-${index}`} type="number" required min={tour.min_age ?? 0} max={tour.max_age ?? 120} value={guest.age} onChange={e => changeGuest(index, { age: e.target.value })} />
            {guest.age !== '' && Number(guest.age) < 18 && <>
              <label htmlFor={`guardian-${index}`}>Người giám hộ khách {index + 1}</label>
              <input id={`guardian-${index}`} required value={guest.guardianName} onChange={e => changeGuest(index, { guardianName: e.target.value })} />
              <label className="checkbox-row"><input type="checkbox" required checked={guest.guardianConsentConfirmed} onChange={e => changeGuest(index, { guardianConsentConfirmed: e.target.checked })} />Người giám hộ đồng ý cho khách {index + 1} tham gia.</label>
            </>}
          </fieldset>)}
          <fieldset className="checkout-guest"><legend>Thông tin liên hệ</legend>
            <label htmlFor="contact-name">Họ tên liên hệ</label><input id="contact-name" autoComplete="name" required value={contactName} onChange={e => setContactName(e.target.value)} />
            <label htmlFor="contact-email">Email liên hệ</label><input id="contact-email" type="email" autoComplete="email" required value={contactEmail} onChange={e => setContactEmail(e.target.value)} />
            <label htmlFor="contact-phone">Số điện thoại liên hệ</label><input id="contact-phone" type="tel" autoComplete="tel" required maxLength={30} value={contactPhone} onChange={e => setContactPhone(e.target.value)} />
          </fieldset>
          <button type="button" className="secondary-button" disabled={!canQuote || quoteMutation.isPending} onClick={() => { setQuote(null); quoteMutation.mutate(); }}>
            {quoteMutation.isPending ? 'Đang tính giá…' : 'Lấy báo giá'}
          </button>
        </fieldset>
      </div>
      <aside className="detail-box checkout-summary">
        <h2>Chi phí và điều kiện</h2>
        <p>Độ tuổi: {tour.min_age ?? 'Chưa cập nhật'}–{tour.max_age ?? 'Chưa cập nhật'}. Mức vận động: {tour.fitness_level || 'Chưa cập nhật'}.</p>
        <p>{tour.cancellation_policy}</p><p>{tour.weather_policy}</p>
        {quote ? <div aria-live="polite"><p>{quote.guestCount} khách · Giá máy chủ xác nhận</p>
          <p>Giá dịch vụ: {formatVnd(quote.subtotalAmountVnd)}</p>
          <p>Phụ phí: {formatVnd(quote.surchargeVnd)} · Thuế: {formatVnd(quote.taxAmountVnd)}</p>
          {quote.voucher && <p>Ưu đãi {quote.voucher.code}: −{formatVnd(quote.discountAmountVnd)}</p>}
          <strong className="checkout-total">{formatVnd(quote.finalAmountVnd)}</strong>
          <p>Thanh toán đợt đầu theo chính sách: {formatVnd(quote.depositAmountVnd)}</p></div>
          : <p role="status">Nhập danh sách khách rồi lấy báo giá để tiếp tục.</p>}
        <label className="checkbox-row"><input type="checkbox" required checked={termsAccepted} disabled={Boolean(attempt)} onChange={e => setTermsAccepted(e.target.checked)} />Tôi đã đọc và đồng ý điều kiện tham gia, chính sách hủy và thời tiết.</label>
        <button className="primary-button" type="submit" disabled={holdMutation.isPending || (!attempt && (!quote || !canQuote || !termsAccepted))}>
          {holdMutation.isPending ? 'Đang kiểm tra giữ chỗ…' : uncertain ? 'Thử lại yêu cầu giữ chỗ' : 'Xác nhận giữ chỗ (15 phút)'}
        </button>
        {uncertain && <Link to="/my-bookings">Kiểm tra đơn đặt tour của tôi</Link>}
        <p>Giữ chỗ chưa phải xác nhận thanh toán. Kết quả và thời hạn được hiển thị trong chi tiết đơn.</p>
      </aside>
    </form>
  </main>;
}
