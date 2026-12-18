"""Which files are accepted, and how each is labelled and previewed."""

KINDS = {
    "pdf": ("PDF", ("pdf",)),
    "word": ("Word", ("doc", "docx")),
    "sheet": ("Spreadsheet", ("xls", "xlsx", "csv")),
    "slides": ("Slides", ("ppt", "pptx")),
    "image": ("Image", ("png", "jpg", "jpeg", "gif", "webp")),
    "text": ("Text", ("txt", "md")),
}
ALLOWED = {ext for _, extensions in KINDS.values() for ext in extensions}

# Only these are ever shown inside the browser. Everything else is a download.
INLINE_MIME = {
    "pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg",
    "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp",
}


def preview_kind(extension):
    if extension == "pdf":
        return "pdf"
    if extension in INLINE_MIME:
        return "image"
    if extension in ("txt", "md", "csv"):
        return "text"
    return None


def content_matches(extension, head):
    """Check the first bytes, so a renamed file cannot pose as another type."""
    if extension == "pdf":
        return b"%PDF-" in head
    if extension == "png":
        return head.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in ("jpg", "jpeg"):
        return head.startswith(b"\xff\xd8\xff")
    if extension == "gif":
        return head.startswith((b"GIF87a", b"GIF89a"))
    if extension == "webp":
        return head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    if extension in ("docx", "xlsx", "pptx"):
        return head.startswith(b"PK")
    if extension in ("doc", "xls", "ppt"):
        return head.startswith(b"\xd0\xcf\x11\xe0")
    return b"\x00" not in head
