from datetime import date, datetime, timezone

import pandas as pd
import streamlit as st

import rules
import storage
import ui

store = storage.get_store()
ui.header("Kalite", store.mode)
kisi = ui.kisi_sidebar()
st.title("Kalite: test ve numune")
st.caption("Test 1-6 üretim tarihlerini sırayla girin, ardından numune durumunu OK veya NOK işaretleyin. "
           "Numune OK olunca kalıp durumu HAZIR olur.")
if not ui.gate("kalite", "Kalite"):
    st.stop()

rows = storage.load_all()
ui.eksik_banner("Kalite", rows)
sol, sag = st.columns([6, 6], gap="large")

with sol:
    f = st.segmented_control("Liste", ["Sonuç bekleyen", "NOK", "Tümü"], default="Sonuç bekleyen", label_visibility="collapsed")
    q = st.text_input("Ara", placeholder="Kod, müşteri", label_visibility="collapsed")
    if f == "NOK":
        L = [r for r in rows if r.get("numune") == "NOK"]
    elif f == "Tümü":
        L = list(rows)
    else:
        L = [r for r in rows if (r.get("gelis") or r.get("durum") != "BİTMEDİ") and r.get("numune") != "OK"]
    if q:
        L = [r for r in L if q.upper() in f"{r['kod']} {r.get('musteri') or ''}".upper()]
    L.sort(key=lambda r: r.get("gelis") or date.max)
    df = pd.DataFrame([{"Kod": r["kod"], "Müşteri": r.get("musteri"), "Firma": r.get("firma"), "Geliş": r.get("gelis"),
                        "Test": len(r["testler"]), "Son test": r["testler"][-1]["tarih"] if r["testler"] else None,
                        "Numune": r.get("numune") or "–",
                        "Pixera": f"✓ {r['rapor_n']}" if r.get("rapor_n") else "–"} for r in L])
    if df.empty:
        st.info("Sonuç bekleyen kalıp yok.")
        sel_kod = None
    else:
        ev = st.dataframe(ui.clean(df), hide_index=True, width="stretch", height=min(520, 40 + 35 * len(df)), on_select="rerun",
                          selection_mode="single-row", key=f"ts_tab_{f}")
        idx = ev.selection.rows
        sel_kod = df.iloc[idx[0]]["Kod"] if idx else None
    st.caption(f"{len(L)} kalıp · satıra tıklayarak seçin")

