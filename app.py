import streamlit as st

st.set_page_config(page_title="Kalıp Takip Sistemi", page_icon="🗂️", layout="wide")

pages = {
    "Genel": [
        st.Page("views/home.py", title="Ana sayfa", default=True),
        st.Page("views/uyarilar.py", title="Uyarılar", url_path="uyarilar", icon=":material/warning:"),
    ],
    "Veri girişi": [
        st.Page("views/teknik_kalip.py", title="Teknik Ofis ve Kalıphane", url_path="teknik-ofis"),
        st.Page("views/kalite.py", title="Kalite", url_path="kalite"),
    ],
    "Raporlama": [
        st.Page("views/rapor.py", title="KPI panosu", url_path="rapor"),
        st.Page("views/pres_rapor.py", title="Pres bazında", url_path="pres"),
        st.Page("views/ebat_rapor.py", title="Çap ve paket boyu", url_path="cap-paket"),
        st.Page("views/liste.py", title="Kalıp listesi", url_path="liste"),
    ],
    # Eski linkler kırılmasın diye gizli yönlendirmeler
    "": [
        st.Page("views/eski_kaliphane.py", title="Kalıphane", url_path="kaliphane", visibility="hidden"),
        st.Page("views/eski_test_numune.py", title="Pres ve Kalite", url_path="test-numune", visibility="hidden"),
    ],
}
st.navigation(pages).run()
