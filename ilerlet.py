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
    st.session_state["xl_surum"] = st.session_state.get("xl_surum", 0) + 1  # Excel giriş tablosu yeni veriyle açılsın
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


@st.dialog("Test girişi")
def _test(r: dict, store, kisi: str) -> None:
    T = list(r.get("testler") or [])
    n = len(T) + 1
    onceki = T[-1]["tarih"] if T else r.get("gelis")
    st.caption(f"{r['kod']} · geliş {ui.fmt(r.get('gelis'))}" + (f" · son test {ui.fmt(T[-1]['tarih'])}"
                                                                  f" ({T[-1].get('sonuc') or 'sonuçsuz'})" if T else ""))
    t = st.date_input(f"Test {n} tarihi *", value=date.today(), format="DD.MM.YYYY")
    import presler
    p_ops = list(presler.VARSAYILAN)
    kalip_p = [x for x in presler.ayir(r.get("pres")) if x in p_ops]
    son_p = T[-1].get("pres") if T else ""
    vars_p = son_p if son_p in p_ops else (kalip_p[0] if len(kalip_p) == 1 else None)
    pres = st.segmented_control("Test alınan pres *", p_ops, default=vars_p, key=f"tp_{r['kod']}_{n}")
    nt = st.text_input("Not", placeholder="Örn. gece vardiyası, billet 480 °C")
    sonuc = st.segmented_control(f"Test {n} sonucu *", ["OK", "NOK"], default=None)
    neden = st.text_area("NOK nedeni *", height=70, placeholder="Örn. et kalınlığı tolerans dışı") if sonuc == "NOK" else ""
    if sonuc == "OK":
        st.caption("Kalıp onaylanır (numune OK, HAZIR), kart yeşile döner ve Tamamlananlara geçer.")
    elif sonuc == "NOK":
        st.caption(f"Kalıp testte kalır, sıradaki adım Test {n + 1}.")
    if st.button("Kaydet", type="primary", width="stretch", disabled=not sonuc):
        if not t:
            st.error("Test tarihi girin")
        elif onceki and t < onceki:
            st.error("Test tarihi bir önceki adımdan önce olamaz")
        elif t > date.today():
            st.error("Test ileri tarihli olamaz")
        elif not pres:
            st.error("Test alınan presi seçin")
        elif sonuc == "NOK" and not neden.strip():
            st.error("NOK nedeni zorunlu")
        else:
            T.append({"tarih": t, "sonuc": sonuc, "pres": pres, "not": (nt.strip() + (" · " if nt.strip() and neden.strip() else "")
                                                         + neden.strip()) if sonuc == "NOK" else nt.strip()})
            if sonuc == "OK":
                _kaydet(store, r, {"testler": T, "numune": "OK", "nok_neden": "", "durum": "HAZIR", "ts_by": kisi,
                                   "ts_at": _now()}, f"Test {n} OK ({pres} pres), kalıp onaylandı ve Tamamlananlara taşındı", kisi,
                        kapat=True)
            else:
                _kaydet(store, r, {"testler": T, "numune": "NOK", "nok_neden": neden.strip(), "durum": "TEST",
                                   "ts_by": kisi, "ts_at": _now()},
                        f"Test {n} NOK ({pres} pres), sıradaki Test {n + 1}", kisi)


@st.dialog("Numune sonucu")
def _onay(r: dict, store, kisi: str) -> None:
    T = r.get("testler") or []
    st.caption(f"{r['kod']} · {len(T)} test · son test {ui.fmt(T[-1]['tarih']) if T else '–'}")
    sonuc = st.segmented_control("Numune", ["OK", "NOK"], default=None)
    neden = st.text_area("NOK nedeni *", height=70, placeholder="Örn. et kalınlığı tolerans dışı") if sonuc == "NOK" else ""
    if sonuc == "OK":
        st.caption("Kalıp HAZIR olacak, kart yeşile dönüp Tamamlananlara gidecek. Pixera raporunu yüklemeyi unutmayın.")
    elif sonuc == "NOK":
        st.caption(f"Kalıp testte kalır, sonra Test {len(T) + 1} girilir.")
    if st.button("Kaydet", type="primary", width="stretch", disabled=not sonuc):
        if sonuc == "NOK" and not neden.strip():
            st.error("NOK nedeni zorunlu")
        elif sonuc == "OK":
            _kaydet(store, r, {"numune": "OK", "nok_neden": "", "durum": "HAZIR", "ts_by": kisi, "ts_at": _now()},
                    "Onaylandı (numune OK), Tamamlananlara taşındı", kisi, kapat=True)
        else:
            _kaydet(store, r, {"numune": "NOK", "nok_neden": neden.strip(), "durum": "TEST", "ts_by": kisi,
                               "ts_at": _now()}, f"Numune NOK (Test {len(T)})", kisi)


