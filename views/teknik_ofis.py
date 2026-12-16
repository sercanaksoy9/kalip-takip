from datetime import date, datetime, timezone

import pandas as pd
import streamlit as st

import rules
import storage
import ui

store = storage.get_store()
ui.header("Teknik Ofis", store.mode)
kisi = ui.kisi_sidebar()
st.title("Teknik Ofis: kalıp kaydı")
st.caption("Kalıp siparişini burada açın. Kod benzersizdir; aynı kodla ikinci kayıt açılamaz.")
if not ui.gate("teknik-ofis", "Teknik Ofis"):
    st.stop()

rows = storage.load_all()
by = {r["kod"]: r for r in rows}
musteriler = sorted({r["musteri"] for r in rows if r.get("musteri")})
firmalar = sorted({r["firma"] for r in rows if r.get("firma")})
YENI, DIGER = "+ Yeni ekle", "+ Yeni ekle"

sol, sag = st.columns([5, 7], gap="large")
with sol:
    mode = st.radio("İşlem", ["Yeni kayıt", "Kaydı düzenle"], horizontal=True, label_visibility="collapsed")
    edit = None
    if mode == "Kaydı düzenle":
        kod_sec = st.selectbox("Düzenlenecek kalıp", [""] + sorted(by), format_func=lambda k: k or "Kod seçin")
        edit = by.get(kod_sec)
        if not edit:
            st.info("Düzenlemek için bir kod seçin.")
            st.stop()
    e = edit or {}
    with st.form("to_form", clear_on_submit=not edit):
        c1, c2 = st.columns(2)
        kod = c1.text_input("Kalıp kodu *", value=e.get("kod", ""), disabled=bool(edit), placeholder="A01106 veya A00423-1")
        neden = c2.selectbox("Yapılış nedeni *", [""] + rules.NEDENLER,
                             index=([""] + rules.NEDENLER).index(e.get("neden") or ""))
        mus_opts = musteriler + [YENI]
        mus_sel = c1.selectbox("Müşteri *", mus_opts, index=mus_opts.index(e["musteri"]) if e.get("musteri") in mus_opts else None,
                               placeholder="Seçin")
        mus_new = c1.text_input("Yeni müşteri adı", placeholder="Listede yoksa")
        fir_opts = firmalar + [DIGER]
        fir_sel = c2.selectbox("Yapan firma", fir_opts, index=fir_opts.index(e["firma"]) if e.get("firma") in fir_opts else None,
                               placeholder="Müşteri kalıbı değilse zorunlu")
        fir_new = c2.text_input("Yeni firma adı", placeholder="Listede yoksa")
        ebat = c1.text_input("Kalıp ebatı", value=e.get("ebat") or "", placeholder="260X160X2")
        bolster = c2.text_input("Bolster", value=e.get("bolster") or "", placeholder="BOLSTER / YAPILACAK / ORTAK BOLSTER (...)")
        onay = c1.date_input("Kalıp onay tarihi", value=e.get("onay"), format="DD.MM.YYYY")
        to_tarih = c2.date_input("Teknik ofis işlem tarihi *", value=e.get("to_tarih") or (None if edit else date.today()), format="DD.MM.YYYY")
        termin = c1.date_input("Kalıp termini", value=e.get("termin"), format="DD.MM.YYYY", help="Firma verildiyse zorunlu")
        ok = st.form_submit_button("Güncelle" if edit else "Kaydet", type="primary")

    if ok:
        v = {
            "kod": (kod or "").strip().upper(),
            "musteri": ((mus_new if mus_sel == YENI or not mus_sel else mus_sel) or "").strip().upper(),
            "firma": ((fir_new if fir_sel == DIGER or not fir_sel else fir_sel) or "").strip().upper(),
            "neden": neden, "ebat": rules.norm_ebat(ebat), "bolster": bolster.strip(),
            "onay": onay, "to_tarih": to_tarih, "termin": termin,
        }
        if edit:
            v["kod"] = edit["kod"]
        errs = rules.validate_to(v, set(by), editing=bool(edit))
        if not kisi:
            errs["kisi"] = "Soldaki menüden adınızı girin"
        if not edit and not errs.get("kod") and store.exists(v["kod"]):
            errs["kod"] = "Bu kod zaten kayıtlı"
        if errs:
            ui.errors_box(errs)
        else:
            now = datetime.now(timezone.utc).isoformat()
            stamp = {"to_by": kisi, "to_at": now}
            if edit:
                store.update(v["kod"], {**{k: v[k] for k in v if k != "kod"}, **stamp})
                store.log(v["kod"], "Teknik Ofis", kisi, v)
                st.success(f"{v['kod']} güncellendi.")
            else:
                store.insert({**v, "durum": "BİTMEDİ", "testler": [], "kaynak": "portal", **stamp})
                store.log(v["kod"], "Teknik Ofis", kisi, {**v, "islem": "yeni kayıt"})
                st.success(f"{v['kod']} kaydedildi. Kalıphane iş listesine düştü.")
            storage.refresh()

with sag:
    st.subheader("Son kayıtlar")
    q = st.text_input("Ara", placeholder="Kod veya müşteri", label_visibility="collapsed")
    L = sorted(storage.load_all(), key=lambda r: (r.get("to_tarih") or date.min, r["kod"]), reverse=True)
    if q:
        L = [r for r in L if q.upper() in (r["kod"] + " " + (r.get("musteri") or "")).upper()]
    df = pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Neden": r.get("neden"), "Firma": r.get("firma"),
                        "TO tarihi": r.get("to_tarih"), "Termin": r.get("termin"), "Durum": r.get("durum"),
                        "Giren": r.get("to_by")} for r in L[:60]])
    st.dataframe(ui.clean(df), hide_index=True, width="stretch", height=520)
