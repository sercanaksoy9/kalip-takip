from datetime import date

import pandas as pd

import excel_giris as x

ROWS = [{"kod": "A01106", "no": 1, "musteri": "ASC", "neden": "YENİ KALIP", "to_tarih": date(2026, 11, 27),
         "firma": "ANLORA", "termin": date(2026, 12, 10), "durum": "BİTMEDİ", "testler": []},
        {"kod": "A01107", "no": 2, "musteri": "PLANTAS", "neden": "YENİ KALIP", "to_tarih": None, "durum": "BİTMEDİ",
         "testler": []}]
T = date(2026, 12, 17)


def _ed(df, edits=None, added=None):
    y = df.copy()
    for pos, d in (edits or {}).items():
        for k, v in d.items():
            y.at[pos, k] = v
    if added:
        y = pd.concat([y, pd.DataFrame(added)], ignore_index=True)
    return y, {"edited_rows": edits or {}, "added_rows": added or [], "deleted_rows": []}


def test_guncelle_ve_eski_eksik_engellemez():
    df = x._df(ROWS)
    y, d = _ed(df, {1: {"BOLSTER": "ortak bolster", "KALIP EBATI": "260 x 160 x 2"}})
    g, n, h = x.degisiklikler(df, y, d, ROWS, T)
    assert h == [] and n == []
    assert g == [("A01107", {"bolster": "ORTAK BOLSTER", "ebat": "260X160X2"})]


def test_gelis_durum_kontrol_ve_kod_degismez():
    df = x._df(ROWS)
    y, d = _ed(df, {0: {"GELİŞ TARİHİ": pd.Timestamp("2026-12-12")}, 1: {"KALIP KODU": "A09999"}})
    g, n, h = x.degisiklikler(df, y, d, ROWS, T)
    assert any("KALIP DURUMU" in m for m in h) and any("değiştirilemez" in m for m in h)


def test_yeni_satir():
    df = x._df(ROWS)
    y, d = _ed(df, added=[{"MÜŞTERİ": "alpro", "KALIP KODU": "a01200", "YAPILIŞ NEDENİ": "YENİ KALIP",
                           "TEKNİK OFİS İŞLEM TARİHİ": pd.Timestamp("2026-12-16"), "PRES": '8"'}])
    g, n, h = x.degisiklikler(df, y, d, ROWS, T)
    assert h == [] and n[0][0] == "A01200" and n[0][1]["musteri"] == "ALPRO" and n[0][1]["pres"] == '8"'
    y2, d2 = _ed(df, added=[{"MÜŞTERİ": "X", "KALIP KODU": "A01106", "YAPILIŞ NEDENİ": "YENİ KALIP"}])
    assert any("kayıtlı" in m for m in x.degisiklikler(df, y2, d2, ROWS, T)[2])
