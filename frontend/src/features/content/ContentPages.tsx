import { useEffect, useState } from 'react';
import { Link, useLocation, useParams, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { apiMutate, ApiError } from '../../services/api/authBookingApi';
import QueryState from '../../components/ui/QueryState';
import { contentRead, contentCategories, type Block, type Entry, type PageData } from './api';
import { safeImageUrl } from '../../utils/safeImageUrl';
import './content.css';

function href(value = '') { return (value.startsWith('/') && !value.startsWith('//') && !value.includes('\\')) || /^https:\/\//i.test(value) ? value : undefined; }
export function ContentBlocks({ blocks }: { blocks: Block[] }) {
  return <div className="cms-body">{blocks.map((b, i) => b.type === 'heading' ? <h2 key={i}>{b.text}</h2> : b.type === 'quote' ? <blockquote key={i}>{b.text}</blockquote> : b.type === 'bullet' ? <ul key={i}><li>{b.text}</li></ul> : b.type === 'link' ? <p key={i}><a href={href(b.url)} rel="noopener noreferrer">{b.text}</a></p> : <p key={i}>{b.text}</p>)}</div>;
}
const names: Record<string, string> = { about: 'Giới thiệu', faq: 'Câu hỏi thường gặp', policies: 'Chính sách', contact: 'Liên hệ' };
export function ContentPage({ page }: { page?: string }) {
  const { slug } = useParams();
  const key = page || slug || '';
  const query = useQuery({ queryKey: ['content', key, page], queryFn: ({ signal }) => contentRead<Entry>(`entries/${encodeURIComponent(key)}/?kind=${page ? 'PAGE' : 'POST'}`, signal), retry: false });
  const missing = query.error instanceof ApiError && query.error.status === 404;
  return <main className="content page cms-page">
    <h1>{query.data?.title || names[key] || 'Bài viết'}</h1>
    {query.isLoading && <p role="status">Đang tải nội dung…</p>}
    {missing ? <p>{page ? 'Nội dung chưa được xuất bản.' : 'Không tìm thấy bài viết đã xuất bản.'}</p> : <QueryState error={query.error} onRetry={() => void query.refetch()} />}
    {query.data && <>{query.data.imageUrl && <img className="cms-cover" src={safeImageUrl(query.data.imageUrl)} alt={query.data.title} />}<p className="cms-lead">{query.data.summary}</p><ContentBlocks blocks={query.data.blocks} /></>}
    {key === 'contact' && <><TicketForm /><Link to="/support">Theo dõi yêu cầu của tôi</Link></>}
  </main>;
}
export function BlogPage() {
  const [params, setParams] = useSearchParams();
  const categories = useQuery({ queryKey: ['content', 'categories'], queryFn: ({ signal }) => contentCategories(signal) });
  const query = useQuery({ queryKey: ['content', 'posts', params.toString()], queryFn: ({ signal }) => contentRead<PageData<Entry>>(`entries/?kind=POST&${params}`, signal) });
  return <main className="content page cms-page"><h1>Cẩm nang hành trình</h1><form className="filter-panel" onSubmit={e => { e.preventDefault(); const data = new FormData(e.currentTarget); setParams({ category: String(data.get('category') || '') }); }}><label>Danh mục bài viết<select name="category" key={params.get('category')} defaultValue={params.get('category') || ''}><option value="">Tất cả danh mục</option>{categories.data?.map(c => <option key={c.slug} value={c.slug}>{c.name}</option>)}</select></label><button className="primary-button">Lọc bài viết</button></form>
    {query.isLoading && <p role="status">Đang tải bài viết…</p>}<QueryState error={query.error} empty={query.data?.data.length === 0} onRetry={() => void query.refetch()} />
    <div className="tour-grid">{query.data?.data.map(entry => <article className="detail-box" key={entry.id}>{entry.imageUrl && <img className="cms-cover" src={safeImageUrl(entry.imageUrl)} alt="" />}<h2><Link to={`/blog/${entry.slug}`}>{entry.title}</Link></h2><p>{entry.summary}</p></article>)}</div>
    {query.data && <Pagination meta={query.data.meta} onPage={p => { const next = new URLSearchParams(params); next.set('page', String(p)); setParams(next); }} />}
  </main>;
}
export function Pagination({ meta, onPage }: { meta: PageData<unknown>['meta']; onPage: (page: number) => void }) {
  return meta.totalPages > 1 ? <nav className="pagination" aria-label="Phân trang"><button disabled={meta.page <= 1} onClick={() => onPage(meta.page-1)}>Trang trước</button><span>{meta.page}/{meta.totalPages}</span><button disabled={meta.page >= meta.totalPages} onClick={() => onPage(meta.page+1)}>Trang sau</button></nav> : null;
}
export function TicketForm({ onCreated }: { onCreated?: (id: string) => void }) {
  const [status, setStatus] = useState(''); const [error, setError] = useState(''); const [pending, setPending] = useState(false);
  return <form className="auth-form" onSubmit={async e => { e.preventDefault(); const form = e.currentTarget; const data = new FormData(form); setPending(true); setError(''); try {
    const ticket = await apiMutate<{ id: string }>('/content/tickets/', 'POST', { subject: data.get('subject'), message: data.get('message'), email: data.get('email') || undefined });
    setStatus('Đã lưu yêu cầu. Email xác nhận đang chờ xử lý.'); form.reset(); onCreated?.(ticket.id);
  } catch (err) { setError((err as Error).message); } finally { setPending(false); } }}><h2>Gửi yêu cầu hỗ trợ</h2>
    <label>Email liên hệ<input name="email" type="email" required maxLength={254} /></label><label>Tiêu đề<input name="subject" required minLength={3} maxLength={200} /></label><label>Nội dung yêu cầu<textarea name="message" required minLength={3} maxLength={5000} /></label>
    <button className="primary-button" disabled={pending}>Gửi yêu cầu</button>{status && <p role="status">{status}</p>}{error && <p role="alert">{error}</p>}
  </form>;
}
export function NewsletterPage() {
  const route = useLocation();
  const [tokenData, setTokenData] = useState(() => new URLSearchParams(route.hash.slice(1)));
  const [message, setMessage] = useState(''); const [error, setError] = useState(''); const [pending, setPending] = useState(false);
  useEffect(() => { if (route.hash) { setTokenData(new URLSearchParams(route.hash.slice(1))); setMessage(''); setError(''); history.replaceState(history.state, '', route.pathname); } }, [route.hash, route.pathname]);
  return <main className="content page cms-page"><h1>Bản tin Healing Tourism</h1><form className="auth-form" onSubmit={async e => { e.preventDefault(); setPending(true); setError(''); const data = new FormData(e.currentTarget); try {
    if (tokenData.get('token')) { const result = await apiMutate<{ status: string }>('/content/newsletter/confirm/', 'POST', { token: tokenData.get('token'), action: tokenData.get('action') }); setMessage(result.status === 'ACTIVE' ? 'Đã xác nhận nhận bản tin.' : 'Đã hủy đăng ký bản tin.'); }
    else { await apiMutate('/content/newsletter/', 'POST', { email: data.get('email'), consent: data.get('consent') === 'on' }); setMessage('Yêu cầu đã được lưu để xử lý. Kiểm tra email xác nhận; chưa có xác nhận gửi thành công.'); }
  } catch (err) { setError((err as Error).message); } finally { setPending(false); } }}>
    {!tokenData.get('token') && <><label>Email bản tin<input name="email" type="email" required maxLength={254} /></label><label className="checkbox-row"><input name="consent" type="checkbox" required />Tôi đồng ý nhận bản tin và có thể hủy đăng ký bất cứ lúc nào.</label></>}
    <button className="primary-button" disabled={pending || !!message}>{tokenData.get('action') === 'UNSUBSCRIBE' ? 'Hủy đăng ký bản tin' : 'Xác nhận'}</button>
    {message && <p role="status">{message}</p>}{error && <p role="alert">{error}</p>}
  </form></main>;
}
