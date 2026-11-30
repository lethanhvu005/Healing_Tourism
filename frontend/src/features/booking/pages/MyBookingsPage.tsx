import { Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchMe, fetchMyBookings } from "../../../services/api/authBookingApi";
import { formatVnd } from "../../../utils/format";
import QueryState from "../../../components/ui/QueryState";

export default function MyBookingsPage() {
  const meQuery = useQuery({ queryKey: ["auth", "me"], queryFn: fetchMe, retry: false });
  const bookingsQuery = useQuery({
    queryKey: ["my-bookings"],
    queryFn: fetchMyBookings,
    enabled: Boolean(meQuery.data),
  });

  if (!meQuery.isLoading && !meQuery.data) return <Navigate to="/login" replace />;

  return (
    <main className="content page">
      <h1>Đơn đặt tour của tôi</h1>
      {bookingsQuery.isLoading && <div className="state">Đang tải danh sách đơn…</div>}
      <QueryState
        error={bookingsQuery.error as Error | null}
        empty={!bookingsQuery.isLoading && !bookingsQuery.error && bookingsQuery.data?.length === 0}
        onRetry={() => void bookingsQuery.refetch()}
      />
      {bookingsQuery.data && bookingsQuery.data.length > 0 && (
        <div className="itinerary-list">
          {bookingsQuery.data.map((b) => (
            <article key={b.id} className="detail-box">
              <h2>
                Mã đơn: {b.bookingCode} · {b.status}
              </h2>
              <p>
                {b.priceSnapshot?.tourTitle} · Khởi hành: {b.priceSnapshot?.startDate} · {b.guestCount} khách
              </p>
              <strong>Tổng thanh toán (snapshot): {formatVnd(b.finalAmountVnd)}</strong>
            </article>
          ))}
        </div>
      )}
    </main>
  );
}
