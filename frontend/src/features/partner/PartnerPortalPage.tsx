import { useState } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiMutate, type AuthUser, type BookingRecord } from '../../services/api/authBookingApi';
import { fetchDestinations, type Tour } from '../../services/api/catalogApi';
import { privateQueryKeys, useAuthSession } from '../../services/api/queryKeys';
import { formatVnd } from '../../utils/format';
import QueryState from '../../components/ui/QueryState';
import {
  partnerRead,
  type PartnerDeparture,
  type PartnerProfile,
  type PartnerReview,
  type PartnerSettlement,
  type PartnerSummary,
} from './api';
import '../operations/operations.css';

type PartnerTab = 'dashboard' | 'profile' | 'tours' | 'bookings' | 'reviews' | 'settlements';
type PartnerTour = Tour & { status?: string };

const tabLabels: Record<PartnerTab, string> = {
  dashboard: 'Tổng quan',
  profile: 'Hồ sơ pháp lý',
  tours: 'Tour & Lịch khởi hành',
  bookings: 'Đơn đặt chỗ',
  reviews: 'Đánh giá',
  settlements: 'Doanh thu & Đối soát',
};

export default function PartnerPortalPage() {
  const auth = useAuthSession();
  if (auth.isLoading) return <main className="content page"><p role="status">Đang xác minh quyền…</p></main>;
  if (!auth.data) return <Navigate to="/login?next=/partner" replace />;
  if (auth.data.role !== 'PARTNER') {
    return (
      <main className="content page">
        <h1>Không đủ quyền truy cập</h1>
        <p>Cổng đối tác chỉ dành cho tài khoản Đối tác đã đăng ký.</p>
        <Link to="/">Về trang chủ</Link>
      </main>
    );
  }
  return <PartnerPortalContent key={auth.data.id} user={auth.data} />;
}

