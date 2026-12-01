import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { loginUser } from "../../../services/api/authBookingApi";
import { clearPrivateSessionCache } from "../../../services/api/queryKeys";

export default function LoginPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  const mut = useMutation({
    mutationFn: () => loginUser(email, password),
    onSuccess: async (user) => {
      await clearPrivateSessionCache(qc, user);
      navigate("/");
    },
    onError: (e: Error) => setErr(e.message),
  });

  return (
    <main className="content page">
      <h1>Đăng nhập</h1>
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
      <Link to="/forgot-password">Quên mật khẩu?</Link>
    </main>
  );
}
