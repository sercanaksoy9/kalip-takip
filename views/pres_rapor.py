import io
from datetime import date

import pandas as pd
import streamlit as st

import kpi
import presler
import storage
import marka
import ui

store = storage.get_store()
ui.header("Pres bazında analiz", store.mode)
today = date.today()
rows = storage.load_all()

st.title("Pres bazında kalıp analizi")
st.caption("Pres alanı Teknik Ofis ve Kalıphane formundan girilir. Ortak kalıp (ör. 6\" ve 8\") her iki presin "
           "satırında sayılır, toplam satırında bir kez sayılır.")

c = st.columns(3)
fir = c[0].selectbox("Firma", ["Tümü"] + sorted({r["firma"] for r in rows if r.get("firma")}))
d1 = c[1].date_input("TO tarihi başlangıç", value=None, format="DD.MM.YYYY")
d2 = c[2].date_input("TO tarihi bitiş", value=None, format="DD.MM.YYYY")
L = [r for r in rows if (fir == "Tümü" or r.get("firma") == fir)
     and (not d1 or (r.get("to_tarih") and r["to_tarih"] >= d1)) and (not d2 or (r.get("to_tarih") and r["to_tarih"] <= d2))]

girilen = [r for r in L if presler.ayir(r.get("pres"))]
ortak = [r for r in girilen if len(presler.ayir(r["pres"])) > 1]
cards = [ui.kpi_card("Pres girilen kalıp", len(girilen), f"{len(L) - len(girilen)} kalıpta pres boş",
                     "warn" if len(girilen) < len(L) else ""),
         ui.kpi_card("Pres sayısı", len({p for r in girilen for p in presler.ayir(r['pres'])}), "kayıtlarda geçen"),
         ui.kpi_card("Ortak kalıp", len(ortak), "birden çok prese ait")]
cc = st.columns(3)
for col, h in zip(cc, cards):
    col.markdown(h, unsafe_allow_html=True)

# Pres dağılımı: yalnız 6", yalnız 8", ortak (ikisi birden)
_P = presler.VARSAYILAN
_grup = {}
for r in girilen:
    ps = set(presler.ayir(r["pres"]))
    k = "Ortak (" + " + ".join(_P) + ")" if set(_P) <= ps else (f"Yalnız {next(iter(ps))}" if len(ps) == 1 else "Diğer")
    _grup[k] = _grup.get(k, 0) + 1
gc = st.columns(3)
for col, k in zip(gc, [f"Yalnız {_P[0]}", f"Yalnız {_P[1]}", "Ortak (" + " + ".join(_P) + ")"]):
    col.markdown(ui.kpi_card(f"{k} pres" if not k.startswith("Ortak") else k, _grup.get(k, 0), "kalıp"),
                 unsafe_allow_html=True)

if not girilen:
    st.info('Henüz hiçbir kalıba pres girilmemiş. Teknik Ofis ve Kalıphane ekranında Yeni kalıp ya da Detaylı düzenle '
            'penceresinden 6" ve/veya 8" seçin. Ortak kalıpsa ikisini birden seçin.')

KOL = {"adet": "Kalıp", "ortak": "Ortak", "acik": "Açık", "lead": "Ort. tedarik (gün)", "ilk_test_pct": "İlk test OK %",
       "ilk_test_n": "Sonuçlanan", "test_per_onay": "Onay başına test", "nok": "NOK", "gecikmis": "Termini geçen"}
t = pd.DataFrame(kpi.pres_ozet(L, presler.ayir, today)).rename(columns={**KOL, "grup": "Pres"})
t_ortak = pd.DataFrame([{"Kod": r["kod"], "Presler": r["pres"], "Müşteri": r.get("musteri"), "Ebat": r.get("ebat"),
                         "Durum": r.get("durum"), "Numune": r.get("numune")} for r in ortak])
cap = presler.cap_eslesme()
t_cap = pd.DataFrame([{"Çap (mm)": k, "Önerilen pres": ", ".join(v)} for k, v in sorted(cap.items())])

