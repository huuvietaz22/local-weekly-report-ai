from app.extractors.base import SourceUnit, normalize_text


def chunk_units(
    units: list[SourceUnit], chunk_size: int, overlap: int
) -> list[tuple[str, SourceUnit]]:
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Cấu hình chunk không hợp lệ.")
    chunks: list[tuple[str, SourceUnit]] = []
    for unit in units:
        text = normalize_text(unit.content)
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start, end)
                if boundary > start:
                    end = boundary
            content = text[start:end].strip()
            if content:
                chunks.append((content, unit))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
