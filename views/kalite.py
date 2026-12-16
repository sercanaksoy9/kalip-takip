"""Kalite: kart listesi + Test ve Onay adımları, Pixera raporu."""
from datetime import date, datetime, timezone

import streamlit as st

import eksik as _eks
import ilerlet
import rules
import storage
import ui

store = storage.get_store()
kisi = "Kalite"  # kayıtlarda giren olarak bölüm adı tutulur
ui.header("Kalite", store.mode)
st.title("Kalite: test ve numune")
st.caption("Kalıbı kartından açın: Test adımında test tarihini, Onay adımında numune sonucunu (OK/NOK) girin. "
           "NOK çıkarsa sıradaki test eklenir. Kayıt, Firmada ve ALBOND adımlarını Teknik Ofis ve Kalıphane doldurur.")
if not ui.gate("kalite", "Kalite"):
    st.stop()

today = date.today()
rows = storage.load_all()
by = {r["kod"]: r for r in rows}
ui.eksik_banner("Kalite", rows)
if st.button("Verileri yenile", icon=":material/refresh:", type="tertiary",
             help="Liste 5 dakikada bir kendiliğinden yenilenir; başka bölümün girdiğini hemen görmek için basın."):
    storage.refresh()
    st.rerun()


@st.dialog("Detaylı düzenle: Test 1-6 ve numune", width="large")
def detay(r: dict):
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
        if errs:
            ui.errors_box(errs)
        else:
            durum = rules.next_durum(r.get("durum") or "BİTMEDİ", numune, len(tests))
            store.update(r["kod"], {**v, "durum": durum, "ts_by": kisi, "ts_at": datetime.now(timezone.utc).isoformat()})
            store.log(r["kod"], "Kalite", kisi, {**v, "durum": durum})
            storage.refresh()
            st.session_state["ilerlet_msg"] = f"{r['kod']} güncellendi, durum: {durum}"
            if durum == "HAZIR":
                st.session_state["ka_sel"] = None
            st.rerun()


def pixera(r: dict):
    st.markdown("**Pixera raporu (PDF)**")
    try:
        mevcut = storage.raporlar(r["kod"])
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
        if not dosya:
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


@st.fragment
def liste():
    """Kart listesi ayrı parça: Aç/Kapat, filtre ve sayfalama sadece bu bölümü yeniden çizer."""
    A = {r["kod"]: ui.asama(r) for r in rows}
    a, b = st.columns([6, 5], vertical_alignment="center")
    with a:
        f = st.segmented_control("Liste", ["Sonuç bekleyen", "NOK", "Gelmeyen", "Tamamlanan", "Tümü"], default="Sonuç bekleyen",
                                 label_visibility="collapsed", key="ka_filtre")
    q = b.text_input("Ara", placeholder="Kod, müşteri, firma", label_visibility="collapsed")
    F = {"NOK": lambda r: r.get("numune") == "NOK", "Gelmeyen": lambda r: A[r["kod"]] < 3,
         "Tamamlanan": lambda r: A[r["kod"]] == 5, "Tümü": lambda r: True}.get(f, lambda r: A[r["kod"]] in (3, 4))
    L = [r for r in rows if F(r)]
    if q:
        L = [r for r in L if q.upper() in f"{r['kod']} {r.get('musteri') or ''} {r.get('firma') or ''}".upper()]
    L.sort(key=lambda r: r.get("gelis") or date.max)

    qk = st.query_params.get("kod")
    if qk and st.session_state.get("ka_qk") != qk:
        st.session_state["ka_sel"], st.session_state["ka_qk"] = qk, qk
    sel = st.session_state.get("ka_sel")
    say = {i: sum(1 for x in A.values() if x == i) for i in range(1, 6)}
    st.caption(f"{len(L)} kalıp listeleniyor · Test bekleyen {say[3]} · Sonuç bekleyen {say[4]} · "
               f"NOK {sum(1 for r in rows if r.get('numune') == 'NOK')} · Tamamlanan {say[5]}")
    if sel in by and sel == st.session_state.get("ka_qk") and A[sel] < 5 and all(r["kod"] != sel for r in L):
        L = [by[sel]] + L
    if not sel and (m := st.session_state.pop("ilerlet_msg", None)):
        st.toast(m, icon="✅")

    st.markdown(ui.CARD_CSS, unsafe_allow_html=True)
    goster = st.session_state.get("ka_sel_n", 15)
    for r in L[:goster]:
        secili = r["kod"] == sel
        k1, k2 = st.columns([12, 2], vertical_alignment="center")
        n_eks = sum(1 for e in _eks.kontrol(r, today) if e.bolum == _eks.KA and e.seviye != _eks.BILGI)
        k1.markdown(ui.kalip_kart(r, today, secili, "tk", n_eks), unsafe_allow_html=True)
        if k2.button("Kapat" if secili else "Aç", key=f"ka_sel_{r['kod']}", type="primary" if secili else "secondary",
                     icon=":material/expand_less:" if secili else ":material/expand_more:", width="stretch"):
            st.session_state["ka_sel"] = None if secili else r["kod"]
            st.rerun(scope="fragment")
        if secili:
            ilerlet.panel(r, store, kisi, bolum="ka")
            if r.get("testler"):
                ui.test_zaman_cizelgesi(r)
            ui.kalip_eksikleri(r, "Kalite")
            if r.get("numune_termin"):
                st.caption(f"Numune termini: {ui.fmt(r['numune_termin'])}")
            with st.container(border=True):
                pixera(r)
            if st.button("Detaylı düzenle (Test 1-6, OK/NOK)", key=f"ka_det_{r['kod']}", icon=":material/tune:", type="tertiary"):
                detay(r)
    if len(L) > goster and st.button(f"Daha fazla göster ({len(L) - goster})", key="ka_more"):
        st.session_state["ka_sel_n"] = goster + 15
        st.rerun(scope="fragment")
    if not L:
        st.info("Bu filtrede kalıp yok.")


liste()
