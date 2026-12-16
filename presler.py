"""Pres listesi ve (isteğe bağlı) çap -> pres öneri tablosu. Streamlit secrets'tan okunur.

secrets örneği:
[presler]
liste = ["Pres 1 (1600 t)", "Pres 2 (2200 t)", "Pres 3 (2750 t)"]

[pres_cap]          # yalnızca öneri; kayda otomatik yazılmaz
"180" = "Pres 1 (1600 t)"
"260" = ["Pres 6", "Pres 8"]   # ortak kalıp
"""
from __future__ import annotations

import streamlit as st


AYRAC = ", "
VARSAYILAN = ['6"', '8"']  # Albond presleri; ortak kalıp ikisini birden seçer. Secrets [presler] liste ile değiştirilebilir.


def ayir(v) -> list[str]:
    """Kayıttaki pres alanı: 'Pres 6, Pres 8' -> ['Pres 6', 'Pres 8'] (ortak kalıp birden çok pres)."""
    return [x.strip() for x in str(v or "").split(",") if x.strip()]


def birlestir(L) -> str:
    return AYRAC.join(dict.fromkeys(x.strip().replace(",", " ") for x in L if x and x.strip()))


def liste(rows: list[dict] | None = None) -> list[str]:
    try:
        L = list(st.secrets.get("presler", {}).get("liste", [])) or list(VARSAYILAN)
    except Exception:
        L = list(VARSAYILAN)
    for r in rows or []:
        for p in ayir(r.get("pres")):
            if p not in L:
                L.append(p)
    return L


def cap_eslesme() -> dict[int, list[str]]:
    """'260' = "Pres 6"  ya da  '260' = ["Pres 6", "Pres 8"]"""
    try:
        return {int(k): ([str(x) for x in v] if isinstance(v, (list, tuple)) else ayir(v))
                for k, v in dict(st.secrets.get("pres_cap", {})).items()}
    except Exception:
        return {}
