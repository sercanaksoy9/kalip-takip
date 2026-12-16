"""Teknik Ofis ve Kalıphane: kart listesi + aşama ilerletme. Veri, adım adım açılan pencerelerde girilir."""
from datetime import date, datetime, timezone

import streamlit as st

import eksik as _eks
import ilerlet
import kpi
import presler
import rules
import storage
import ui

store = storage.get_store()
kisi = BOLUM = "Teknik Ofis ve Kalıphane"  # kayıtlarda giren olarak bölüm adı tutulur
ui.header(BOLUM, store.mode)
st.title(BOLUM)
st.caption("Kalıbı kartından seçin ve sıradaki adıma tıklayın: Firmada → ALBOND. Test ve Onay Kalite ekranında girilir. "
           "Her adım yalnızca kendi alanlarını sorar. Yeni kalıp için “Yeni kalıp” ile Kayıt adımını açın.")
if not ui.gate("teknik-ofis", BOLUM):
    st.stop()

today = date.today()
rows = storage.load_all()
by = {r["kod"]: r for r in rows}
ui.eksik_banner(BOLUM, rows)
if st.button("Verileri yenile", icon=":material/refresh:", type="tertiary",
             help="Liste 5 dakikada bir kendiliğinden yenilenir; başka bölümün girdiğini hemen görmek için basın."):
    storage.refresh()
    st.rerun()
musteriler = sorted({r["musteri"] for r in rows if r.get("musteri")})
firmalar = sorted({r["firma"] for r in rows if r.get("firma")})
YENI = "+ Yeni ekle"
pres_list = presler.liste(rows)
cap_pres = presler.cap_eslesme()
sonraki_no = max([r.get("no") or 0 for r in rows] + [0]) + 1


def _sec(label, opts, cur, **kw):
    return st.selectbox(label, opts, index=opts.index(cur) if cur in opts else None, **kw)


def _kayit_alanlari(e: dict, yeni: bool) -> dict:
    """Kayıt adımının alanları (Excel sırası). Yeni kayıtta ve detaylı düzenlemede ortak."""
    c1, c2 = st.columns(2)
    c1.text_input("NO", value=str(e.get("no") or sonraki_no), disabled=True, help="Otomatik verilir")
    kod = c2.text_input("Kalıp kodu *", value=e.get("kod", ""), disabled=not yeni, placeholder="A01106 veya A00423-1")
    to_tarih = c1.date_input("Teknik ofis işlem tarihi *", value=e.get("to_tarih") or (today if yeni else None),
                             format="DD.MM.YYYY")
    onay = c2.date_input("Kalıp onay tarihi", value=e.get("onay"), format="DD.MM.YYYY")
    with c1:
        mus_sel = _sec("Müşteri *", musteriler + [YENI], e.get("musteri"), placeholder="Seçin")
    mus_new = c2.text_input("Yeni müşteri adı", placeholder="Listede yoksa")
    with c1:
        neden = _sec("Yapılış nedeni *", rules.NEDENLER, e.get("neden"), placeholder="Seçin")
    ebat = c2.text_input("Kalıp ebatı", value=e.get("ebat") or "", placeholder="260X160X2")
    bolster = c1.text_input("Bolster", value=e.get("bolster") or "", placeholder="BOLSTER / YAPILACAK / ORTAK BOLSTER")
    _cap = (kpi.parse_ebat(e.get("ebat")) or (None,))[0]
    _mevcut = presler.ayir(e.get("pres"))
    _oneri = _mevcut or cap_pres.get(_cap, [])
    with c2:
        pres_sel = st.multiselect("Pres", sorted(set(pres_list) | set(_oneri)), default=_oneri, accept_new_options=True,
                                  placeholder="Seçin ya da yazın", help='Ortak kalıpsa ikisini birden seçin (6" ve 8").')
    return {"kod": (kod or "").strip().upper(), "to_tarih": to_tarih, "onay": onay,
            "musteri": ((mus_new if mus_sel == YENI or not mus_sel else mus_sel) or "").strip().upper(),
            "neden": neden or "", "ebat": rules.norm_ebat(ebat), "bolster": bolster.strip(),
            "pres": presler.birlestir(pres_sel)}


