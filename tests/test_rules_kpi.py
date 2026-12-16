import json
import sys

import pytest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import kpi  # noqa: E402
import rules  # noqa: E402

D = date.fromisoformat
TODAY = D("2026-12-16")


def seed():
    rows = json.loads((ROOT / "data" / "seed.json").read_text(encoding="utf-8"))
    for r in rows:
        for f in ["onay", "to_tarih", "termin", "gelis", "numune_termin"]:
            r[f] = D(r[f]) if r.get(f) else None
        r["testler"] = [{"tarih": D(t["tarih"]), "sonuc": "", "not": ""} for t in r["testler"]]
    return rows


def test_to_valid():
    v = {"kod": "A01150", "musteri": "MUSTERI A", "neden": "YENİ KALIP", "firma": "FIRMA B", "ebat": "260X160X2",
         "to_tarih": D("2026-12-15"), "termin": D("2026-12-30"), "onay": None}
    assert rules.validate_to(v, set(), False, TODAY) == {}


def test_to_errors():
    v = {"kod": "B123", "musteri": "", "neden": "YENİ KALIP", "firma": "FIRMA B", "ebat": "260*160",
         "to_tarih": D("2026-12-20"), "termin": None, "onay": None}
    e = rules.validate_to(v, set(), False, TODAY)
    assert set(e) == {"kod", "musteri", "ebat", "to_tarih", "termin"}
    assert "kod" in rules.validate_to({**v, "kod": "A01150"}, {"A01150"}, False, TODAY)


def test_musteri_kalibi_firma_optional():
    v = {"kod": "A01150", "musteri": "MUSTERI C", "neden": "MÜŞTERİ KALIBI", "firma": "", "ebat": "",
         "to_tarih": D("2026-12-15"), "termin": None, "onay": None}
    assert rules.validate_to(v, set(), False, TODAY) == {}


def test_kh_rules():
    r = {"to_tarih": D("2026-12-01")}
    assert "gelis" in rules.validate_kh({"gelis": D("2026-11-30"), "durum": "TEST"}, r, TODAY)
    assert "gelis" in rules.validate_kh({"gelis": None, "durum": "HAZIR"}, r, TODAY)
    assert "durum" in rules.validate_kh({"gelis": D("2026-12-05"), "durum": "BİTMEDİ"}, r, TODAY)
    assert rules.validate_kh({"gelis": D("2026-12-05"), "durum": "TEST"}, r, TODAY) == {}


def test_ts_rules():
    r = {"gelis": D("2026-12-05"), "to_tarih": D("2026-12-01")}
    t = lambda d, s="": {"tarih": D(d), "sonuc": s, "not": ""}
    assert "t0" in rules.validate_ts({"testler": [t("2026-12-04")]}, r, TODAY)
    assert "t1" in rules.validate_ts({"testler": [t("2026-12-08"), t("2026-12-07")]}, r, TODAY)
    assert "numune" in rules.validate_ts({"testler": [], "numune": "OK"}, r, TODAY)
    assert "numune" in rules.validate_ts({"testler": [t("2026-12-08", "DÜZELTME")], "numune": "OK"}, r, TODAY)
    assert "nok_neden" in rules.validate_ts({"testler": [t("2026-12-08")], "numune": "NOK"}, r, TODAY)
    assert rules.validate_ts({"testler": [t("2026-12-08", "OK")], "numune": "OK"}, r, TODAY) == {}
    assert "testler" in rules.validate_ts({"testler": [t("2026-12-08")]}, {"gelis": None}, TODAY)


def test_next_durum():
    assert rules.next_durum("TEST", "OK", 2) == "HAZIR"
    assert rules.next_durum("HAZIR", "", 1) == "TEST"
    assert rules.next_durum("BİTMEDİ", "", 0) == "BİTMEDİ"


