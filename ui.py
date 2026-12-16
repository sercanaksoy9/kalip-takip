"""Ortak görünüm: kurumsal (Fiori benzeri) stil, başlık, kullanıcı ve bölüm şifresi."""
from __future__ import annotations

from datetime import date

import streamlit as st

CSS = """
<style>
:root{--brand:#0064d9;--ink:#1d2d3e;--mut:#556b82;--line:#d9dde3;--pos:#256f3a;--warn:#c35500;--neg:#aa0808}
html,body,[class*="css"]{font-family:"Noto Sans","Segoe UI",system-ui,sans-serif}
.block-container{padding-top:5.6rem;max-width:1380px}
h1,h2,h3{color:var(--ink);letter-spacing:0}
.kt-shell{display:flex;align-items:center;gap:14px;padding:10px 18px;margin:0 0 18px;background:#fff;
  border:1px solid var(--line);border-top:4px solid #0a3d7a;border-radius:10px;box-shadow:0 1px 4px rgb(0 0 0/.06);flex-wrap:wrap}
.kt-div{width:1px;height:26px;background:var(--line)}.kt-crumb{color:var(--mut);font-size:14px}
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
.kt-bar{position:fixed;top:0;left:0;right:0;height:52px;z-index:999991;display:flex;align-items:center;gap:14px;
  padding:0 18px;background:#1f3b63;color:#fff;box-shadow:0 1px 3px rgb(0 0 0/.25)}
.kt-bar .kt-brand{background:#fff;border-radius:6px;padding:4px 10px;display:flex;align-items:center;height:36px}
.kt-bar b{font-size:16px;color:#fff;white-space:nowrap}.kt-desc{color:#c8d6e8;font-size:13px;border-left:1px solid #4d6a92;padding-left:14px}
.kt-bar .sp{flex:1}.kt-time{font-size:13px;color:#e6eef8;white-space:nowrap}
.kt-pill{font-size:11px;font-weight:800;letter-spacing:.06em;border:1.5px solid #fff;border-radius:14px;padding:3px 10px;display:flex;
  align-items:center;gap:6px;white-space:nowrap}.kt-pill i{width:7px;height:7px;border-radius:50%;background:#2ecc71}
.kt-pill.off i{background:#f39c12}
.kt-wm{font-weight:900;letter-spacing:.04em;font-size:17px;color:#1d2d3e}
.kt-crumbs{font-size:13px;color:#1d2d3e;font-weight:600;margin:0 0 14px}
header[data-testid="stHeader"]{top:52px;background:transparent}
section[data-testid="stSidebar"]{top:52px!important;height:calc(100vh - 52px)!important;background:#fff;border-right:1px solid var(--line)}
[data-testid="stNavSectionHeader"]{text-transform:uppercase;font-size:11.5px!important;letter-spacing:.08em;color:#7a8ea3!important;font-weight:700!important}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:#e8f1fc!important;border-left:3px solid #0064d9}
[data-testid="stSidebarNavLink"][aria-current="page"] span{color:#0a4fa8!important;font-weight:700}
@media (max-width: 900px){.kt-desc,.kt-time{display:none}}
/* KPI kartı (referans tasarım) */
.kp{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px 10px;box-shadow:0 1px 3px rgb(0 0 0/.04)}
.kp .h{font-weight:700;color:var(--ink);font-size:15px}.kp .p{font-size:12.5px;color:var(--mut)}
.kp .r{display:flex;align-items:baseline;gap:8px;margin:8px 0 10px}.kp .v{font-size:38px;font-weight:400;color:var(--ink);line-height:1}
.kp .u{font-size:14px;color:var(--mut)}.kp .sp{flex:1}.kp .dl{font-size:12px;font-weight:700}
.kp .dl.g{color:#256f3a}.kp .dl.b{color:#c35500}
.kp .f{display:flex;justify-content:space-between;border-top:1px solid #eef1f4;padding-top:8px;font-size:12px;color:var(--mut)}
.kp .st{font-weight:700}.kp .st:before{content:"●";margin-right:4px}.kp .st.n{color:#256f3a}.kp .st.d{color:#e6a100}.kp .st.a{color:#d93025}
.kp .ic{float:right;font-size:20px}

.stButton>button,.stDownloadButton>button,div[data-testid="stFormSubmitButton"]>button{border-radius:8px;font-weight:600}
</style>
"""


