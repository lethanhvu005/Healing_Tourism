import { useState } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { createBookingHold, fetchQuote } from "../../../services/api/authBookingApi";
import { privateQueryKeys, useAuthSession } from "../../../services/api/queryKeys";
import { fetchTour } from "../../../services/api/catalogApi";
import { formatVnd } from "../../../utils/format";

export default function CheckoutPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const tourSlug = params.get("tour") || "";
  const departureId = params.get("departureId") || "";
  const meQuery = useAuthSession();
  const userId = meQuery.data?.id ?? "";
  const tourQuery = useQuery({
    queryKey: ["tour", tourSlug],
    queryFn: ({ signal }) => fetchTour(tourSlug, signal),
    enabled: Boolean(tourSlug),
  });

  const [guestName, setGuestName] = useState("");
  const [guestAge, setGuestAge] = useState(25);
  const [guardianName, setGuardianName] = useState("");
  const [guardianConsent, setGuardianConsent] = useState(false);
  const [contactPhone, setContactPhone] = useState("0909000000");
  const [err, setErr] = useState("");

  const quoteQuery = useQuery({
    queryKey: privateQueryKeys.quote(userId, departureId, guestAge),
    queryFn: () => fetchQuote(departureId, [{ fullName: guestName || "Khách", age: guestAge }]),
    enabled: Boolean(departureId && userId),
  });

  const holdMut = useMutation({
    mutationFn: () =>
      createBookingHold(
        {
          departureId,
          guests: [
            {
              fullName: guestName,
              age: guestAge,
              guardianName: guestAge < 18 ? guardianName : "",
              guardianConsentConfirmed: guestAge < 18 ? guardianConsent : false,
            },
          ],
          contactName: guestName || meQuery.data?.fullName || "Khách hàng",
          contactEmail: meQuery.data?.email || "",
          contactPhone,
        },
        `web-hold-${departureId}-${Date.now()}`,
      ),
    onSuccess: () => navigate("/my-bookings"),
    onError: (e: Error) => setErr(e.message),
  });

  if (!meQuery.isLoading && !meQuery.data) return <Navigate to="/login" replace />;

  return (
    <main className="content page">
      <h1>Đặt tour & Giữ chỗ nguyên tử</h1>
      {tourQuery.data && <p className="lead">{tourQuery.data.title}</p>}
      {quoteQuery.data && (
        <div className="detail-box">
          <strong>Tổng chi phí từ máy chủ (VND): {formatVnd(quoteQuery.data.finalAmountVnd)}</strong>
        </div>
      )}
      <form
        className="auth-form"
        onSubmit={(e) => {
          e.preventDefault();
          setErr("");
          holdMut.mutate();
        }}
      >
        {err && (
          <div className="state error-state" role="alert">
            {err}
          </div>
        )}
        <div className="filter-field">
          <label htmlFor="chk-guest-name">Họ tên khách tham gia</label>
          <input id="chk-guest-name" required value={guestName} onChange={(e) => setGuestName(e.target.value)} />
        </div>
        <div className="filter-field">
          <label htmlFor="chk-guest-age">Độ tuổi</label>
          <input
            id="chk-guest-age"
            type="number"
            min={0}
            max={120}
            required
            value={guestAge}
            onChange={(e) => setGuestAge(Number(e.target.value))}
          />
        </div>
        {guestAge < 18 && (
          <>
            <div className="filter-field">
              <label htmlFor="chk-guardian-name">Họ tên người giám hộ hợp pháp</label>
              <input id="chk-guardian-name" required value={guardianName} onChange={(e) => setGuardianName(e.target.value)} />
            </div>
            <label className="checkbox-row" htmlFor="chk-guardian-consent">
              <input
                id="chk-guardian-consent"
                type="checkbox"
                checked={guardianConsent}
                onChange={(e) => setGuardianConsent(e.target.checked)}
              />
              Tôi xác nhận người giám hộ đồng ý cho khách dưới 18 tuổi tham gia.
            </label>
          </>
        )}
        <div className="filter-field">
          <label htmlFor="chk-phone">Số điện thoại liên hệ</label>
          <input id="chk-phone" required value={contactPhone} onChange={(e) => setContactPhone(e.target.value)} />
        </div>
        <button className="primary-button" type="submit" disabled={holdMut.isPending || !departureId}>
          {holdMut.isPending ? "Đang giữ chỗ…" : "Xác nhận giữ chỗ (15 phút)"}
        </button>
      </form>
    </main>
  );
}