function PartnerPortalContent({ user }: { user: AuthUser }) {
  const { section = 'dashboard' } = useParams();
  const tab = (section in tabLabels ? section : 'dashboard') as PartnerTab;
  const cache = useQueryClient();
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [selectedTourId, setSelectedTourId] = useState('');
  const [replyDrafts, setReplyDrafts] = useState<Record<string, string>>({});

  const summaryQ = useQuery({
    queryKey: ['private', user.id, 'partner', 'summary'],
    queryFn: ({ signal }) => partnerRead<PartnerSummary>('summary/', signal),
  });
  const profileQ = useQuery({
    queryKey: ['private', user.id, 'partner', 'profile'],
    queryFn: ({ signal }) => partnerRead<PartnerProfile>('profile/', signal),
    enabled: tab === 'profile' || tab === 'dashboard',
  });
  const toursQ = useQuery({
    queryKey: ['private', user.id, 'partner', 'tours'],
    queryFn: ({ signal }) => partnerRead<{ results: PartnerTour[] }>('tours/', signal),
    enabled: tab === 'tours',
  });
  const destinationsQ = useQuery({
    queryKey: ['public', 'destinations', 'partner-select'],
    queryFn: ({ signal }) => fetchDestinations(signal),
    enabled: tab === 'tours',
  });
  const departuresQ = useQuery({
    queryKey: ['private', user.id, 'partner', 'departures', selectedTourId],
    queryFn: ({ signal }) => partnerRead<{ results: PartnerDeparture[] }>(`tours/${selectedTourId}/departures/`, signal),
    enabled: tab === 'tours' && Boolean(selectedTourId),
  });
  const bookingsQ = useQuery({
    queryKey: ['private', user.id, 'partner', 'bookings'],
    queryFn: ({ signal }) => partnerRead<{ results: BookingRecord[] }>('bookings/', signal),
    enabled: tab === 'bookings',
  });
  const reviewsQ = useQuery({
    queryKey: ['private', user.id, 'partner', 'reviews'],
    queryFn: ({ signal }) => partnerRead<{ results: PartnerReview[] }>('reviews/', signal),
    enabled: tab === 'reviews',
  });
  const settlementsQ = useQuery({
    queryKey: ['private', user.id, 'partner', 'settlements'],
    queryFn: ({ signal }) => partnerRead<{ results: PartnerSettlement[] }>('settlements/', signal),
    enabled: tab === 'settlements',
  });

  const mut = useMutation({
    mutationFn: async (payload: { path: string; method: string; body?: unknown }) =>
      apiMutate(payload.path, payload.method, payload.body),
    onSuccess: () => {
      setErr('');
      setMsg('Đã lưu cập nhật thành công.');
      void cache.invalidateQueries({ queryKey: privateQueryKeys.root() });
    },
    onError: (e: Error) => {
      setMsg('');
      setErr(e.message);
    },
  });

  const summary = summaryQ.data;
  const profile = profileQ.data;

  return (
    <main className="content page operations-page">
      <p className="eyebrow">Healing Tourism · Cổng Đối Tác</p>
      <h1>{tabLabels[tab]}</h1>

      <nav className="operations-tabs" aria-label="Điều hướng cổng đối tác">
        {(Object.keys(tabLabels) as PartnerTab[]).map((t) => (
          <Link key={t} to={`/partner/${t}`} aria-current={tab === t ? 'page' : undefined}>
            {tabLabels[t]}
          </Link>
        ))}
      </nav>

      {msg && <p role="status">{msg}</p>}
      {err && <p role="alert">{err}</p>}

      {tab === 'dashboard' && (
        <>
          <QueryState error={summaryQ.error} onRetry={() => void summaryQ.refetch()} />
          {summary && (
            <div className="operations-metrics">
              <article className="detail-box"><h2>Trạng thái xác minh</h2><strong>{summary.verificationStatus}</strong></article>
              <article className="detail-box"><h2>Tour thuộc đối tác</h2><strong>{summary.tourCount} ({summary.publishedTourCount} đã duyệt)</strong></article>
              <article className="detail-box"><h2>Đơn đặt chỗ</h2><strong>{summary.bookingCount}</strong></article>
              <article className="detail-box"><h2>Tổng thực thu</h2><strong>{formatVnd(summary.grossReceivedVnd)}</strong></article>
              <article className="detail-box"><h2>Hoàn tiền</h2><strong>{formatVnd(summary.refundedVnd)}</strong></article>
              <article className="detail-box"><h2>Hoa hồng ({(summary.commissionRateBps / 100).toFixed(1)}%)</h2><strong>{formatVnd(summary.commissionAmountVnd)}</strong></article>
              <article className="detail-box"><h2>Thực nhận dự kiến</h2><strong>{formatVnd(summary.netPayableVnd)}</strong></article>
              <article className="detail-box"><h2>Kỳ đối soát chờ duyệt</h2><strong>{summary.pendingSettlementCount}</strong></article>
            </div>
          )}
        </>
      )}

      {tab === 'profile' && (
        <>
          <QueryState error={profileQ.error} onRetry={() => void profileQ.refetch()} />
          {profile && (
            <form
              className="detail-box"
              onSubmit={(e) => {
                e.preventDefault();
                const fd = new FormData(e.currentTarget);
                mut.mutate({
                  path: '/partner/profile/',
                  method: 'PATCH',
                  body: {
                    companyName: fd.get('companyName'),
                    taxCode: fd.get('taxCode'),
                    travelLicenseNo: fd.get('travelLicenseNo'),
                  },
                });
              }}
            >
              <h2>Thông tin doanh nghiệp ({profile.verificationStatus})</h2>
              <p>Lưu ý: Thay đổi tên doanh nghiệp, mã số thuế hoặc giấy phép lữ hành sẽ chuyển hồ sơ về trạng thái chờ Admin xét duyệt lại.</p>
              <div className="filter-field">
                <label htmlFor="p-company">Tên doanh nghiệp</label>
                <input id="p-company" name="companyName" defaultValue={profile.companyName} required />
              </div>
              <div className="filter-field">
                <label htmlFor="p-tax">Mã số thuế</label>
                <input id="p-tax" name="taxCode" defaultValue={profile.taxCode} required />
              </div>
              <div className="filter-field">
                <label htmlFor="p-license">Số giấy phép lữ hành</label>
                <input id="p-license" name="travelLicenseNo" defaultValue={profile.travelLicenseNo} />
              </div>
              <button className="primary-button" disabled={mut.isPending}>Cập nhật hồ sơ</button>
            </form>
          )}
        </>
      )}

      {tab === 'tours' && (
        <>
          <QueryState error={toursQ.error} onRetry={() => void toursQ.refetch()} empty={toursQ.data?.results.length === 0} />
          <form
            className="detail-box"
            onSubmit={(e) => {
              e.preventDefault();
              const fd = new FormData(e.currentTarget);
              mut.mutate({
                path: '/partner/tours/',
                method: 'POST',
                body: {
                  destinationId: fd.get('destinationId'),
                  title: fd.get('title'),
                  summary: fd.get('summary'),
                  basePriceVnd: Number(fd.get('basePriceVnd') || 0),
                  durationDays: Number(fd.get('durationDays') || 2),
                },
              });
              e.currentTarget.reset();
            }}
          >
            <h2>Tạo tour mới (Bản nháp)</h2>
            <div className="filter-panel">
              <div className="filter-field">
                <label htmlFor="pt-dest">Điểm đến</label>
                <select id="pt-dest" name="destinationId" required>
                  <option value="">-- Chọn điểm đến --</option>
                  {destinationsQ.data?.map((d) => <option key={d.id} value={d.id}>{d.name} ({d.province})</option>)}
                </select>
              </div>
              <div className="filter-field"><label htmlFor="pt-title">Tên tour</label><input id="pt-title" name="title" required /></div>
              <div className="filter-field"><label htmlFor="pt-summary">Mô tả ngắn</label><input id="pt-summary" name="summary" /></div>
              <div className="filter-field"><label htmlFor="pt-price">Giá cơ bản (VND)</label><input id="pt-price" name="basePriceVnd" type="number" min={0} required /></div>
              <div className="filter-field"><label htmlFor="pt-days">Số ngày</label><input id="pt-days" name="durationDays" type="number" min={1} defaultValue={2} required /></div>
              <button className="primary-button" disabled={mut.isPending}>Tạo tour nháp</button>
            </div>
          </form>

          {toursQ.data && toursQ.data.results.length > 0 && (
            <div className="operations-table-wrap">
              <table>
                <thead><tr><th>Tour</th><th>Trạng thái</th><th>Giá VND</th><th>Thao tác</th></tr></thead>
                <tbody>
                  {toursQ.data.results.map((t) => (
                    <tr key={t.id}>
                      <td>{t.title}</td>
                      <td>{t.status}</td>
                      <td>{formatVnd(t.basePriceVnd)}</td>
                      <td className="detail-actions">
                        <button type="button" className="secondary-button" onClick={() => setSelectedTourId(t.id)}>Lịch khởi hành</button>
                        {t.status === 'DRAFT' && (
                          <button type="button" className="primary-button" onClick={() => mut.mutate({ path: `/partner/tours/${t.id}/`, method: 'PATCH', body: { status: 'PENDING_REVIEW' } })}>
                            Gửi duyệt
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {selectedTourId && (
            <section className="detail-box">
              <h2>Quản lý lịch khởi hành</h2>
              <form
                className="filter-panel"
                onSubmit={(e) => {
                  e.preventDefault();
                  const fd = new FormData(e.currentTarget);
                  mut.mutate({
                    path: `/partner/tours/${selectedTourId}/departures/`,
                    method: 'POST',
                    body: {
                      startDate: fd.get('startDate'),
                      endDate: fd.get('endDate'),
                      maxCapacity: Number(fd.get('maxCapacity') || 10),
                    },
                  });
                }}
              >
                <div className="filter-field"><label htmlFor="dep-start">Ngày đi</label><input id="dep-start" name="startDate" type="date" required /></div>
                <div className="filter-field"><label htmlFor="dep-end">Ngày về</label><input id="dep-end" name="endDate" type="date" required /></div>
                <div className="filter-field"><label htmlFor="dep-cap">Sức chứa</label><input id="dep-cap" name="maxCapacity" type="number" min={1} defaultValue={12} required /></div>
                <button className="primary-button" disabled={mut.isPending}>Thêm lịch</button>
              </form>
              {departuresQ.data?.results.map((dep) => (
                <div key={dep.id} className="detail-actions">
                  <span>{dep.startDate} → {dep.endDate} · Đã giữ/xác nhận: {dep.confirmedSeats + dep.activeHoldSeats}/{dep.maxCapacity} · {dep.status}</span>
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => mut.mutate({ path: `/partner/departures/${dep.id}/`, method: 'PATCH', body: { maxCapacity: dep.maxCapacity + 2 } })}
                  >
                    +2 chỗ
                  </button>
                </div>
              ))}
            </section>
          )}
        </>
      )}

      {tab === 'bookings' && (
        <>
          <QueryState error={bookingsQ.error} onRetry={() => void bookingsQ.refetch()} empty={bookingsQ.data?.results.length === 0} />
          {bookingsQ.data && bookingsQ.data.results.length > 0 && (
            <div className="operations-table-wrap">
              <table>
                <thead><tr><th>Mã đơn</th><th>Trạng thái</th><th>Khách</th><th>Tổng tiền</th></tr></thead>
                <tbody>
                  {bookingsQ.data.results.map((b) => (
                    <tr key={b.id}>
                      <td>{b.bookingCode}</td>
                      <td>{b.status}</td>
                      <td>{b.guestCount}</td>
                      <td>{formatVnd(b.finalAmountVnd)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      {tab === 'reviews' && (
        <>
          <QueryState error={reviewsQ.error} onRetry={() => void reviewsQ.refetch()} empty={reviewsQ.data?.results.length === 0} />
          {reviewsQ.data?.results.map((rv) => (
            <article key={rv.id} className="detail-box">
              <h2>{rv.tourTitle} · {rv.rating}★</h2>
              <p><strong>{rv.authorName}</strong>: {rv.comment}</p>
              {rv.partnerReply && <p><em>Phản hồi của đối tác:</em> {rv.partnerReply}</p>}
              <div className="filter-panel">
                <label className="sr-only" htmlFor={`reply-${rv.id}`}>Phản hồi đánh giá</label>
                <input
                  id={`reply-${rv.id}`}
                  value={replyDrafts[rv.id] ?? rv.partnerReply}
                  onChange={(e) => setReplyDrafts((prev) => ({ ...prev, [rv.id]: e.target.value }))}
                  placeholder="Nhập phản hồi tới khách hàng…"
                />
                <button
                  type="button"
                  className="primary-button"
                  disabled={mut.isPending}
                  onClick={() => mut.mutate({ path: `/partner/reviews/${rv.id}/reply/`, method: 'POST', body: { replyText: replyDrafts[rv.id] ?? rv.partnerReply } })}
                >
                  Gửi phản hồi
                </button>
              </div>
            </article>
          ))}
        </>
      )}

      {tab === 'settlements' && (
        <>
          <QueryState error={settlementsQ.error} onRetry={() => void settlementsQ.refetch()} />
          <form
            className="detail-box"
            onSubmit={(e) => {
              e.preventDefault();
              const fd = new FormData(e.currentTarget);
              mut.mutate({
                path: '/partner/settlements/',
                method: 'POST',
                body: { periodStart: fd.get('periodStart'), periodEnd: fd.get('periodEnd') },
              });
            }}
          >
            <h2>Gửi yêu cầu đối soát kỳ mới</h2>
            <div className="filter-panel">
              <div className="filter-field"><label htmlFor="st-start">Từ ngày</label><input id="st-start" name="periodStart" type="date" required /></div>
              <div className="filter-field"><label htmlFor="st-end">Đến ngày</label><input id="st-end" name="periodEnd" type="date" required /></div>
              <button className="primary-button" disabled={mut.isPending}>Tạo yêu cầu đối soát</button>
            </div>
          </form>
          {settlementsQ.data && settlementsQ.data.results.length > 0 && (
            <div className="operations-table-wrap">
              <table>
                <thead><tr><th>Kỳ đối soát</th><th>Thực thu</th><th>Hoàn tiền</th><th>Hoa hồng</th><th>Thực nhận</th><th>Trạng thái</th></tr></thead>
                <tbody>
                  {settlementsQ.data.results.map((st) => (
                    <tr key={st.id}>
                      <td>{st.period_start} → {st.period_end}</td>
                      <td>{formatVnd(st.grossAmountVnd)}</td>
                      <td>{formatVnd(st.refundAmountVnd)}</td>
                      <td>{formatVnd(st.commissionAmountVnd)}</td>
                      <td>{formatVnd(st.netAmountVnd)}</td>
                      <td>{st.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </main>
  );
}
