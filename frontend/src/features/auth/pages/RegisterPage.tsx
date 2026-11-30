import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { registerUser } from "../../../services/api/authBookingApi";
import { clearPrivateSessionCache } from "../../../services/api/queryKeys";

export default function RegisterPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [err, setErr] = useState("");

  const mut = useMutation({
    mutationFn: () => registerUser(email, password, fullName, phone),
    onSuccess: async (user) => {
      await clearPrivateSessionCache(qc, user);
      navigate("/");
    },
    onError: (e: Error) => setErr(e.message),
  });

  return (
    <main className="content page">
      <h1>Đăng ký tài khoản</h1>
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
          <label htmlFor="reg-name">Họ và tên</label>
          <input id="reg-name" required value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </div>
        <div className="filter-field">
          <label htmlFor="reg-email">Email</label>
          <input id="reg-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="filter-field">
          <label htmlFor="reg-phone">Số điện thoại</label>
          <input id="reg-phone" value={phone} onChange={(e) => setPhone(e.target.value)} />
        </div>
        <div className="filter-field">
          <label htmlFor="reg-password">Mật khẩu (tối thiểu 8 ký tự)</label>
          <input id="reg-password" type="password" minLength={8} required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button className="primary-button" type="submit" disabled={mut.isPending}>
          {mut.isPending ? "Đang tạo tài khoản…" : "Đăng ký"}
        </button>
      </form>
    </main>
  );
}
