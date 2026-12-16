"""Kalıp aşama ilerletme modülü: Kayıt → Firmada → Geldi → Test → Onay.

Her adım yalnızca kendi alanlarını sorar, sıra zorunludur, son adım geri alınabilir ve her işlem log'a yazılır.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

import streamlit as st

import storage
import ui

BOLUM = "Teknik Ofis ve Kalıphane"
YENI = "+ Yeni ekle"
IKON = {1: ":material/edit_note:", 2: ":material/local_shipping:", 3: ":material/inventory_2:",
        4: ":material/science:", 5: ":material/verified:"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _kaydet(store, r: dict, alanlar: dict, islem: str, kisi: str, kapat: bool = False) -> None:
    store.update(r["kod"], alanlar)
    log = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in alanlar.items() if not k.endswith("_at")}
    store.log(r["kod"], BOLUM, kisi, {"islem": islem, **log})
    storage.refresh()
    st.session_state["ilerlet_msg"] = f"{r['kod']}: {islem}"
    if kapat:
        st.session_state["tk_sel"] = None
    st.rerun()


@st.dialog("Firmaya gönder")
def _firmada(r: dict, store, kisi: str, firmalar: list[str]) -> None:
    st.caption(f"{r['kod']} kalıbını yapan firmaya gönderiyorsunuz. Kalıp bu adımdan sonra dışarıda sayılır.")
    opts = firmalar + [YENI]
    sec = st.selectbox("Yapan firma *", opts, index=opts.index(r["firma"]) if r.get("firma") in opts else None,
                       placeholder="Seçin")
    yeni = st.text_input("Yeni firma adı", placeholder="Listede yoksa") if sec == YENI else ""
    c1, c2 = st.columns(2)
    gon = c1.date_input("Gönderim tarihi *", value=r.get("gonderim") or date.today(), format="DD.MM.YYYY")
    ter = c2.date_input("Kalıp termini *", value=r.get("termin"), format="DD.MM.YYYY")
    if st.button("Firmaya gönderildi", type="primary", width="stretch"):
        firma = ((yeni if sec == YENI else sec) or "").strip().upper()
        hata = [m for m, kosul in [("Firma seçin", not firma), ("Gönderim tarihi girin", not gon),
                                   ("Termin girin", not ter), ("Termin gönderimden önce olamaz", ter and gon and ter < gon),
                                   ("Gönderim ileri tarihli olamaz", gon and gon > date.today())] if kosul]
        if hata:
            st.error(" · ".join(hata))
        else:
            _kaydet(store, r, {"firma": firma, "gonderim": gon, "termin": ter, "durum": "BİTMEDİ",
                               "kh_by": kisi, "kh_at": _now()}, "Firmaya gönderildi", kisi)


@st.dialog("Kalıp geldi")
def _geldi(r: dict, store, kisi: str) -> None:
    st.caption(f"{r['kod']} · {r.get('firma') or 'firma yok'} · gönderim {ui.fmt(r.get('gonderim'))} · "
               f"termin {ui.fmt(r.get('termin'))}")
    g = st.date_input("Geliş tarihi *", value=date.today(), format="DD.MM.YYYY")
    if r.get("termin") and g and g > r["termin"]:
        st.warning(f"Termin {(g - r['termin']).days} gün aşılmış olacak.")
    if st.button("Geldi olarak işaretle", type="primary", width="stretch"):
        if not g:
            st.error("Geliş tarihi girin")
        elif r.get("gonderim") and g < r["gonderim"]:
            st.error("Geliş, gönderim tarihinden önce olamaz")
        elif g > date.today():
            st.error("Geliş ileri tarihli olamaz")
        else:
            _kaydet(store, r, {"gelis": g, "durum": "TEST", "kh_by": kisi, "kh_at": _now()}, "Kalıp geldi", kisi)


@st.dialog("Teste al")
def _test(r: dict, store, kisi: str) -> None:
    st.caption(f"{r['kod']} · geliş {ui.fmt(r.get('gelis'))}. Bu tarih Kalite ekranında Test 1 olarak görünür.")
    t = st.date_input("Test 1 tarihi *", value=date.today(), format="DD.MM.YYYY")
    n = st.text_input("Not", placeholder="Örn. Pres 6, gece vardiyası")
    if st.button("Test yapıldı", type="primary", width="stretch"):
        if not t:
            st.error("Test tarihi girin")
        elif r.get("gelis") and t < r["gelis"]:
            st.error("Test, geliş tarihinden önce olamaz")
        else:
            _kaydet(store, r, {"testler": [{"tarih": t, "sonuc": "", "not": n.strip()}], "durum": "TEST",
                               "ts_by": kisi}, "Test 1 girildi", kisi)


@st.dialog("Kalıbı onayla")
def _onay(r: dict, store, kisi: str) -> None:
    T = r.get("testler") or []
    st.caption(f"{r['kod']} · {len(T)} test · son test {ui.fmt(T[-1]['tarih']) if T else '–'}")
    st.markdown("Numune **OK** olarak kaydedilecek, kalıp durumu **HAZIR** olacak ve kart yeşile dönecek. "
                "Kalite, Pixera raporunu kendi ekranından yükler.")
    if st.button("Onayla, kalıp tamamlandı", type="primary", width="stretch", icon=":material/verified:"):
        _kaydet(store, r, {"numune": "OK", "nok_neden": "", "durum": "HAZIR", "ts_by": kisi, "ts_at": _now()},
                "Onaylandı (numune OK), Tamamlananlara taşındı", kisi, kapat=True)


GERI = {
    2: ("Firmaya gönderimi geri al", lambda r: {"gonderim": None, "firma": None, "durum": "BİTMEDİ"}),
    3: ("Gelişi geri al", lambda r: {"gelis": None, "durum": "BİTMEDİ"}),
    4: ("Testi geri al", lambda r: {"testler": [], "numune": None, "durum": "TEST"}),
    5: ("Onayı geri al", lambda r: {"numune": None, "durum": "TEST", "ts_at": None}),
}


@st.dialog("Son adımı geri al")
def _geri(r: dict, store, kisi: str, a: int) -> None:
    ad, f = GERI[a]
    st.markdown(f"**{r['kod']}** için *{ui.ASAMALAR[a - 1]}* adımı geri alınacak, kalıp *{ui.ASAMALAR[a - 2]}* aşamasına döner.")
    if a == 4 and len(r.get("testler") or []) > 1:
        st.warning(f"Bu kalıpta {len(r['testler'])} test var, hepsi silinir. Tek testi düzeltmek için Kalite ekranını kullanın.")
    if st.button(ad, type="primary", width="stretch"):
        _kaydet(store, r, f(r), f"Geri alındı: {ui.ASAMALAR[a - 1]}", kisi)


def panel(r: dict, store, kisi: str, firmalar: list[str]) -> None:
    """Seçili kalıp için aşama butonları. Sadece sıradaki adım tıklanabilir."""
    if msg := st.session_state.pop("ilerlet_msg", None):
        st.toast(msg, icon="✅")
    a = ui.asama(r)
    with st.container(border=True):
        st.markdown('<div class="sec">Kalıp ilerlet</div>', unsafe_allow_html=True)
        cols = st.columns(5, gap="small")
        for i, ad in enumerate(ui.ASAMALAR, start=1):
            bitti, sira = i <= a, i == a + 1
            ad = "ALBOND" if i == 3 else ad
            etiket = f"✓ {ad}" if bitti else ad
            if cols[i - 1].button(etiket, key=f"ilr_{r['kod']}_{i}", icon=None if bitti else IKON[i],
                                  type="primary" if sira else "secondary", disabled=not sira, width="stretch"):
                {2: lambda: _firmada(r, store, kisi, firmalar), 3: lambda: _geldi(r, store, kisi),
                 4: lambda: _test(r, store, kisi), 5: lambda: _onay(r, store, kisi)}[i]()
        if a == 5:
            st.success("Kalıp tamamlandı: numune OK, durum HAZIR.", icon=":material/verified:")
        else:
            ipucu = {1: "Sıradaki adım: firmaya gönder (firma, gönderim tarihi, termin).",
                     2: f"Kalıp dışarıda: {r.get('firma') or '–'}, gönderim {ui.fmt(r.get('gonderim'))}, "
                        f"termin {ui.fmt(r.get('termin'))}. Sıradaki: ALBOND (geliş).",
                     3: f"Kalıp geldi ({ui.fmt(r.get('gelis'))}). Sıradaki: Test.",
                     4: f"Test {len(r.get('testler') or [])} yapıldı. Sıradaki: Onay."}[a]
            st.caption(ipucu)
        if a >= 2 and st.button("Son adımı geri al", key=f"ilr_geri_{r['kod']}", icon=":material/undo:", type="tertiary"):
            _geri(r, store, kisi, a)
