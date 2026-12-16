"""Ortak görünüm: kurumsal (Fiori benzeri) stil, başlık, kullanıcı ve bölüm şifresi."""
from __future__ import annotations

from datetime import date

import streamlit as st

CSS = """
<style>
:root{--brand:#0064d9;--ink:#1d2d3e;--mut:#556b82;--line:#d9dde3;--pos:#256f3a;--warn:#c35500;--neg:#aa0808}
html,body,[class*="css"]{font-family:"Noto Sans","Segoe UI",system-ui,sans-serif}
.block-container{padding-top:5rem;max-width:1320px}
h1,h2,h3{color:var(--ink);letter-spacing:0}
.kt-shell{display:flex;align-items:center;gap:12px;padding:10px 16px;margin:0 0 18px;background:#fff;
  border:1px solid var(--line);border-radius:12px;box-shadow:0 1px 4px rgb(0 0 0/.05);flex-wrap:wrap}
.kt-logo{width:34px;height:34px;border-radius:8px;background:var(--brand);color:#fff;display:grid;place-items:center;font-weight:700}
.kt-shell b{font-size:16px;color:var(--ink)}.kt-shell span{color:var(--mut);font-size:14px}
.kt-shell .sp{flex:1}.kt-mode{font-size:12.5px;color:var(--mut)}
.kt-tile{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px;min-height:150px;
  box-shadow:0 0 2px rgb(0 0 0/.08),0 2px 6px rgb(0 0 0/.06);display:flex;flex-direction:column;justify-content:space-between}
.kt-tile b{font-size:16px;color:var(--ink)}.kt-tile small{color:var(--mut);display:block}
.kt-tile .num{font-size:38px;font-weight:300;color:var(--brand);line-height:1}
.kt-tile .num span{font-size:13px;color:var(--mut);margin-left:6px}
.kt-tile.neg .num{color:var(--neg)}
.kt-kpi{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.kt-kpi .l{font-size:13px;color:var(--mut)}.kt-kpi .v{font-size:30px;font-weight:300;line-height:1.2;color:var(--ink)}
.kt-kpi .d{font-size:12.5px;color:var(--mut)}
.kt-kpi.pos .v{color:var(--pos)}.kt-kpi.warn .v{color:var(--warn)}.kt-kpi.neg .v{color:var(--neg)}
.kt-obj{display:flex;flex-wrap:wrap;gap:10px 26px;font-size:14px;margin:4px 0 12px}
.kt-obj div span{display:block;font-size:12px;color:var(--mut)}
div[data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:12px}
.stButton>button,.stDownloadButton>button,div[data-testid="stFormSubmitButton"]>button{border-radius:8px;font-weight:600}
</style>
"""


