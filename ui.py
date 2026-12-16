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


HERO_CSS = """
<style>
.kt-hero{position:relative;overflow:hidden;border-radius:18px;margin:0 0 22px;padding:22px 26px 18px;
 background:linear-gradient(120deg,#0a2540 0%,#0f3a66 55%,#12497f 100%);color:#e9f1fb;
 box-shadow:0 6px 24px rgba(10,37,64,.18)}
.kt-hero h1{color:#fff!important;font-size:30px!important;margin:0 0 4px!important;padding:0!important;line-height:1.2}
.kt-hero p{color:#b8cde4;margin:0;font-size:14px}
.kt-hero .row{display:flex;gap:24px;align-items:center;flex-wrap:wrap}
.kt-hero .txt{flex:1 1 320px}
.kt-hero svg.press{flex:0 1 520px;width:100%;max-width:520px;height:auto}
.kt-steps{display:flex;margin-top:16px;position:relative}
.kt-steps:before{content:"";position:absolute;left:4%;right:4%;top:15px;height:2px;background:rgba(255,255,255,.18)}
.kt-steps .flow{position:absolute;top:11px;left:4%;width:10px;height:10px;border-radius:50%;
 background:#ffb347;box-shadow:0 0 10px #ff9a2e;animation:kt-flow 7s linear infinite}
.kt-step{flex:1;text-align:center;position:relative;z-index:1}
.kt-step i{display:inline-flex;width:32px;height:32px;border-radius:50%;align-items:center;justify-content:center;
 background:#173f69;border:2px solid #4f8fd1;font-style:normal;font-size:13px;font-weight:700;color:#fff}
.kt-step.on i{background:#0064d9;border-color:#8cc0ff}
.kt-step b{display:block;color:#fff;font-size:12.5px;margin-top:6px}
.kt-step small{display:block;color:#9fb8d4;font-size:11.5px}
@keyframes kt-flow{0%{left:4%;opacity:0}5%{opacity:1}95%{opacity:1}100%{left:95%;opacity:0}}
@keyframes kt-ram{0%,100%{transform:translateX(0)}50%{transform:translateX(26px)}}
@keyframes kt-bil{0%,100%{transform:scaleX(1)}50%{transform:scaleX(.62)}}
@keyframes kt-prof{0%{stroke-dashoffset:0}100%{stroke-dashoffset:-40}}
@keyframes kt-glow{0%,100%{opacity:.55}50%{opacity:1}}
@keyframes kt-spark{0%{opacity:0;transform:translate(0,0)}30%{opacity:1}100%{opacity:0;transform:translate(14px,-12px)}}
.kt-hero .ram{animation:kt-ram 3.2s ease-in-out infinite}
.kt-hero .bil{transform-origin:214px 70px;transform-box:view-box;animation:kt-bil 3.2s ease-in-out infinite}
.kt-hero .prof{stroke-dasharray:22 18;animation:kt-prof 1.1s linear infinite}
.kt-hero .glow{animation:kt-glow 1.6s ease-in-out infinite}
.kt-hero .spk{animation:kt-spark 1.4s ease-out infinite}
.kt-hero .spk.s2{animation-delay:.5s}.kt-hero .spk.s3{animation-delay:.9s}
@media (prefers-reduced-motion: reduce){.kt-hero *{animation:none!important}}
</style>
"""

PRESS_SVG = """
<svg class="press" viewBox="0 0 520 140" role="img" aria-label="Ekstrüzyon presi: billet kalıptan geçip profil oluyor">
 <defs>
  <linearGradient id="ktHot" x1="0" x2="1"><stop offset="0" stop-color="#ff7a1a"/><stop offset="1" stop-color="#ffc861"/></linearGradient>
  <linearGradient id="ktSteel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fb3c8"/><stop offset=".5" stop-color="#e3ebf3"/><stop offset="1" stop-color="#7d93aa"/></linearGradient>
  <linearGradient id="ktAlu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f8fc"/><stop offset=".5" stop-color="#c4d2e0"/><stop offset="1" stop-color="#eef3f8"/></linearGradient>
 </defs>
 <rect x="18" y="104" width="484" height="6" rx="3" fill="#1d4f80"/>
 <g class="ram"><rect x="28" y="56" width="70" height="28" rx="3" fill="url(#ktSteel)"/>
  <rect x="98" y="50" width="12" height="40" rx="2" fill="#8aa1b8"/></g>
 <rect x="104" y="40" width="130" height="60" rx="6" fill="none" stroke="#5d86b0" stroke-width="3"/>
 <rect class="bil glow" x="114" y="52" width="100" height="36" rx="5" fill="url(#ktHot)"/>
 <text x="164" y="34" text-anchor="middle" fill="#9fb8d4" font-size="11" font-family="sans-serif">billet ~480°C</text>
 <rect x="232" y="30" width="26" height="80" rx="4" fill="url(#ktSteel)" stroke="#5d7a96"/>
 <rect x="240" y="62" width="10" height="16" fill="#0a2540"/>
 <text x="245" y="124" text-anchor="middle" fill="#9fb8d4" font-size="11" font-family="sans-serif">kalıp</text>
 <rect x="258" y="62" width="244" height="16" rx="2" fill="url(#ktAlu)"/>
 <line class="prof" x1="258" y1="70" x2="502" y2="70" stroke="#8aa1b8" stroke-width="2"/>
 <text x="440" y="54" text-anchor="middle" fill="#9fb8d4" font-size="11" font-family="sans-serif">profil →</text>
 <circle class="spk" cx="262" cy="60" r="1.8" fill="#ffd27a"/>
 <circle class="spk s2" cx="262" cy="80" r="1.5" fill="#ffd27a"/>
 <circle class="spk s3" cx="264" cy="66" r="1.2" fill="#ffe3a8"/>
</svg>
"""


def hero(rows: list[dict]) -> None:
    """Ana sayfa başlığı: pres animasyonu ve kalıbın yaşam döngüsü, her adımda canlı kalıp sayısı."""
    def n(f):
        return sum(1 for r in rows if f(r))
    adimlar = [
        ("1", "Teknik ofis kaydı", n(lambda r: r.get("durum") == "BİTMEDİ" and not r.get("firma")), "firma bekliyor"),
        ("2", "Kalıp yapımda", n(lambda r: r.get("durum") == "BİTMEDİ" and r.get("firma")), "firmada"),
        ("3", "Geldi, test bekliyor", n(lambda r: r.get("gelis") and not r.get("testler") and r.get("numune") != "OK"), "kalıphanede"),
        ("4", "Pres testi", n(lambda r: r.get("testler") and not r.get("numune")), "deneme basımı"),
        ("5", "Numune NOK", n(lambda r: r.get("numune") == "NOK"), "düzeltmede"),
        ("6", "Onaylı / hazır", n(lambda r: r.get("durum") == "HAZIR"), "üretime hazır"),
    ]
    steps = "".join(f'<div class="kt-step{" on" if c else ""}"><i>{no}</i><b>{esc(ad)}</b>'
                    f'<small>{c} kalıp · {esc(alt)}</small></div>' for no, ad, c, alt in adimlar)
    st.markdown(HERO_CSS + f'<div class="kt-hero"><div class="row"><div class="txt"><h1>Yeni kalıp süreci, tek ekranda</h1>'
                f'<p>Teknik ofis ve kalıphane kaydı açıp gelişi işler, kalite test ve numuneyi kapatır. '
                f'Rapor her girişte güncellenir.</p></div>{PRESS_SVG}</div>'
                f'<div class="kt-steps"><span class="flow"></span>{steps}</div></div>', unsafe_allow_html=True)
