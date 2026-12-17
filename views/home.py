import io
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import eksik
import kpi
import marka
import storage
import ui

store = storage.get_store()
ui.header("Ana Sayfa", store.mode)
rows = storage.load_all()
today = date.today()
k = kpi.calc(rows, today)
eo = eksik.ozet(rows, today)
AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
f1 = lambda x: "–" if x is None else f"{x:.1f}".replace(".", ",")


def donem(gun_bas, gun_bit, alan):
    a, b = today - timedelta(days=gun_bit), today - timedelta(days=gun_bas)
    return [r for r in rows if alan(r) and a < alan(r) <= b]


son_test = lambda r: (r.get("testler") or [{}])[-1].get("tarih") if r.get("testler") else None
gel = lambda r: r.get("gelis")
s30, onc = donem(0, 30, gel), donem(30, 120, gel)
t30, tonc = donem(0, 30, son_test), donem(30, 120, son_test)
k30, konc = kpi.calc(s30, today), kpi.calc(onc, today)
q30, qonc = kpi.calc(t30, today), kpi.calc(tonc, today)
d_lbl = f"Son 30 gün · {today:%d}.{today:%m}.{today:%Y}"


def fark(a, b, birim, ters=False):
    if a is None or b is None:
        return "", None
    d = a - b
    return f"{'▲' if d > 0 else '▼' if d < 0 else '•'} {f1(abs(d))}{birim}", (d <= 0) if not ters else (d >= 0)


def seviye(v, normal, dikkat, buyuk_iyi=True):
    if v is None:
        return "n"
    if buyuk_iyi:
        return "n" if v >= normal else "d" if v >= dikkat else "a"
    return "n" if v <= normal else "d" if v <= dikkat else "a"


ui.hero(rows)  # Kalıbın yolculuğu: sayfanın en üstünde

c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
c1.markdown("## Genel Bakış")
lead = k30["lead"] if k30["lead"] is not None else k["lead"]
ozet = pd.DataFrame([
    ["Açık kalıp", k["acik"]], ["Termini geçen", k["gecikmis"]], ["Ort. tedarik süresi (gün)", f1(k["lead"])],
    ["Termine uyum %", k["termin_pct"]], ["İlk test OK %", k["ilk_test_pct"]], ["Numune NOK", k["nok"]],
    ["Eksik veri: Teknik Ofis ve Kalıphane (kalıp)", eo[eksik.TK]["kalip"]], ["Eksik veri: Kalite (kalıp)", eo[eksik.KA]["kalip"]]],
    columns=["Gösterge", "Değer"])
