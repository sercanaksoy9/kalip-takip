"""Kalıphane Excel girişi: 'YENİ KALIP RAPORU.xlsx' ile aynı sütunlar, aynı sıra, tablo halinde.

NO → NUMUNE TERMİN TARİHİ arası Teknik Ofis ve Kalıphane tarafından girilir. TEST ve NUMUNE DURUMU
Kalite'nin alanlarıdır; tabloda Excel'deki yerinde salt okunur görünür.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

import pandas as pd
import streamlit as st

import presler
import rules
import storage
import ui

# Excel başlığı -> veri alanı (Excel sırası)
KOLON = [("NO", "no"), ("KALIP ONAY TARİHİ", "onay"), ("TEKNİK OFİS İŞLEM TARİHİ", "to_tarih"), ("MÜŞTERİ", "musteri"),
         ("KALIP KODU", "kod"), ("YAPAN FİRMA", "firma"), ("YAPILIŞ NEDENİ", "neden"), ("KALIP EBATI", "ebat"),
         ("BOLSTER", "bolster"), ("KALIP DURUMU", "durum"), ("KALIP TERMİNİ", "termin"), ("GELİŞ TARİHİ", "gelis"),
         ("NUMUNE TERMİN TARİHİ", "numune_termin")]
TARIH = {"onay", "to_tarih", "termin", "gelis", "numune_termin"}
METIN_BUYUK = {"musteri", "kod", "firma", "bolster"}
KALITE = [f"TEST {i}" for i in range(1, 7)] + ["NUMUNE DURUMU"]


def _df(L: list[dict]) -> pd.DataFrame:
    out = []
    for r in L:
        o = {b: r.get(f) for b, f in KOLON}
        o["PRES"] = r.get("pres") or ""
        T = r.get("testler") or []
        for i in range(6):
            o[f"TEST {i + 1}"] = T[i]["tarih"] if i < len(T) else None
        o["NUMUNE DURUMU"] = r.get("numune") or ""
        out.append(o)
    cols = [b for b, _ in KOLON] + ["PRES"] + KALITE
    df = pd.DataFrame(out, columns=cols)
    for b, f in KOLON:  # datetime64: boş hücre "None" değil boş görünür
        if f in TARIH:
            df[b] = pd.to_datetime(df[b])
    for c in KALITE[:-1]:
        df[c] = pd.to_datetime(df[c])
    df["NO"] = pd.to_numeric(df["NO"], errors="coerce").astype("Int64")
    for b, f in KOLON:
        if f not in TARIH and f != "no":
            df[b] = df[b].fillna("").astype(str)
    df["PRES"] = df["PRES"].fillna("")
    return df


def _deger(f: str, v):
    if v is None or v is pd.NaT or (not isinstance(v, (list, str)) and pd.isna(v)):
        return None
    if f in TARIH:
        if isinstance(v, datetime):
            return v.date()
        return v if isinstance(v, date) else pd.to_datetime(v).date()
    if f == "no":
        return int(v)
    v = str(v).strip()
    if f in METIN_BUYUK:
        v = v.upper()
    if f == "ebat":
        v = rules.norm_ebat(v)
    return v or None


def _satir(row: pd.Series) -> dict:
    return {f: _deger(f, row.get(b)) for b, f in KOLON}


def _kontrol(v: dict, eski: dict | None, kodlar: set[str], today: date) -> list[str]:
    """Eski kayıtta yalnızca değişen alanlar denetlenir (geçmiş eksikler kaydı engellemesin); yeni satırda hepsi."""
    yeni = eski is None
    e = rules.validate_to({**v, "kod": v.get("kod") or ""}, kodlar if yeni else set(), editing=not yeni, today=today)
    if not v.get("firma"):
        e.pop("firma", None)  # firma kalıp dışarı gidince girilir
    e.pop("termin", None) if not v.get("firma") else None
    k = rules.validate_kh({"gelis": v.get("gelis"), "durum": v.get("durum") or "BİTMEDİ"}, {"to_tarih": v.get("to_tarih")},
                          today=today)
    e.update(k)
    if v.get("numune_termin") and v.get("gelis") and v["numune_termin"] < v["gelis"]:
        e["numune_termin"] = "Numune termini geliş tarihinden önce olamaz"
    if not yeni:
        degisen = {f for f in v if v.get(f) != eski.get(f)}
        e = {f: m for f, m in e.items() if f in degisen or (f == "durum" and "gelis" in degisen)
             or (f == "gelis" and "durum" in degisen)}
    ad = {f: b for b, f in KOLON}
    return [f"{ad.get(f, f)}: {m}" for f, m in e.items()]


def degisiklikler(df, yeni_df, durum: dict, rows: list[dict], today: date):
    """Tablodaki düzenlemeleri kayda çevirir: (güncellenen [(kod, alanlar)], yeni [(kod, kayıt)], hatalar)."""
    by = {r["kod"]: r for r in rows}
    kodlar = set(by)
    hatalar, guncel, yeniler = [], [], []
    for pos, deg in durum.get("edited_rows", {}).items():
        eski = by[df.iloc[int(pos)]["KALIP KODU"]]
        v = _satir(yeni_df.iloc[int(pos)])
        if v["kod"] != eski["kod"]:
            hatalar.append(f"{eski['kod']}: KALIP KODU değiştirilemez (yeni kalıp için alttaki boş satırı kullanın)")
            continue
        v["pres"] = _deger("pres", yeni_df.iloc[int(pos)].get("PRES"))
        v.pop("no", None)
        h = _kontrol(v, eski, kodlar, today)
        if h:
            hatalar += [f"{eski['kod']} · {m}" for m in h]
        else:
            fark = {k: x for k, x in v.items() if k != "kod" and x != eski.get(k) and not (x is None and not eski.get(k))}
            if fark:
                guncel.append((eski["kod"], fark))
    for i in range(len(df), len(yeni_df)):
        row = yeni_df.iloc[i]
        if row.drop(labels=["NO"] + [c for c in VIS if c in row.index]).isna().all() or all(str(x).strip() in ("", "None", "nan", "NaT") for x in row.drop(labels=["NO"] + [c for c in VIS if c in row.index])):
            continue
        v = _satir(row)
        v["pres"] = _deger("pres", row.get("PRES"))
        v["durum"] = v.get("durum") or "BİTMEDİ"
        if not v.get("to_tarih"):
            v["to_tarih"] = today
        h = _kontrol(v, None, kodlar | {k for k, _ in yeniler}, today)
        if h:
            hatalar += [f"Yeni satır {v.get('kod') or '(kodsuz)'} · {m}" for m in h]
        else:
            yeniler.append((v["kod"], v))
    return guncel, yeniler, hatalar


ASAMA_AD = {1: "📄 Kayıt", 2: "🏭 Firmada", 3: "🅰️ ALBOND", 4: "🧪 Test", 5: "✅ Onay"}
VIS = ["İLERLEME", "AŞAMA", "UYARI"]  # salt okunur görsel sütunlar (kayda girmez)
KISA = {"KALIP ONAY TARİHİ": "ONAY", "TEKNİK OFİS İŞLEM TARİHİ": "TO İŞLEM", "MÜŞTERİ": "MÜŞTERİ",
        "KALIP KODU": "KALIP KODU", "YAPAN FİRMA": "FİRMA", "YAPILIŞ NEDENİ": "NEDEN", "KALIP EBATI": "EBAT",
        "BOLSTER": "BOLSTER", "KALIP DURUMU": "DURUM", "KALIP TERMİNİ": "TERMİN", "GELİŞ TARİHİ": "GELİŞ",
        "NUMUNE TERMİN TARİHİ": "NUMUNE TERMİN"}
XL_CSS = """<style>
.xl-kpi{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px;margin:2px 0 10px}
.xl-kpi div{background:#fff;border:1px solid #e5e9f0;border-left:4px solid var(--c);border-radius:8px;padding:4px 10px;display:flex;align-items:baseline;gap:8px}
.xl-kpi b{font-size:19px;font-weight:600;color:var(--c);line-height:1.3}
.xl-kpi span{font-size:12px;color:#556b82}
[data-testid=stDataFrame] [role=columnheader]{font-weight:700}
.xl-sheet{display:flex;align-items:center;gap:10px;background:#fff;border:1px solid #1f3a5f;border-bottom:0;
 border-top:4px solid #1f3a5f;padding:7px 12px;margin:0;font-size:13px;color:#1f3a5f}
.st-key-xl_tablo [data-testid=stMarkdownContainer]{margin-bottom:0!important}
.xl-sheet b{letter-spacing:.04em}.xl-sheet span:last-child{color:#556b82;margin-left:auto}
.xl-ico{background:#1f3a5f;color:#fff;font-size:12px;border-radius:3px;padding:0 5px}
.st-key-xl_tablo [data-testid=stDataFrame]>div,.st-key-xl_tablo [data-testid=stDataFrameResizable]{border-radius:0!important;border:1px solid #1f3a5f!important;
 box-shadow:0 2px 6px rgb(15 40 80/.10)}
</style>"""


def _uyari(r: dict, today: date, n_eks: int) -> str:
    t = r.get("termin")
    if t and not r.get("gelis") and r.get("durum") != "HAZIR" and t < today:
        return f"⏰ {(today - t).days} gün geçti"
    if n_eks:
        return f"✎ {n_eks} eksik"
    return ""


def ekran(rows: list[dict], store, kisi: str, bolum: str) -> None:
    import eksik
    today = date.today()
    st.markdown(XL_CSS, unsafe_allow_html=True)
    A = {r["kod"]: ui.asama(r) for r in rows}
    E: dict[str, int] = {}
    for e in eksik.tum(rows, today, eksik.TK):
        if e.seviye != eksik.BILGI:
            E[e.kod] = E.get(e.kod, 0) + 1
    gec = lambda r: bool(r.get("termin") and not r.get("gelis") and r.get("durum") != "HAZIR" and r["termin"] < today)
    acik = [r for r in rows if A[r["kod"]] < 5]
    sayi = {"Açık": len(acik), "Kayıtta": sum(A[r["kod"]] == 1 for r in rows), "Firmada": sum(A[r["kod"]] == 2 for r in rows),
            "ALBOND'da": sum(A[r["kod"]] in (3, 4) for r in rows), "Termini geçen": sum(gec(r) for r in rows),
            "Eksikli": sum(1 for r in acik if E.get(r["kod"])), "Tümü": len(rows)}
    renk = {"Açık": "#0a3d7a", "Kayıtta": "#6a7d93", "Firmada": "#e76500", "ALBOND'da": "#0064d9",
            "Termini geçen": "#bb0000", "Eksikli": "#a35a00"}
    st.markdown('<div class="xl-kpi">' + "".join(
        f'<div style="--c:{renk[k]}"><b>{sayi[k]}</b><span>{ui.esc(k)}</span></div>' for k in renk) + "</div>",
        unsafe_allow_html=True)

    # --- Filtre ve arama
    secenek = list(sayi)
    f = st.segmented_control("Gösterim", secenek, default="Açık", 
                             label_visibility="collapsed", key="xl_filtre") or "Açık"
    c1, c2, c3, c4, c5, c6 = st.columns([3, 2, 2, 2, 1.4, 0.6], vertical_alignment="center")
    q = c1.text_input("Ara", placeholder="🔍 Kod, müşteri, firma, ebat", key="xl_ara", label_visibility="collapsed")
    uniq = lambda alan: sorted({str(r.get(alan)) for r in rows if r.get(alan)})
    f_firma = c2.multiselect("Firma", uniq("firma"), placeholder="Firma: tümü", key="xl_ffirma", label_visibility="collapsed")
    f_mus = c3.multiselect("Müşteri", uniq("musteri"), placeholder="Müşteri: tümü", key="xl_fmus", label_visibility="collapsed")
    f_ned = c4.multiselect("Neden", rules.NEDENLER, placeholder="Neden: tümü", key="xl_fned", label_visibility="collapsed")
    f_pres = c5.selectbox("Pres", ["Tümü"] + presler.VARSAYILAN + ["Ortak", "Boş"], key="xl_fpres", label_visibility="collapsed",
                           format_func=lambda x: "Pres: tümü" if x == "Tümü" else f"Pres: {x}")
    with c6.popover("", icon=":material/help:", help="Nasıl girilir"):
        st.markdown("Excel raporuyla aynı sütunlar ve sıra (başlığın üstüne gelince tam Excel adı görünür). "
                    "Hücreye tıklayıp yazın, tarihte takvim açılır. Yeni kalıp için en alttaki boş satıra yazın. "
                    "**Kaydet**'e basınca işlenir ve Durum sekmesine yansır. Gri sütunlar (İLERLEME, AŞAMA, UYARI) salt okunur. "
                    "Test tarihleri ve numune OK/NOK onayı Kalite sekmesinde girilir.")

    kosul = {"Açık": lambda r: A[r["kod"]] < 5, "Kayıtta": lambda r: A[r["kod"]] == 1,
             "Firmada": lambda r: A[r["kod"]] == 2, "ALBOND'da": lambda r: A[r["kod"]] in (3, 4),
             "Termini geçen": gec, "Eksikli": lambda r: A[r["kod"]] < 5 and E.get(r["kod"]), "Tümü": lambda r: True}[f]
    L = [r for r in rows if kosul(r)]
    if q:
        Q = q.upper()
        L = [r for r in L if Q in f"{r['kod']} {r.get('musteri') or ''} {r.get('firma') or ''} {r.get('ebat') or ''}".upper()]
    if f_firma:
        L = [r for r in L if r.get("firma") in f_firma]
    if f_mus:
        L = [r for r in L if r.get("musteri") in f_mus]
    if f_ned:
        L = [r for r in L if r.get("neden") in f_ned]
    if f_pres != "Tümü":
        P = lambda r: [p.strip() for p in (r.get("pres") or "").split(",") if p.strip()]
        L = [r for r in L if (not P(r) if f_pres == "Boş" else len(P(r)) > 1 if f_pres == "Ortak" else f_pres in P(r))]
    L.sort(key=lambda r: (r.get("no") or 10**9))
    df = _df(L).drop(columns=KALITE)  # Test ve numune onayı Kalite sekmesinde girilir
    df.insert(0, "UYARI", [_uyari(r, today, E.get(r["kod"], 0)) for r in L])
    df.insert(0, "AŞAMA", [ASAMA_AD[A[r["kod"]]] for r in L])
    df.insert(0, "İLERLEME", [A[r["kod"]] for r in L])
    st.caption(f"{len(L)} kalıp listeleniyor" + (" · filtre uygulandı" if (q or f_firma or f_mus or f_ned or f_pres != "Tümü") else ""))
    surum = st.session_state.setdefault("xl_surum", 0)
    ed_key = "xl_ed_" + str(abs(hash((surum, f, q, tuple(f_firma), tuple(f_mus), tuple(f_ned), f_pres))))
    D = lambda b, **k: st.column_config.DateColumn(KISA[b], format="DD.MM.YY", help=b + (" · " + k.pop("h") if "h" in k else ""),
                                                  width=92, **k)
    T = lambda b, h="", **k: st.column_config.TextColumn(KISA[b], help=b + (" · " + h if h else ""), **k)
    cfg = {
        "İLERLEME": st.column_config.ProgressColumn("İLERLEME", min_value=0, max_value=5, format="%d/5", width=80,
                                                    pinned=True, help="Kayıt → Firmada → ALBOND → Test → Onay"),
        "AŞAMA": st.column_config.TextColumn("AŞAMA", disabled=True, width=105, pinned=True),
        "UYARI": st.column_config.TextColumn("UYARI", disabled=True, width=110, help="Termin aşımı veya bu bölümün eksik alanı"),
        "NO": st.column_config.NumberColumn("NO", disabled=True, help="Yeni satırda otomatik verilir", width=45),
        "KALIP ONAY TARİHİ": D("KALIP ONAY TARİHİ"),
        "TEKNİK OFİS İŞLEM TARİHİ": D("TEKNİK OFİS İŞLEM TARİHİ", h="Zorunlu"),
        "MÜŞTERİ": T("MÜŞTERİ", "Zorunlu", width=110),
        "KALIP KODU": T("KALIP KODU", "A01106 veya A00423-1. Kayıtlı kalıpta değiştirilemez.", width=95, pinned=True),
        "YAPAN FİRMA": T("YAPAN FİRMA", "Müşteri kalıbı değilse, kalıp dışarı gidince", width=100),
        "YAPILIŞ NEDENİ": st.column_config.SelectboxColumn("NEDEN", options=rules.NEDENLER, help="YAPILIŞ NEDENİ · Zorunlu", width=110),
        "KALIP EBATI": T("KALIP EBATI", "Çap X paket boyu X göz, ör. 260X160X2", width=90),
        "BOLSTER": T("BOLSTER", width=90),
        "KALIP DURUMU": st.column_config.SelectboxColumn("DURUM", options=rules.DURUMLAR, default="BİTMEDİ",
                                                         help="KALIP DURUMU", width=85),
        "KALIP TERMİNİ": D("KALIP TERMİNİ"),
        "GELİŞ TARİHİ": D("GELİŞ TARİHİ"),
        "NUMUNE TERMİN TARİHİ": D("NUMUNE TERMİN TARİHİ"),
        "PRES": st.column_config.SelectboxColumn("PRES", options=presler.liste(rows) + [", ".join(presler.VARSAYILAN)],
                                                 help="Ortak kalıpsa iki presli seçenek", width=80),
    }
    zebra = df.style.apply(lambda s: ["background-color:#f3f6fa" if i % 2 else "" for i in range(len(s))], axis=0)
    with st.container(key="xl_tablo", gap=None):
        st.markdown(f'<div class="xl-sheet"><span class="xl-ico">▦</span><b>YENİ KALIP RAPORU</b>'
                    f'<span>Teknik Ofis ve Kalıphane girişi · {len(df)} satır</span></div>', unsafe_allow_html=True)
        yeni_df = st.data_editor(zebra, key=ed_key, column_config=cfg, hide_index=True, num_rows="dynamic",
                                 width="stretch", row_height=30, height=min(30 * (len(df) + 3) + 8, 470),
                                 disabled=VIS)
    durum = st.session_state.get(ed_key, {})
    n_deg = len(durum.get("edited_rows", {})) + len([x for x in durum.get("added_rows", []) if any(x.values())])
    n_sil = len(durum.get("deleted_rows", []))
    s1, s2, s3 = st.columns([2, 2, 6], vertical_alignment="center")
    kaydet = s1.button(f"Kaydet ({n_deg})" if n_deg else "Kaydet", type="primary", icon=":material/save:",
                       disabled=not n_deg, width="stretch", key="xl_kaydet")
    if s2.button("Vazgeç", icon=":material/undo:", disabled=not (n_deg or n_sil), width="stretch", key="xl_vazgec"):
        st.session_state["xl_surum"] = surum + 1
        st.rerun()
    if n_sil:
        s3.warning("Satır silme bu ekrandan yapılmaz; silinen satırlar kaydedilmez.", icon=":material/info:")
    elif n_deg:
        s3.caption(f"{n_deg} satırda kaydedilmemiş değişiklik var.")
    if not kaydet:
        return

    guncel, yeniler, hatalar = degisiklikler(df, yeni_df, durum, rows, today)
    sonraki_no = max([r.get("no") or 0 for r in rows] + [0]) + 1
    if hatalar:
        st.error("**Kaydedilmedi, düzeltin:**\n\n" + "\n".join(f"- {m}" for m in hatalar[:25]))
        return
    now = datetime.now(timezone.utc).isoformat()
    for kod, fark in guncel:
        store.update(kod, {**fark, "to_by": kisi, "to_at": now, "kh_by": kisi, "kh_at": now})
        store.log(kod, bolum, kisi, {"islem": "excel giriş", **{k: (x.isoformat() if isinstance(x, date) else x)
                                                                 for k, x in fark.items()}})
    for j, (kod, v) in enumerate(yeniler):
        v = {k: x for k, x in v.items() if x is not None}
        store.insert({**v, "no": sonraki_no + j, "testler": [], "kaynak": "portal", "to_by": kisi, "to_at": now})
        store.log(kod, bolum, kisi, {"islem": "excel giriş · yeni kayıt",
                                     **{k: (x.isoformat() if isinstance(x, date) else x) for k, x in v.items()}})
    storage.refresh()
    st.session_state["xl_surum"] = surum + 1
    st.session_state["ilerlet_msg"] = (f"{len(guncel)} kalıp güncellendi" + (f", {len(yeniler)} yeni kalıp eklendi" if yeniler else "")
                                       if guncel or yeniler else "Değişiklik yok")
    st.rerun()
