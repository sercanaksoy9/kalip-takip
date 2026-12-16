from datetime import date

import eksik

T = date(2026, 12, 16)


def base(**kw):
    r = {"kod": "A01000", "to_tarih": date(2026, 12, 1), "onay": date(2026, 11, 30), "musteri": "X", "firma": "F",
         "neden": "YENİ KALIP", "ebat": "260X160X2", "pres": "Pres 6", "termin": date(2026, 12, 20), "durum": "BİTMEDİ",
         "gelis": None, "numune_termin": None, "testler": [], "numune": None, "nok_neden": None}
    r.update(kw)
    return r


def alanlar(r, bolum=None):
    return {(e.bolum, e.alan) for e in eksik.kontrol(r, T) if bolum in (None, e.bolum)}


def test_tam_kayit_uyari_yok():
    assert alanlar(base()) == set()


def test_termin_gecti_gelis_yok_kalıphaneye():
    a = eksik.kontrol(base(termin=date(2026, 12, 10)), T)
    assert any(e.bolum == eksik.TK and e.alan == "Geliş tarihi" and e.seviye == eksik.KRITIK for e in a)


def test_firma_var_termin_yok():
    assert (eksik.TK, "Kalıp termini") in alanlar(base(termin=None))


def test_musteri_kalibi_firma_istemez():
    assert (eksik.TK, "Yapan firma") not in alanlar(base(firma=None, neden="MÜŞTERİ KALIBI", termin=None))


def test_gelis_var_test_yok_esik():
    assert (eksik.KA, "Test 1") not in alanlar(base(gelis=date(2026, 12, 15), durum="TEST", numune_termin=T))
    assert (eksik.KA, "Test 1") in alanlar(base(gelis=date(2026, 12, 10), durum="TEST", numune_termin=T))


def test_son_testten_sonra_numune_yok():
    r = base(gelis=date(2026, 12, 2), durum="TEST", numune_termin=date(2026, 12, 30),
             testler=[{"tarih": date(2026, 12, 3)}])
    assert (eksik.KA, "Numune durumu") in alanlar(r)


def test_nok_neden_ve_ozet():
    r = base(gelis=date(2026, 12, 2), durum="TEST", numune_termin=date(2026, 12, 30), numune="NOK",
             testler=[{"tarih": date(2026, 12, 3)}])
    assert (eksik.KA, "NOK nedeni") in alanlar(r)
    o = eksik.ozet([r, base()], T)
    assert o[eksik.KA]["kalip"] == 1 and o[eksik.TK]["kalip"] == 0


def test_pres_bos_uyarisi():
    assert (eksik.TK, "Pres") in alanlar(base(pres=None))
    assert (eksik.TK, "Pres") not in alanlar(base(pres=None, durum="HAZIR", gelis=date(2026, 12, 5),
                                                   numune_termin=T, numune="OK", testler=[{"tarih": T}]))


def test_pixera_uyarisi_sadece_portal_kayitlarinda():
    r = base(gelis=date(2026, 12, 2), durum="HAZIR", numune_termin=date(2026, 12, 30), numune="OK",
             testler=[{"tarih": date(2026, 12, 3)}], rapor_n=0, ts_at="2026-12-16T10:00:00Z")
    assert (eksik.KA, "Pixera raporu") in alanlar(r)
    assert (eksik.KA, "Pixera raporu") not in alanlar({**r, "rapor_n": 1})
    assert (eksik.KA, "Pixera raporu") not in alanlar({**r, "ts_at": None})