def _hatalar(v: dict, editing: bool) -> dict:
    errs = rules.validate_to(v, set(by), editing=editing)
    if not v.get("firma"):  # firma Firmada adımında girilir
        errs.pop("firma", None)
    return errs


@st.dialog("Yeni kalıp · Kayıt", width="large")
def yeni_kalip():
    with st.form("tk_yeni"):
        v = _kayit_alanlari({}, yeni=True)
        kh_not = st.text_area("Not", height=68)
        ok = st.form_submit_button("Kaydı aç", type="primary", width="stretch")
    if ok:
        v["kh_not"] = kh_not.strip()
        errs = _hatalar(v, editing=False)
        if not errs.get("kod") and store.exists(v["kod"]):
            errs["kod"] = "Bu kod zaten kayıtlı"
        if errs:
            ui.errors_box(errs)
            return
        now = datetime.now(timezone.utc).isoformat()
        store.insert({**v, "no": sonraki_no, "durum": "BİTMEDİ", "testler": [], "kaynak": "portal",
                      "to_by": kisi, "to_at": now})
        store.log(v["kod"], BOLUM, kisi, {**{k: (x.isoformat() if isinstance(x, date) else x) for k, x in v.items()},
                                          "islem": "yeni kayıt"})
        storage.refresh()
        st.session_state["tk_sel"] = v["kod"]
        st.session_state["ilerlet_msg"] = f"{v['kod']} kaydedildi (NO {sonraki_no}). Sıradaki adım: Firmada."
        st.rerun()


@st.dialog("Detaylı düzenle", width="large")
def detay(e: dict):
    st.caption("Tüm alanlar. Günlük akışta aşama butonlarını kullanın; burası düzeltme içindir.")
    with st.form(f"tk_detay_{e['kod']}"):
        v = _kayit_alanlari(e, yeni=False)
        c1, c2 = st.columns(2)
        with c1:
            fir_sel = _sec("Yapan firma", firmalar + [YENI], e.get("firma"), placeholder="Seçin")
        fir_new = c2.text_input("Yeni firma adı", placeholder="Listede yoksa")
        gonderim = c1.date_input("Firmaya gönderim tarihi", value=e.get("gonderim"), format="DD.MM.YYYY")
        termin = c2.date_input("Kalıp termini", value=e.get("termin"), format="DD.MM.YYYY")
        gelis = c1.date_input("Geliş tarihi", value=e.get("gelis"), format="DD.MM.YYYY")
        numune_termin = c2.date_input("Numune termin tarihi", value=e.get("numune_termin"), format="DD.MM.YYYY")
        durum = c1.selectbox("Kalıp durumu", rules.DURUMLAR, index=rules.DURUMLAR.index(e.get("durum") or "BİTMEDİ"))
        kh_not = st.text_area("Not", value=e.get("kh_not") or "", height=68)
        ok = st.form_submit_button("Güncelle", type="primary", width="stretch")
    if ok:
        v.update(kod=e["kod"], firma=((fir_new if fir_sel == YENI or not fir_sel else fir_sel) or "").strip().upper(),
                 gonderim=gonderim, termin=termin, gelis=gelis, numune_termin=numune_termin, durum=durum,
                 kh_not=kh_not.strip())
        errs = _hatalar(v, editing=True)
        errs.update(rules.validate_kh(v, {"to_tarih": v["to_tarih"]}))
        if gonderim and gelis and gelis < gonderim:
            errs["gelis"] = "Geliş, gönderim tarihinden önce olamaz"
        if numune_termin and gelis and numune_termin < gelis:
            errs["numune_termin"] = "Numune termini geliş tarihinden önce olamaz"
        if errs:
            ui.errors_box(errs)
            return
        now = datetime.now(timezone.utc).isoformat()
        store.update(e["kod"], {**{k: v[k] for k in v if k != "kod"}, "to_by": kisi, "to_at": now, "kh_by": kisi, "kh_at": now})
        store.log(e["kod"], BOLUM, kisi, {**{k: (x.isoformat() if isinstance(x, date) else x) for k, x in v.items()},
                                          "islem": "detaylı düzenleme"})
        storage.refresh()
        st.session_state["ilerlet_msg"] = f"{e['kod']} güncellendi."
        st.rerun()


