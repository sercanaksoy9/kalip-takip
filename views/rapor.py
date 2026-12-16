from datetime import date

import pandas as pd
import streamlit as st

import kpi
import storage
import ui

store = storage.get_store()
ui.header("KPI panosu", store.mode)
ui.kisi_sidebar()
today = date.today()
rows = storage.load_all()

c = st.columns(4)
fir = c[0].selectbox("Firma", ["Tümü"] + sorted({r["firma"] for r in rows if r.get("firma")}))
mus = c[1].selectbox("Müşteri", ["Tümü"] + sorted({r["musteri"] for r in rows if r.get("musteri")}))
d1 = c[2].date_input("TO tarihi başlangıç", value=None, format="DD.MM.YYYY")
d2 = c[3].date_input("TO tarihi bitiş", value=None, format="DD.MM.YYYY")
L = [r for r in rows if (fir == "Tümü" or r.get("firma") == fir) and (mus == "Tümü" or r.get("musteri") == mus)
     and (not d1 or (r.get("to_tarih") and r["to_tarih"] >= d1)) and (not d2 or (r.get("to_tarih") and r["to_tarih"] <= d2))]
k = kpi.calc(L, today)
f1 = lambda x: "–" if x is None else f"{x:.1f}".replace(".", ",")

st.title(f"{k['acik']} kalıp açık, {k['gecikmis']} tanesi termini geçti")
st.caption(f"{k['n']} kayıt · {k['hazir']} hazır, {k['test']} testte, {k['bitmedi']} gelmedi")

cards = [
    ui.kpi_card("Ort. tedarik süresi", f"{f1(k['lead'])} gün", f"{k['lead_n']} kalıp ölçüldü", "warn" if (k["lead"] or 0) > 21 else ""),
    ui.kpi_card("Termine uyum", "–" if k["termin_pct"] is None else f"%{k['termin_pct']}", f"{k['termin_n']} terminli geliş",
                "neg" if k["termin_pct"] is not None and k["termin_pct"] < 80 else "pos"),
    ui.kpi_card("Termini geçen, gelmeyen", k["gecikmis"], "bugün itibarıyla", "neg" if k["gecikmis"] else "pos"),
    ui.kpi_card("İlk test OK", "–" if k["ilk_test_pct"] is None else f"%{k['ilk_test_pct']}", f"{k['ilk_test_n']} sonuçlanan kalıp",
                "warn" if k["ilk_test_pct"] is not None and k["ilk_test_pct"] < 85 else "pos"),
    ui.kpi_card("Onay başına test", f1(k["test_per_onay"]), "OK alan kalıplarda"),
    ui.kpi_card("Numune NOK", k["nok"], "açık NOK kayıt", "neg" if k["nok"] else ""),
]
cols = st.columns(6)
for col, html in zip(cols, cards):
    col.markdown(html, unsafe_allow_html=True)

st.write("")
a, b = st.columns(2, gap="large")
with a:
    st.subheader("Tedarikçi performansı")
    groups = {}
    for r in L:
        groups.setdefault(r.get("firma") or "(Belirtilmemiş)", []).append(r)
    fr = []
    for f, S in sorted(groups.items(), key=lambda x: -len(x[1])):
        g = kpi.calc(S, today)
        fr.append({"Firma": f, "Kalıp": g["n"], "Açık": g["acik"],
                   "Süre (gün)": None if g["lead"] is None else round(g["lead"], 1),
                   "Termin %": g["termin_pct"], "İlk test OK %": g["ilk_test_pct"], "Sonuçlanan": g["ilk_test_n"]})
    st.dataframe(ui.clean(pd.DataFrame(fr)), hide_index=True, width="stretch")
    st.caption("Tedarik süresi: teknik ofis işlem tarihinden geliş tarihine gün. "
               "İlk test OK: tek denemede numune onayı alan kalıpların oranı.")
with b:
    st.subheader("Müşteri bazında durum")
    md = pd.DataFrame([{"Müşteri": r.get("musteri"), "Durum": r.get("durum")} for r in L])
    if not md.empty:
        pv = md.pivot_table(index="Müşteri", columns="Durum", aggfunc="size", fill_value=0)
        for col in ["HAZIR", "TEST", "BİTMEDİ"]:
            if col not in pv:
                pv[col] = 0
        pv = pv[["HAZIR", "TEST", "BİTMEDİ"]]
        pv = pv.loc[pv.sum(axis=1).sort_values(ascending=False).index[:12]]
        st.bar_chart(pv, horizontal=True, color=["#256f3a", "#e76500", "#aa0808"], height=360)

a, b = st.columns(2, gap="large")
with a:
    st.subheader("Açık kalıpların yaşı")
    st.bar_chart(pd.DataFrame(kpi.age_buckets(L, today), columns=["Yaş", "Adet"]).set_index("Yaş"), color="#0064d9", height=260)
    st.caption("Açık = durumu HAZIR olmayan. Yaş: teknik ofis tarihinden bugüne gün.")
with b:
    st.subheader("Aylık kalıp açılışı")
    mon = pd.Series([r["to_tarih"].strftime("%Y-%m") for r in L if r.get("to_tarih")]).value_counts().sort_index()
    st.bar_chart(mon.rename("Adet"), color="#0064d9", height=260)

a, b = st.columns(2, gap="large")
with a:
    st.subheader("Termini geçen, gelmeyen kalıplar")
    late = sorted([r for r in L if kpi.is_late(r, today)], key=lambda r: r["termin"])
    if late:
        st.dataframe(ui.clean(pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Firma": r.get("firma"),
                                    "Termin": r["termin"], "Gecikme (gün)": (today - r["termin"]).days} for r in late])),
                     hide_index=True, width="stretch")
    else:
        st.success("Termini geçen kalıp yok.")
with b:
    st.subheader("Veri kalitesi")
    dq = pd.DataFrame(kpi.data_quality(L), columns=["Kontrol", "Eksik kayıt"])
    dq["Oran %"] = (100 * dq["Eksik kayıt"] / max(1, len(L))).round(0).astype(int)
    st.dataframe(ui.clean(dq), hide_index=True, width="stretch")
    st.caption("Eksik alan KPI'ları bozar. Hedef: her satır sıfır.")
