import io
from datetime import date

import pandas as pd
import streamlit as st

import kpi
import storage
import marka
import ui

store = storage.get_store()
ui.header("Kalıp listesi", store.mode)
today = date.today()
st.title("Kalıp listesi")
rows = storage.load_all()

c = st.columns([3, 2, 2])
q = c[0].text_input("Ara", placeholder="Kod, müşteri, firma")
dur = c[1].selectbox("Durum", ["Tümü", "BİTMEDİ", "TEST", "HAZIR"])
num = c[2].selectbox("Numune", ["Tümü", "OK", "NOK", "Sonuç yok"])
L = [r for r in rows
     if (not q or q.upper() in f"{r['kod']} {r.get('musteri') or ''} {r.get('firma') or ''}".upper())
     and (dur == "Tümü" or r.get("durum") == dur)
     and (num == "Tümü" or (num == "Sonuç yok" and not r.get("numune")) or r.get("numune") == num)]


def excel_rows(L):
    out = []
    for i, r in enumerate(L, 1):
        T = r["testler"]
        o = {"NO": i, "KALIP ONAY TARİHİ": r.get("onay"), "TEKNİK OFİS İŞLEM TARİHİ": r.get("to_tarih"),
             "MÜŞTERİ": r.get("musteri"), "KALIP KODU": r["kod"], "YAPAN FİRMA": r.get("firma"),
             "YAPILIŞ NEDENİ": r.get("neden"), "KALIP EBATI": r.get("ebat"), "BOLSTER": r.get("bolster"),
             "KALIP DURUMU": r.get("durum"), "KALIP TERMİNİ": r.get("termin"), "GELİŞ TARİHİ": r.get("gelis"),
             "TEDARİK SÜRESİ (GÜN)": kpi.lead_days(r),
             "TERMİN SAPMASI (GÜN)": (r["gelis"] - r["termin"]).days if r.get("gelis") and r.get("termin") else None,
             "NUMUNE TERMİN TARİHİ": r.get("numune_termin")}
        for j in range(max(6, max((len(x["testler"] or []) for x in L), default=0))):
            o[f"TEST {j+1}"] = T[j]["tarih"] if j < len(T) else None
            o[f"TEST {j+1} SONUÇ"] = T[j]["sonuc"] if j < len(T) else None
        o.update({"TEST SAYISI": len(T), "NUMUNE DURUMU": r.get("numune"), "PİXERA RAPORU": r.get("rapor_n") or 0, "NOK NEDENİ": r.get("nok_neden"),
                  "KALIPHANE NOTU": r.get("kh_not"), "TO GİREN": r.get("to_by"), "KALIPHANE GİREN": r.get("kh_by"),
                  "TEST GİREN": r.get("ts_by")})
        out.append(o)
    return pd.DataFrame(out)


def build_xlsx(L) -> bytes:
    df = excel_rows(L)
    k = kpi.calc(L, today)
    ks = pd.DataFrame([
        ["Kalıp sayısı", k["n"], ""], ["Açık kalıp", k["acik"], "HAZIR olmayan"],
        ["Ort. tedarik süresi (gün)", None if k["lead"] is None else round(k["lead"], 1), f"{k['lead_n']} kalıp"],
        ["Termine uyum %", k["termin_pct"], f"{k['termin_n']} terminli geliş"],
        ["Termini geçen, gelmeyen", k["gecikmis"], f"rapor tarihi {today:%d.%m.%Y}"],
        ["İlk test OK %", k["ilk_test_pct"], f"{k['ilk_test_n']} sonuçlanan"],
        ["Onay başına test", None if k["test_per_onay"] is None else round(k["test_per_onay"], 2), ""],
        ["Numune NOK", k["nok"], ""]], columns=["KPI", "Değer", "Not"])
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl", date_format="DD.MM.YYYY") as w:
        df.to_excel(w, sheet_name="Tüm Kalıplar", index=False)
        ks.to_excel(w, sheet_name="KPI Özeti", index=False)
        pd.DataFrame([{"KALIP KODU": r["kod"], "MÜŞTERİ": r.get("musteri"), "TEST NO": j + 1, "TARİH": x.get("tarih"),
                       "PRES": x.get("pres") or None, "SONUÇ": x.get("sonuc") or None, "NOT": x.get("not") or None}
                      for r in L for j, x in enumerate(r["testler"] or [])]
                     or [{"KALIP KODU": None}]).to_excel(w, sheet_name="Testler", index=False)
        ws = w.sheets["Tüm Kalıplar"]
        ws.auto_filter.ref = ws.dimensions
        ws.freeze_panes = "F2"
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(10, min(28, len(str(col[0].value)) + 2))
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value, date):
                    cell.number_format = "DD.MM.YYYY"
    return buf.getvalue()


st.download_button("Excel'e aktar", marka.excel_markala(build_xlsx(L), "Kalıp Raporu"), file_name=f"Kalip_Raporu_{today:%Y-%m-%d}.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
view = excel_rows(L)[["KALIP KODU", "MÜŞTERİ", "YAPAN FİRMA", "YAPILIŞ NEDENİ", "KALIP EBATI", "TEKNİK OFİS İŞLEM TARİHİ",
                      "KALIP TERMİNİ", "GELİŞ TARİHİ", "KALIP DURUMU", "TEST SAYISI", "NUMUNE DURUMU", "PİXERA RAPORU"]] if L else pd.DataFrame()
st.dataframe(ui.clean(view), hide_index=True, width="stretch", height=560)
st.caption(f"{len(L)} kayıt")
