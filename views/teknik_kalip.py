from pathlib import Path
import runpy

import streamlit as st

import storage
import ui

PARTS = Path(__file__).parent / "parts"
GORUNUM = {"Kalıp kaydı": "kayit.py", "Geliş ve durum": "gelis.py"}

store = storage.get_store()
ui.header("Teknik Ofis ve Kalıphane", store.mode)
kisi = ui.kisi_sidebar()
st.title("Teknik Ofis ve Kalıphane")
st.caption("Kalıp kaydını açın, ardından geliş tarihini ve kalıp durumunu işleyin. İkisi aynı ekranda.")
if not ui.gate("teknik-ofis", "Teknik Ofis ve Kalıphane"):
    st.stop()

st.session_state.setdefault("tk_view", "Kalıp kaydı")
secim = st.segmented_control("Görünüm", list(GORUNUM), key="tk_view", required=True, label_visibility="collapsed")
runpy.run_path(str(PARTS / GORUNUM[secim or "Kalıp kaydı"]), init_globals={"store": store, "kisi": kisi})
