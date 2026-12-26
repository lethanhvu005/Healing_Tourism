import UserAvatar from "../../../components/ui/UserAvatar";
import { useState, type FormEvent } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { AUTH_ME_QUERY_KEY, clearPrivateSessionCache, useAuthSession } from '../../../services/api/queryKeys';
import { apiMutate, ensureCsrfToken, type AuthUser } from '../../../services/api/authBookingApi';

export default function ProfilePage() {
  const session = useAuthSession();
  if (session.isLoading) return <main className="content page">Đang tải hồ sơ…</main>;
  if (!session.data) return <Navigate to="/login" replace />;
  return <ProfileForm key={session.data.id} user={session.data} />;
}

function ProfileForm({ user }: { user: AuthUser }) {
  const cache = useQueryClient();
  const navigate = useNavigate();
  const [name, setName] = useState(user.fullName || '');
  const [phone, setPhone] = useState(user.phone || '');
  const [birth, setBirth] = useState(user.profile?.birthDate || '');
  const [marketing, setMarketing] = useState(user.profile?.marketingConsent || false);
  const [emergencyName, setEmergencyName] = useState(user.profile?.emergency_contact_name || '');
  const [emergencyPhone, setEmergencyPhone] = useState(user.profile?.emergency_contact_phone || '');
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [deletePassword, setDeletePassword] = useState('');
  const [consentDelete, setConsentDelete] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const shared = Boolean(user.profile?.avatarUrl?.startsWith('/api/v1/auth/avatars/'));
  async function refreshAvatar() {
    await cache.invalidateQueries({ queryKey: AUTH_ME_QUERY_KEY });
    await cache.invalidateQueries({ queryKey: ['private', user.id, 'community-posts'] });
  }
  async function run(action: () => Promise<void>) {
    setBusy(true); setError(''); setMessage('');
    try { await action(); } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  function save(event: FormEvent) {
    event.preventDefault(); void run(async () => {
      const response = await apiMutate<{ data: AuthUser }>('/auth/me/', 'PATCH', { fullName: name, phone, birthDate: birth || null,
        marketingConsentAccepted: marketing, emergency_contact_name: emergencyName, emergency_contact_phone: emergencyPhone });
      cache.setQueryData(AUTH_ME_QUERY_KEY, response.data); setMessage('Đã lưu hồ sơ.');
    });
  }
  async function exportData() {
    const response = await fetch('/api/v1/auth/me/export/', { credentials: 'include' });
    if (!response.ok) throw new Error('Không thể xuất dữ liệu.');
    const blob = new Blob([JSON.stringify((await response.json()).data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = 'healing-tourism-my-data.json'; a.click(); URL.revokeObjectURL(url);
    setMessage('Đã xuất dữ liệu của bạn.');
  }
  return <main className="content page"><h1>Hồ sơ cá nhân</h1>
    {error && <p className="state error-state" role="alert">{error}</p>}{message && <p className="state" role="status">{message}</p>}
    <section className="detail-box"><p>{user.email} · {user.email_verified_at ? 'Đã xác minh email' : 'Email chưa xác minh'}</p>
      {!user.email_verified_at && <button className="secondary-button" disabled={busy} onClick={() => void run(async () => {
        const result = await apiMutate<{ detail: string }>('/auth/email/request/', 'POST', { email: user.email }); setMessage(result.detail);
      })}>Gửi email xác minh</button>}
      <UserAvatar person={user} viewer={user} size={96} alt="Ảnh đại diện của bạn" />
      {user.avatarUrl && (
        <label>
          <input type="checkbox" checked={shared} disabled={busy} onChange={event => {
            const publishAvatar = event.target.checked;
            void run(async () => {
              await apiMutate('/auth/me/', 'PATCH', { publishAvatar });
              await refreshAvatar();
              setMessage(publishAvatar ? 'Đã chia sẻ ảnh đại diện.' : 'Đã ẩn ảnh đại diện với người khác.');
            });
          }} />
          Hiển thị ảnh đại diện công khai trên bài viết, bình luận và phản hồi của tôi
        </label>
      )}
      <label>Ảnh đại diện (JPEG/PNG, tối đa 2 MB)<input type="file" accept="image/png,image/jpeg" disabled={busy} onChange={event => {
        const file = event.target.files?.[0]; if (!file) return;
        void run(async () => {
          const data = new FormData(); data.set('avatar', file);
          const response = await fetch('/api/v1/auth/me/avatar/', { method: 'POST', credentials: 'include', headers: { 'X-CSRFToken': await ensureCsrfToken() }, body: data });
          if (!response.ok) throw new Error('Ảnh không hợp lệ hoặc vượt giới hạn 2 MB.');
          await refreshAvatar(); setMessage('Đã lưu ảnh đại diện.');
        });
      }} /></label>
    </section>
    <form className="auth-form" onSubmit={save}><h2>Thông tin và thông báo</h2>
      <label>Họ và tên<input required maxLength={150} value={name} onChange={e => setName(e.target.value)} /></label>
      <label>Số điện thoại<input type="tel" maxLength={30} value={phone} onChange={e => setPhone(e.target.value)} /></label>
      <label>Ngày sinh<input type="date" value={birth} onChange={e => setBirth(e.target.value)} /></label>
      <label>Người liên hệ khẩn cấp<input maxLength={150} value={emergencyName} onChange={e => setEmergencyName(e.target.value)} /></label>
      <label>Điện thoại khẩn cấp<input type="tel" maxLength={30} value={emergencyPhone} onChange={e => setEmergencyPhone(e.target.value)} /></label>
      <label className="checkbox-row"><input type="checkbox" checked={marketing} onChange={e => setMarketing(e.target.checked)} />Nhận ưu đãi qua email</label>
      <p>Thông báo giao dịch và bảo mật cần thiết luôn được gửi khi tài khoản hoạt động.</p>
      <button className="primary-button" disabled={busy}>Lưu hồ sơ</button>
    </form>
    <form className="auth-form" onSubmit={e => { e.preventDefault(); void run(async () => {
      await apiMutate('/auth/password/change/', 'POST', { currentPassword: current, newPassword: next });
      setCurrent(''); setNext(''); await clearPrivateSessionCache(cache, null); navigate('/login');
    }); }}><h2>Đổi mật khẩu</h2>
      <label>Mật khẩu hiện tại<input type="password" autoComplete="current-password" required value={current} onChange={e => setCurrent(e.target.value)} /></label>
      <label>Mật khẩu mới<input type="password" autoComplete="new-password" required minLength={8} maxLength={128} value={next} onChange={e => setNext(e.target.value)} /></label>
      <p>Đổi mật khẩu sẽ yêu cầu đăng nhập lại trên mọi thiết bị.</p><button className="primary-button" disabled={busy}>Đổi mật khẩu</button>
    </form>
    <section className="detail-box"><h2>Quyền riêng tư</h2><button className="secondary-button" disabled={busy} onClick={() => void run(exportData)}>Tải dữ liệu của tôi</button>
      <p>Xóa tài khoản sẽ ẩn danh hồ sơ và thông tin liên hệ/người tham gia; giữ mã giao dịch, số tiền và lịch sử trạng thái phục vụ đối soát. Đơn đang hoạt động hoặc tiền chưa tất toán phải được xử lý trước.</p>
      <form className="auth-form" onSubmit={e => { e.preventDefault(); if (!consentDelete) return; void run(async () => {
        await apiMutate('/auth/me/delete-request/', 'POST', { currentPassword: deletePassword });
        setDeletePassword(''); await clearPrivateSessionCache(cache, null); navigate('/login');
      }); }}>
        <label>Mật khẩu xác nhận xóa<input type="password" autoComplete="current-password" required value={deletePassword} onChange={e => setDeletePassword(e.target.value)} /></label>
        <label className="checkbox-row"><input type="checkbox" required checked={consentDelete} onChange={e => setConsentDelete(e.target.checked)} />Tôi hiểu và muốn xóa tài khoản.</label>
        <button className="secondary-button" disabled={busy || !consentDelete}>Xóa tài khoản</button>
      </form>
    </section>
  </main>;
}
