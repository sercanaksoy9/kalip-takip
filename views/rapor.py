from datetime import date

import pandas as pd
import streamlit as st

import kpi
import storage
import ui

store = storage.get_store()
ui.header("KPI panosu", store.mode)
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
import altair as alt

BL, OR, GR, RD, GY = "#0064d9", "#e76500", "#256f3a", "#aa0808", "#c9d3de"


def donut(df, renkler, merkez, alt_yazi, h=220):
    base = alt.Chart(df).encode(theta=alt.Theta("Adet:Q", stack=True),
                                color=alt.Color("Grup:N", scale=alt.Scale(domain=list(df["Grup"]), range=renkler),
                                                legend=alt.Legend(orient="bottom", title=None)),
                                tooltip=["Grup", "Adet"])
    arc = base.mark_arc(innerRadius=58, outerRadius=88, cornerRadius=3)
    t1 = alt.Chart(pd.DataFrame({"t": [merkez]})).mark_text(fontSize=26, fontWeight=300, color="#1d2d3e", dy=-6).encode(text="t:N")
    t2 = alt.Chart(pd.DataFrame({"t": [alt_yazi]})).mark_text(fontSize=11, color="#556b82", dy=16).encode(text="t:N")
    return (arc + t1 + t2).properties(height=h)


a, b, c3 = st.columns(3, gap="large")
with a:
    st.markdown("**Kalıp durumu**")
    d = pd.DataFrame({"Grup": ["HAZIR", "TEST", "BİTMEDİ"], "Adet": [k["hazir"], k["test"], k["bitmedi"]]})
    st.altair_chart(donut(d, [GR, BL, OR], str(k["n"]), "kalıp"), width="stretch")
with b:
    st.markdown("**Termine uyum**")
    ter = [r for r in L if r.get("termin") and r.get("gelis")]
    zam = sum(1 for r in ter if r["gelis"] <= r["termin"])
    d = pd.DataFrame({"Grup": ["Zamanında", "Geç geldi"], "Adet": [zam, len(ter) - zam]})
    st.altair_chart(donut(d, [GR, RD], "–" if not ter else f"%{round(100 * zam / len(ter))}", f"{len(ter)} terminli geliş"),
                    width="stretch")
with c3:
    st.markdown("**İlk test sonucu**")
    res = [r for r in L if r.get("numune") in ("OK", "NOK") and r.get("testler")]
    fp = sum(1 for r in res if r["numune"] == "OK" and len(r["testler"]) == 1)
    tekrar = sum(1 for r in res if r["numune"] == "OK" and len(r["testler"]) > 1)
    d = pd.DataFrame({"Grup": ["İlk testte OK", "Tekrar testle OK", "NOK"], "Adet": [fp, tekrar, len(res) - fp - tekrar]})
    st.altair_chart(donut(d, [GR, OR, RD], "–" if not res else f"%{round(100 * fp / len(res))}", "ilk test OK"), width="stretch")

a, b = st.columns(2, gap="large")
with a:
    st.markdown("**Tedarik süresi dağılımı** (TO tarihi → geliş, gün)")
    ld = pd.DataFrame({"Gün": [kpi.lead_days(r) for r in L if kpi.lead_days(r) is not None]})
    if not ld.empty:
        hist = alt.Chart(ld).mark_bar(color=BL, cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
            x=alt.X("Gün:Q", bin=alt.Bin(step=5), title="gün"), y=alt.Y("count():Q", title="kalıp"),
            tooltip=[alt.Tooltip("count():Q", title="kalıp")])
        rule = alt.Chart(pd.DataFrame({"x": [ld["Gün"].mean()]})).mark_rule(color=OR, strokeDash=[4, 3], size=2).encode(x="x:Q")
        st.altair_chart((hist + rule).properties(height=240), width="stretch")
        st.caption(f"Turuncu çizgi ortalama: {f1(ld['Gün'].mean())} gün · {len(ld)} kalıp")
