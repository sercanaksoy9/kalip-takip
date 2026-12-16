from datetime import date

import streamlit as st

import eksik
import kpi
import storage
import ui

store = storage.get_store()
ui.header("Ana sayfa", store.mode)
ui.kisi_sidebar()
rows = storage.load_all()
k = kpi.calc(rows)
eo = eksik.ozet(rows)
today = date.today()

st.title("Yeni kalıp süreci, tek ekranda")
st.caption("Teknik ofis ve kalıphane kaydı açıp gelişi işler, kalite test ve numuneyi kapatır. "
           "Rapor her girişte güncellenir.")


def tile(title, sub, num, unit, page, tone=""):
    st.markdown(f'<div class="kt-tile {tone}"><div><b>{title}</b><small>{sub}</small></div>'
                f'<div class="num">{num}<span>{unit}</span></div></div>', unsafe_allow_html=True)
    st.page_link(page, label="Aç", icon=":material/arrow_forward:")


st.subheader("Veri girişi")
c = st.columns(3)
with c[0]:
    tile("Teknik Ofis ve Kalıphane", f"Kayıt, geliş, durum · eksik veri: {eo['Teknik Ofis ve Kalıphane']['kalip']} kalıp",
         k["bitmedi"], "gelmeyen kalıp", "views/teknik_kalip.py")
with c[1]:
    tile("Kalite", f"Test 1-6 ve numune · eksik veri: {eo['Kalite']['kalip']} kalıp",
         sum(1 for r in rows if (r.get("gelis") or r.get("durum") != "BİTMEDİ") and r.get("numune") != "OK"),
         "sonuç bekleyen", "views/kalite.py")
with c[2]:
    toplam_kritik = sum(v["kritik"] for v in eo.values())
    tile("Eksik veri uyarıları", "Bölüm bazında, doğrudan düzenlemeye gider",
         sum(v["kalip"] for v in eo.values()), f"kalıp · {toplam_kritik} kritik", "views/uyarilar.py",
         "neg" if toplam_kritik else "")

st.subheader("Raporlama")
c = st.columns(3)
with c[0]:
    tile("Kalıp KPI panosu", "Tedarik süresi, termin, ilk test",
         "–" if k["ilk_test_pct"] is None else f"%{k['ilk_test_pct']}", "ilk test OK", "views/rapor.py")
with c[1]:
    tile("Kalıp listesi", "Filtrele ve Excel'e aktar", k["n"], "kayıt", "views/liste.py")
with c[2]:
    tile("Termini geçen kalıplar", "Gelmedi, termin aşıldı", k["gecikmis"], "adet", "views/rapor.py",
         "neg" if k["gecikmis"] else "")

st.subheader("Bölüm linkleri")
st.caption("Her bölüme kendi linkini gönderin. Adres çubuğundaki uygulama adresinin sonuna aşağıdaki yolu ekleyin.")
st.table({"Bölüm": ["Teknik Ofis ve Kalıphane", "Kalite", "Uyarılar", "KPI panosu"],
          "Link sonu": ["/teknik-ofis", "/kalite", "/uyarilar", "/rapor"]})
if store.mode.startswith("Yerel"):
    st.warning("Deneme modundasınız: veriler yalnızca bu sunucuda tutuluyor. Canlı kullanım için "
               "Streamlit secrets'a Supabase bilgilerini girin (README).")
