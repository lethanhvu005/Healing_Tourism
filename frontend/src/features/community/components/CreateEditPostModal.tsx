import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Dialog from "../../../components/ui/Dialog";
import { X } from "lucide-react";
import { fetchDestinations, fetchTours } from "../../../services/api/catalogApi";
import {
  createCommunityPost,
  updateCommunityPost,
  type CommunityPost,
} from "../../../services/api/communityApi";

const TOPICS = [
  "Tắm rừng",
  "Thiền & Yoga",
  "Trekking",
  "Ẩm thực lành",
  "Kinh nghiệm du lịch",
  "Khác",
];

const ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_FILE_SIZE = 5 * 1024 * 1024;
const MAX_IMAGES = 6;

interface CreateEditPostModalProps {
  open: boolean;
  editingPost?: CommunityPost | null;
  onClose: () => void;
}

export default function CreateEditPostModal({ open, editingPost, onClose }: CreateEditPostModalProps) {
  const qc = useQueryClient();
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [topic, setTopic] = useState(TOPICS[0]);
  const [hashtags, setHashtags] = useState("");
  const [destinationId, setDestinationId] = useState("");
  const [tourId, setTourId] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [previews, setPreviews] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [submitStatus, setSubmitStatus] = useState<"DRAFT" | "PENDING">("PENDING");

  const destQuery = useQuery({
    queryKey: ["destinations"],
    queryFn: ({ signal }) => fetchDestinations(signal),
    enabled: open,
  });

  const toursQuery = useQuery({
    queryKey: ["tours-picker"],
    queryFn: ({ signal }) => fetchTours("", signal),
    enabled: open,
  });

  useEffect(() => {
    if (!open) return;
    if (editingPost) {
      setTitle(editingPost.title || "");
      setBody(editingPost.body || "");
      setTopic(editingPost.topic || TOPICS[0]);
      setHashtags((editingPost.hashtags || []).join(", "));
      setDestinationId(editingPost.destination?.id || "");
      setTourId(editingPost.tour?.id || "");
    } else {
      setTitle("");
      setBody("");
      setTopic(TOPICS[0]);
      setHashtags("");
      setDestinationId("");
      setTourId("");
    }
    setFiles([]);

    setError("");
  }, [open, editingPost]);

  useEffect(() => {
    const urls = files.map(file => URL.createObjectURL(file));
    setPreviews(urls);
    return () => urls.forEach(url => URL.revokeObjectURL(url));
  }, [files]);

  const mutation = useMutation({
    mutationFn: async (status: "DRAFT" | "PENDING") => {
      const fd = new FormData();
      fd.set("title", title.trim());
      fd.set("body", body.trim());
      fd.set("topic", topic);
      fd.set("hashtags", hashtags.trim());
      fd.set("destinationId", destinationId);
      fd.set("tourId", tourId);
      fd.set("status", status);
      files.forEach((file) => fd.append("images", file));

      if (editingPost) {
        return updateCommunityPost(editingPost.id, fd);
      }
      return createCommunityPost(fd);
    },
    onSuccess: () => {
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("community-posts") });
      void qc.invalidateQueries({ queryKey: ["private"] });
      onClose();
    },
    onError: (err: Error) => {
      setError(err.message || "Không thể lưu bài viết.");
    },
  });

  if (!open) return null;

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const selected = Array.from(event.target.files || []);
    setError("");
    const valid: File[] = [];
    for (const file of selected) {
      if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
        setError(`Định dạng ảnh không hỗ trợ: ${file.name} (chỉ JPEG, PNG, WebP).`);
        continue;
      }
      if (file.size > MAX_FILE_SIZE) {
        setError(`Ảnh ${file.name} vượt quá 5MB.`);
        continue;
      }
      valid.push(file);
    }
    if (files.length + valid.length + (editingPost?.images?.length ?? editingPost?.imageUrls?.length ?? 0) > MAX_IMAGES) { setError("Mỗi bài viết được đính kèm tối đa 6 ảnh."); event.target.value = ""; return; }
    const combined = [...files, ...valid];

    setFiles(combined);

    event.target.value = "";
  };

  const removeFile = (index: number) => {

    setFiles((prev) => prev.filter((_, i) => i !== index));

  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const hasImages = files.length > 0 || Boolean(editingPost?.images?.length || editingPost?.imageUrls?.length);
    if (!hasImages && body.trim().length < 5) {
      setError("Vui lòng nhập nội dung ít nhất 5 ký tự hoặc chọn ít nhất 1 hình ảnh.");
      return;
    }
    setError("");
    mutation.mutate(submitStatus);
  };

  return (
    <Dialog open={open} onClose={() => { if (!mutation.isPending) onClose(); }} titleId="post-modal-title">
        <div className="ht-modal-header">
          <h2 id="post-modal-title">{editingPost ? "Chỉnh sửa bài viết" : "Chia sẻ trải nghiệm hành trình"}</h2>
          <button type="button" className="secondary-button" style={{ padding: "0.35rem 0.65rem" }} onClick={onClose} aria-label="Đóng cửa sổ" disabled={mutation.isPending}>
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <p style={{ margin: 0, fontSize: "0.84rem", color: "var(--ht-ink-muted)" }}>
            Có thể đăng văn bản, hình ảnh, hoặc kết hợp cả hai (tối đa {MAX_IMAGES} ảnh JPEG/PNG/WebP ≤ 5MB).
          </p>
          <div className="filter-field">
            <label htmlFor="post-title-input">Tiêu đề bài viết (tuỳ chọn nếu đăng ảnh)</label>
            <input
              id="post-title-input"
              maxLength={180}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="VD: 3 ngày tắm rừng và thiền sáng ở Đà Lạt"
            />
          </div>

          <div className="detail-meta-grid" style={{ margin: 0 }}>
            <div className="filter-field">
              <label htmlFor="post-topic-select">Chủ đề</label>
              <select id="post-topic-select" value={topic} onChange={(e) => setTopic(e.target.value)}>
                {TOPICS.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <div className="filter-field">
              <label htmlFor="post-hashtags-input">Hashtag (phân cách bằng dấu phẩy)</label>
              <input
                id="post-hashtags-input"
                value={hashtags}
                onChange={(e) => setHashtags(e.target.value)}
                placeholder="dalat, tamrung, healing"
              />
            </div>
          </div>

          <div className="detail-meta-grid" style={{ margin: 0 }}>
            <div className="filter-field">
              <label htmlFor="post-dest-select">Gắn điểm đến (tuỳ chọn)</label>
              <select id="post-dest-select" value={destinationId} onChange={(e) => setDestinationId(e.target.value)}>
                <option value="">Không gắn điểm đến</option>
                {destQuery.data?.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.province})
                  </option>
                ))}
              </select>
            </div>
            <div className="filter-field">
              <label htmlFor="post-tour-select">Gắn tour liên quan (tuỳ chọn)</label>
              <select id="post-tour-select" value={tourId} onChange={(e) => setTourId(e.target.value)}>
                <option value="">Không gắn tour</option>
                {toursQuery.data?.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="filter-field">
            <label htmlFor="post-body-textarea">Nội dung chia sẻ (tuỳ chọn nếu đã chọn ảnh)</label>
            <textarea
              id="post-body-textarea"
              rows={6}
              maxLength={5000}
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder="Kể lại cảm nhận, lịch trình, lưu ý chuẩn bị cho mọi người..."
              style={{
                border: "1px solid var(--ht-border-crisp)",
                borderRadius: 10,
                padding: "0.7rem 0.85rem",
                font: "inherit",
                resize: "vertical",
              }}
            />
          </div>

          <div className="filter-field">
            <label htmlFor="post-images-input">Hình ảnh hành trình (tối đa {MAX_IMAGES} ảnh, JPEG/PNG/WebP ≤ 5MB)</label>
            <input
              id="post-images-input"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              multiple
              onChange={handleFileChange}
            />
            {previews.length > 0 && (
              <div className="upload-preview-grid">
                {previews.map((src, idx) => (
                  <div key={src} className="upload-preview-item">
                    <img src={src} alt={`Ảnh xem trước ${idx + 1}`} />
                    <button
                      type="button"
                      className="upload-preview-remove"
                      aria-label={`Xóa ảnh ${idx + 1}`}
                      onClick={() => removeFile(idx)}
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {(destQuery.error || toursQuery.error) && <p role="alert">Không thể tải lựa chọn điểm đến/tour. <button type="button" onClick={() => { void destQuery.refetch(); void toursQuery.refetch(); }}>Thử lại</button></p>}
          {error && (
            <p role="alert" style={{ color: "var(--ht-status-danger-text)", margin: 0 }}>
              {error}
            </p>
          )}

          <div className="detail-actions" style={{ justifyContent: "flex-end", margin: 0 }}>
            <button
              type="submit"
              className="secondary-button"
              disabled={mutation.isPending}
              onClick={() => setSubmitStatus("DRAFT")}
            >
              Lưu nháp
            </button>
            <button
              type="submit"
              className="primary-button"
              style={{ marginTop: 0 }}
              disabled={mutation.isPending}
              onClick={() => setSubmitStatus("PENDING")}
            >
              {mutation.isPending
                ? "Đang gửi…"
                : editingPost
                  ? "Cập nhật & gửi duyệt"
                  : body.trim().length > 0 && files.length === 0
                    ? "Gửi duyệt & đăng bài"
                    : "Gửi bài viết"}
            </button>
          </div>
        </form>
    </Dialog>
  );
}
