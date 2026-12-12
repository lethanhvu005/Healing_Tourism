import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { loginUser, apiMutate, fetchMe } from "../../../services/api/authBookingApi";
import { clearPrivateSessionCache } from "../../../services/api/queryKeys";

export default function LoginPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [params] = useSearchParams();
  const [mfa, setMfa] = useState(false);
  const [code, setCode] = useState('');
  const [enrollment, setEnrollment] = useState('');
  const [mfaPending, setMfaPending] = useState(false);
  const rawNext = params.get('next') || '';
  const next =
    rawNext.startsWith('/') && !rawNext.startsWith('//') && !rawNext.includes('\\')
      ? rawNext
      : '/';

  const mut = useMutation({
    mutationFn: () => loginUser(email, password),
    onSuccess: async (user) => {
      await clearPrivateSessionCache(qc, user);
      setPassword('');
      if (['ADMIN', 'SUPER_ADMIN'].includes(user.role)) setMfa(true);
      else navigate(next);
    },
    onError: (e: Error) => setErr(e.message),
  });

  async function enroll() {
    setErr(''); setMfaPending(true);
    try { const result = await apiMutate<{ secret: string }>('/auth/mfa/enroll/', 'POST'); setEnrollment(result.secret); }
    catch (error) { setErr((error as Error).message); }
    finally { setMfaPending(false); }
  }
  async function verify() {
    setErr(''); setMfaPending(true);
    try { await apiMutate('/auth/mfa/verify/', 'POST', { code }); setEnrollment(''); setCode(''); await clearPrivateSessionCache(qc, await fetchMe()); navigate('/management'); }
    catch (error) { setErr((error as Error).message); }
    finally { setMfaPending(false); }
  }

  return (
    <main className="content page">
      <h1>{mfa ? 'Xác minh tài khoản quản trị' : 'Đăng nhập'}</h1>
      {mfa ? <form className="auth-form" onSubmit={e => { e.preventDefault(); void verify(); }}>
        <p>Nhập mã 6 chữ số từ ứng dụng xác thực của bạn.</p>
        {err && <p role="alert">{err}</p>}
        <div className="filter-field"><label htmlFor="login-totp">Mã xác thực MFA</label><input id="login-totp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} required value={code} onChange={e => setCode(e.target.value)} /></div>
        <button className="primary-button" disabled={mfaPending}>Xác minh và tiếp tục</button>
        <button className="secondary-button" type="button" disabled={mfaPending} onClick={() => void enroll()}>Thiết lập MFA lần đầu</button>
        {enrollment && <div className="detail-box"><p>Thêm khóa này vào ứng dụng xác thực rồi nhập mã ở trên. Khóa chỉ hiển thị trong phiên thiết lập này.</p><code style={{ overflowWrap: 'anywhere' }}>{enrollment}</code></div>}
      </form> : <>
      <form
        className="auth-form"
        onSubmit={(e) => {
          e.preventDefault();
          setErr("");
          mut.mutate();
        }}
      >
        {err && (
          <div className="state error-state" role="alert">
            {err}
          </div>
        )}
        <div className="filter-field">
          <label htmlFor="login-email">Email</label>
          <input id="login-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="filter-field">
          <label htmlFor="login-password">Mật khẩu</label>
          <input id="login-password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button className="primary-button" type="submit" disabled={mut.isPending}>
          {mut.isPending ? "Đang đăng nhập…" : "Đăng nhập"}
        </button>
      </form>
      <p style={{ display: "flex", gap: "1rem", flexWrap: "wrap" }}>
        <Link to="/forgot-password">Quên mật khẩu?</Link>
        <Link to="/register">Chưa có tài khoản? Đăng ký ngay</Link>
      </p>
      </>}
    </main>
  );
}
