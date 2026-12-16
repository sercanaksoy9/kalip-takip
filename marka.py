"""Kurumsal kimlik: logo (assets/logo.png|svg), firma ve uygulama adı, Excel başlığı."""
from __future__ import annotations

import base64
import io
from datetime import datetime
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).parent / "assets"
RENK = "#0a3d7a"


def ad() -> tuple[str, str]:
    try:
        m = dict(st.secrets.get("marka", {}))
    except Exception:
        m = {}
    return m.get("firma", "Albond"), m.get("uygulama", "Kalıp Takip Raporları")


def logo_yolu() -> Path | None:
    for n in ("logo.png", "logo.svg", "logo.jpg"):
        if (ASSETS / n).exists():
            return ASSETS / n
    return None


def logo_html(h: int = 30) -> str:
    p = logo_yolu()
    firma, _ = ad()
    if not p:
        return f'<span class="kt-wm">{firma.upper()}</span>'
    mime = {"svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg"}[p.suffix[1:]]
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f'<img src="data:{mime};base64,{b64}" alt="{firma}" style="height:{h}px;display:block">'


def sidebar_logo() -> None:
    p = logo_yolu()
    if p and p.suffix != ".svg":
        st.logo(str(p), size="large")


def excel_markala(data: bytes, rapor: str) -> bytes:
    """Her sayfanın üstüne logo / firma, rapor adı ve tarih bandı ekler; başlık satırını kurumsal renge boyar."""
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    firma, uyg = ad()
    wb = load_workbook(io.BytesIO(data))
    p = logo_yolu()
    for ws in wb.worksheets:
        fp = ws.freeze_panes
        af = ws.auto_filter.ref
        ws.insert_rows(1, 3)
        ws["A1"] = f"{firma} · {uyg}"
        ws["A1"].font = Font(bold=True, size=14, color=RENK.lstrip("#"))
        ws["A2"] = f"{rapor} · {ws.title}"
        ws["A2"].font = Font(size=11, color="556B82")
        ws["A3"] = f"Rapor tarihi: {datetime.now():%d.%m.%Y %H:%M}"
        ws["A3"].font = Font(size=9, color="8396A8")
        ws.row_dimensions[1].height = 26
        for c in ws[4]:
            if c.value is not None:
                c.fill = PatternFill("solid", fgColor=RENK.lstrip("#"))
                c.font = Font(bold=True, color="FFFFFF")
                c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.row_dimensions[4].height = 30
        if fp:
            col = "".join(ch for ch in fp if ch.isalpha())
            ws.freeze_panes = f"{col}5"
        else:
            ws.freeze_panes = "A5"
        if af:
            ws.auto_filter.ref = None
        if ws.max_row >= 4 and ws.max_column:
            from openpyxl.utils import get_column_letter
            ws.auto_filter.ref = f"A4:{get_column_letter(ws.max_column)}{ws.max_row}"
        if p and p.suffix == ".png":
            try:
                from openpyxl.drawing.image import Image as XLImage
                img = XLImage(str(p))
                img.height, img.width = 40, int(40 * img.width / max(1, img.height))
                from openpyxl.utils import get_column_letter
                img.anchor = f"{get_column_letter(max(4, ws.max_column - 1))}1"
                ws.add_image(img)
            except Exception:
                pass
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
