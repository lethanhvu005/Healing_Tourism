import { useEffect, useRef, useState, type ReactNode } from "react";
import { ChevronDown, SlidersHorizontal, X } from "lucide-react";

export function FilterGroup({ title, children, expanded = false }: {
  title: string; children: ReactNode; expanded?: boolean;
}) {
  return (
    <details className="filter-section" open={expanded}>
      <summary>{title}<ChevronDown size={16} aria-hidden="true" /></summary>
      <div>{children}</div>
    </details>
  );
}

export function FilterChoices({ options, selected, onToggle }: {
  options: { value: string; label: string }[];
  selected: string[];
  onToggle: (value: string) => void;
}) {
  const [all, setAll] = useState(false);
  const visible = options.filter((item, i) => all || i < 4 || selected.includes(item.value));
  return (
    <div className="filter-check-list">
      {visible.map(({ value, label }) => (
        <label key={value} className="filter-check-item">
          <input type="checkbox" checked={selected.includes(value)} onChange={() => onToggle(value)} />
          {label}
        </label>
      ))}
      {(all || visible.length < options.length) && (
        <button type="button" className="filter-expand" aria-expanded={all} onClick={() => setAll(!all)}>
          {all ? "Thu gọn" : `Xem thêm (${options.length - visible.length})`}
        </button>
      )}
    </div>
  );
}

export function TourFilters({ children, open, onClose, count }: {
  children: ReactNode; open: boolean; onClose: () => void; count?: number;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const panel = dialog.current;
    if (!open || !panel) return;
    const trigger = document.activeElement;
    panel.showModal();
    const desktop = window.matchMedia("(min-width: 1025px)");
    desktop.addEventListener("change", onClose);
    return () => {
      desktop.removeEventListener("change", onClose);
      panel.close();
      if (trigger instanceof HTMLElement) trigger.focus({ preventScroll: true });
    };
  }, [open, onClose]);

  const filters = (
    <aside id="tours-filter-sidebar" className={`tours-sidebar ${open ? "is-drawer-open" : ""}`} aria-label="Bộ lọc tour">
      <div className="tours-sidebar-header">
        <SlidersHorizontal size={19} aria-hidden="true" />
        <h2>Bộ lọc hành trình</h2>
        <button type="button" className="tours-sidebar-close" onClick={onClose} aria-label="Đóng bộ lọc">
          <X size={20} />
        </button>
      </div>
      <div className="tours-filter-body">{children}</div>
      {open && (
        <button type="button" className="tours-filter-done" onClick={onClose}>
          {count == null ? "Xem kết quả" : `Xem ${count} hành trình`}
        </button>
      )}
    </aside>
  );
  if (!open) return filters;
  return (
    <dialog ref={dialog} className="tours-dialog" aria-label="Bộ lọc tour" onCancel={onClose}
      onClick={event => { if (event.target === event.currentTarget) onClose(); }}>
      {filters}
    </dialog>
  );
}
