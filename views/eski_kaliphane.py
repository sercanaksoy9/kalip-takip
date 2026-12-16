import streamlit as st

# Eski /kaliphane linki: birleşik sayfanın "Geliş ve durum" görünümüne yönlendirir.
st.session_state["tk_view"] = "Geliş ve durum"
st.switch_page("views/teknik_kalip.py")