with sag:
    sel_kod = sel_kod or st.query_params.get("kod")
    r = next((x for x in rows if x["kod"] == sel_kod), None)
    if not r:
        st.subheader("Kalıp seçin")
        st.info("Soldaki listeden bir satır seçin.")
        st.stop()
    st.subheader(r["kod"])
    ui.obj_head(r)
    ui.kalip_eksikleri(r, "Kalite")
    if r.get("numune_termin"):
        st.caption(f"Numune termini: {ui.fmt(r['numune_termin'])} (Teknik Ofis ve Kalıphane girer)")
    if not r.get("gelis"):
        st.warning("Kalıphane geliş tarihi girilmemiş. Önce kalıphane kaydı tamamlanmalı.")
    eski = r["testler"] or []
    with st.form(f"ts_{r['kod']}"):
        st.markdown("**Test üretim tarihi**")
        st.caption("Test 1 zorunlu. Test 2-6 yalnızca numune OK çıkmadıysa girilir.")
        cols = st.columns(3)
        tarihler = []
        for i in range(6):
            d0 = eski[i]["tarih"] if i < len(eski) else None
            tarihler.append(cols[i % 3].date_input("Test 1 *" if i == 0 else f"Test {i + 1}", value=d0, format="DD.MM.YYYY", key=f"t{i}_{r['kod']}"))
        st.markdown("**Numune durumu**")
        opts = ["", "OK", "NOK"]
        numune = st.segmented_control("OK / NOK", opts[1:], default=r.get("numune") or None, key=f"num_{r['kod']}")
        nok_neden = st.text_area("NOK nedeni", value=r.get("nok_neden") or "", height=70,
                                 placeholder="NOK ise zorunlu. Örn. et kalınlığı tolerans dışı")
        ok = st.form_submit_button("Kaydet", type="primary")
    if ok:
        numune = numune or ""
        errs = {}
        if not tarihler[0]:
            errs["test1"] = "Test 1 tarihi zorunlu"
        son = max([i for i, d in enumerate(tarihler) if d] + [-1])
        if any(not tarihler[i] for i in range(son)):
            errs["sira"] = "Testleri sırayla girin (ör. Test 2 boşken Test 3 girilemez)"
        tests = []
        for i, d in enumerate(tarihler[:son + 1]):
            prev = eski[i] if i < len(eski) else {}
            tests.append({"tarih": d, "sonuc": prev.get("sonuc") or "", "not": prev.get("not") or ""})
        v = {"testler": tests, "numune": numune, "nok_neden": nok_neden.strip()}
        errs.update(rules.validate_ts(v, r))
        if not kisi:
            errs["kisi"] = "Soldaki menüden adınızı girin"
        if errs:
            ui.errors_box(errs)
        else:
            durum = rules.next_durum(r.get("durum") or "BİTMEDİ", numune, len(tests))
            store.update(r["kod"], {**v, "durum": durum, "ts_by": kisi, "ts_at": datetime.now(timezone.utc).isoformat()})
            store.log(r["kod"], "Kalite", kisi, {**v, "durum": durum})
            storage.refresh()
            st.success(f"{r['kod']} güncellendi, durum: {durum}")

    # ---- Pixera raporu (PDF)
    st.markdown("---")
    st.markdown("**Pixera raporu (PDF)**")
    try:
        mevcut = store.raporlar(r["kod"])
    except Exception as e:
        mevcut = []
        st.error(f"Raporlar okunamadı: {str(e)[:200]}")
    if mevcut:
        for x in mevcut:
            a, b, c = st.columns([6, 2, 2], vertical_alignment="center")
            a.markdown(f":material/picture_as_pdf: **{ui.esc(x.get('ad') or 'rapor.pdf')}**  \n"
                       f"<small>Test {x.get('test_no') or '–'} · {round((x.get('boyut') or 0) / 1024)} KB · "
                       f"{ui.esc(x.get('yukleyen') or '')} · {str(x.get('at') or '')[:16].replace('T', ' ')}</small>",
                       unsafe_allow_html=True)
            if b.button("Hazırla", key=f"pd_{x['id']}", help="Dosyayı indirmeye hazırla"):
                st.session_state[f"pdf_{x['id']}"] = store.rapor_indir(x["dosya"])
            if st.session_state.get(f"pdf_{x['id']}"):
                b.download_button("İndir", st.session_state[f"pdf_{x['id']}"], file_name=x.get("ad") or "pixera.pdf",
                                  mime="application/pdf", key=f"dl_{x['id']}")
            if c.button("Sil", key=f"rs_{x['id']}", icon=":material/delete:"):
                store.rapor_sil(x["id"], x["dosya"])
                store.log(r["kod"], "Kalite", kisi, {"pixera_silindi": x.get("ad")})
                storage.refresh()
                st.rerun()
    else:
        st.caption("Bu kalıba henüz Pixera raporu yüklenmedi.")
    with st.form(f"px_{r['kod']}", clear_on_submit=True):
        u1, u2 = st.columns([3, 1])
        dosya = u1.file_uploader(f"PDF yükle (en fazla {storage.RAPOR_MAX_MB} MB)", type=["pdf"], key=f"up_{r['kod']}")
        n_test = max(1, len(r["testler"] or []))
        test_no = u2.selectbox("Test no", list(range(1, 7)), index=n_test - 1)
        yukle = st.form_submit_button("Raporu yükle", icon=":material/upload:")
    if yukle:
        if not kisi:
            st.error("Soldaki menüden adınızı girin.")
        elif not dosya:
            st.error("PDF dosyası seçin.")
        else:
            data = dosya.getvalue()
            if not data.startswith(b"%PDF"):
                st.error("Dosya PDF değil.")
            elif len(data) > storage.RAPOR_MAX_MB * 1024 * 1024:
                st.error(f"Dosya {storage.RAPOR_MAX_MB} MB'tan büyük.")
            else:
                try:
                    store.rapor_ekle(r["kod"], test_no, dosya.name, data, kisi)
                    store.log(r["kod"], "Kalite", kisi, {"pixera_yuklendi": dosya.name, "test_no": test_no})
                    storage.refresh()
                    st.success(f"{dosya.name} yüklendi (Test {test_no}).")
                    st.rerun()
                except Exception as e:
                    st.error(f"Yüklenemedi: {str(e)[:300]}")
