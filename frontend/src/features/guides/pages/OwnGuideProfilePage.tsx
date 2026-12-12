import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Camera, CheckCircle2, ExternalLink, Image as ImageIcon, ShieldAlert, Trash2 } from "lucide-react";
import {
  deleteMyGuideImage,
  fetchMyGuideProfile,
  saveMyGuideProfile,
  uploadMyGuideImage,
} from "../../../services/api/guidesApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import Dialog from "../../../components/ui/Dialog";
import type { AuthUser } from "../../../services/api/authBookingApi";
import QueryState from "../../../components/ui/QueryState";
import { safeImageUrl } from "../../../utils/safeImageUrl";
import "../guide-profile.css";

const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_SIZE = 5 * 1024 * 1024;
const MAX_GALLERY = 12;

const VERIFICATION_LABELS: Record<string, string> = {
  VERIFIED: "Đã xác minh bởi Healing Tourism",
  PENDING: "Đang chờ xác minh",
  UNVERIFIED: "Chưa xác minh",
  REJECTED: "Cần bổ sung hồ sơ xác minh",
};

export default function OwnGuideProfilePage() {
  const auth = useAuthSession();
  if (auth.isLoading) return <main className="content page"><p role="status">Đang kiểm tra phiên đăng nhập…</p></main>;
  if (auth.error) return <main className="content page"><QueryState error={auth.error} onRetry={() => void auth.refetch()} /></main>;
  if (!auth.data) return <main className="content page"><h1>Đăng nhập để quản lý hồ sơ hướng dẫn viên</h1><Link className="primary-button" to="/login?next=/guides/me">Đăng nhập ngay</Link></main>;
  return <OwnGuideProfileContent key={auth.data.id} user={auth.data} />;
}

