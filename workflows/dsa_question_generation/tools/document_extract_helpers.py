"""Document text extraction utilities."""
from __future__ import annotations

async def extract_from_pdf_s3(s3_url: str) -> str:
    """Download PDF from S3 and extract text."""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(s3_url)
            pdf_bytes = resp.content
        try:
            import pypdf
            import io
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(pages)
        except ImportError:
            return "[pdf_extraction_unavailable: pypdf not installed]"
    except Exception as exc:
        return f"[pdf_extraction_error: {exc}]"

async def extract_from_docx_s3(s3_url: str) -> str:
    """Download DOCX from S3 and extract text."""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(s3_url)
            docx_bytes = resp.content
        try:
            import docx
            import io
            doc = docx.Document(io.BytesIO(docx_bytes))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except ImportError:
            return "[docx_extraction_unavailable: python-docx not installed]"
    except Exception as exc:
        return f"[docx_extraction_error: {exc}]"

async def extract_from_image_s3(s3_url: str) -> str:
    """Download image from S3 and return base64 data URI for vision models."""
    import base64
    import httpx
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(s3_url)
            b64 = base64.b64encode(resp.content).decode()
            ct = resp.headers.get("content-type","image/jpeg")
            return f"data:{ct};base64,{b64}"
    except Exception as exc:
        return f"[image_extraction_error: {exc}]"
