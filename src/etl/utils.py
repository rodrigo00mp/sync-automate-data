def normalize_email(s: str) -> str:
    return (s or "").strip().lower()


def split_name(full_name: str) -> tuple[str, str]:
    full = (full_name or "").strip()
    if not full:
        return "", ""
    parts = full.split()
    if len(parts) == 1:
        return parts[0].title(), ""
    return parts[0].title(), " ".join(p.title() for p in parts[1:])
