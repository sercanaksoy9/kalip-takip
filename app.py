import streamlit as st

st.set_page_config(page_title="Kalıp Takip Sistemi", page_icon="🗂️", layout="wide")

pages = {
    "Genel": [
        st.Page("views/home.py", title="Ana sayfa", default=True),
    ],
    "Veri girişi": [
        st.Page("views/teknik_ofis.py", title="Teknik Ofis", url_path="teknik-ofis"),
        st.Page("views/kaliphane.py", title="Kalıphane", url_path="kaliphane"),
        st.Page("views/pres_kalite.py", title="Pres ve Kalite", url_path="test-numune"),
    ],
    "Raporlama": [
        st.Page("views/rapor.py", title="KPI panosu", url_path="rapor"),
        st.Page("views/liste.py", title="Kalıp listesi", url_path="liste"),
    ],
}
st.navigation(pages).run()
