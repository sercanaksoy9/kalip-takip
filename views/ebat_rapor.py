import io
from datetime import date

import pandas as pd
import streamlit as st

import kpi
import storage
import marka
import ui

store = storage.get_store()
ui.header("Çap ve paket boyu raporu", store.mode)
today = date.today()
rows = storage.load_all()

for r in rows:
    p = kpi.parse_ebat(r.get("ebat"))
    r["_cap"], r["_paket"], r["_goz"] = p if p else (None, None, None)
olculu = [r for r in rows if r["_cap"]]
bos = [r for r in rows if not r["_cap"]]

st.title("Kalıp çapı ve paket boyuna göre rapor")
st.caption("Kalıp ebatı 'çap X paket boyu X göz sayısı' (mm, mm, adet) olarak okunur. Örnek: 260X160X2 = Ø260 kalıp, "
           "160 mm paket, 2 gözlü. Ebatı boş ya da biçim dışı kalıplar ayrıca listelenir.")

c = st.columns(3)
fir = c[0].selectbox("Firma", ["Tümü"] + sorted({r["firma"] for r in olculu if r.get("firma")}))
d1 = c[1].date_input("TO tarihi başlangıç", value=None, format="DD.MM.YYYY")
d2 = c[2].date_input("TO tarihi bitiş", value=None, format="DD.MM.YYYY")
L = [r for r in olculu if (fir == "Tümü" or r.get("firma") == fir)
     and (not d1 or (r.get("to_tarih") and r["to_tarih"] >= d1)) and (not d2 or (r.get("to_tarih") and r["to_tarih"] <= d2))]

k = kpi.calc(L, today)
f1 = lambda x: "–" if x is None else f"{x:.1f}".replace(".", ",")
cards = [ui.kpi_card("Ebatı bilinen kalıp", k["n"], f"{len(bos)} kalıpta ebat boş", "warn" if bos else ""),
         ui.kpi_card("Çap çeşidi", len({r['_cap'] for r in L}), "farklı kalıp çapı"),
         ui.kpi_card("Paket boyu çeşidi", len({r['_paket'] for r in L}), "farklı paket boyu"),
         ui.kpi_card("Ort. tedarik süresi", f"{f1(k['lead'])} gün", f"{k['lead_n']} kalıp ölçüldü")]
cc = st.columns(4)
for col, h in zip(cc, cards):
    col.markdown(h, unsafe_allow_html=True)

KOL = {"grup": None, "adet": "Kalıp", "hazir": "Hazır", "acik": "Açık", "lead": "Ort. tedarik (gün)",
       "lead_n": "Ölçülen", "termin_pct": "Termine uyum %", "ilk_test_pct": "İlk test OK %",
       "ilk_test_n": "Sonuçlanan", "test_per_onay": "Onay başına test", "nok": "NOK", "gecikmis": "Termini geçen"}


def tablo(anahtar, ad):
    df = pd.DataFrame(kpi.ebat_ozet(L, anahtar, today))
    if df.empty:
        return df
    return df.rename(columns={**KOL, "grup": ad})


t_cap = tablo(lambda r: r["_cap"], "Çap (mm)")
t_pak = tablo(lambda r: r["_paket"], "Paket boyu (mm)")
t_cp = tablo(lambda r: f"Ø{r['_cap']} × {r['_paket']}", "Çap × paket")
t_goz = tablo(lambda r: r["_goz"], "Göz sayısı")
firma = (pd.crosstab(pd.Series([f"Ø{r['_cap']}" for r in L], name="Çap"),
                     pd.Series([r.get("firma") or "(boş)" for r in L], name="Firma"), margins=True, margins_name="Toplam")
         if L else pd.DataFrame())
tl = pd.DataFrame([{"Çap (mm)": r["_cap"], "Paket boyu (mm)": r["_paket"], "Firma": r.get("firma") or "(boş)",
                    "Tedarik (gün)": kpi.lead_days(r)} for r in L if kpi.lead_days(r) is not None])

if not L:
    st.info("Filtreye uyan, ebatı girilmiş kalıp yok.")
    st.stop()

tab = st.tabs(["Çap", "Paket boyu", "Çap × paket", "Göz sayısı", "Firma dağılımı", f"Ebatı boş ({len(bos)})"])
with tab[0]:
    a, b = st.columns([7, 5])
    a.dataframe(ui.clean(t_cap), hide_index=True, width="stretch")
    b.bar_chart(t_cap.set_index("Çap (mm)")[["Kalıp"]], height=260)
    if not tl.empty:
        st.markdown("**Çapa göre tedarik süresi (firma bazında ortalama, gün)**")
        st.dataframe(ui.clean(tl.pivot_table(index="Çap (mm)", columns="Firma", values="Tedarik (gün)", aggfunc="mean")
                              .round(1).reset_index()), hide_index=True, width="stretch")
with tab[1]:
    a, b = st.columns([7, 5])
    a.dataframe(ui.clean(t_pak), hide_index=True, width="stretch")
    b.bar_chart(t_pak.set_index("Paket boyu (mm)")[["Kalıp"]], height=260)
with tab[2]:
    st.dataframe(ui.clean(t_cp), hide_index=True, width="stretch")
    st.markdown("**Kalıp sayısı matrisi**")
    st.dataframe(pd.crosstab(pd.Series([r["_cap"] for r in L], name="Çap"),
                             pd.Series([r["_paket"] for r in L], name="Paket boyu")).reset_index(),
                 hide_index=True, width="stretch")
with tab[3]:
    st.dataframe(ui.clean(t_goz), hide_index=True, width="stretch")
with tab[4]:
    st.dataframe(firma.reset_index(), hide_index=True, width="stretch")
with tab[5]:
    st.caption("Bu kalıplar rapora girmedi. Ebatı Teknik Ofis ve Kalıphane formundan girin.")
    st.dataframe(ui.clean(pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Firma": r.get("firma"),
                                         "Neden": r.get("neden"), "Girilen ebat": r.get("ebat"), "Durum": r.get("durum")}
                                        for r in bos])), hide_index=True, width="stretch")


def xlsx() -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for df, ad in [(t_cap, "Çap"), (t_pak, "Paket boyu"), (t_cp, "Çap x paket"), (t_goz, "Göz sayısı"),
                       (firma.reset_index(), "Firma dağılımı")]:
            df.to_excel(w, sheet_name=ad, index=False)
        pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Firma": r.get("firma"), "Ebat": r.get("ebat"),
                       "Durum": r.get("durum")} for r in bos]).to_excel(w, sheet_name="Ebatı boş", index=False)
        for ws in w.sheets.values():
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = max(10, min(24, len(str(col[0].value)) + 2))
    return buf.getvalue()


st.download_button("Excel'e aktar", marka.excel_markala(xlsx(), "Çap ve Paket Boyu Raporu"), file_name=f"Kalip_Cap_Paket_Raporu_{today:%Y-%m-%d}.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
