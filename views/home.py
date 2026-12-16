from datetime import date

import streamlit as st

import kpi
import storage
import ui

store = storage.get_store()
ui.header("Ana sayfa", store.mode)
ui.kisi_sidebar()
rows = storage.load_all()
k = kpi.calc(rows)
today = date.today()

st.title("Yeni kalıp süreci, tek ekranda")
st.caption("Teknik ofis kaydı açar, kalıphane gelişi işler, pres ve kalite test ile numuneyi kapatır. "
           "Rapor her girişte güncellenir.")


def tile(title, sub, num, unit, page, tone=""):
    st.markdown(f'<div class="kt-tile {tone}"><div><b>{title}</b><small>{sub}</small></div>'
                f'<div class="num">{num}<span>{unit}</span></div></div>', unsafe_allow_html=True)
    st.page_link(page, label="Aç", icon=":material/arrow_forward:")


st.subheader("Veri girişi")
c = st.columns(3)
with c[0]:
    tile("Yeni kalıp kaydı", "Teknik Ofis",
         sum(1 for r in rows if r.get("to_tarih") and r["to_tarih"].strftime("%Y-%m") == today.strftime("%Y-%m")),
         "bu ay", "views/teknik_ofis.py")
with c[1]:
    tile("Kalıp geliş ve durum", "Kalıphane", k["bitmedi"], "bekleyen", "views/kaliphane.py")
with c[2]:
    tile("Test ve numune onayı", "Pres ve Kalite",
         sum(1 for r in rows if (r.get("gelis") or r.get("durum") != "BİTMEDİ") and r.get("numune") != "OK"),
         "bekleyen", "views/pres_kalite.py")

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
st.table({"Bölüm": ["Teknik Ofis", "Kalıphane", "Pres ve Kalite", "KPI panosu"],
          "Link sonu": ["/teknik-ofis", "/kaliphane", "/test-numune", "/rapor"]})
if store.mode.startswith("Yerel"):
    st.warning("Deneme modundasınız: veriler yalnızca bu sunucuda tutuluyor. Canlı kullanım için "
               "Streamlit secrets'a Supabase bilgilerini girin (README).")
