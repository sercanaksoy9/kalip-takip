from datetime import date, datetime, timezone

import pandas as pd
import streamlit as st

import kpi
import presler
import rules
import storage
import ui

store = storage.get_store()
kisi = "Teknik Ofis ve Kalıphane"  # kayıtlarda giren olarak bölüm adı tutulur
ui.header("Teknik Ofis ve Kalıphane", store.mode)
st.title("Teknik Ofis ve Kalıphane")
st.caption("Kalıp kaydını açın, geliş tarihini ve kalıp durumunu aynı formda işleyin. "
           "Alanlar Excel raporundaki sütun sırasıyla aynıdır. Test ve numune sonucu Kalite bölümündedir.")
if not ui.gate("teknik-ofis", "Teknik Ofis ve Kalıphane"):
    st.stop()

today = date.today()
rows = storage.load_all()
by = {r["kod"]: r for r in rows}
ui.eksik_banner("Teknik Ofis ve Kalıphane", rows)
musteriler = sorted({r["musteri"] for r in rows if r.get("musteri")})
firmalar = sorted({r["firma"] for r in rows if r.get("firma")})
YENI = "+ Yeni ekle"
pres_list = presler.liste(rows)
cap_pres = presler.cap_eslesme()
sonraki_no = max([r.get("no") or 0 for r in rows] + [0]) + 1

sol, sag = st.columns([5, 7], gap="large")

# ---- Sağ: kalıp listesi (satır seçilince formda düzenlenir)
with sag:
    f = st.segmented_control("Liste", ["Bekleyen", "Termini geçen", "Tümü"], default="Bekleyen",
                             label_visibility="collapsed", key="tk_filtre")
    q = st.text_input("Ara", placeholder="Kod, müşteri, firma", label_visibility="collapsed")
    if f == "Termini geçen":
        L = [r for r in rows if kpi.is_late(r, today)]
    elif f == "Tümü":
        L = list(rows)
    else:
        L = [r for r in rows if r.get("durum") == "BİTMEDİ"]
    if q:
        L = [r for r in L if q.upper() in f"{r['kod']} {r.get('musteri') or ''} {r.get('firma') or ''}".upper()]
    L.sort(key=lambda r: (r.get("no") or 10**9), reverse=True)
    import eksik as _eks
    qk = st.query_params.get("kod")
    if qk and st.session_state.get("tk_qk") != qk:
        st.session_state["tk_sel"], st.session_state["tk_qk"] = qk, qk
    st.caption(f"{len(L)} kalıp · düzenlemek için kartı seçin")
    sel_kod = ui.kart_listesi(L, "tk_sel", today, "tk",
                              lambda r: sum(1 for e in _eks.kontrol(r, today) if e.bolum == _eks.TK and e.seviye != _eks.BILGI))

