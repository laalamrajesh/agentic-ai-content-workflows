"""Builtin OCR tool stub."""

from __future__ import annotations

from typing import Any

from platform_core.tools.registry.tool_registry import register_tool


@register_tool("ocr_image", description="Run OCR on an image byte stream.")
async def ocr_image(content: bytes, *, language: str = "eng") -> dict[str, Any]:
    return {
        "text": "",
        "language": language,
        "warning": (
            "platform_core.tools.parsing.ocr_tool is a stub. Wire a real OCR "
            "provider (Tesseract, Textract, etc.) before relying on it."
        ),
        "size_bytes": len(content),
    }