buf = io.BytesIO()
ozet.to_excel(buf, index=False, sheet_name="Genel Bakış")
c2.download_button("Excel özet indir", marka.excel_markala(buf.getvalue(), "Genel Bakış Özeti"), type="primary",
                   icon=":material/download:", file_name=f"Kalip_Ozet_{today:%Y-%m-%d}.xlsx", width="stretch",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.markdown("#### Ana göstergeler")
g = st.columns(4)
dl, iyi = fark(k30["lead"], konc["lead"], " gün")
g[0].markdown(ui.kp_kart("Tedarik süresi", d_lbl + " gelen", f1(k30["lead"]), "gün", dl, iyi,
                         f"{k30['lead_n']} kalıp · önceki 3 ay: {f1(konc['lead'])} gün", seviye(k30["lead"], 21, 28, False)), unsafe_allow_html=True)
dl, iyi = fark(k30["termin_pct"], konc["termin_pct"], " puan", ters=True)
g[1].markdown(ui.kp_kart("Termine uyum", d_lbl + " gelen", "–" if k30["termin_pct"] is None else k30["termin_pct"], "%", dl, iyi,
                         f"{k30['termin_n']} kalıp · önceki 3 ay: %{konc['termin_pct'] if konc['termin_pct'] is not None else '–'}",
                         seviye(k30["termin_pct"], 80, 60)), unsafe_allow_html=True)
dl, iyi = fark(q30["ilk_test_pct"], qonc["ilk_test_pct"], " puan", ters=True)
g[2].markdown(ui.kp_kart("İlk test OK", d_lbl + " test", "–" if q30["ilk_test_pct"] is None else q30["ilk_test_pct"], "%", dl, iyi,
                         f"{q30['ilk_test_n']} kalıp · önceki 3 ay: %{qonc['ilk_test_pct'] if qonc['ilk_test_pct'] is not None else '–'}",
                         seviye(q30["ilk_test_pct"], 85, 70)), unsafe_allow_html=True)
yasli = sum(1 for r in rows if r.get("durum") != "HAZIR" and r.get("to_tarih") and (today - r["to_tarih"]).days > 30)
g[3].markdown(ui.kp_kart("Açık kalıp", "Bugün itibarıyla", k["acik"], "kalıp", f"{k['gecikmis']} termin geçti" if k["gecikmis"] else "",
                         False, f"30 günden eski: {yasli} kalıp", "a" if k["gecikmis"] else "d" if yasli else "n"),
              unsafe_allow_html=True)

st.markdown("#### Bölümler")
bekleyen_ka = sum(1 for r in rows if (r.get("gelis") or r.get("durum") != "BİTMEDİ") and r.get("numune") != "OK")
toplam_kritik = sum(v["kritik"] for v in eo.values())
bolumler = [
    ("Teknik Ofis ve Kalıphane", "Gelmeyen kalıp", f"{k['bitmedi']}", "kalıp", f"Eksik veri: {eo[eksik.TK]['kalip']} kalıp",
     "a" if eo[eksik.TK]["kritik"] else "d" if eo[eksik.TK]["kalip"] else "n", "🛠️", "views/teknik_kalip.py"),
    ("Kalite", "Sonuç bekleyen", f"{bekleyen_ka}", "kalıp", f"NOK: {k['nok']} · eksik: {eo[eksik.KA]['kalip']}",
     "a" if eo[eksik.KA]["kritik"] else "d" if eo[eksik.KA]["kalip"] or k["nok"] else "n", "🔍", "views/kalite.py"),
    ("Uyarılar", "Eksik veri", f"{sum(v['kalip'] for v in eo.values())}", "kalıp", f"{toplam_kritik} kritik uyarı",
     "a" if toplam_kritik else "n", "⚠️", "views/uyarilar.py"),
    ("KPI Panosu", "İlk test OK", "–" if k["ilk_test_pct"] is None else f"%{k['ilk_test_pct']}", "", f"{k['ilk_test_n']} sonuçlanan kalıp",
     seviye(k["ilk_test_pct"], 85, 70), "📊", "views/rapor.py"),
    ("Pres Bazında", "Pres girilen kalıp", f"{sum(1 for r in rows if r.get('pres'))}", "kalıp", "Ortak kalıplar dahil",
     "d" if not any(r.get("pres") for r in rows) else "n", "🏭", "views/pres_rapor.py"),
    ("Çap ve Paket Boyu", "Ebatı bilinen", f"{sum(1 for r in rows if kpi.parse_ebat(r.get('ebat')))}", "kalıp",
     f"Ebatı boş: {sum(1 for r in rows if not kpi.parse_ebat(r.get('ebat')))}", "d", "📐", "views/ebat_rapor.py"),
]
for i in range(0, len(bolumler), 3):
    cs = st.columns(3)
    for c, (bas, don, val, bir, alt, dur, ik, sayfa) in zip(cs, bolumler[i:i + 3]):
        c.markdown(ui.kp_kart(bas, don, val, bir, "", None, alt, dur, ik), unsafe_allow_html=True)
        c.page_link(sayfa, label="Aç", icon=":material/arrow_forward:")

with st.expander("Bölüm linkleri"):
    st.caption("Her bölüme kendi linkini gönderin. Uygulama adresinin sonuna aşağıdaki yolu ekleyin.")
    st.table({"Bölüm": ["Teknik Ofis ve Kalıphane", "Kalite", "Uyarılar", "KPI Panosu"],
              "Link sonu": ["/teknik-ofis", "/kalite", "/uyarilar", "/rapor"]})
