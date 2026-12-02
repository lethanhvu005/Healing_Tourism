import { useState } from 'react';
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuthSession, privateQueryKeys } from '../../services/api/queryKeys';
import { apiMutate } from '../../services/api/authBookingApi';
import QueryState from '../../components/ui/QueryState';
import { contentRead, type PageData } from './api';
import { Pagination, TicketForm } from './ContentPages';
import { safeImageUrl } from '../../utils/safeImageUrl';

type Ticket = { id: string; subject: string; status: string; messages: PageData<{ id: string; message: string; role: string; fromStatus: string; toStatus: string }> };
type Notice = { id: string; event: string; read: boolean; emailStatus: string; bookingId?: string; ticketId?: string };
const labels: Record<string, string> = { OPEN: 'Mới tiếp nhận', IN_PROGRESS: 'Đang xử lý', CLOSED: 'Đã đóng', CUSTOMER: 'Khách hàng', STAFF: 'Nhân viên hỗ trợ', ADMIN: 'Quản trị viên', SUPER_ADMIN: 'Quản trị viên', GUEST: 'Khách liên hệ', PENDING: 'Chờ gửi', RETRY: 'Đang thử gửi lại', SENT: 'Đã gửi', FAILED: 'Chưa gửi được', CANCELLED: 'Đã ngừng gửi', SUPPORT_RECEIVED: 'Đã tiếp nhận yêu cầu hỗ trợ', SUPPORT_UPDATED: 'Yêu cầu hỗ trợ có cập nhật', BOOKING_CREATED: 'Đã tạo đơn đặt tour', BOOKING_CONFIRMED: 'Đơn đặt tour đã xác nhận', BOOKING_CANCELLED: 'Đơn đặt tour đã hủy', PAYMENT_CONFIRMED: 'Đã xác minh thanh toán', SCHEDULE_CHANGED: 'Lịch khởi hành đã thay đổi', REFUND_REQUESTED: 'Đã ghi nhận yêu cầu hoàn tiền', REFUND_APPROVED: 'Yêu cầu hoàn tiền đã được duyệt', REFUND_REJECTED: 'Yêu cầu hoàn tiền bị từ chối', REFUND_COMPLETED: 'Đã hoàn tiền', DEPARTURE_WEATHER_CANCELLED: 'Lịch khởi hành bị hủy do thời tiết' };
const label = (value: string) => labels[value] || 'Thông báo mới';
export function SupportPage({ inbox = false }: { inbox?: boolean }) {
  const auth = useAuthSession(); const { id } = useParams(); const [page, setPage] = useState(1); const [error, setError] = useState(''); const [pending, setPending] = useState(false); const cache = useQueryClient(); const navigate = useNavigate();
  const path = inbox ? 'inbox/' : `tickets/${id ? `${id}/` : ''}`;
  const query = useQuery({ queryKey: ['private', auth.data?.id, 'community', path, page], queryFn: ({ signal }) => contentRead<Ticket | PageData<Ticket | Notice>>(`${path}?page=${page}`, signal), enabled: !!auth.data, retry: false });
  if (auth.isLoading) return <main className="content page"><p role="status">Đang xác minh…</p></main>;
  if (!auth.data) return <Navigate to="/login" replace />;
  const detail = query.data && 'messages' in query.data ? query.data : undefined;
  const rows = query.data && 'data' in query.data ? query.data : undefined;
  return <main className="content page cms-page"><h1>{inbox ? 'Hộp thư thông báo' : 'Hỗ trợ khách hàng'}</h1><nav className="operations-tabs"><Link to="/support">Yêu cầu hỗ trợ</Link><Link to="/inbox">Thông báo</Link></nav>
    <QueryState error={query.error} empty={rows?.data.length === 0} onRetry={() => void query.refetch()} />{query.isLoading && <p role="status">Đang tải…</p>}{error && <p role="alert">{error}</p>}
    {rows?.data.map(row => <article className="detail-box" key={row.id}>{'event' in row ? <><h2>{label(row.event)}</h2><p>Email: {label(row.emailStatus)} · {row.read ? 'Đã đọc' : 'Chưa đọc'}</p>{row.bookingId && <Link to={`/my-bookings/${row.bookingId}`}>Xem đơn</Link>}{row.ticketId && <Link to={`/support/${row.ticketId}`}>Xem yêu cầu hỗ trợ</Link>}{!row.read && <button className="secondary-button" disabled={pending} onClick={async () => { setPending(true); try { await apiMutate(`/content/inbox/${row.id}/`, 'POST'); await query.refetch(); } catch (e) { setError((e as Error).message); } finally { setPending(false); } }}>Đánh dấu đã đọc</button>}</> : <><h2><Link to={`/support/${row.id}`}>{row.subject}</Link></h2><p>{label(row.status)}</p></>}</article>)}
    {rows && <Pagination meta={rows.meta} onPage={setPage} />}
    {detail && <><h2>{detail.subject}</h2><p>{label(detail.status)}</p>{detail.messages.data.map(m => <article className="detail-box" key={m.id}><strong>{label(m.role)} · {label(m.toStatus)}</strong><p className="cms-body">{m.message}</p></article>)}<Pagination meta={detail.messages.meta} onPage={setPage} />
      <form className="auth-form" onSubmit={async e => { e.preventDefault(); const form = e.currentTarget; const data = new FormData(form); setPending(true); setError(''); try { await apiMutate(`/content/tickets/${detail.id}/`, 'POST', { message: data.get('message'), expectedStatus: detail.status, status: data.get('status') || detail.status }); form.reset(); await cache.invalidateQueries({ queryKey: privateQueryKeys.root() }); } catch (err) { setError((err as Error).message); } finally { setPending(false); } }}><label>Phản hồi hỗ trợ<textarea name="message" required minLength={3} maxLength={5000} /></label>
      {['STAFF', 'ADMIN', 'SUPER_ADMIN'].includes(auth.data.role) && <label>Trạng thái yêu cầu<select name="status" defaultValue={detail.status}>{['OPEN', 'IN_PROGRESS', 'CLOSED'].map(s => <option key={s} value={s}>{label(s)}</option>)}</select></label>}<button className="primary-button" disabled={pending}>Gửi phản hồi</button></form></>}
    {!inbox && !id && <TicketForm onCreated={newId => { void cache.invalidateQueries({ queryKey: privateQueryKeys.root() }); navigate(`/support/${newId}`); }} />}
  </main>;
}
type Review = { id: string; rating: number; comment: string; verifiedParticipant: boolean; providerReply: string; canReply: boolean; images: string[] };
export function TourReviews({ slug }: { slug: string }) {
  const [page, setPage] = useState(1); const [message, setMessage] = useState(''); const auth = useAuthSession();
  const query = useQuery({ queryKey: ['private', auth.data?.id, 'reviews', slug, page], queryFn: ({ signal }) => contentRead<PageData<Review>>(`reviews/tour/${encodeURIComponent(slug)}/?page=${page}`, signal), enabled: !auth.isLoading });
  return <section className="detail-section"><h2>Đánh giá hành trình</h2><p>Chỉ đánh giá đã duyệt được hiển thị. Viết đánh giá từ đơn đã hoàn thành trong Đơn của tôi.</p><QueryState error={query.error} empty={query.data?.data.length === 0} onRetry={() => void query.refetch()} />{message && <p role="status">{message}</p>}
    {query.data?.data.map(r => <article className="detail-box" key={r.id}><strong>{r.rating}/5 · {r.verifiedParticipant ? 'Đã tham gia' : 'Chưa xác minh tham gia'}</strong><p>{r.comment}</p><div className="review-images">{r.images.map(src => <img key={src} src={safeImageUrl(src)} alt="Ảnh của người đánh giá" />)}</div>{r.providerReply && <blockquote>Phản hồi đơn vị tổ chức: {r.providerReply}</blockquote>}
      {auth.data && <form onSubmit={async e => { e.preventDefault(); const form = new FormData(e.currentTarget); try { await apiMutate(`/content/reviews/${r.id}/report/`, 'POST', { text: form.get('reason') }); setMessage('Đã ghi nhận báo cáo để kiểm duyệt.'); } catch (err) { setMessage((err as Error).message); } }}><label>Lý do báo cáo<input name="reason" required minLength={3} maxLength={1000} /></label><button className="secondary-button">Báo cáo đánh giá</button></form>}
      {r.canReply && <form onSubmit={async e => { e.preventDefault(); const form = new FormData(e.currentTarget); try { await apiMutate(`/content/reviews/${r.id}/reply/`, 'POST', { text: form.get('reply') }); await query.refetch(); } catch (err) { setMessage((err as Error).message); } }}><label>Phản hồi của đơn vị tổ chức<input name="reply" required minLength={3} maxLength={1000} /></label><button className="secondary-button">Gửi phản hồi đánh giá</button></form>}
    </article>)}{query.data && <Pagination meta={query.data.meta} onPage={setPage} />}
  </section>;
}
export function ReviewForm({ bookingId }: { bookingId: string }) {
  const [message, setMessage] = useState(''); const [error, setError] = useState(''); const [pending, setPending] = useState(false);
  return <section className="detail-box"><h2>Đánh giá chuyến đi đã hoàn thành</h2><form className="auth-form" onSubmit={async e => { e.preventDefault(); setPending(true); setError(''); const data = new FormData(e.currentTarget); data.set('bookingId', bookingId); try {
    const csrf = await (await fetch('/api/v1/auth/csrf/', { credentials: 'include' })).json();
    const response = await fetch('/api/v1/content/reviews/', { method: 'POST', credentials: 'include', headers: { 'X-CSRFToken': csrf.csrfToken }, body: data }); const result = await response.json(); if (!response.ok) throw new Error(result.detail || 'Không thể gửi đánh giá.'); setMessage('Đánh giá đã được lưu và đang chờ kiểm duyệt.');
  } catch (err) { setError((err as Error).message); } finally { setPending(false); } }}><label>Số sao<select name="rating" required>{[5,4,3,2,1].map(n => <option key={n}>{n}</option>)}</select></label><label>Nhận xét<textarea name="comment" required minLength={3} maxLength={5000} /></label><label>Ảnh đánh giá (tối đa 3 ảnh, mỗi ảnh 5 MB)<input type="file" name="images" multiple accept="image/jpeg,image/png,image/webp" /></label><button className="primary-button" disabled={pending || !!message}>Gửi đánh giá</button>{message && <p role="status">{message}</p>}{error && <p role="alert">{error}</p>}</form></section>;
}
