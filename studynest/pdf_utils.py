from pypdf import PdfReader


def extract_text(upload, max_chars=15000):
    try:
        reader = PdfReader(upload)
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if not text:
            return "", "No selectable text found. OCR for scanned PDFs isn't included."
        if len(text) > max_chars:
            return text[:max_chars], f"Text clipped to {max_chars:,} characters."
        return text, None
    except Exception as exc:
        return "", f"PDF read error: {exc}"
