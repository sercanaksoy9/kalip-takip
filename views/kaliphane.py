from datetime import date, datetime, timezone

import pandas as pd
import streamlit as st

import kpi
import rules
import storage
import ui

store = storage.get_store()
ui.header("Kalıphane", store.mode)
kisi = ui.kisi_sidebar()
st.title("Kalıphane: geliş ve kalıp durumu")
st.caption("Listeden kalıbı seçin, geliş tarihini ve durumu işleyin.")
if not ui.gate("kaliphane", "Kalıphane"):
    st.stop()

today = date.today()
rows = storage.load_all()
sol, sag = st.columns([7, 5], gap="large")

with sol:
    f = st.segmented_control("Liste", ["Bekleyen", "Termini geçen", "Tümü"], default="Bekleyen", label_visibility="collapsed")
    q = st.text_input("Ara", placeholder="Kod, müşteri, firma", label_visibility="collapsed")
    if f == "Termini geçen":
        L = [r for r in rows if kpi.is_late(r, today)]
    elif f == "Tümü":
        L = list(rows)
    else:
        L = [r for r in rows if r.get("durum") == "BİTMEDİ"]
    if q:
        L = [r for r in L if q.upper() in f"{r['kod']} {r.get('musteri') or ''} {r.get('firma') or ''}".upper()]
    L.sort(key=lambda r: (r.get("termin") or date.max, r.get("to_tarih") or date.max))
    df = pd.DataFrame([{
        "Kod": r["kod"], "Müşteri": r.get("musteri"), "Firma": r.get("firma"), "Termin": r.get("termin"),
        "Gecikme (gün)": (today - r["termin"]).days if kpi.is_late(r, today) else None,
        "Bekleme (gün)": ((r.get("gelis") or today) - r["to_tarih"]).days if r.get("to_tarih") else None,
        "Durum": r.get("durum")} for r in L])
    if df.empty:
        st.info("Bu listede kalıp yok.")
        sel_kod = None
    else:
        ev = st.dataframe(ui.clean(df), hide_index=True, width="stretch", height=min(520, 40 + 35 * len(df)), on_select="rerun",
                          selection_mode="single-row", key=f"kh_tab_{f}")
        idx = ev.selection.rows
        sel_kod = df.iloc[idx[0]]["Kod"] if idx else None
    st.caption(f"{len(L)} kalıp · satıra tıklayarak seçin")

with sag:
    r = next((x for x in rows if x["kod"] == sel_kod), None)
    if not r:
        st.subheader("Kalıp seçin")
        st.info("Soldaki listeden bir satır seçin.")
        st.stop()
    st.subheader(r["kod"])
    ui.obj_head(r)
    with st.form(f"kh_{r['kod']}"):
        c1, c2 = st.columns(2)
        gelis = c1.date_input("Geliş tarihi", value=r.get("gelis"), format="DD.MM.YYYY")
        durum = c2.selectbox("Kalıp durumu *", rules.DURUMLAR, index=rules.DURUMLAR.index(r.get("durum") or "BİTMEDİ"))
        bolster = st.text_input("Bolster", value=r.get("bolster") or "")
        kh_not = st.text_area("Kalıphane notu", value=r.get("kh_not") or "", height=80,
                              placeholder="Örn. nitrasyon bekliyor, düzeltmeye gönderildi")
        ok = st.form_submit_button("Kaydet", type="primary")
    if ok:
        v = {"gelis": gelis, "durum": durum, "bolster": bolster.strip(), "kh_not": kh_not.strip()}
        errs = rules.validate_kh(v, r)
        if not kisi:
            errs["kisi"] = "Soldaki menüden adınızı girin"
        if errs:
            ui.errors_box(errs)
        else:
            store.update(r["kod"], {**v, "kh_by": kisi, "kh_at": datetime.now(timezone.utc).isoformat()})
            store.log(r["kod"], "Kalıphane", kisi, v)
            storage.refresh()
            msg = f"{r['kod']} güncellendi."
            if gelis and r.get("termin") and gelis > r["termin"]:
                st.warning(msg + f" Termin {(gelis - r['termin']).days} gün aşıldı ({r.get('firma')}).")
            else:
                st.success(msg)