GERI = {
    2: ("Firmaya gönderimi geri al", lambda r: {"gonderim": None, "firma": None, "durum": "BİTMEDİ"}),
    3: ("Gelişi geri al", lambda r: {"gelis": None, "durum": "BİTMEDİ"}),
    4: ("Son testi geri al", lambda r: {"testler": (r.get("testler") or [])[:-1], "durum": "TEST",
                                         "numune": "NOK" if len(r.get("testler") or []) > 1 and
                                         (r["testler"][-2].get("sonuc") == "NOK") else None}),
    5: ("Onayı geri al", lambda r: {"numune": None, "durum": "TEST", "ts_at": None}),
}


@st.dialog("Son adımı geri al")
def _geri(r: dict, store, kisi: str, a: int) -> None:
    ad, f = GERI[a]
    st.markdown(f"**{r['kod']}** için *{ui.ASAMALAR[a - 1]}* adımı geri alınacak, kalıp *{ui.ASAMALAR[a - 2]}* aşamasına döner.")
    if a == 4 and len(r.get("testler") or []) > 1:
        st.caption(f"Yalnızca Test {len(r['testler'])} silinir, önceki testler kalır.")
    if st.button(ad, type="primary", width="stretch"):
        _kaydet(store, r, f(r), f"Geri alındı: {ui.ASAMALAR[a - 1]}", kisi)


SAHIP = {2: "tk", 3: "tk", 4: "ka", 5: "ka"}
SAHIP_AD = {"tk": "Teknik Ofis ve Kalıphane", "ka": "Kalite"}


def panel(r: dict, store, kisi: str, firmalar: list[str] | None = None, bolum: str = "tk") -> None:
    """Seçili kalıp için aşama butonları. Sadece sıradaki adım ve yalnızca adımın sahibi bölüm ilerletebilir."""
    if msg := st.session_state.pop("ilerlet_msg", None):
        st.toast(msg, icon="✅")
    a = ui.asama(r)
    T = r.get("testler") or []
    with st.container(border=True):
        st.markdown('<div class="sec">Kalıp ilerlet</div>', unsafe_allow_html=True)
        cols = st.columns(5, gap="small")
        for i, ad in enumerate(ui.ASAMALAR, start=1):
            ad = "ALBOND" if i == 3 else ad
            bitti, sira = i <= a, i == a + 1 and not (i == 5 and r.get("numune") == "NOK")  # NOK sonrası önce yeni test
            yetki = i == 1 or SAHIP[i] == bolum
            etiket = f"✓ {ad}" if bitti else (ad if yetki else f"{ad} 🔒")
            yardim = None if yetki else f"{SAHIP_AD[SAHIP[i]]} dolduracak"
            if cols[i - 1].button(etiket, key=f"ilr_{bolum}_{r['kod']}_{i}", icon=None if bitti else IKON[i], help=yardim,
                                  type="primary" if sira and yetki else "secondary", disabled=not (sira and yetki),
                                  width="stretch"):
                {2: lambda: _firmada(r, store, kisi, firmalar or []), 3: lambda: _geldi(r, store, kisi),
                 4: lambda: _test(r, store, kisi), 5: lambda: _onay(r, store, kisi)}[i]()
        if a == 5:
            st.success("Kalıp tamamlandı: numune OK, durum HAZIR.", icon=":material/verified:")
        else:
            nok = r.get("numune") == "NOK"
            ipucu = {1: "Sıradaki adım: firmaya gönder (firma, gönderim tarihi, termin).",
                     2: f"Kalıp dışarıda: {r.get('firma') or '–'}, gönderim {ui.fmt(r.get('gonderim'))}, "
                        f"termin {ui.fmt(r.get('termin'))}. Sıradaki: ALBOND (geliş).",
                     3: f"Kalıp geldi ({ui.fmt(r.get('gelis'))}). Sıradaki: Test.",
                     4: f"Test {len(T)} yapıldı" + (f", numune NOK ({r.get('nok_neden') or 'neden yok'}). Sıradaki: Test {len(T) + 1}."
                                                     if nok else ". Sıradaki: numune sonucu (Onay).")}[a]
            sahip = SAHIP.get(a + 1)
            if sahip and sahip != bolum:
                ipucu += f" Bu adımı {SAHIP_AD[sahip]} dolduracak."
            st.caption(ipucu)
        b1, b2 = st.columns(2)
        if bolum == "ka" and a == 4 and b1.button(f"Test {len(T) + 1} ekle", key=f"ilr_ek_{r['kod']}",
                                                                icon=":material/add:", type="primary" if r.get("numune") == "NOK" else "secondary"):
            _test(r, store, kisi)
        if a >= 2 and SAHIP[a] == bolum and b2.button("Son adımı geri al", key=f"ilr_geri_{bolum}_{r['kod']}",
                                                      icon=":material/undo:", type="tertiary"):
            _geri(r, store, kisi, a)


