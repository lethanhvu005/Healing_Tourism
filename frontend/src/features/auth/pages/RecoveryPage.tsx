import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { apiMutate } from '../../../services/api/authBookingApi';
import { clearPrivateSessionCache } from '../../../services/api/queryKeys';

export default function RecoveryPage({ mode }: { mode: 'forgot' | 'reset' | 'verify' }) {
  const [token] = useState(() => new URLSearchParams(location.hash.slice(1)).get('token') || '');
  useEffect(() => { history.replaceState(null, '', location.pathname); }, []);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const cache = useQueryClient();
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('');
    try {
      const path = mode === 'forgot' ? '/auth/password/forgot/' : mode === 'reset' ? '/auth/password/reset/' : '/auth/email/verify/';
      const response = await apiMutate<{ detail?: string }>(path, 'POST', mode === 'forgot' ? { email } : { token, password: password || undefined });
      if (mode === 'reset') await clearPrivateSessionCache(cache, null);
      setMessage(response.detail || (mode === 'reset' ? 'Đã đổi mật khẩu. Vui lòng đăng nhập lại.' : 'Đã xác minh email.'));
      setPassword(''); setDone(true);
    } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  return <main className="content page"><h1>{mode === 'forgot' ? 'Quên mật khẩu' : mode === 'reset' ? 'Đặt lại mật khẩu' : 'Xác minh email'}</h1>
    <form className="auth-form" onSubmit={submit}>
      {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
      {mode === 'forgot' && <label>Email<input type="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>}
      {mode === 'reset' && <label>Mật khẩu mới<input type="password" autoComplete="new-password" required minLength={8} maxLength={128} value={password} onChange={e => setPassword(e.target.value)} /></label>}
      {mode !== 'forgot' && !token && <p role="alert">Liên kết thiếu mã xác nhận. Vui lòng yêu cầu email mới.</p>}
      <button className="primary-button" disabled={busy || done || (mode !== 'forgot' && !token)}>{busy ? 'Đang xử lý…' : mode === 'forgot' ? 'Gửi hướng dẫn' : 'Xác nhận'}</button>
      <Link to="/login">Đăng nhập</Link>
    </form></main>;
}
