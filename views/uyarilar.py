import pandas as pd
import streamlit as st

import eksik
import storage
import ui

store = storage.get_store()
ui.header("Uyarılar", store.mode)
ui.kisi_sidebar()
st.title("Eksik veri uyarıları")
st.caption("Her uyarı, alanı doldurması gereken bölüme atanır. Satırı seçip 'Düzenle' ile ilgili kayda gidin. "
           f"Eşikler: Test 1 için gelişten {eksik.ESIK['test_bekleme_gun']} gün, numune sonucu için son testten "
           f"{eksik.ESIK['numune_bekleme_gun']} gün, numune termini için gelişten {eksik.ESIK['numune_termin_gun']} gün.")

rows = storage.load_all()
by = {r["kod"]: r for r in rows}
o = eksik.ozet(rows)
c = st.columns(len(eksik.BOLUMLER))
for col, b in zip(c, eksik.BOLUMLER):
    col.markdown(f'<div class="kt-kpi"><small>{b}</small><div style="font-size:28px;font-weight:600">'
                 f'{o[b]["kalip"]} <span style="font-size:14px;color:#556b82">kalıp · {o[b]["kritik"]} kritik</span>'
                 f'</div></div>', unsafe_allow_html=True)

qp = st.query_params.get("bolum")
varsayilan = eksik.KA if qp == "kalite" else eksik.TK
f1, f2 = st.columns([3, 3])
bolum = f1.segmented_control("Bölüm", eksik.BOLUMLER, default=varsayilan, required=True, key="uy_bolum")
seviye = f2.segmented_control("Seviye", [eksik.KRITIK, eksik.UYARI, eksik.BILGI], selection_mode="multi",
                              default=[eksik.KRITIK, eksik.UYARI], key="uy_seviye")
L = [e for e in eksik.tum(rows, bolum=bolum) if e.seviye in (seviye or [])]

if not L:
    st.success("Seçili filtrede eksik veri yok.")
    st.stop()

sol, sag = st.columns([8, 4], gap="large")
with sol:
    df = pd.DataFrame([{"Seviye": e.seviye, "Kod": e.kod, "Müşteri": by[e.kod].get("musteri"),
                        "Eksik alan": e.alan, "Açıklama": e.mesaj} for e in L])
    ev = st.dataframe(ui.clean(df), hide_index=True, width="stretch", height=min(560, 40 + 35 * len(df)),
                      on_select="rerun", selection_mode="single-row", key=f"uy_tab_{bolum}")
    st.caption(f"{len(L)} uyarı · {len({e.kod for e in L})} kalıp")
    idx = ev.selection.rows
    if idx:
        kod = df.iloc[idx[0]]["Kod"]
        hedef = "views/kalite.py" if bolum == eksik.KA else "views/teknik_kalip.py"
        if st.button(f"{kod} kaydını düzenle", type="primary", icon=":material/edit:"):
            st.switch_page(hedef, query_params={"kod": kod})
with sag:
    st.subheader("Alan bazında")
    st.dataframe(df.groupby("Eksik alan").size().sort_values(ascending=False).rename("Adet").reset_index(),
                 hide_index=True, width="stretch")