def esc(v) -> str:
    return (str(v if v is not None else "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def fmt(d: date | None) -> str:
    return d.strftime("%d.%m.%Y") if d else "–"


def header(title: str, store_mode: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    import marka
    import storage as _s
    firma, uyg = marka.ad()
    marka.sidebar_logo()
    canli = store_mode == "Supabase"
    from datetime import datetime as _dt
    st.markdown(
        f'<div class="kt-bar"><div class="kt-brand">{marka.logo_html(26)}</div><b>{esc(uyg)}</b>'
        f'<span class="kt-desc">Teknik ofis, kalıphane ve kalite kalıp süreci panosu</span><div class="sp"></div>'
        f'<span class="kt-time">Veri {_dt.now():%d.%m.%Y %H:%M}</span>'
        f'<span class="kt-pill {"on" if canli else "off"}"><i></i>{"CANLI VERİ" if canli else "YEREL DENEME"}</span></div>'
        f'<div class="kt-crumbs">Ana Sayfa{" › " + esc(title) if title != "Ana Sayfa" else ""}</div>',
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
@keyframes kt-spark{0%{opacity:0;transform:translate(0,0)}30%{opacity:1}100%{opacity:0;transform:translate(6px,-6px)}}
@keyframes kt-prof{0%{stroke-dashoffset:0}100%{stroke-dashoffset:-40}}
/* 12 sn döngü: 0-25 CNC, 25-50 erozyon, 50-75 nitrasyon, 75-100 pres testi */
@keyframes kt-cav{0%{stroke-dashoffset:100;fill-opacity:0}22%{stroke-dashoffset:0;fill-opacity:0}25%,100%{stroke-dashoffset:0;fill-opacity:1}}
@keyframes kt-p1{0%,24%{opacity:1}25%,100%{opacity:0}}
@keyframes kt-p2{0%,24%{opacity:0}25%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes kt-p3{0%,49%{opacity:0}55%,70%{opacity:.85}75%,100%{opacity:.6}}
@keyframes kt-p4{0%,74%{opacity:0}78%,97%{opacity:1}100%{opacity:0}}
@keyframes kt-edm{0%,24%{opacity:0;stroke-dashoffset:100}25%{opacity:1;stroke-dashoffset:100}47%{stroke-dashoffset:0;opacity:1}50%,100%{opacity:0}}
@keyframes kt-h1{0%,24%{opacity:.9}25%,100%{opacity:.08}}
@keyframes kt-h2{0%,24%{opacity:.08}25%,49%{opacity:.9}50%,100%{opacity:.08}}
@keyframes kt-h3{0%,49%{opacity:.08}50%,74%{opacity:.9}75%,100%{opacity:.08}}
@keyframes kt-h4{0%,74%{opacity:.08}75%,99%{opacity:.9}100%{opacity:.08}}
.kt-hero .cav{stroke-dasharray:100;animation:kt-cav 12s linear infinite}
.kt-hero .cnc{opacity:0;animation:kt-p1 12s linear infinite}
.kt-hero .wire{opacity:0;animation:kt-p2 12s linear infinite}
.kt-hero .edm{opacity:0;stroke-dasharray:100;animation:kt-edm 12s linear infinite}
.kt-hero .nit{opacity:.6;animation:kt-p3 12s linear infinite}
.kt-hero .alu,.kt-hero .out{opacity:0;animation:kt-p4 12s linear infinite}
.kt-hero .hl{opacity:.08}.kt-hero .h1{animation:kt-h1 12s linear infinite}.kt-hero .h2{animation:kt-h2 12s linear infinite}
.kt-hero .h3{animation:kt-h3 12s linear infinite}.kt-hero .h4{animation:kt-h4 12s linear infinite}
.kt-hero .prof{stroke-dasharray:22 18;animation:kt-prof 1.1s linear infinite}
.kt-hero .spk{animation:kt-spark .5s ease-out infinite}.kt-hero .s2{animation-delay:.25s}
@media (prefers-reduced-motion: reduce){.kt-hero *{animation:none!important}.kt-hero .alu,.kt-hero .out{opacity:1}.kt-hero .cnc,.kt-hero .wire{display:none}}
</style>
"""

PRESS_SVG = """
<svg class="press" viewBox="0 0 520 150" role="img" aria-label="Kalıp yapımı: CNC işleme, tel erozyon, nitrasyon, pres testi">
 <defs>
  <radialGradient id="ktDie" cx=".4" cy=".35" r=".75"><stop offset="0" stop-color="#e6edf4"/><stop offset=".6" stop-color="#9fb2c6"/><stop offset="1" stop-color="#6c8299"/></radialGradient>
  <radialGradient id="ktNit" cx=".4" cy=".35" r=".75"><stop offset="0" stop-color="#d9c79a"/><stop offset=".6" stop-color="#8a7a5a"/><stop offset="1" stop-color="#4f4636"/></radialGradient>
  <linearGradient id="ktAlu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f8fc"/><stop offset=".5" stop-color="#c4d2e0"/><stop offset="1" stop-color="#eef3f8"/></linearGradient>
  <path id="ktCav" d="M-34,-24 h68 v14 h-26 v36 h-16 v-36 h-26 z"/>
 </defs>
 <!-- kalıp diski (ön görünüş) -->
 <g transform="translate(92,75)">
  <circle r="62" fill="url(#ktDie)" stroke="#4f6c8a" stroke-width="2"/>
  <circle class="nit" r="62" fill="url(#ktNit)"/>
  <circle r="54" fill="none" stroke="rgba(10,37,64,.25)" stroke-dasharray="3 5"/>
  <circle cx="-46" cy="-30" r="4" fill="#5d7690"/><circle cx="46" cy="-30" r="4" fill="#5d7690"/>
  <circle cx="-46" cy="32" r="4" fill="#5d7690"/><circle cx="46" cy="32" r="4" fill="#5d7690"/>
  <use href="#ktCav" class="cav" fill="#0a2540" stroke="#0a2540" stroke-width="2" pathLength="100"/>
  <use href="#ktCav" class="edm" fill="none" stroke="#7fd3ff" stroke-width="2.2" pathLength="100"/>
  <use href="#ktCav" class="alu" fill="url(#ktAlu)"/>
  <g class="cnc"><circle r="7" fill="#e8eef5" stroke="#4f6c8a" stroke-width="2"><animateMotion dur="3s" repeatCount="indefinite" rotate="auto"><mpath href="#ktCav"/></animateMotion></circle></g>
  <g class="wire"><g><animateMotion dur="3s" repeatCount="indefinite"><mpath href="#ktCav"/></animateMotion>
   <circle r="2.4" fill="#bfeaff"/><circle class="spk" r="1.5" cx="3" cy="-3" fill="#ffe08a"/><circle class="spk s2" r="1.3" cx="-3" cy="3" fill="#ffd27a"/></g></g>
 </g>
 <!-- yan görünüş: profil çıkışı (pres testi) -->
 <g class="out"><rect x="154" y="68" width="70" height="14" rx="2" fill="url(#ktAlu)"/><line class="prof" x1="154" y1="75" x2="224" y2="75" stroke="#8aa1b8" stroke-width="2"/></g>
 <!-- aşama listesi -->
 <g font-family="sans-serif" font-size="13">
  <rect class="hl h1" x="258" y="14" width="248" height="28" rx="14" fill="#0064d9"/>
  <rect class="hl h2" x="258" y="46" width="248" height="28" rx="14" fill="#0064d9"/>
  <rect class="hl h3" x="258" y="78" width="248" height="28" rx="14" fill="#0064d9"/>
  <rect class="hl h4" x="258" y="110" width="248" height="28" rx="14" fill="#0064d9"/>
  <text x="274" y="33" fill="#fff">1  CNC işleme · kalıp gözü açılıyor</text>
  <text x="274" y="65" fill="#fff">2  Tel erozyon · profil formu</text>
  <text x="274" y="97" fill="#fff">3  Nitrasyon · yüzey sertleştirme</text>
  <text x="274" y="129" fill="#fff">4  Pres testi · ilk profil</text>
 </g>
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
    st.markdown(HERO_CSS + f'<div class="kt-hero"><div class="row"><div class="txt"><h1>Kalıbın yolculuğu</h1>'
                f'<p>Teknik ofis ve kalıphane kaydı açıp gelişi işler, kalite test ve numuneyi kapatır. '
                f'Rapor her girişte güncellenir.</p></div>{PRESS_SVG}</div>'
                f'<div class="kt-steps"><span class="flow"></span>{steps}</div></div>', unsafe_allow_html=True)


# ---------- Görsel kart bileşenleri ----------
CARD_CSS = """
<style>
.kc{position:relative;background:#fff;border:1px solid var(--line);border-left:5px solid var(--c,#8396a8);border-radius:12px;
 padding:10px 14px 10px 14px;box-shadow:0 1px 3px rgb(0 0 0/.05);margin:0}
.kc.sel{box-shadow:0 0 0 2px #0064d9;border-color:#0064d9}
.kc .t{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.kc .t b{font-size:15px;color:var(--ink)}.kc .t .m{color:var(--mut);font-size:13px}
.kc .bd{font-size:11px;font-weight:700;padding:2px 8px;border-radius:10px;color:#fff;background:var(--c,#8396a8)}
.kc .ch{font-size:11.5px;padding:2px 8px;border-radius:10px;background:#eef2f6;color:#33475b}
.kc .ch.late{background:#ffeaea;color:#aa0808}.kc .ch.soon{background:#fff3e0;color:#c35500}.kc .ch.ok{background:#e8f5ec;color:#256f3a}
.kc .ch.eks{background:#fff3e0;color:#c35500}
.kc .sub{font-size:12.5px;color:var(--mut);margin:3px 0 7px}
.kc .pg{display:flex;gap:4px}.kc .pg i{flex:1;height:6px;border-radius:3px;background:#e3e8ee}
.kc .pg i.on{background:var(--c,#0064d9)}
.kc.done{background:#f1faf3}
.kc.ust{border-bottom-left-radius:0;border-bottom-right-radius:0;border-bottom:none;margin-bottom:0}
.kc.ust .srt{padding-right:7%}
[class*="st-key-ks_"]{margin-top:-.55rem;background:#fff;border:1px solid var(--line);border-top:none;
 border-radius:0 0 12px 12px;padding:0 12px 10px 14px;gap:0}
[class*="st-key-ks_"]{overflow:visible!important}
[class*="st-key-ks_"] button{min-height:30px;padding:1px 6px;border-radius:8px}
[class*="st-key-kb_"][class*="_menu"] button{border-color:var(--line)}
[class*="st-key-ks_"] button p{font-size:12.5px}
[class*="st-key-ks_"] button:disabled{background:transparent;border-color:transparent;color:#7a8ea3}
.kc .srt{display:flex;gap:6px;margin-top:6px}
.kc .stp{flex:1;text-align:center;font-size:11px;color:#9aa8b6;line-height:1.25}
.kc .stp>i{display:block;height:6px;border-radius:3px;margin-bottom:6px}
.kc .stp svg{display:block;margin:0 auto 2px}
.kc .stp b{display:block;font-weight:600;font-size:11.5px}
.kc .stp.on b{color:#1d2d3e}
.kc .stp .as{display:block;font-size:10.5px;color:#56687a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kc .stp .lg{display:inline-block;opacity:.45;filter:grayscale(1)}.kc .stp .lg.on{opacity:1;filter:none}
.kc .stp .lg{margin-top:1px}
.kc .stp em.td{display:inline-block;width:9px;height:9px;border-radius:50%;background:#7aa7d9;margin:0 1.5px}
.kc .stp em.tm{font-style:normal;font-size:10px;color:#56687a;margin-right:2px}.kc .stp em.td.ok{background:#256f3a}.kc .stp em.td.nok{background:#aa0808}.kc .stp .lg .kt-wm{font-size:11.5px;font-weight:800;letter-spacing:.08em;color:#1f3b63;padding:0}
.kc .stp .lg img{display:inline-block!important;height:14px}
.kc .pl{display:flex;justify-content:space-between;font-size:10.5px;color:#7a8ea3;margin-top:3px}
.kc .dots{display:flex;gap:6px;align-items:center;margin-top:2px}
.kc .dots i,.tl i{width:12px;height:12px;border-radius:50%;background:#e3e8ee;display:inline-block;font-style:normal}
.kc .dots i.d,.tl i.d{background:#7aa7d9}.kc .dots i.ok,.tl i.ok{background:#256f3a}.kc .dots i.nok,.tl i.nok{background:#aa0808}
.tl{display:flex;align-items:flex-start;margin:4px 0 14px}
.tl div{flex:1;text-align:center;position:relative;font-size:11.5px;color:var(--mut)}
.tl div:before{content:"";position:absolute;top:8px;left:-50%;width:100%;height:2px;background:#d9dde3;z-index:0}
.tl div:first-child:before{display:none}
.tl i{width:18px;height:18px;position:relative;z-index:1;border:3px solid #fff;box-shadow:0 0 0 1px #d9dde3}
.tl b{display:block;color:var(--ink);font-size:12px;margin-top:3px}
.sec{font-size:12px;font-weight:700;letter-spacing:.04em;color:#0064d9;text-transform:uppercase;margin:2px 0 2px}
</style>
"""
DURUM_RENK = {"BİTMEDİ": "#e76500", "TEST": "#0064d9", "HAZIR": "#256f3a"}
ASAMALAR = ["Kayıt", "Firmada", "Geldi", "Test", "Onay"]


def asama(r: dict) -> int:
    if r.get("numune") == "OK" or r.get("durum") == "HAZIR":
        return 5
    if r.get("testler"):
        return 4
    if r.get("gelis") or r.get("durum") == "TEST":
        return 3
    if r.get("firma") or r.get("gonderim"):
        return 2
    return 1


# Aşama ikonları (inline SVG, stroke = currentColor)
_SVG = {
    "evrak": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="M10 12h6M10 15h6M10 18h4"/>',
    # ekstrüzyon kalıbı: disk, profil boşlukları ve cıvata delikleri
    "kalip": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5.2" stroke-dasharray="2 1.6"/>'
             '<path d="M9.6 10.2h4.8v1.4h-3.2v2.2H9.6z" fill="currentColor" stroke="none"/>'
             '<circle cx="12" cy="4.6" r=".9" fill="currentColor" stroke="none"/><circle cx="12" cy="19.4" r=".9" fill="currentColor" stroke="none"/>'
             '<circle cx="4.6" cy="12" r=".9" fill="currentColor" stroke="none"/><circle cx="19.4" cy="12" r=".9" fill="currentColor" stroke="none"/>',
    "albond": '<path d="M3 20V9l9-5 9 5v11"/><path d="M8 20v-6h8v6"/><path d="M3 20h18"/>',
    # pres: üst kiriş, kolonlar, piston, tabla
    "pres": '<path d="M3 4h18v3H3zM5 7v13M19 7v13M3 20h18"/><path d="M10 7v4h4V7"/><path d="M8 11h8v2.5H8z"/>'
            '<path d="M8 17h8v3H8z"/>',
    "onay": '<circle cx="12" cy="12" r="9"/><path d="M7.5 12.3l3 3 6-6.3"/>',
}
_IKON_SIRA = ["evrak", "kalip", "albond", "pres", "onay"]


def _ikon_css() -> str:
    """İkonlar CSS mask olarak bir kez tanımlanır; kartlar yalnızca sınıf adı taşır (sayfa boyutu küçük kalır)."""
    import urllib.parse
    out = [".kc .ic{display:block;width:30px;height:30px;margin:0 auto 2px;background:currentColor;"
           "-webkit-mask-size:contain;mask-size:contain;-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat}"]
    for ad, g in _SVG.items():
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="1.6" '
               f'stroke-linecap="round" stroke-linejoin="round">{g.replace("currentColor", "black")}</svg>')
        u = "url(\"data:image/svg+xml," + urllib.parse.quote(svg) + "\")"
        out.append(f".kc .ic-{ad}{{-webkit-mask-image:{u};mask-image:{u}}}")
    return "\n".join(out)


def _svg(ad: str, renk: str) -> str:
    return f'<span class="ic ic-{ad}" style="color:{renk}"></span>'


CARD_CSS = CARD_CSS.replace("</style>", _ikon_css() + "\n</style>", 1)


def _tsonuc(r: dict, j: int) -> str:
    """Testin sonucu; eski kayıtlarda yalnızca numune sonucu var, o son teste yazılır."""
    T = r.get("testler") or []
    return T[j].get("sonuc") or (r.get("numune") or "" if j == len(T) - 1 else "")


@st.cache_resource(show_spinner=False)
def _logo14() -> str:
    import marka
    return marka.logo_html(14)


def asama_seridi(r: dict, a: int, etiket: bool = True) -> str:
    """Kart altındaki 5 aşama: çubuk, ikon, ad ve altta bilgi. Biten aşama renkli, bekleyen gri."""
    import marka
    renk_on = "#256f3a" if a == 5 else "var(--c,#0064d9)"
    T = r.get("testler") or []
    alt = [fmt(r.get("to_tarih")) if r.get("to_tarih") else "",
           esc(r.get("firma") or ""),
           "",
           ((f'<em class="tm">+{len(T) - 6}</em>' if len(T) > 6 else "")
            + "".join(f'<em class="td {({"OK": "ok", "NOK": "nok"}).get(_tsonuc(r, j), "")}" title="Test {j + 1}: '
                      f'{_tsonuc(r, j) or "sonuçsuz"}"></em>' for j in range(max(0, len(T) - 6), len(T)))) if T else "",
           "OK" if a == 5 else ""]
    h = []
    for i, ad in enumerate(ASAMALAR):
        on = i < a
        renk = renk_on if on else "#b8c2cc"
        ikon = _svg(_IKON_SIRA[i], renk)
        if i == 2:  # Geldi: Albond
            alt_i = (f'<span class="lg{" on" if on else ""}">{_logo14()}</span>'
                     + (f'<span class="as">{fmt(r["gelis"])}</span>' if r.get("gelis") else ""))
        else:
            alt_i = f'<span class="as">{alt[i] or "&nbsp;"}</span>'
        et = "" if (i == 2 or not etiket) else f"<b>{ad}</b>"  # Geldi yerine yalnızca ALBOND
        if not etiket and i == 2:
            alt_i = (f'<span class="as">{fmt(r["gelis"])}</span>' if r.get("gelis") else '<span class="as">&nbsp;</span>')
        h.append(f'<div class="stp{" on" if on else ""}"><i style="background:{renk if on else "#e3e8ee"}"></i>'
                 f'{ikon}{et}{alt_i}</div>')
    return '<div class="srt">' + "".join(h) + "</div>"


def _termin_chip(r: dict, today: date) -> str:
    t = r.get("termin")
    if not t or r.get("gelis") or r.get("durum") == "HAZIR":
        return ""
    d = (t - today).days
    if d < 0:
        return f'<span class="ch late">⏱ {-d} gün gecikti</span>'
    return f'<span class="ch {"soon" if d <= 3 else "ok"}">⏱ {d} gün kaldı</span>'


def _test_dots(r: dict) -> str:
    n = len(r.get("testler") or [])
    son = {"OK": "ok", "NOK": "nok"}.get(r.get("numune") or "", "d")
    return "".join(f'<i class="{son if i == n - 1 else "d"}" title="Test {i+1}"></i>' if i < n else '<i title="Test %d"></i>' % (i + 1)
                   for i in range(max(n, 1)))


def kalip_kart(r: dict, today: date, secili: bool = False, mod: str = "tk", eksik_n: int = 0,
               butonlu: str = "") -> str:
    """butonlu: altına Streamlit aşama butonları gelecekse o satırın key'i (kart alt kenarı ona bağlanır)."""
    renk = DURUM_RENK.get(r.get("durum"), "#8396a8")
    a = asama(r)
    if a == 5:
        renk = "#256f3a"
    elif r.get("numune") == "NOK":
        renk = "#aa0808"
    alt = " · ".join(esc(x) for x in [r.get("firma") or "firma yok", r.get("ebat") or "ebat yok", r.get("pres")] if x)
    eks = f'<span class="ch eks">✎ {eksik_n} eksik</span>' if eksik_n else ""
    if mod == "ka":
        alt = " · ".join(esc(x) for x in [r.get("firma"), f"geliş {fmt(r.get('gelis'))}" if r.get("gelis") else "gelmedi"] if x)
        alt_html = (f'<div class="dots">{_test_dots(r)}<span class="ch">{len(r.get("testler") or [])} test</span>'
                    + (f'<span class="ch ok">📄 Pixera {r["rapor_n"]}</span>' if r.get("rapor_n") else "") + "</div>")
    else:
        alt_html = asama_seridi(r, a, etiket=not butonlu)
    num = r.get("numune")
    badge = f'<span class="bd">{esc(r.get("durum") or "–")}</span>' + (
        f'<span class="bd" style="background:{"#256f3a" if num == "OK" else "#aa0808"}">{num}</span>' if num else "")
    ek = (f'<style>.st-key-{butonlu}{{border-left:5px solid {renk}!important;'
          f'{"border-color:#0064d9!important;" if secili else ""}{"background:#f1faf3!important;" if a == 5 else ""}}}</style>'
          if butonlu else "")
    return (ek + f'<div class="kc{" sel" if secili else ""}{" done" if a == 5 else ""}{" ust" if butonlu else ""}" style="--c:{renk}"><div class="t"><b>{esc(r["kod"])}</b>'
            f'<span class="m">{esc(r.get("musteri") or "")}</span>{badge}{_termin_chip(r, today)}{eks}</div>'
            f'<div class="sub">{alt}</div>{alt_html}</div>')


def kart_listesi(L: list[dict], key: str, today: date, mod: str = "tk", eksik_say=None, sayfa: int = 30) -> str | None:
    """Kalıpları kart olarak listeler; seçilen kodu döndürür (session_state[key])."""
    st.markdown(CARD_CSS, unsafe_allow_html=True)
    sel = st.session_state.get(key)
    goster = st.session_state.get(f"{key}_n", sayfa)
    with st.container(height=640, border=False):
        for r in L[:goster]:
            a, b = st.columns([11, 2], vertical_alignment="center")
            a.markdown(kalip_kart(r, today, r["kod"] == sel, mod, eksik_say(r) if eksik_say else 0), unsafe_allow_html=True)
            if b.button("Seç" if r["kod"] != sel else "Seçili", key=f"{key}_{r['kod']}",
                        type="primary" if r["kod"] == sel else "secondary", width="stretch"):
                st.session_state[key] = r["kod"]
                st.rerun()
        if len(L) > goster and st.button(f"Daha fazla göster ({len(L) - goster})", key=f"{key}_more"):
            st.session_state[f"{key}_n"] = goster + sayfa
            st.rerun()
    return sel


def test_zaman_cizelgesi(r: dict) -> None:
    st.markdown(CARD_CSS, unsafe_allow_html=True)
    T = r.get("testler") or []
    son = {"OK": "ok", "NOK": "nok"}.get(r.get("numune") or "", "d")
    h = []
    bas = max(0, len(T) - 8)  # çok testte son 8 test gösterilir
    if bas:
        h.append(f'<div><i class="d"></i><b>+{bas}</b>önceki</div>')
    for i in range(bas, len(T)):
        cls = {"OK": "ok", "NOK": "nok"}.get(_tsonuc(r, i), "d")
        p = f' · {esc(T[i]["pres"])}' if T[i].get("pres") else ""
        h.append(f'<div><i class="{cls}"></i><b>Test {i+1}</b>{fmt(T[i].get("tarih"))}{p}</div>')
    if r.get("numune") != "OK":
        h.append(f'<div><i></i><b>Test {len(T) + 1}</b>–</div>')
    st.markdown('<div class="tl">' + "".join(h) + "</div>", unsafe_allow_html=True)


def kp_kart(baslik: str, donem: str, deger, birim: str = "", degisim: str = "", iyi: bool | None = None,
            alt: str = "", durum: str = "n", ikon: str = "") -> str:
    """Referans tasarımdaki KPI kartı. durum: n=Normal, d=Dikkat, a=Alarm."""
    dl = f'<span class="dl {"g" if iyi else "b"}">{esc(degisim)}</span>' if degisim else ""
    etiket = {"n": "Normal", "d": "Dikkat", "a": "Alarm"}.get(durum, "")
    return (f'<div class="kp">{f"<span class=ic>{ikon}</span>" if ikon else ""}<div class="h">{esc(baslik)}</div>'
            f'<div class="p">{esc(donem)}</div><div class="r"><span class="v">{esc(deger)}</span>'
            f'<span class="u">{esc(birim)}</span><span class="sp"></span>{dl}</div>'
            f'<div class="f"><span>{esc(alt)}</span><span class="st {durum}">{etiket}</span></div></div>')
