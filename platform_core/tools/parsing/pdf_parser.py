"""Builtin PDF parsing tool stub.

Real implementations should plug a parser (pdfminer, pypdfium, Unstructured,
or Docling). The stub keeps boilerplate dependency-free.
"""

from __future__ import annotations

from typing import Any

from platform_core.tools.registry.tool_registry import register_tool


@register_tool("parse_pdf", description="Extract plain text from a PDF byte stream.")
async def parse_pdf(content: bytes, *, max_pages: int | None = None) -> dict[str, Any]:
    return {
        "pages": 0,
        "text": "",
        "warning": (
            "platform_core.tools.parsing.pdf_parser is a stub. Wire a real "
            "parser before relying on this tool."
        ),
        "size_bytes": len(content),
        "max_pages": max_pages,
    }
