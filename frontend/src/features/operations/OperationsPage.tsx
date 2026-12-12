import { useEffect, useState } from 'react';
import { Link, Navigate, useParams, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiMutate, ApiError, type AuthUser, type BookingRecord } from '../../services/api/authBookingApi';
import { useAuthSession, privateQueryKeys } from '../../services/api/queryKeys';
import { formatVnd } from '../../utils/format';
import QueryState from '../../components/ui/QueryState';
import { operationsRead, type Dashboard, type OrderRow, type CustomerRow, type AuditRow, type PageData } from './api';
import CommunityModerationPanel from './CommunityModerationPanel';
import GuidesManagementPanel from './GuidesManagementPanel';
import './operations.css';

type Tab = 'dashboard' | 'bookings' | 'customers' | 'audit' | 'catalog' | 'community' | 'guides';
const titles: Record<Tab, string> = {
  dashboard: 'Tổng quan',
  bookings: 'Đơn đặt tour',
  customers: 'Khách hàng',
  audit: 'Nhật ký',
  catalog: 'Nội dung và lịch tour',
  community: 'Kiểm duyệt cộng đồng',
  guides: 'Hướng dẫn viên & Phân công',
};

export default function OperationsPage() {
  const auth = useAuthSession();
  if (auth.isLoading) return <main className="content page"><p role="status">Đang xác minh quyền…</p></main>;
  if (!auth.data) return <Navigate to="/login" replace />;
  if (!['STAFF', 'ADMIN', 'SUPER_ADMIN'].includes(auth.data.role)) return <main className="content page"><h1>Không đủ quyền truy cập</h1><p>Khu vực này dành cho nhân viên được phân quyền.</p><Link to="/">Về trang chủ</Link></main>;
  return <OperationsContent key={auth.data.id} user={auth.data} />;
}

