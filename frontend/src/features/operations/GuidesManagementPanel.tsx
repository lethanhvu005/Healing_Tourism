import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  assignGuideToDeparture,
  createManageGuide,
  deleteManageGuide,
  fetchDepartureGuides,
  fetchManageGuides,
  unassignGuideFromDeparture,
  updateManageGuide,
  type GuideProfile,
} from "../../services/api/guidesApi";
import QueryState from "../../components/ui/QueryState";

export default function GuidesManagementPanel() {
  const qc = useQueryClient();
  const [feedback, setFeedback] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [fullName, setFullName] = useState("");
  const [title, setTitle] = useState("");
  const [shortBio, setShortBio] = useState("");
  const [operatingRegions, setOperatingRegions] = useState("");
  const [languages, setLanguages] = useState("Tiếng Việt");
  const [specialties, setSpecialties] = useState("");
  const [experienceYears, setExperienceYears] = useState("3");
  const [verificationStatus, setVerificationStatus] = useState("VERIFIED");

  // Assignment state
  const [departureId, setDepartureId] = useState("");
  const [assignGuideId, setAssignGuideId] = useState("");
  const [assignRole, setAssignRole] = useState("LEAD");

  const guidesQuery = useQuery({
    queryKey: ["private", "manage-guides"],
    queryFn: ({ signal }) => fetchManageGuides("", signal),
    retry: false,
  });

  const assignedQuery = useQuery({
    queryKey: ["departure-guides", departureId.trim()],
    queryFn: ({ signal }) => fetchDepartureGuides(departureId.trim(), signal),
    enabled: departureId.trim().length > 4,
    retry: false,
  });

  const resetForm = () => {
    setEditingId(null);
    setFullName("");
    setTitle("");
    setShortBio("");
    setOperatingRegions("");
    setLanguages("Tiếng Việt");
    setSpecialties("");
    setExperienceYears("3");
    setVerificationStatus("VERIFIED");
  };

  const saveMut = useMutation({
    mutationFn: async () => {
      const payload = {
        fullName: fullName.trim(),
        title: title.trim(),
        shortBio: shortBio.trim(),
        operatingRegions: operatingRegions.split(",").map((s) => s.trim()).filter(Boolean),
        languages: languages.split(",").map((s) => s.trim()).filter(Boolean),
        specialties: specialties.split(",").map((s) => s.trim()).filter(Boolean),
        experienceYears: Math.max(0, Number(experienceYears) || 0),
        verificationStatus,
        isActive: true,
      };
      if (editingId) return updateManageGuide(editingId, payload);
      return createManageGuide(payload);
    },
    onSuccess: () => {
      setFeedback(editingId ? "Đã cập nhật hồ sơ hướng dẫn viên." : "Đã tạo mới hướng dẫn viên.");
      resetForm();
      void qc.invalidateQueries({ queryKey: ["private", "manage-guides"] });
      void qc.invalidateQueries({ queryKey: ["guides"] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const verifyMut = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      updateManageGuide(id, { verificationStatus: status }),
    onSuccess: () => {
      setFeedback("Đã cập nhật trạng thái xác minh.");
      void qc.invalidateQueries({ queryKey: ["private", "manage-guides"] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => deleteManageGuide(id),
    onSuccess: () => {
      setFeedback("Đã xóa hướng dẫn viên.");
      void qc.invalidateQueries({ queryKey: ["private", "manage-guides"] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const assignMut = useMutation({
    mutationFn: () =>
      assignGuideToDeparture(departureId.trim(), {
        guideId: assignGuideId,
        role: assignRole || "LEAD",
      }),
    onSuccess: () => {
      setFeedback("Đã phân công hướng dẫn viên cho lịch khởi hành.");
      void qc.invalidateQueries({ queryKey: ["departure-guides", departureId.trim()] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const unassignMut = useMutation({
    mutationFn: (assignmentId: string) => unassignGuideFromDeparture(departureId.trim(), assignmentId),
    onSuccess: () => {
      setFeedback("Đã gỡ phân công hướng dẫn viên.");
      void qc.invalidateQueries({ queryKey: ["departure-guides", departureId.trim()] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const startEdit = (g: GuideProfile) => {
    setEditingId(g.id);
    setFullName(g.fullName || "");
    setTitle(g.title || "");
    setShortBio(g.shortBio || "");
    setOperatingRegions((g.operatingRegions || []).join(", "));
    setLanguages((g.languages || []).join(", "));
    setSpecialties((g.specialties || []).join(", "));
    setExperienceYears(String(g.experienceYears ?? 0));
    setVerificationStatus(g.verificationStatus || "PENDING");
  };

  const handleSave = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!fullName.trim()) return;
    saveMut.mutate();
  };

  return (
    <section aria-label="Quản lý hướng dẫn viên và phân công">
      {feedback && (
        <p role="status" className="availability" style={{ marginBottom: "1rem" }}>
          {feedback}
        </p>
      )}

      <div className="detail-meta-grid">
        {/* Create / Edit Guide Form */}
        <form className="detail-box" onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          <h2>{editingId ? "Cập nhật hướng dẫn viên" : "Thêm hướng dẫn viên mới"}</h2>
          <div className="filter-field">
            <label htmlFor="gm-name">Họ và tên</label>
            <input id="gm-name" required value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </div>
          <div className="filter-field">
            <label htmlFor="gm-title">Chức danh</label>
            <input id="gm-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="VD: Chuyên gia tắm rừng" />
          </div>
          <div className="filter-field">
            <label htmlFor="gm-bio">Giới thiệu ngắn</label>
            <input id="gm-bio" value={shortBio} onChange={(e) => setShortBio(e.target.value)} />
          </div>
          <div className="filter-field">
            <label htmlFor="gm-regions">Khu vực hoạt động (phân cách dấu phẩy)</label>
            <input id="gm-regions" value={operatingRegions} onChange={(e) => setOperatingRegions(e.target.value)} placeholder="Lâm Đồng, Lào Cai" />
          </div>
          <div className="filter-field">
            <label htmlFor="gm-langs">Ngôn ngữ (phân cách dấu phẩy)</label>
            <input id="gm-langs" value={languages} onChange={(e) => setLanguages(e.target.value)} />
          </div>
          <div className="filter-field">
            <label htmlFor="gm-specs">Chuyên môn (phân cách dấu phẩy)</label>
            <input id="gm-specs" value={specialties} onChange={(e) => setSpecialties(e.target.value)} placeholder="Tắm rừng, Thiền" />
          </div>
          <div className="detail-meta-grid" style={{ margin: 0 }}>
            <div className="filter-field">
              <label htmlFor="gm-exp">Số năm kinh nghiệm</label>
              <input id="gm-exp" type="number" min={0} value={experienceYears} onChange={(e) => setExperienceYears(e.target.value)} />
            </div>
            <div className="filter-field">
              <label htmlFor="gm-ver">Trạng thái xác minh</label>
              <select id="gm-ver" value={verificationStatus} onChange={(e) => setVerificationStatus(e.target.value)}>
                <option value="PENDING">Chờ xác minh</option>
                <option value="VERIFIED">Đã xác minh</option>
                <option value="SUSPENDED">Tạm ngưng</option>
              </select>
            </div>
          </div>
          <div className="detail-actions" style={{ margin: 0 }}>
            <button type="submit" className="primary-button" style={{ marginTop: 0 }} disabled={saveMut.isPending}>
              {editingId ? "Lưu thay đổi" : "Tạo hướng dẫn viên"}
            </button>
            {editingId && (
              <button type="button" className="secondary-button" onClick={resetForm}>
                Hủy sửa
              </button>
            )}
          </div>
        </form>

        {/* Assign Guide to Departure */}
        <div className="detail-box" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          <h2>Phân công người dẫn đoàn cho lịch khởi hành</h2>
          <div className="filter-field">
            <label htmlFor="assign-dep-id">Departure ID</label>
            <input
              id="assign-dep-id"
              value={departureId}
              onChange={(e) => setDepartureId(e.target.value)}
              placeholder="Nhập UUID lịch khởi hành..."
            />
          </div>
          <div className="filter-field">
            <label htmlFor="assign-guide-select">Chọn hướng dẫn viên</label>
            <select id="assign-guide-select" value={assignGuideId} onChange={(e) => setAssignGuideId(e.target.value)}>
              <option value="">-- Chọn hướng dẫn viên --</option>
              {guidesQuery.data?.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.fullName} ({g.verificationStatus || "PENDING"})
                </option>
              ))}
            </select>
          </div>
          <div className="filter-field">
            <label htmlFor="assign-role">Vai trò dẫn đoàn</label>
            <select id="assign-role" value={assignRole} onChange={(e) => setAssignRole(e.target.value)}>
              <option value="LEAD">Trưởng đoàn (LEAD)</option>
              <option value="PRIMARY">Hướng dẫn viên chính (PRIMARY)</option>
              <option value="ASSISTANT">Hướng dẫn viên hỗ trợ (ASSISTANT)</option>
            </select>
          </div>
          <button
            type="button"
            className="primary-button"
            style={{ marginTop: 0, alignSelf: "flex-start" }}
            disabled={!departureId.trim() || !assignGuideId || assignMut.isPending}
            onClick={() => assignMut.mutate()}
          >
            Phân công ngay
          </button>

          {departureId.trim().length > 4 && (
            <div style={{ marginTop: "0.5rem" }}>
              <h3>Danh sách đã phân công cho lịch này</h3>
              {assignedQuery.isLoading && <p role="status">Đang kiểm tra phân công…</p>}
              {assignedQuery.data?.length === 0 && <p style={{ color: "var(--ht-ink-muted)" }}>Chưa có hướng dẫn viên nào được gán.</p>}
              {assignedQuery.data && assignedQuery.data.length > 0 && (
                <ul>
                  {assignedQuery.data.map((ag) => (
                    <li key={ag.assignmentId || ag.id} style={{ marginBottom: "0.4rem" }}>
                      <strong>{ag.fullName}</strong> ({ag.role || "HDV"}){" "}
                      {ag.assignmentId && (
                        <button
                          type="button"
                          className="nav-btn"
                          style={{ color: "#c92a2a", marginLeft: "0.5rem" }}
                          disabled={unassignMut.isPending}
                          onClick={() => unassignMut.mutate(ag.assignmentId!)}
                        >
                          Gỡ phân công
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Guides List Table */}
      <div className="detail-box">
        <h2>Danh sách hướng dẫn viên</h2>
        {guidesQuery.isLoading && <p role="status">Đang tải danh sách hướng dẫn viên…</p>}
        <QueryState
          error={guidesQuery.error as Error | null}
          empty={!guidesQuery.isLoading && !guidesQuery.error && guidesQuery.data?.length === 0}
          onRetry={() => void guidesQuery.refetch()}
        />
        {guidesQuery.data && guidesQuery.data.length > 0 && (
          <div className="operations-table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Họ tên</th>
                  <th>Khu vực</th>
                  <th>Kinh nghiệm</th>
                  <th>Xác minh</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {guidesQuery.data.map((g) => (
                  <tr key={g.id}>
                    <td>
                      <strong>{g.fullName}</strong>
                      {g.title && <small>{g.title}</small>}
                    </td>
                    <td>{(g.operatingRegions || []).join(", ") || "—"}</td>
                    <td>{g.experienceYears ?? 0} năm</td>
                    <td>{g.verificationStatus || "PENDING"}</td>
                    <td>
                      <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
                        <button type="button" className="secondary-button" style={{ padding: "0.3rem 0.65rem" }} onClick={() => startEdit(g)}>
                          Sửa
                        </button>
                        {g.verificationStatus !== "VERIFIED" && (
                          <button
                            type="button"
                            className="secondary-button"
                            style={{ padding: "0.3rem 0.65rem" }}
                            disabled={verifyMut.isPending}
                            onClick={() => verifyMut.mutate({ id: g.id, status: "VERIFIED" })}
                          >
                            Xác minh
                          </button>
                        )}
                        <button
                          type="button"
                          className="secondary-button"
                          style={{ padding: "0.3rem 0.65rem", color: "#c92a2a" }}
                          disabled={deleteMut.isPending}
                          onClick={() => {
                            if (window.confirm(`Xóa hồ sơ hướng dẫn viên ${g.fullName}?`)) deleteMut.mutate(g.id);
                          }}
                        >
                          Xóa
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
