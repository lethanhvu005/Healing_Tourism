

export default function QueryState({
  error,
  empty,
  onRetry,
  onReset,
}: {
  error?: Error | null;
  empty?: boolean;
  onRetry?: () => void;
  onReset?: () => void;
}) {
  if (error) {
    return (
      <div className="state error-state" role="alert" aria-live="polite">
        <strong>Không thể tải dữ liệu từ máy chủ</strong>
        <span>{error.message}</span>
        <button type="button" onClick={() => (onRetry ? onRetry() : window.location.reload())}>
          Thử lại
        </button>
      </div>
    );
  }
  if (empty) {
    return (
      <div className="state" aria-live="polite">
        <strong>Chưa có dữ liệu phù hợp</strong>
        <span>Hiện chưa có bản ghi nào khớp với tiêu chí tìm kiếm trong cơ sở dữ liệu.</span>
        {onReset && (
          <button type="button" onClick={onReset}>
            Đặt lại bộ lọc
          </button>
        )}
      </div>
    );
  }
  return null;
}