@pytest.mark.skipif(not (ROOT / "data" / "seed.json").exists(), reason="seed.json repoda yok (müşteri verisi)")
def test_kpi_matches_excel_analysis():
    k = kpi.calc(seed(), TODAY)
    assert k["n"] == 100 and k["hazir"] == 52 and k["bitmedi"] == 45 and k["test"] == 3
    assert k["lead_n"] == 24 and round(k["lead"], 1) == 19.3
    assert k["termin_n"] == 7 and k["termin_pct"] == 29  # 2 / 7 terminli geliş zamanında
    assert k["gecikmis"] == 0  # A01099 HAZIR göründüğü için gecikmiş sayılmaz
    assert k["nok"] == 2
    assert k["ilk_test_n"] == 47 and k["ilk_test_pct"] == 81


def test_kpi_synthetic():
    t = lambda d: {"tarih": D(d), "sonuc": "", "not": ""}
    rows = [
        {"durum": "HAZIR", "to_tarih": D("2026-11-01"), "gelis": D("2026-11-21"), "termin": D("2026-11-20"),
         "numune": "OK", "testler": [t("2026-11-22")], "firma": "X", "neden": "YENİ KALIP", "ebat": "260X160X1"},
        {"durum": "HAZIR", "to_tarih": D("2026-11-01"), "gelis": D("2026-11-11"), "termin": D("2026-11-15"),
         "numune": "OK", "testler": [t("2026-11-12"), t("2026-11-14")], "firma": "X", "neden": "YENİ KALIP"},
        {"durum": "BİTMEDİ", "to_tarih": D("2026-12-01"), "gelis": None, "termin": D("2026-12-10"),
         "numune": None, "testler": [], "firma": "Y", "neden": "YENİ KALIP"},
    ]
    k = kpi.calc(rows, TODAY)
    assert k["lead"] == 15 and k["termin_pct"] == 50 and k["gecikmis"] == 1
    assert k["ilk_test_pct"] == 50 and k["test_per_onay"] == 1.5 and k["acik"] == 1


def test_parse_ebat_ve_ozet():
    assert kpi.parse_ebat("260X160X2") == (260, 160, 2)
    assert kpi.parse_ebat("200 x 50 x 2") == (200, 50, 2)
    assert kpi.parse_ebat("") is None and kpi.parse_ebat("ABC") is None
    rows = [{"kod": "A1", "ebat": "260X160X2", "durum": "HAZIR", "testler": []},
            {"kod": "A2", "ebat": "260X160X1", "durum": "BİTMEDİ", "testler": []},
            {"kod": "A3", "ebat": None, "durum": "BİTMEDİ", "testler": []}]
    o = kpi.ebat_ozet(rows, lambda r: (kpi.parse_ebat(r.get("ebat")) or (None,))[0])
    assert [(x["grup"], x["adet"]) for x in o] == [(260, 2), (None, 1)]


def test_pres_ortak_cift_sayilmaz():
    ayir = lambda v: [x.strip() for x in str(v or "").split(",") if x.strip()]
    rows = [{"kod": "A1", "pres": "Pres 6, Pres 8", "durum": "HAZIR", "testler": []},
            {"kod": "A2", "pres": "Pres 6", "durum": "BİTMEDİ", "testler": []},
            {"kod": "A3", "pres": None, "durum": "BİTMEDİ", "testler": []}]
    o = {x["grup"]: x for x in kpi.pres_ozet(rows, ayir)}
    assert o["Pres 6"]["adet"] == 2 and o["Pres 8"]["adet"] == 1 and o["Pres 6"]["ortak"] == 1
    assert o["(pres girilmemiş)"]["adet"] == 1
    assert o["TOPLAM (tekil kalıp)"]["adet"] == 3


def test_test_sayisi_sinirsiz():
    from datetime import date, timedelta
    import rules
    g = date(2026, 11, 1)
    tests = [{"tarih": g + timedelta(days=i + 1), "sonuc": "NOK", "not": ""} for i in range(9)]
    e = rules.validate_ts({"testler": tests, "numune": "NOK", "nok_neden": "x"}, {"gelis": g}, today=date(2026, 12, 16))
    assert "testler" not in e
