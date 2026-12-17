"""Kalıphane Excel girişi: 'YENİ KALIP RAPORU.xlsx' ile aynı sütunlar, aynı sıra, tablo halinde.

NO → NUMUNE TERMİN TARİHİ arası Teknik Ofis ve Kalıphane tarafından girilir. TEST 1-6 ve NUMUNE DURUMU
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
        if row.drop(labels=["NO"]).isna().all() or all(str(x).strip() in ("", "None", "nan", "NaT") for x in row.drop(labels=["NO"])):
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


def ekran(rows: list[dict], store, kisi: str, bolum: str) -> None:
    today = date.today()
    st.caption("Excel raporuyla aynı sütunlar ve sıra. Hücreye tıklayıp yazın, tarih hücrelerinde takvim açılır. "
               "Yeni kalıp için tablonun en altındaki boş satıra yazın. Değişiklikler **Kaydet**'e basınca işlenir. "
               "Gri sütunlar (TEST 1-6, NUMUNE DURUMU) Kalite'nin, burada sadece görünür.")
    a, b, c = st.columns([4, 4, 3], vertical_alignment="center")
    with a:
        f = st.segmented_control("Gösterim", ["Açık kalıplar", "Tümü"], default="Açık kalıplar",
                                 label_visibility="collapsed", key="xl_filtre")
    q = b.text_input("Ara", placeholder="Kod, müşteri, firma", label_visibility="collapsed", key="xl_ara")
    L = [r for r in rows if f == "Tümü" or r.get("durum") != "HAZIR"]
    if q:
        L = [r for r in L if q.upper() in f"{r['kod']} {r.get('musteri') or ''} {r.get('firma') or ''}".upper()]
    L.sort(key=lambda r: (r.get("no") or 10**9))
    df = _df(L)
    surum = st.session_state.setdefault("xl_surum", 0)
    ed_key = f"xl_ed_{surum}_{f}_{q}"
    cfg = {
        "NO": st.column_config.NumberColumn("NO", disabled=True, help="Yeni satırda otomatik verilir", width=50),
        "KALIP ONAY TARİHİ": st.column_config.DateColumn(format="DD.MM.YYYY", width=135),
        "TEKNİK OFİS İŞLEM TARİHİ": st.column_config.DateColumn(format="DD.MM.YYYY", help="Zorunlu", width=135),
        "MÜŞTERİ": st.column_config.TextColumn(help="Zorunlu"),
        "KALIP KODU": st.column_config.TextColumn(help="A01106 veya A00423-1. Kayıtlı kalıpta değiştirilemez."),
        "YAPAN FİRMA": st.column_config.TextColumn(help="Müşteri kalıbı değilse, kalıp dışarı gidince"),
        "YAPILIŞ NEDENİ": st.column_config.SelectboxColumn(options=rules.NEDENLER, help="Zorunlu"),
        "KALIP EBATI": st.column_config.TextColumn(help="Çap X paket boyu X göz, ör. 260X160X2"),
        "KALIP DURUMU": st.column_config.SelectboxColumn(options=rules.DURUMLAR, default="BİTMEDİ"),
        "KALIP TERMİNİ": st.column_config.DateColumn(format="DD.MM.YYYY", width=135),
        "GELİŞ TARİHİ": st.column_config.DateColumn(format="DD.MM.YYYY", width=135),
        "NUMUNE TERMİN TARİHİ": st.column_config.DateColumn(format="DD.MM.YYYY", width=135),
        "PRES": st.column_config.SelectboxColumn(options=presler.liste(rows) + [", ".join(presler.VARSAYILAN)],
                                                 help="Ortak kalıpsa iki presli seçenek"),
        **{t: st.column_config.DateColumn(format="DD.MM.YYYY", disabled=True, width=90) for t in KALITE[:-1]},
        "NUMUNE DURUMU": st.column_config.TextColumn("NUMUNE DURUMU (OK / NOK)", disabled=True),
    }
    st.markdown("<style>[data-testid=stDataFrame] [role=columnheader]{font-weight:700}</style>", unsafe_allow_html=True)
    yeni_df = st.data_editor(df, key=ed_key, column_config=cfg, hide_index=True, num_rows="dynamic",
                             width="stretch", height=min(38 * (len(df) + 3), 640))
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