def _aktif(r: dict, i: int, a: int, bolum: str) -> bool:
    """Aşama butonu tıklanabilir mi? Sıradaki adım + adımın sahibi bölüm. Kalite'de NOK sonrası Test yeniden açılır."""
    nok = r.get("numune") == "NOK"
    n = len(r.get("testler") or [])
    if SAHIP.get(i) != bolum:
        return False
    if i == 4:
        return a == 3 or (a == 4 and nok)  # test sayısı sınırsız
    if i == 5:  # Onay test sonucuyla otomatik dolar; yalnızca sonucu girilmemiş eski testler için açık
        return a == 4 and not nok and not (r.get("testler") or [{}])[-1].get("sonuc")
    return i == a + 1


@st.dialog("Diğer işlemler")
def _menu(r: dict, store, kisi: str, bolum: str, ekstra) -> None:
    a = ui.asama(r)
    st.caption(f"{r['kod']} · {r.get('musteri') or ''} · {ui.ASAMALAR[a - 1] if a != 3 else 'ALBOND'}")
    for etk, ikon, fn in ekstra or []:
        if st.button(etk, icon=ikon, width="stretch"):
            st.session_state["_menu_sec"] = (etk, r["kod"])
            st.rerun()
    if a >= 2 and SAHIP[a] == bolum and st.button(GERI[a][0], icon=":material/undo:", width="stretch"):
        st.session_state["_menu_sec"] = ("__geri__", r["kod"])
        st.rerun()


def menu_isle(rows_by: dict, store, kisi: str, bolum: str, ekstra) -> None:
    """Menü penceresinde seçilen işlemi bir sonraki çizimde aç (Streamlit'te iki pencere iç içe açılamaz)."""
    sec = st.session_state.pop("_menu_sec", None)
    if not sec or sec[1] not in rows_by:
        return
    r = rows_by[sec[1]]
    if sec[0] == "__geri__":
        _geri(r, store, kisi, ui.asama(r))
        return
    for etk, _, fn in ekstra(r) if callable(ekstra) else ekstra:
        if etk == sec[0]:
            fn(r)


def kart(r: dict, store, kisi: str, bolum: str, today, n_eks: int = 0, firmalar=None, ekstra=None,
         secili: bool = False) -> None:
    """Kalıp kartı: üstte bilgi + ikon şeridi, altında doğrudan tıklanan aşama başlıkları ve ⋯ menüsü."""
    a = ui.asama(r)
    key = f"ks_{bolum}_{r['kod']}".replace("-", "_")
    bk = "kb" + key[2:]  # buton key'leri farklı önekle (konteyner CSS'i butonlara bulaşmasın)
    st.markdown(ui.kalip_kart(r, today, secili, "tk", n_eks, butonlu=key), unsafe_allow_html=True)
    nok = r.get("numune") == "NOK"
    n = len(r.get("testler") or [])
    with st.container(key=key):
        cols = st.columns([1, 1, 1, 1, 1, .4], gap="small", vertical_alignment="center")
        for i, ad in enumerate(ui.ASAMALAR, start=1):
            ad = "ALBOND" if i == 3 else ad
            akt = _aktif(r, i, a, bolum)
            if i == 4 and akt and a == 4:
                ad = f"Test {n + 1}"
            bitti = i <= a and not akt
            kilit = not bitti and not akt and SAHIP.get(i) and SAHIP[i] != bolum
            etiket = f"✓ {ad}" if bitti else (f"{ad} 🔒" if kilit else ad)
            yardim = (f"{SAHIP_AD[SAHIP[i]]} dolduracak" if kilit else
                      ("Test sonucu OK girilince kendiliğinden dolar" if i == 5 and not akt and a < 5 else None))
            if cols[i - 1].button(etiket, key=f"{bk}_{i}", type="primary" if akt else "secondary", disabled=not akt,
                                  help=yardim, width="stretch"):
                {2: lambda: _firmada(r, store, kisi, firmalar or []), 3: lambda: _geldi(r, store, kisi),
                 4: lambda: _test(r, store, kisi), 5: lambda: _onay(r, store, kisi)}[i]()
        if cols[5].button("", key=f"{bk}_menu", icon=":material/more_vert:", help="Diğer işlemler", width="stretch"):
            _menu(r, store, kisi, bolum, ekstra)


@st.dialog("Eksik alanlar")
def eksikler(r: dict, bolum_ad: str) -> None:
    import eksik
    L = [e for e in eksik.kontrol(r) if e.bolum == bolum_ad]
    if not L:
        st.success("Bu kalıpta bu bölüme ait eksik yok.")
    for e in L:
        (st.error if e.seviye == eksik.KRITIK else st.warning if e.seviye != eksik.BILGI else st.info)(e.mesaj)
