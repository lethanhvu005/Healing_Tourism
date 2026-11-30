import { Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchMe } from "../../../services/api/authBookingApi";

export default function ProfilePage() {
  const meQuery = useQuery({ queryKey: ["auth", "me"], queryFn: fetchMe, retry: false });
  if (!meQuery.isLoading && !meQuery.data) return <Navigate to="/login" replace />;
  const user = meQuery.data;
  return (
    <main className="content page">
      <h1>Hồ sơ cá nhân</h1>
      {user && (
        <div className="detail-box">
          <p>
            <strong>Email:</strong> {user.email}
          </p>
          <p>
            <strong>Họ và tên:</strong> {user.fullName || "Chưa cập nhật"}
          </p>
          <p>
            <strong>Vai trò:</strong> {user.role}
          </p>
        </div>
      )}
    </main>
  );
}