# ---- Sol: kayıt formu (Excel sütun sırası)
with sol:
    edit = by.get(sel_kod)
    e = edit or {}
    if edit:
        st.subheader(f"{edit['kod']} düzenleniyor")
        if st.button("Yeni kayıt aç", icon=":material/add:"):
            st.session_state["tk_sel"] = None
            st.query_params.clear()
            st.rerun()
        ui.kalip_eksikleri(edit, "Teknik Ofis ve Kalıphane")
    else:
        st.subheader("Yeni kalıp kaydı")
    with st.form(f"tk_form_{e.get('kod', 'yeni')}", clear_on_submit=not edit):
        st.markdown('<div class="sec">1 · Kayıt</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.text_input("NO", value=str(e.get("no") or sonraki_no), disabled=True, help="Otomatik verilir")
        onay = c2.date_input("Kalıp onay tarihi", value=e.get("onay"), format="DD.MM.YYYY")
        to_tarih = c1.date_input("Teknik ofis işlem tarihi *", value=e.get("to_tarih") or (None if edit else today),
                                 format="DD.MM.YYYY")
        mus_opts = musteriler + [YENI]
        mus_sel = c2.selectbox("Müşteri *", mus_opts, placeholder="Seçin",
                               index=mus_opts.index(e["musteri"]) if e.get("musteri") in mus_opts else None)
        kod = c1.text_input("Kalıp kodu *", value=e.get("kod", ""), disabled=bool(edit), placeholder="A01106 veya A00423-1")
        mus_new = c2.text_input("Yeni müşteri adı", placeholder="Listede yoksa")
        fir_opts = firmalar + [YENI]
        fir_sel = c1.selectbox("Yapan firma", fir_opts, placeholder="Müşteri kalıbı değilse zorunlu",
                               index=fir_opts.index(e["firma"]) if e.get("firma") in fir_opts else None)
        fir_new = c2.text_input("Yeni firma adı", placeholder="Listede yoksa")
        neden = c1.selectbox("Yapılış nedeni *", [""] + rules.NEDENLER,
                             index=([""] + rules.NEDENLER).index(e.get("neden") or ""))
        st.markdown('<div class="sec">2 · Kalıp ve tedarik</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        ebat = c1.text_input("Kalıp ebatı", value=e.get("ebat") or "", placeholder="260X160X2")
        bolster = c2.text_input("Bolster", value=e.get("bolster") or "", placeholder="BOLSTER / YAPILACAK / ORTAK BOLSTER")
        _cap = (kpi.parse_ebat(e.get("ebat")) or (None,))[0]
        termin = c1.date_input("Kalıp termini", value=e.get("termin"), format="DD.MM.YYYY", help="Firma verildiyse zorunlu")
        st.markdown('<div class="sec">3 · Kalıphane / geliş</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        durum = c1.selectbox("Kalıp durumu *", rules.DURUMLAR, index=rules.DURUMLAR.index(e.get("durum") or "BİTMEDİ"))
        gelis = c2.date_input("Geliş tarihi", value=e.get("gelis"), format="DD.MM.YYYY")
        numune_termin = c1.date_input("Numune termin tarihi", value=e.get("numune_termin"), format="DD.MM.YYYY")
        _mevcut = presler.ayir(e.get("pres"))
        _oneri = _mevcut or cap_pres.get(_cap, [])
        pres_sel = st.multiselect("Pres", sorted(set(pres_list) | set(_oneri)), default=_oneri,
                                  accept_new_options=True, placeholder="Seçin ya da yazın",
                                  help="Ortak kalıpsa birden çok pres seçin (ör. Pres 6 ve Pres 8)."
                                  + (" Çap eşlemesinden önerildi." if _oneri and not _mevcut else ""))
        kh_not = st.text_area("Not", value=e.get("kh_not") or "", height=70,
                              placeholder="Örn. nitrasyon bekliyor, düzeltmeye gönderildi")
        ok = st.form_submit_button("Güncelle" if edit else "Kaydet", type="primary")

    if ok:
        v = {
            "kod": edit["kod"] if edit else (kod or "").strip().upper(),
            "onay": onay, "to_tarih": to_tarih,
            "musteri": ((mus_new if mus_sel == YENI or not mus_sel else mus_sel) or "").strip().upper(),
            "firma": ((fir_new if fir_sel == YENI or not fir_sel else fir_sel) or "").strip().upper(),
            "neden": neden, "ebat": rules.norm_ebat(ebat), "bolster": bolster.strip(),
            "pres": presler.birlestir(pres_sel),
            "durum": durum, "termin": termin, "gelis": gelis, "numune_termin": numune_termin,
            "kh_not": kh_not.strip(),
        }
        errs = rules.validate_to(v, set(by), editing=bool(edit))
        errs.update(rules.validate_kh(v, {"to_tarih": to_tarih}))
        if numune_termin and gelis and numune_termin < gelis:
            errs["numune_termin"] = "Numune termini geliş tarihinden önce olamaz"
        if not edit and not errs.get("kod") and store.exists(v["kod"]):
            errs["kod"] = "Bu kod zaten kayıtlı"
        if errs:
            ui.errors_box(errs)
        else:
            now = datetime.now(timezone.utc).isoformat()
            stamp = {"to_by": kisi, "to_at": now, "kh_by": kisi, "kh_at": now}
            if edit:
                store.update(v["kod"], {**{k: v[k] for k in v if k != "kod"}, **stamp})
                store.log(v["kod"], "Teknik Ofis ve Kalıphane", kisi, v)
                st.success(f"{v['kod']} güncellendi.")
            else:
                store.insert({**v, "no": sonraki_no, "testler": [], "kaynak": "portal", **stamp})
                store.log(v["kod"], "Teknik Ofis ve Kalıphane", kisi, {**v, "islem": "yeni kayıt"})
                st.success(f"{v['kod']} kaydedildi (NO {sonraki_no}).")
            if gelis and termin and gelis > termin:
                st.warning(f"Termin {(gelis - termin).days} gün aşıldı ({v['firma'] or 'firma yok'}).")
            storage.refresh()