def esc(v) -> str:
    return (str(v if v is not None else "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def fmt(d: date | None) -> str:
    return d.strftime("%d.%m.%Y") if d else "–"


def header(title: str, store_mode: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        f'<div class="kt-shell"><div class="kt-logo">KT</div><b>Kalıp Takip Sistemi</b><span>{esc(title)}</span>'
        f'<div class="sp"></div><div class="kt-mode">Veri: {esc(store_mode)}</div></div>',
        unsafe_allow_html=True,
    )
    import storage
    problem = getattr(storage.get_store(), "problem", "")
    if problem:
        c1, c2 = st.columns([6, 1])
        c1.error(f"**Veritabanına bağlanılamadı, yerel deneme modundasınız. Girilen veri kalıcı değil.**\n\n{problem}")
        if c2.button("Yeniden dene", key=f"retry_{title}"):
            storage._store.clear()
            storage.refresh()
            st.rerun()


def kisi_sidebar() -> str:
    with st.sidebar:
        st.markdown("**Giriş yapan**")
        k = st.text_input("Ad soyad", key="kisi", placeholder="Örn. Ahmet Yılmaz",
                          help="Her kayıtta kimin girdiği saklanır.")
    return (k or "").strip()


def gate(bolum_key: str, bolum_adi: str) -> bool:
    """secrets [pins] altında bu bölüme şifre tanımlıysa ister. Tanımlı değilse herkes girer."""
    try:
        pins = dict(st.secrets.get("pins", {}))
    except Exception:
        pins = {}
    alias = {"kalite": ["test-numune", "pres-kalite", "pres"], "teknik-ofis": ["teknik_ofis", "teknik-kalip", "kaliphane"]}
    pin = pins.get(bolum_key) or next((pins[a] for a in alias.get(bolum_key, []) if a in pins), None)
    if not pin or st.session_state.get(f"ok_{bolum_key}"):
        return True
    with st.form(f"pin_{bolum_key}"):
        st.markdown(f"**{bolum_adi}** bölümü şifre ile korunuyor.")
        p = st.text_input("Bölüm şifresi", type="password")
        if st.form_submit_button("Giriş", type="primary"):
            if p == str(pin):
                st.session_state[f"ok_{bolum_key}"] = True
                st.rerun()
            st.error("Şifre hatalı")
    return False


def errors_box(errs: dict) -> None:
    if errs:
        st.error("Kayıt yapılmadı, şunları düzeltin:\n\n" + "\n".join(f"- {m}" for m in errs.values()))


def obj_head(r: dict) -> None:
    items = [("Müşteri", r.get("musteri")), ("Firma", r.get("firma") or "–"), ("Neden", r.get("neden")),
             ("Ebat", r.get("ebat") or "–"), ("TO tarihi", fmt(r.get("to_tarih"))), ("Termin", fmt(r.get("termin"))),
             ("Geliş", fmt(r.get("gelis"))), ("Durum", r.get("durum")), ("Numune", r.get("numune") or "–")]
    st.markdown('<div class="kt-obj">' + "".join(f"<div><span>{a}</span>{esc(b)}</div>" for a, b in items) + "</div>",
                unsafe_allow_html=True)


def kpi_card(label: str, value, sub: str = "", tone: str = "") -> str:
    return f'<div class="kt-kpi {tone}"><div class="l">{esc(label)}</div><div class="v">{esc(value)}</div><div class="d">{esc(sub)}</div></div>'


def clean(df):
    """Tablo görünümü: tarihleri GG.AA.YYYY yapar, boşları '–' gösterir."""
    import pandas as pd
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].map(lambda v: "–" if v is None or (isinstance(v, float) and pd.isna(v))
                            else (v.strftime("%d.%m.%Y") if isinstance(v, date) else v))
        vals = out[c].tolist()
        if any(isinstance(v, str) for v in vals) and any(not isinstance(v, str) for v in vals):
            out[c] = [v if isinstance(v, str) else (f"{v:g}" if isinstance(v, float) else str(v)) for v in vals]
    return out


def eksik_banner(bolum: str, rows: list[dict]) -> None:
    """Bölüm sayfasının üstünde eksik veri bildirimi. Oturumda ilk açılışta bir kez bildirim (toast) da gösterir."""
    import eksik
    o = eksik.ozet(rows)[bolum]
    if not o["kalip"]:
        st.success("Bu bölümde eksik veri yok.", icon=":material/check_circle:")
        return
    key = f"toast_{bolum}"
    if not st.session_state.get(key):
        st.toast(f"{bolum}: {o['kalip']} kalıpta eksik veri var", icon=":material/warning:")
        st.session_state[key] = True
    c1, c2 = st.columns([5, 1], vertical_alignment="center")
    kritik = f", **{o['kritik']} kritik**" if o["kritik"] else ""
    (c1.error if o["kritik"] else c1.warning)(
        f"**Eksik veri: {o['kalip']} kalıp** ({o['toplam']} alan{kritik}). Bu bölümün doldurması gereken alanlar.",
        icon=":material/warning:")
    c2.page_link("views/uyarilar.py", label="Uyarı ekranı", icon=":material/arrow_forward:",
                 query_params={"bolum": "kalite" if bolum == eksik.KA else "teknik"})


def kalip_eksikleri(r: dict, bolum: str) -> None:
    import eksik
    L = [e for e in eksik.kontrol(r) if e.bolum == bolum]
    if L:
        st.warning("Bu kalıpta eksik: " + "; ".join(e.mesaj for e in L), icon=":material/edit_note:")