with b:
    st.markdown("**Firma bazında ortalama tedarik süresi**")
    fr = []
    groups = {}
    for r in L:
        groups.setdefault(r.get("firma") or "(Belirtilmemiş)", []).append(r)
    for fn, S in sorted(groups.items(), key=lambda x: -len(x[1])):
        g = kpi.calc(S, today)
        fr.append({"Firma": fn, "Kalıp": g["n"], "Açık": g["acik"],
                   "Süre (gün)": None if g["lead"] is None else round(g["lead"], 1),
                   "Termin %": g["termin_pct"], "İlk test OK %": g["ilk_test_pct"], "Sonuçlanan": g["ilk_test_n"]})
    fdf = pd.DataFrame(fr)
    fx = fdf.dropna(subset=["Süre (gün)"]) if not fdf.empty else fdf
    if not fx.empty:
        bar = alt.Chart(fx).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3).encode(
            y=alt.Y("Firma:N", sort="-x", title=None), x=alt.X("Süre (gün):Q", title="gün"),
            color=alt.condition(alt.datum["Süre (gün)"] > 21, alt.value(OR), alt.value(BL)),
            tooltip=["Firma", "Kalıp", "Süre (gün)", "Termin %", "İlk test OK %"])
        txt = bar.mark_text(align="left", dx=4, color="#1d2d3e").encode(text="Süre (gün):Q")
        st.altair_chart((bar + txt).properties(height=240), width="stretch")
        st.caption("Turuncu: 21 günü aşan firma")

st.markdown("**Aylık akış:** açılan, gelen ve onaylanan kalıp")
ay = []
for r in L:
    if r.get("to_tarih"):
        ay.append({"Ay": r["to_tarih"].strftime("%Y-%m"), "Seri": "Açılan (TO)"})
    if r.get("gelis"):
        ay.append({"Ay": r["gelis"].strftime("%Y-%m"), "Seri": "Gelen"})
    T = r.get("testler") or []
    if r.get("numune") == "OK" and T and T[-1].get("tarih"):
        ay.append({"Ay": T[-1]["tarih"].strftime("%Y-%m"), "Seri": "Numune OK"})
if ay:
    ad = pd.DataFrame(ay).value_counts().rename("Adet").reset_index()
    ch = alt.Chart(ad).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X("Ay:N", title=None), xOffset="Seri:N", y=alt.Y("Adet:Q", title="kalıp"),
        color=alt.Color("Seri:N", scale=alt.Scale(domain=["Açılan (TO)", "Gelen", "Numune OK"], range=[GY, BL, GR]),
                        legend=alt.Legend(orient="top", title=None)), tooltip=["Ay", "Seri", "Adet"])
    st.altair_chart(ch.properties(height=260), width="stretch")

a, b = st.columns(2, gap="large")
with a:
    st.markdown("**Açık kalıpların yaşı**")
    st.bar_chart(pd.DataFrame(kpi.age_buckets(L, today), columns=["Yaş", "Adet"]).set_index("Yaş"), color=BL, height=220)
with b:
    st.markdown("**Müşteri bazında durum** (ilk 10)")
    md = pd.DataFrame([{"Müşteri": r.get("musteri"), "Durum": r.get("durum")} for r in L])
    if not md.empty:
        pv = md.pivot_table(index="Müşteri", columns="Durum", aggfunc="size", fill_value=0)
        for col in ["HAZIR", "TEST", "BİTMEDİ"]:
            if col not in pv:
                pv[col] = 0
        pv = pv[["HAZIR", "TEST", "BİTMEDİ"]]
        pv = pv.loc[pv.sum(axis=1).sort_values(ascending=False).index[:10]]
        st.bar_chart(pv, horizontal=True, color=[GR, BL, OR], height=260)

with st.expander("Tablolar: tedarikçi performansı, termini geçenler, veri kalitesi"):
    st.markdown("**Tedarikçi performansı**")
    st.dataframe(ui.clean(fdf), hide_index=True, width="stretch")
    st.markdown("**Termini geçen, gelmeyen kalıplar**")
    late = sorted([r for r in L if kpi.is_late(r, today)], key=lambda r: r["termin"])
    if late:
        st.dataframe(ui.clean(pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Firma": r.get("firma"),
                                             "Termin": r["termin"], "Gecikme (gün)": (today - r["termin"]).days} for r in late])),
                     hide_index=True, width="stretch")
    else:
        st.success("Termini geçen kalıp yok.")
    st.markdown("**Veri kalitesi**")
    dq = pd.DataFrame(kpi.data_quality(L), columns=["Kontrol", "Eksik kayıt"])
    dq["Oran %"] = (100 * dq["Eksik kayıt"] / max(1, len(L))).round(0).astype(int)
    st.dataframe(ui.clean(dq), hide_index=True, width="stretch")