function OperationsContent({ user }: { user: AuthUser }) {
  const { section = user.role === 'STAFF' ? 'bookings' : 'dashboard', id } = useParams();
  const tab = section as Tab;
  const [params, setParams] = useSearchParams();
  const isAdmin = user.role !== 'STAFF';
  const allowed = tab === 'bookings' || tab === 'community' || isAdmin;
  const isCustomPanel = tab === 'community' || tab === 'guides';
  const endpoint = tab === 'catalog' ? 'dashboard' : tab;
  const query = useQuery({
    queryKey: ['private', user.id, 'operations', tab, id, params.toString()],
    queryFn: ({ signal }) => operationsRead<Dashboard | PageData<OrderRow | CustomerRow | AuditRow> | BookingRecord | { customer: CustomerRow; bookings: PageData<OrderRow> }>(`${endpoint}/${id ? `${id}/` : ''}?${params}`, signal),
    enabled: Boolean(titles[tab]) && allowed && !isCustomPanel, retry: false,
  });
  const cache = useQueryClient();
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [selectedAction, setSelectedAction] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  useEffect(() => { setSelectedAction(''); setConfirmed(false); setReason(''); setError(''); }, [id, tab]);
  const mutation = useMutation({ mutationFn: async (payload: { path: string; method: string; body: unknown }) => apiMutate(payload.path, payload.method, payload.body),
    onSuccess: () => { setError(''); setSelectedAction(''); setConfirmed(false); void cache.invalidateQueries({ queryKey: privateQueryKeys.root() }); },
    onError: (err: Error) => setError(err.message),
  });
  function update(key: string, value: string) { const next = new URLSearchParams(params); if (value) next.set(key, value); else next.delete(key); if (key !== 'page') next.delete('page'); setParams(next); }
  async function exportReport(report: string) {
    const next = new URLSearchParams(params); next.set('report', report); next.delete('page');
    const response = await fetch(`/api/v1/operations/reports/?${next}`, { credentials: 'include' });
    if (!response.ok) { const data = await response.json(); setError(data.detail || 'Không thể xuất báo cáo.'); return; }
    const url = URL.createObjectURL(await response.blob()); const link = document.createElement('a'); link.href = url; link.download = `${report}.csv`; link.click(); URL.revokeObjectURL(url);
  }
  const data = query.data;
  const page = data && 'meta' in data ? data : undefined;
  const dashboard = data && 'orderCount' in data ? data : undefined;
  const booking = data && 'bookingCode' in data ? data : undefined;
  const customer = data && 'customer' in data ? data : undefined;
  return <main className="content page operations-page">
    <p className="eyebrow">Healing Tourism · Vận hành</p><h1>{titles[tab] || 'Không tìm thấy trang quản trị'}</h1>
    <nav className="operations-tabs" aria-label="Điều hướng quản trị">{(Object.keys(titles) as Tab[]).filter(t => isAdmin || t === 'bookings' || t === 'community').map(t => <Link key={t} to={`/management/${t}`} aria-current={tab === t ? 'page' : undefined}>{titles[t]}</Link>)}</nav>
    {!allowed ? <p role="alert">Vai trò hiện tại không có quyền xem mục này.</p> : tab === 'community' ? <CommunityModerationPanel /> : tab === 'guides' ? <GuidesManagementPanel /> : <>
      {!id && tab !== 'catalog' && <form className="filter-panel" onSubmit={e => { e.preventDefault(); const form = new FormData(e.currentTarget); const next = new URLSearchParams(); for (const key of ['start', 'end', 'q', 'status']) { const value = form.get(key)?.toString(); if (value) next.set(key, value); } setParams(next); }}>
        <div className="filter-field"><label htmlFor="op-start">Từ ngày</label><input key={`start-${params.get('start')}`} id="op-start" name="start" type="date" defaultValue={params.get('start') || ''} /></div>
        <div className="filter-field"><label htmlFor="op-end">Đến ngày</label><input key={`end-${params.get('end')}`} id="op-end" name="end" type="date" defaultValue={params.get('end') || ''} /></div>
        {tab !== 'dashboard' && <div className="filter-field"><label htmlFor="op-q">Tìm trong {titles[tab]?.toLowerCase()}</label><input key={params.get('q')} id="op-q" name="q" maxLength={100} defaultValue={params.get('q') || ''} /></div>}
        {tab === 'bookings' && <div className="filter-field"><label htmlFor="op-status">Trạng thái</label><select id="op-status" name="status" defaultValue={params.get('status') || ''}><option value="">Tất cả</option>{['PENDING_PAYMENT', 'PENDING_CONFIRMATION', 'CONFIRMED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED', 'EXPIRED', 'EXCEPTION_RECONCILE'].map(s => <option key={s}>{s}</option>)}</select></div>}
        <button className="primary-button">Áp dụng bộ lọc</button><button className="secondary-button" type="button" onClick={() => setParams({})}>Đặt lại</button>
      </form>}
      {query.isLoading && <p role="status">Đang tải dữ liệu vận hành…</p>}
      <QueryState error={query.error} onRetry={() => void query.refetch()} empty={page?.data.length === 0} />
      {query.error instanceof ApiError && query.error.code === 'MFA_REQUIRED' && <Link to="/login?next=/management">Đăng nhập và xác minh MFA để tiếp tục</Link>}
      {error && <p role="alert">{error}</p>}
      {dashboard && tab === 'dashboard' && <>
        <p>Từ {dashboard.start} đến {dashboard.end} · múi giờ Việt Nam. Số liệu của môi trường hiện tại; giao dịch sandbox không phải tiền thật.</p>
        <div className="operations-metrics">{([
          ['Đơn tạo trong kỳ', dashboard.orderCount], ['Giá trị đơn đã xác nhận', formatVnd(dashboard.confirmedOrderValueVnd)],
          ['Đã thu qua giao dịch xác minh', formatVnd(dashboard.receivedVnd)], ['Đã hoàn có mã provider', formatVnd(dashboard.refundedVnd)],
          ['Thực thu sau hoàn', formatVnd(dashboard.netReceivedVnd)], ['Yêu cầu hoàn đang chờ', formatVnd(dashboard.pendingRefundVnd)],
          ['Tiền chờ đối soát', formatVnd(dashboard.reconciliationVnd)], ['Tỷ lệ hủy của đơn trong kỳ', `${dashboard.cancellationRate}%`],
          ['Khách hàng mới', dashboard.customerCount], ['Tour tạo trong kỳ', dashboard.tourCount], ['Đối tác mới', dashboard.partnerCount],
        ] as const).map(([label, value]) => <article className="detail-box" key={label}><h2>{label}</h2><strong>{value}</strong></article>)}</div>
        <p>Tiền thu tính theo ngày giao dịch được xác minh; tiền hoàn theo ngày hoàn tất. Giá trị đơn dùng snapshot của đơn tạo trong kỳ, không suy ra doanh thu từ giá tour hiện tại.</p>
        <h2>Hành trình được đặt nhiều</h2><ul>{dashboard.bestsellers.map((b, i) => <li key={`${b.tourId}-${i}`}>{b.title || 'Tour lưu trữ'} — {b.orders} đơn, {b.guests} khách</li>)}</ul>
        <div className="detail-actions">{['bookings', 'receipts', 'refunds', 'customers'].map(report => <button className="secondary-button" key={report} onClick={() => void exportReport(report).catch(() => setError('Mất kết nối khi xuất báo cáo.'))}>Xuất CSV {report}</button>)}</div>
      </>}
      {tab === 'catalog' && dashboard && <section className="detail-box"><h2>Quản lý dữ liệu nguồn</h2><p>Tạo bản nháp, cập nhật dữ liệu và xác minh hồ sơ an toàn trước khi xuất bản. Màn hình dữ liệu yêu cầu phiên quản trị đã xác minh MFA.</p><nav className="operations-tabs" aria-label="Dữ liệu nghiệp vụ">
        {[['catalog/tour', 'Tour và media'], ['catalog/destination', 'Điểm đến'], ['catalog/activity', 'Hoạt động'], ['inventory/tourdeparture', 'Lịch khởi hành'], ['inventory/packagequota', 'Quota gói'], ['booking/voucher', 'Voucher'], ['catalog/safetyrequirement', 'Hồ sơ an toàn']].map(([path, label]) => <a key={path} href={`/admin/${path}/`}>{label}</a>)}
        {[['content/contententry', 'CMS và bài viết'], ['content/contentcategory', 'Danh mục bài viết'], ['content/contentasset', 'Ảnh CMS lưu DB'], ['content/review', 'Kiểm duyệt đánh giá'], ['content/reviewreport', 'Báo cáo đánh giá'], ['content/contentrevision', 'Lịch sử CMS']].map(([path, label]) => <a key={path} href={`/admin/${path}/`}>{label}</a>)}
        <Link to="/support">Xử lý hỗ trợ</Link>
      </nav></section>}
      {page && page.data.length > 0 && <div className="operations-table-wrap"><table><thead><tr>{tab === 'bookings' ? <><th>Mã đơn</th><th>Hành trình</th><th>Trạng thái</th><th>Khách</th><th>Giá đã chốt</th></> : tab === 'customers' ? <><th>Khách hàng</th><th>Email</th><th>Trạng thái</th></> : <><th>Thời gian</th><th>Thao tác / người thực hiện</th><th>Đối tượng</th><th>Thay đổi / request ID</th></>}</tr></thead><tbody>
        {page.data.map(row => 'bookingCode' in row ? <tr key={row.id}><td><Link to={`/management/bookings/${row.id}`}>{row.bookingCode}</Link></td><td>{row.tourTitle}</td><td>{row.status}</td><td>{row.guestCount}</td><td>{formatVnd(row.finalAmountVnd)}</td></tr> : 'email' in row ? <tr key={row.id}><td><Link to={`/management/customers/${row.id}`}>{row.name || 'Xem khách hàng'}</Link></td><td>{row.email}</td><td>{row.deleted ? 'Đã ẩn danh' : row.active ? 'Hoạt động' : 'Đã khóa'}</td></tr> : <tr key={row.id}><td>{new Date(row.createdAt).toLocaleString('vi-VN')}</td><td>{row.action}<small>{row.actorId}</small></td><td>{row.targetType}<small>{row.targetId}</small></td><td>{JSON.stringify(row.changes)}<small>{row.correlationId}</small></td></tr>)}
      </tbody></table></div>}
      {page && page.meta.totalPages > 1 && <nav className="pagination" aria-label="Phân trang quản trị"><button disabled={page.meta.page <= 1} onClick={() => update('page', String(page.meta.page - 1))}>Trang trước</button><span>Trang {page.meta.page} / {page.meta.totalPages}</span><button disabled={page.meta.page >= page.meta.totalPages} onClick={() => update('page', String(page.meta.page + 1))}>Trang sau</button></nav>}
      {booking && <>
        <Link to="/management/bookings">← Danh sách đơn</Link><h2>{booking.bookingCode}</h2><p>{booking.status} · {booking.priceSnapshot?.tourTitle} · {formatVnd(booking.finalAmountVnd)}</p>
        <div className="detail-meta-grid"><section className="detail-box"><h3>Liên hệ đặt tour</h3><p>{booking.contactName}</p><p>{booking.contactEmail} · {booking.contactPhone}</p><ul>{booking.guests?.map((g, i) => <li key={i}>{g.fullName}, {g.age} tuổi</li>)}</ul></section><section className="detail-box"><h3>Giá và chính sách đã chốt</h3><pre>{JSON.stringify(booking.priceSnapshot, null, 2)}</pre><pre>{JSON.stringify(booking.policySnapshot, null, 2)}</pre></section></div>
        <h3>Lịch sử trạng thái</h3><ul>{booking.history?.map((h, i) => <li key={i}>{h.createdAt} — {h.status}: {h.reason}</li>)}</ul>
        {isAdmin && <section><h3>Thanh toán và hoàn tiền</h3><ul>{booking.payments?.map(p => <li key={p.id}>{p.status} · đã thu {formatVnd(p.amountPaidVnd)}</li>)}</ul><ul>{booking.refunds?.map(r => <li key={r.id}>{r.status} · {formatVnd(r.amountVnd)} {r.providerRefundRef ? `(${r.providerRefundRef})` : ''}{r.status === 'APPROVED' && <button type="button" className="secondary-button" disabled={mutation.isPending} onClick={() => mutation.mutate({ path: `/payments/refunds/${r.id}/execute/`, method: 'POST', body: {} })}>Thực thi hoàn tiền</button>}</li>)}</ul>{booking.status === 'EXCEPTION_RECONCILE' && <div className="detail-actions"><button type="button" className="primary-button" disabled={mutation.isPending} onClick={() => mutation.mutate({ path: `/payments/bookings/${booking.id}/reconcile/`, method: 'POST', body: { resolution: 'FORCE_CONFIRM', reason: reason || 'Đối soát xác nhận bổ sung' } })}>Đối soát: Xác nhận giữ chỗ</button><button type="button" className="secondary-button" disabled={mutation.isPending} onClick={() => mutation.mutate({ path: `/payments/bookings/${booking.id}/reconcile/`, method: 'POST', body: { resolution: 'CREATE_REFUND', reason: reason || 'Đối soát hủy & hoàn tiền' } })}>Đối soát: Tạo hoàn tiền</button></div>}<p>Yêu cầu hoàn cần kiểm chứng provider trước khi hoàn tất; không thể sửa trực tiếp số tiền đã thu.</p></section>}
        <form className="detail-box operations-action" onSubmit={e => { e.preventDefault(); if (confirmed) mutation.mutate({ path: `/operations/bookings/${booking.id}/`, method: 'POST', body: { action: selectedAction, expectedStatus: booking.status, reason } }); }}>
          <div className="filter-field"><label htmlFor="op-action">Thao tác nghiệp vụ</label><select id="op-action" value={selectedAction} onChange={e => { setSelectedAction(e.target.value); setConfirmed(false); }} required><option value="">Chọn thao tác</option>{isAdmin && <><option value="CONFIRM">Xác nhận sau kiểm chứng thanh toán</option><option value="CANCEL">Hủy theo chính sách snapshot</option></>}<option value="START">Bắt đầu hành trình</option><option value="COMPLETE">Hoàn tất hành trình</option></select></div>
          <div className="filter-field"><label htmlFor="op-reason">Lý do nghiệp vụ</label><input id="op-reason" value={reason} onChange={e => setReason(e.target.value)} required minLength={3} maxLength={500} /></div>
          <label className="checkbox-row"><input type="checkbox" checked={confirmed} onChange={e => setConfirmed(e.target.checked)} required />Tôi xác nhận thao tác với đơn {booking.bookingCode}</label>
          <button className="primary-button" disabled={!selectedAction || !confirmed || mutation.isPending}>Thực hiện thao tác</button>
        </form>
      </>}
      {customer && <><h2>{customer.customer.name || customer.customer.email}</h2><p>{customer.customer.email}</p><p>{customer.customer.active ? 'Đang hoạt động' : 'Đã khóa'}</p>
        {!customer.customer.deleted && <button className="secondary-button" disabled={mutation.isPending} onClick={() => { if (window.confirm(`${customer.customer.active ? 'Khóa' : 'Mở khóa'} quyền đăng nhập của khách hàng này?`)) mutation.mutate({ path: `/operations/customers/${customer.customer.id}/`, method: 'PATCH', body: { active: !customer.customer.active, expectedActive: customer.customer.active } }); }}>{customer.customer.active ? 'Khóa đăng nhập' : 'Mở khóa đăng nhập'}</button>}
        <h3>Lịch sử đơn</h3><ul>{customer.bookings.data.map(b => <li key={b.id}><Link to={`/management/bookings/${b.id}`}>{b.bookingCode}</Link> — {b.status}, {formatVnd(b.finalAmountVnd)}</li>)}</ul>
        {customer.bookings.meta.totalPages > 1 && <nav className="pagination"><button disabled={customer.bookings.meta.page <= 1} onClick={() => update('page', String(customer.bookings.meta.page-1))}>Trang trước</button><span>{customer.bookings.meta.page}/{customer.bookings.meta.totalPages}</span><button disabled={customer.bookings.meta.page >= customer.bookings.meta.totalPages} onClick={() => update('page', String(customer.bookings.meta.page+1))}>Trang sau</button></nav>}
      </>}
    </>}
  </main>;
}
