from datetime import date, datetime, timezone

import pandas as pd
import streamlit as st

import rules
import storage
import ui

store = storage.get_store()
ui.header("Pres ve Kalite", store.mode)
kisi = ui.kisi_sidebar()
st.title("Pres ve Kalite: test ve numune")
st.caption("Her deneme basımını tarih ve sonucuyla girin, numune onayını kalite verir. "
           "Numune OK olunca kalıp durumu HAZIR olur.")
if not ui.gate("test-numune", "Pres ve Kalite"):
    st.stop()

rows = storage.load_all()
sol, sag = st.columns([6, 6], gap="large")

with sol:
    f = st.segmented_control("Liste", ["Sonuç bekleyen", "NOK", "Tümü"], default="Sonuç bekleyen", label_visibility="collapsed")
    q = st.text_input("Ara", placeholder="Kod, müşteri", label_visibility="collapsed")
    if f == "NOK":
        L = [r for r in rows if r.get("numune") == "NOK"]
    elif f == "Tümü":
        L = list(rows)
    else:
        L = [r for r in rows if (r.get("gelis") or r.get("durum") != "BİTMEDİ") and r.get("numune") != "OK"]
    if q:
        L = [r for r in L if q.upper() in f"{r['kod']} {r.get('musteri') or ''}".upper()]
    L.sort(key=lambda r: r.get("gelis") or date.max)
    df = pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Firma": r.get("firma"), "Geliş": r.get("gelis"),
                        "Test": len(r["testler"]), "Son test": r["testler"][-1]["tarih"] if r["testler"] else None,
                        "Numune": r.get("numune") or "–"} for r in L])
    if df.empty:
        st.info("Sonuç bekleyen kalıp yok.")
        sel_kod = None
    else:
        ev = st.dataframe(ui.clean(df), hide_index=True, width="stretch", height=min(520, 40 + 35 * len(df)), on_select="rerun",
                          selection_mode="single-row", key=f"ts_tab_{f}")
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
    if not r.get("gelis"):
        st.warning("Kalıphane geliş tarihi girilmemiş. Önce kalıphane kaydı tamamlanmalı.")
    st.markdown("**Deneme basımları** (en fazla 6; satır eklemek için tablonun altındaki + işareti)")
    tdf = pd.DataFrame(r["testler"] or [], columns=["tarih", "sonuc", "not"])
    tdf["tarih"] = pd.to_datetime(tdf["tarih"])
    ed = st.data_editor(
        tdf, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_{r['kod']}",
        column_config={
            "tarih": st.column_config.DateColumn("Tarih", format="DD.MM.YYYY", required=True),
            "sonuc": st.column_config.SelectboxColumn("Sonuç", options=rules.TEST_SONUC),
            "not": st.column_config.TextColumn("Not (pres no, hata)"),
        })
    with st.form(f"ts_{r['kod']}"):
        c1, c2 = st.columns(2)
        numune_termin = c1.date_input("Numune termin tarihi", value=r.get("numune_termin"), format="DD.MM.YYYY")
        opts = ["", "OK", "NOK"]
        numune = c2.selectbox("Numune durumu", opts, index=opts.index(r.get("numune") or ""),
                              format_func=lambda x: x or "Sonuç yok")
        nok_neden = st.text_area("NOK nedeni / düzeltme", value=r.get("nok_neden") or "", height=80,
                                 placeholder="Örn. et kalınlığı tolerans dışı, köşe dolmuyor")
        ok = st.form_submit_button("Kaydet", type="primary")
    if ok:
        tests = []
        for _, t in ed.iterrows():
            d = t["tarih"]
            d = None if pd.isna(d) else pd.Timestamp(d).date()
            tests.append({"tarih": d, "sonuc": t.get("sonuc") or "", "not": (t.get("not") or "").strip()})
        tests = [t for t in tests if t["tarih"] or t["sonuc"] or t["not"]]
        v = {"testler": tests, "numune": numune, "nok_neden": nok_neden.strip(), "numune_termin": numune_termin}
        errs = rules.validate_ts(v, r)
        if not kisi:
            errs["kisi"] = "Soldaki menüden adınızı girin"
        if errs:
            ui.errors_box(errs)
        else:
            durum = rules.next_durum(r.get("durum") or "BİTMEDİ", numune, len(tests))
            store.update(r["kod"], {**v, "durum": durum, "ts_by": kisi, "ts_at": datetime.now(timezone.utc).isoformat()})
            store.log(r["kod"], "Pres ve Kalite", kisi, {**v, "durum": durum})
            storage.refresh()
            st.success(f"{r['kod']} güncellendi, durum: {durum}")
