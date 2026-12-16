import streamlit as st

st.set_page_config(page_title="Kalıp Takip Raporları", page_icon="🗂️", layout="wide")

pages = {
    "Genel": [
        st.Page("views/home.py", title="Ana Sayfa", icon=":material/home:", default=True),
        st.Page("views/uyarilar.py", title="Uyarılar", url_path="uyarilar", icon=":material/warning:"),
    ],
    "Veri Girişi": [
        st.Page("views/teknik_kalip.py", title="Teknik Ofis ve Kalıphane", icon=":material/precision_manufacturing:", url_path="teknik-ofis"),
        st.Page("views/kalite.py", title="Kalite", icon=":material/verified:", url_path="kalite"),
    ],
    "Raporlama": [
        st.Page("views/rapor.py", title="KPI Panosu", icon=":material/monitoring:", url_path="rapor"),
        st.Page("views/pres_rapor.py", title="Pres Bazında", icon=":material/factory:", url_path="pres"),
        st.Page("views/ebat_rapor.py", title="Çap ve Paket Boyu", icon=":material/straighten:", url_path="cap-paket"),
        st.Page("views/liste.py", title="Kalıp Listesi", icon=":material/table_view:", url_path="liste"),
    ],
    # Eski linkler kırılmasın diye gizli yönlendirmeler
    "": [
        st.Page("views/eski_kaliphane.py", title="Kalıphane", url_path="kaliphane", visibility="hidden"),
        st.Page("views/eski_test_numune.py", title="Pres ve Kalite", url_path="test-numune", visibility="hidden"),
    ],
}
st.navigation(pages).run()