# Test alınan pres (Kalite test penceresinde her test için girilir)
tp = {}
for r in L:
    for j, x in enumerate(r.get("testler") or []):
        p = x.get("pres")
        if not p:
            continue
        d = tp.setdefault(p, {"Pres": p, "Test": 0, "OK": 0, "NOK": 0, "Sonuçsuz": 0, "İlk test": 0, "İlk test OK": 0,
                              "kaliplar": set()})
        d["Test"] += 1
        d[{"OK": "OK", "NOK": "NOK"}.get(x.get("sonuc"), "Sonuçsuz")] += 1
        d["kaliplar"].add(r["kod"])
        if j == 0 and x.get("sonuc"):
            d["İlk test"] += 1
            d["İlk test OK"] += x.get("sonuc") == "OK"
t_tp = pd.DataFrame([{**{k: v for k, v in d.items() if k != "kaliplar"}, "Kalıp": len(d["kaliplar"]),
                      "İlk test OK %": round(100 * d["İlk test OK"] / d["İlk test"]) if d["İlk test"] else None,
                      "Kalıp başına test": round(d["Test"] / len(d["kaliplar"]), 1)} for d in tp.values()])

tab = st.tabs([f"Test presi ({int(t_tp['Test'].sum()) if not t_tp.empty else 0} test)", "Pres özeti", f"Ortak kalıplar ({len(ortak)})", "Pres × çap", "Çap → pres eşlemesi"])
with tab[0]:
    if t_tp.empty:
        st.info('Henüz pres bilgisiyle girilmiş test yok. Kalite ekranında her test için "Test alınan pres" (6" / 8") '
                'seçiliyor; girildikçe burada pres bazında test sayısı, OK/NOK ve ilk test OK oranı görünür.')
    else:
        cols = ["Pres", "Kalıp", "Test", "OK", "NOK", "Sonuçsuz", "Kalıp başına test", "İlk test", "İlk test OK %"]
        st.dataframe(t_tp[cols].sort_values("Pres"), hide_index=True, width="stretch")
        st.caption("İlk test OK %: kalıbın Test 1'i bu preste yapıldı ve OK çıktı / bu preste sonuçlanan Test 1 sayısı.")
with tab[1]:
    a, b = st.columns([7, 5])
    a.dataframe(ui.clean(t), hide_index=True, width="stretch")
    g = t[~t["Pres"].str.startswith(("(", "TOPLAM"))]
    if not g.empty:
        b.bar_chart(g.set_index("Pres")[["Kalıp", "Açık"]], height=280, stack=False)
with tab[2]:
    st.dataframe(ui.clean(t_ortak), hide_index=True, width="stretch") if not t_ortak.empty else st.info("Ortak kalıp yok.")
with tab[3]:
    pc = [(p, (kpi.parse_ebat(r.get("ebat")) or ("ebat boş",))[0]) for r in girilen for p in presler.ayir(r["pres"])]
    if pc:
        st.dataframe(pd.crosstab(pd.Series([x[0] for x in pc], name="Pres"),
                                 pd.Series([str(x[1]) for x in pc], name="Çap")).reset_index(), hide_index=True, width="stretch")
    else:
        st.info("Pres girilmiş kalıp yok.")
with tab[4]:
    if t_cap.empty:
        st.info("Çap → pres eşlemesi tanımlı değil. Secrets'a [pres_cap] bölümü eklenince burada görünür; "
                "form yalnızca öneri olarak kullanır, kayıtlara kendiliğinden yazmaz.")
    else:
        st.dataframe(t_cap, hide_index=True, width="stretch")


def xlsx() -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        t.to_excel(w, sheet_name="Pres özeti", index=False)
        if not t_tp.empty:
            t_tp.to_excel(w, sheet_name="Test presi", index=False)
        t_ortak.to_excel(w, sheet_name="Ortak kalıplar", index=False)
        pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Ebat": r.get("ebat"), "Durum": r.get("durum")}
                      for r in L if not presler.ayir(r.get("pres"))]).to_excel(w, sheet_name="Pres boş", index=False)
        for ws in w.sheets.values():
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = max(10, min(26, len(str(col[0].value)) + 2))
    return buf.getvalue()


st.download_button("Excel'e aktar", marka.excel_markala(xlsx(), "Pres Bazında Analiz"), file_name=f"Kalip_Pres_Analizi_{today:%Y-%m-%d}.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