@st.fragment
def liste():
    """Kart listesi ayrı parça: Aç/Kapat, filtre ve sayfalama sadece bu bölümü yeniden çizer."""
    # ---- Üst çubuk: filtre, arama, yeni kalıp
    a, b, c = st.columns([6, 4, 2], vertical_alignment="center")
    with a:
        f = st.segmented_control("Liste", ["Bekleyen", "Dışarıda", "Termini geçen", "Tamamlanan", "Tümü"], default="Bekleyen",
                                 label_visibility="collapsed", key="tk_filtre")
    q = b.text_input("Ara", placeholder="Kod, müşteri, firma", label_visibility="collapsed")
    if c.button("Yeni kalıp", icon=":material/add:", type="primary", width="stretch"):
        yeni_kalip()

    A = {r["kod"]: ui.asama(r) for r in rows}
    L = {"Dışarıda": lambda r: A[r["kod"]] == 2, "Termini geçen": lambda r: kpi.is_late(r, today),
         "Tamamlanan": lambda r: A[r["kod"]] == 5, "Tümü": lambda r: True}.get(f, lambda r: A[r["kod"]] < 5)
    L = [r for r in rows if L(r)]
    if q:
        L = [r for r in L if q.upper() in f"{r['kod']} {r.get('musteri') or ''} {r.get('firma') or ''}".upper()]
    L.sort(key=lambda r: (r.get("no") or 10**9), reverse=True)

    qk = st.query_params.get("kod")
    if qk and st.session_state.get("tk_qk") != qk:
        st.session_state["tk_sel"], st.session_state["tk_qk"] = qk, qk
    sel = st.session_state.get("tk_sel")
    say = {i: sum(1 for x in A.values() if x == i) for i in range(1, 6)}
    st.caption(f"{len(L)} kalıp listeleniyor · Kayıtta {say[1]} · Firmada {say[2]} · ALBOND {say[3]} · Testte {say[4]} · "
               f"Tamamlanan {say[5]}")

    # uyarı linkinden gelen kalıp filtrede yoksa en üstte göster (tamamlananlar hariç)
    if sel in by and sel == st.session_state.get("tk_qk") and A[sel] < 5 and all(r["kod"] != sel for r in L):
        L = [by[sel]] + L

    if not sel and (m := st.session_state.pop("ilerlet_msg", None)):
        st.toast(m, icon="✅")
    st.markdown(ui.CARD_CSS, unsafe_allow_html=True)
    goster = st.session_state.get("tk_sel_n", 15)
    for r in L[:goster]:
        secili = r["kod"] == sel
        k1, k2 = st.columns([12, 2], vertical_alignment="center")
        n_eks = sum(1 for e in _eks.kontrol(r, today) if e.bolum == _eks.TK and e.seviye != _eks.BILGI)
        k1.markdown(ui.kalip_kart(r, today, secili, "tk", n_eks), unsafe_allow_html=True)
        if k2.button("Kapat" if secili else "Aç", key=f"tk_sel_{r['kod']}", type="primary" if secili else "secondary",
                     icon=":material/expand_less:" if secili else ":material/expand_more:", width="stretch"):
            st.session_state["tk_sel"] = None if secili else r["kod"]
            st.rerun(scope="fragment")
        if secili:
            ilerlet.panel(r, store, kisi, firmalar, bolum="tk")
            ui.kalip_eksikleri(r, BOLUM)
            if st.button("Detaylı düzenle (tüm alanlar)", key=f"tk_det_{r['kod']}", icon=":material/tune:", type="tertiary"):
                detay(r)
    if len(L) > goster and st.button(f"Daha fazla göster ({len(L) - goster})", key="tk_more"):
        st.session_state["tk_sel_n"] = goster + 15
        st.rerun(scope="fragment")
    if not L:
        st.info("Bu filtrede kalıp yok.")


liste()
