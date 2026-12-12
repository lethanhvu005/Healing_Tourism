import re
import unicodedata


def normalize_vietnamese(text: str | None) -> str:
    """Normalize Vietnamese text to lowercase ASCII without diacritics for accent-insensitive search."""
    if not text:
        return ""
    replaced = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", replaced)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", stripped).strip().lower()


def parse_multi_param(params, *names: str) -> list[str]:
    """Extract multi-select query param values from repeated keys or comma-separated strings."""
    values: list[str] = []
    seen: set[str] = set()
    for name in names:
        raw_list = params.getlist(name) if hasattr(params, "getlist") else ([params[name]] if name in params else [])
        for raw in raw_list:
            if not raw:
                continue
            for item in str(raw).split(","):
                cleaned = item.strip()
                if cleaned and cleaned not in seen:
                    seen.add(cleaned)
                    values.append(cleaned)
    return values