function OwnGuideProfileContent({ user }: { user: AuthUser }) {
  const qc = useQueryClient();

  const [fullName, setFullName] = useState("");
  const [title, setTitle] = useState("");
  const [shortBio, setShortBio] = useState("");
  const [bio, setBio] = useState("");
  const [operatingRegions, setOperatingRegions] = useState("");
  const [languages, setLanguages] = useState("Tiếng Việt");
  const [specialties, setSpecialties] = useState("");
  const [skills, setSkills] = useState("");
  const [experienceYears, setExperienceYears] = useState("0");
  const [feedback, setFeedback] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [uploadingKind, setUploadingKind] = useState<string>("");
  const [imageToDelete, setImageToDelete] = useState<string>();
  const initializedProfile = useRef<string>();

  const profileQuery = useQuery({
    queryKey: ["private", user?.id, "my-guide-profile"],
    queryFn: ({ signal }) => fetchMyGuideProfile(signal),
    enabled: Boolean(user),
    retry: false,
  });

  const profile = profileQuery.data;

  useEffect(() => {
    if (!profileQuery.isSuccess) return;
    const profileKey = profile?.id ?? "new";
    if (initializedProfile.current === profileKey) return;
    initializedProfile.current = profileKey;
    if (profile) {
      setFullName(profile.fullName || user?.fullName || "");
      setTitle(profile.title || "");
      setShortBio(profile.shortBio || "");
      setBio(profile.bio || "");
      setOperatingRegions((profile.operatingRegions || []).join(", "));
      setLanguages((profile.languages || []).join(", ") || "Tiếng Việt");
      setSpecialties((profile.specialties || []).join(", "));
      setSkills((profile.skills || []).join(", "));
      setExperienceYears(String(profile.experienceYears ?? 0));
    } else {
      setFullName(user.fullName || "");
    }
  }, [profile, user, profileQuery.isSuccess]);

  const saveMut = useMutation({
    mutationFn: () =>
      saveMyGuideProfile(
        {
          fullName: fullName.trim(),
          title: title.trim(),
          shortBio: shortBio.trim(),
          bio: bio.trim(),
          operatingRegions: operatingRegions.split(",").map((s) => s.trim()).filter(Boolean),
          languages: languages.split(",").map((s) => s.trim()).filter(Boolean),
          specialties: specialties.split(",").map((s) => s.trim()).filter(Boolean),
          skills: skills.split(",").map((s) => s.trim()).filter(Boolean),
          experienceYears: Math.max(0, Number(experienceYears) || 0),
        },
        Boolean(profile),
      ),
    onSuccess: (saved) => {
      setErrorMsg("");
      setFeedback("Đã lưu hồ sơ & cẩm nang hướng dẫn viên thành công.");
      qc.setQueryData(["private", user?.id, "my-guide-profile"], saved);
      void qc.invalidateQueries({ queryKey: ["guides"] });
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("guide-profile") });
    },
    onError: (err: Error) => {
      setFeedback("");
      setErrorMsg(err.message || "Không thể lưu hồ sơ hướng dẫn viên.");
    },
  });

  const deleteImageMut = useMutation({
    mutationFn: (imageId: string) => deleteMyGuideImage(imageId),
    onSuccess: () => {
      setErrorMsg("");
      setFeedback("Đã xóa hình ảnh khỏi hồ sơ.");
      setImageToDelete(undefined);
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("guide-profile") });
      void qc.invalidateQueries({ queryKey: ["private", user?.id, "my-guide-profile"] });
      void qc.invalidateQueries({ queryKey: ["guides"] });
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  if (profileQuery.isLoading) return <main className="content page"><p role="status">Đang tải hồ sơ hướng dẫn viên của bạn…</p></main>;
  if (profileQuery.error) return <main className="content page"><h1>Hồ sơ hướng dẫn viên của tôi</h1><QueryState error={profileQuery.error} onRetry={() => void profileQuery.refetch()} /></main>;

  const handleSave = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!fullName.trim()) {
      setErrorMsg("Vui lòng nhập họ và tên hiển thị.");
      return;
    }
    setErrorMsg("");
    saveMut.mutate();
  };

  const handleUpload = async (event: ChangeEvent<HTMLInputElement>, kind: "AVATAR" | "COVER" | "GALLERY") => {
    const selected = Array.from(event.target.files || []);
    event.target.value = "";
    if (!selected.length) return;
    setErrorMsg("");
    setFeedback("");

    const galleryCount = (profile?.images || []).filter((img) => img.kind === "GALLERY").length;
    if (kind === "GALLERY" && galleryCount + selected.length > MAX_GALLERY) { setErrorMsg(`Bộ sưu tập chỉ còn ${Math.max(0, MAX_GALLERY-galleryCount)} vị trí ảnh trống.`); return; }
    const filesToUpload = kind === "GALLERY" ? selected : [selected[0]];

    if (kind === "GALLERY" && filesToUpload.length === 0) {
      setErrorMsg(`Bộ sưu tập đã đạt tối đa ${MAX_GALLERY} ảnh.`);
      return;
    }

    for (const file of filesToUpload) {
      if (!ALLOWED_TYPES.includes(file.type)) {
        setErrorMsg(`Định dạng không hỗ trợ: ${file.name} (chỉ JPEG, PNG, WebP).`);
        return;
      }
      if (file.size > MAX_SIZE) {
        setErrorMsg(`Ảnh ${file.name} vượt quá 5MB.`);
        return;
      }
    }

    try {
      setUploadingKind(kind);
      for (const file of filesToUpload) {
        await uploadMyGuideImage(file, kind);
      }
      setFeedback("Đã tải ảnh lên hồ sơ hướng dẫn viên.");

    } catch (err) {
      setErrorMsg((err as Error).message || "Không thể tải ảnh lên.");
    } finally {
      await qc.invalidateQueries({ queryKey: ["private", user.id, "my-guide-profile"] });
      void qc.invalidateQueries({ queryKey: ["guides"] });
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("guide-profile") });
      setUploadingKind("");
    }
  };

  const galleryImages = (profile?.images || []).filter((img) => img.kind === "GALLERY");
  const avatarImage = (profile?.images || []).find((img) => img.kind === "AVATAR");
  const coverImage = (profile?.images || []).find((img) => img.kind === "COVER");
  const verificationStatus = profile?.verificationStatus || "UNVERIFIED";

  return (
    <main className="content page">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Hồ sơ Hướng dẫn viên của tôi</p>
          <h1>Đăng ảnh &amp; Cẩm nang dẫn đoàn</h1>
        </div>
        <div className="detail-actions" style={{ margin: 0 }}>
          {profile?.slug && (
            <Link to={`/guides/${profile.slug}`} className="primary-button" style={{ marginTop: 0 }}>
              <ExternalLink size={15} aria-hidden="true" />
              <span>Xem trang Hướng dẫn viên của tôi →</span>
            </Link>
          )}
          <Link to="/guides" className="secondary-button" style={{ textDecoration: "none" }}>
            ← Quay lại trang Hướng dẫn viên
          </Link>
        </div>
      </div>

      {profileQuery.isLoading && <p role="status">Đang tải hồ sơ hướng dẫn viên của bạn…</p>}
      <QueryState error={profileQuery.error as Error | null} onRetry={() => void profileQuery.refetch()} />

      {profile && (
        <div
          className="detail-box"
          style={{
            marginBottom: "1.25rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
            gap: "0.75rem",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "0.55rem" }}>
            {verificationStatus === "VERIFIED" ? (
              <CheckCircle2 size={18} color="var(--ht-botanical)" aria-hidden="true" />
            ) : (
              <ShieldAlert size={18} color="var(--ht-sunrise-dark)" aria-hidden="true" />
            )}
            <span>
              Trạng thái xác minh:{" "}
              <strong>{VERIFICATION_LABELS[verificationStatus] || verificationStatus}</strong>
            </span>
          </div>
          <small style={{ color: "var(--ht-ink-muted)" }}>
            Trạng thái xác minh được cấp bởi quản trị viên Healing Tourism sau khi kiểm tra hồ sơ thực tế.
          </small>
        </div>
      )}

      {feedback && (
        <p role="status" className="availability" style={{ marginBottom: "1rem", display: "block" }}>
          {feedback}
        </p>
      )}
      {errorMsg && (
        <p role="alert" className="state error-state" style={{ marginBottom: "1rem", padding: "0.85rem 1rem" }}>
          {errorMsg}
        </p>
      )}

      <div className="detail-meta-grid" style={{ alignItems: "start" }}>
        {/* Profile & Guide Handbook Form */}
        <form className="detail-box guide-self-form" onSubmit={handleSave}>
          <h2>Thông tin &amp; Hướng dẫn dẫn đoàn</h2>

          <div className="filter-field">
            <label htmlFor="my-guide-name">Họ và tên hiển thị</label>
            <input
              id="my-guide-name"
              required
              maxLength={120}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="VD: Nguyễn Minh An"
            />
          </div>

          <div className="filter-field">
            <label htmlFor="my-guide-title">Chức danh / Vai trò</label>
            <input
              id="my-guide-title"
              maxLength={140}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="VD: Hướng dẫn viên Tắm rừng & Sinh thái Tây Nguyên"
            />
          </div>

          <div className="filter-field">
            <label htmlFor="my-guide-shortbio">Giới thiệu ngắn</label>
            <input
              id="my-guide-shortbio"
              maxLength={280}
              value={shortBio}
              onChange={(e) => setShortBio(e.target.value)}
              placeholder="1–2 câu tóm tắt phong cách dẫn đoàn của bạn"
            />
          </div>

          <div className="filter-field">
            <label htmlFor="my-guide-bio">Cẩm nang &amp; Hướng dẫn chia sẻ cho khách</label>
            <textarea
              id="my-guide-bio"
              rows={6}
              maxLength={4000}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Chia sẻ kinh nghiệm đi rừng, lưu ý an toàn, hành trang cần chuẩn bị và câu chuyện nghề của bạn..."
            />
          </div>

          <div className="detail-meta-grid" style={{ margin: 0 }}>
            <div className="filter-field">
              <label htmlFor="my-guide-regions">Khu vực hoạt động (phân cách dấu phẩy)</label>
              <input
                id="my-guide-regions"
                value={operatingRegions}
                onChange={(e) => setOperatingRegions(e.target.value)}
                placeholder="Lâm Đồng, Lào Cai"
              />
            </div>
            <div className="filter-field">
              <label htmlFor="my-guide-langs">Ngôn ngữ (phân cách dấu phẩy)</label>
              <input
                id="my-guide-langs"
                value={languages}
                onChange={(e) => setLanguages(e.target.value)}
                placeholder="Tiếng Việt, Tiếng Anh"
              />
            </div>
          </div>

          <div className="detail-meta-grid" style={{ margin: 0 }}>
            <div className="filter-field">
              <label htmlFor="my-guide-specs">Chuyên môn (phân cách dấu phẩy)</label>
              <input
                id="my-guide-specs"
                value={specialties}
                onChange={(e) => setSpecialties(e.target.value)}
                placeholder="Tắm rừng, Thiền & Chánh niệm"
              />
            </div>
            <div className="filter-field">
              <label htmlFor="my-guide-skills">Kỹ năng nổi bật (phân cách dấu phẩy)</label>
              <input
                id="my-guide-skills"
                value={skills}
                onChange={(e) => setSkills(e.target.value)}
                placeholder="Sơ cứu thiên nhiên, Định vị GPS"
              />
            </div>
          </div>

          <div className="filter-field" style={{ maxWidth: 200 }}>
            <label htmlFor="my-guide-exp">Số năm kinh nghiệm</label>
            <input
              id="my-guide-exp"
              type="number"
              min={0}
              max={60}
              value={experienceYears}
              onChange={(e) => setExperienceYears(e.target.value)}
            />
          </div>

          <div>
            <button type="submit" className="primary-button" style={{ marginTop: 0 }} disabled={saveMut.isPending || Boolean(uploadingKind)}>
              {saveMut.isPending ? "Đang lưu…" : profile ? "Cập nhật hồ sơ & hướng dẫn" : "Tạo hồ sơ hướng dẫn viên"}
            </button>
          </div>
        </form>

        {/* Direct Image Uploads (Avatar, Cover, Gallery) */}
        <section className="detail-box" aria-label="Quản lý hình ảnh hướng dẫn viên" style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
          <h2>Hình ảnh hồ sơ &amp; Hành trang</h2>

          {!profile ? (
            <p style={{ color: "var(--ht-ink-muted)", margin: 0 }}>
              Vui lòng lưu thông tin hồ sơ ở cột bên trái trước để mở khu vực tải ảnh chân dung, ảnh bìa và bộ sưu tập hành trình.
            </p>
          ) : (
            <>
              {/* AVATAR */}
              <div>
                <h3 style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                  <Camera size={16} aria-hidden="true" />
                  Ảnh chân dung
                </h3>
                <p style={{ margin: "0 0 0.6rem", fontSize: "0.84rem", color: "var(--ht-ink-muted)" }}>
                  Hiển thị trên trang cá nhân và thẻ hướng dẫn viên (JPEG/PNG/WebP ≤ 5MB).
                </p>
                {safeImageUrl(avatarImage?.url || profile.avatarUrl) && (
                  <div style={{ marginBottom: "0.6rem" }}>
                    <img
                      src={safeImageUrl(avatarImage?.url || profile.avatarUrl)}
                      alt={profile.fullName}
                      style={{ width: 120, height: 120, objectFit: "cover", borderRadius: 16 }}
                    />
                  </div>
                )}
                <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
                  <label htmlFor="upload-guide-avatar" className="secondary-button" style={{ display: "inline-block" }}>
                    {uploadingKind === "AVATAR" ? "Đang tải…" : "Tải / Thay ảnh chân dung"}
                  </label>
                  <input
                    id="upload-guide-avatar"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="sr-only"
                    disabled={Boolean(uploadingKind) || deleteImageMut.isPending}
                    onChange={(e) => void handleUpload(e, "AVATAR")}
                  />
                  {avatarImage && (
                    <button
                      type="button"
                      className="nav-btn"
                      style={{ color: "#c92a2a" }}
                      disabled={deleteImageMut.isPending || Boolean(uploadingKind)}
                      onClick={() => setImageToDelete(avatarImage.id)}
                    >
                      Xóa ảnh
                    </button>
                  )}
                </div>
              </div>

              {/* COVER */}
              <div>
                <h3 style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                  <ImageIcon size={16} aria-hidden="true" />
                  Ảnh bìa
                </h3>
                {safeImageUrl(coverImage?.url || profile.coverImageUrl) && (
                  <div style={{ marginBottom: "0.6rem" }}>
                    <img
                      src={safeImageUrl(coverImage?.url || profile.coverImageUrl)}
                      alt={`Ảnh bìa ${profile.fullName}`}
                      style={{ width: "100%", height: 150, objectFit: "cover", borderRadius: 14 }}
                    />
                  </div>
                )}
                <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
                  <label htmlFor="upload-guide-cover" className="secondary-button" style={{ display: "inline-block" }}>
                    {uploadingKind === "COVER" ? "Đang tải…" : "Tải / Thay ảnh bìa"}
                  </label>
                  <input
                    id="upload-guide-cover"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="sr-only"
                    disabled={Boolean(uploadingKind) || deleteImageMut.isPending}
                    onChange={(e) => void handleUpload(e, "COVER")}
                  />
                  {coverImage && (
                    <button
                      type="button"
                      className="nav-btn"
                      style={{ color: "#c92a2a" }}
                      disabled={deleteImageMut.isPending || Boolean(uploadingKind)}
                      onClick={() => setImageToDelete(coverImage.id)}
                    >
                      Xóa ảnh bìa
                    </button>
                  )}
                </div>
              </div>

              {/* GALLERY */}
              <div>
                <h3>
                  Bộ sưu tập hoạt động &amp; Hành trang ({galleryImages.length}/{MAX_GALLERY})
                </h3>
                <div style={{ marginBottom: "0.75rem" }}>
                  <label htmlFor="upload-guide-gallery" className="secondary-button" style={{ display: "inline-block" }}>
                    {uploadingKind === "GALLERY" ? "Đang tải…" : "Thêm ảnh hoạt động (tối đa 12 ảnh)"}
                  </label>
                  <input
                    id="upload-guide-gallery"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    multiple
                    className="sr-only"
                    disabled={Boolean(uploadingKind) || deleteImageMut.isPending || galleryImages.length >= MAX_GALLERY}
                    onChange={(e) => void handleUpload(e, "GALLERY")}
                  />
                </div>

                {galleryImages.length > 0 && (
                  <div className="guide-self-media">
                    {galleryImages.map((img) => {
                      const url = safeImageUrl(img.url);
                      if (!url) return null;
                      return (
                        <figure key={img.id} style={{ position: "relative" }}>
                          <img src={url} alt="Ảnh hoạt động hướng dẫn viên" loading="lazy" />
                          <button
                            type="button"
                            className="upload-preview-remove"
                            aria-label="Xóa ảnh khỏi bộ sưu tập"
                            disabled={deleteImageMut.isPending || Boolean(uploadingKind)}
                            onClick={() => setImageToDelete(img.id)}
                          >
                            <Trash2 size={12} aria-hidden="true" />
                          </button>
                        </figure>
                      );
                    })}
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </div>
      <Dialog open={Boolean(imageToDelete)} onClose={() => { if (!deleteImageMut.isPending) setImageToDelete(undefined); }} titleId="delete-guide-image-title">
        <h2 id="delete-guide-image-title">Xóa ảnh khỏi hồ sơ?</h2><p>Ảnh này sẽ được gỡ khỏi trang hướng dẫn viên.</p>
        <div className="detail-actions"><button type="button" disabled={deleteImageMut.isPending} onClick={()=>setImageToDelete(undefined)}>Hủy</button><button type="button" disabled={deleteImageMut.isPending} onClick={()=>deleteImageMut.mutate(imageToDelete!)}>Xác nhận xóa ảnh</button></div>
        {deleteImageMut.error && <p role="alert">{deleteImageMut.error.message}</p>}
      </Dialog>
    </main>
  );
}
