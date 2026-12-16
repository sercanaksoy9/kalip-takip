"""KPI hesapları. Girdi: kalıp kayıtları (dict listesi, tarih alanları date veya None)."""
from __future__ import annotations

from datetime import date
from statistics import mean


def n_tests(r: dict) -> int:
    return len(r.get("testler") or [])


def is_late(r: dict, today: date | None = None) -> bool:
    today = today or date.today()
    return bool(r.get("termin") and not r.get("gelis") and r.get("durum") != "HAZIR" and r["termin"] < today)


def lead_days(r: dict):
    if r.get("gelis") and r.get("to_tarih"):
        return (r["gelis"] - r["to_tarih"]).days
    return None


def calc(rows: list[dict], today: date | None = None) -> dict:
    today = today or date.today()
    lead = [d for d in (lead_days(r) for r in rows) if d is not None]
    ter = [r for r in rows if r.get("termin") and r.get("gelis")]
    on_time = sum(1 for r in ter if r["gelis"] <= r["termin"])
    res = [r for r in rows if r.get("numune") in ("OK", "NOK") and n_tests(r) > 0]
    fp = sum(1 for r in res if r["numune"] == "OK" and n_tests(r) == 1)
    ok = [n_tests(r) for r in rows if r.get("numune") == "OK" and n_tests(r) > 0]
    pct = lambda a, b: round(100 * a / b) if b else None
    return {
        "n": len(rows),
        "acik": sum(1 for r in rows if r.get("durum") != "HAZIR"),
        "bitmedi": sum(1 for r in rows if r.get("durum") == "BİTMEDİ"),
        "test": sum(1 for r in rows if r.get("durum") == "TEST"),
        "hazir": sum(1 for r in rows if r.get("durum") == "HAZIR"),
        "lead": mean(lead) if lead else None,
        "lead_n": len(lead),
        "termin_pct": pct(on_time, len(ter)),
        "termin_n": len(ter),
        "gecikmis": sum(1 for r in rows if is_late(r, today)),
        "ilk_test_pct": pct(fp, len(res)),
        "ilk_test_n": len(res),
        "test_per_onay": mean(ok) if ok else None,
        "nok": sum(1 for r in rows if r.get("numune") == "NOK"),
    }


def data_quality(rows: list[dict]) -> list[tuple[str, int]]:
    return [
        ("Firma boş (müşteri kalıbı hariç)", sum(1 for r in rows if not r.get("firma") and r.get("neden") != "MÜŞTERİ KALIBI")),
        ("Ebat boş", sum(1 for r in rows if not r.get("ebat"))),
        ("TO tarihi boş", sum(1 for r in rows if not r.get("to_tarih"))),
        ("Termin boş (firma var)", sum(1 for r in rows if r.get("firma") and not r.get("termin"))),
        ("Gelmiş görünüyor ama geliş tarihi yok", sum(1 for r in rows if r.get("durum") != "BİTMEDİ" and not r.get("gelis"))),
        ("Numune OK ama test tarihi yok", sum(1 for r in rows if r.get("numune") == "OK" and not n_tests(r))),
    ]


def age_buckets(rows: list[dict], today: date | None = None) -> list[tuple[str, int]]:
    today = today or date.today()
    acik = [r for r in rows if r.get("durum") != "HAZIR"]
    out = []
    for label, a, b in [("0-7 gün", 0, 7), ("8-14 gün", 8, 14), ("15-30 gün", 15, 30), ("30+ gün", 31, 10**6)]:
        out.append((label, sum(1 for r in acik if r.get("to_tarih") and a <= (today - r["to_tarih"]).days <= b)))
    out.append(("Tarihsiz", sum(1 for r in acik if not r.get("to_tarih"))))
    return out


def parse_ebat(s):
    """'260X160X2' -> (çap 260, paket boyu 160, göz 2). Biçim dışıysa None."""
    import re
    m = re.match(r"^\s*(\d{3})\s*[xX×*]\s*(\d{2,3})\s*[xX×*]\s*(\d{1,2})\s*$", s or "")
    return tuple(int(x) for x in m.groups()) if m else None


def ebat_ozet(rows: list[dict], anahtar, today: date | None = None) -> list[dict]:
    """anahtar(r) -> grup adı. Her grup için kalıp sayısı ve süreç KPI'ları."""
    gruplar: dict = {}
    for r in rows:
        gruplar.setdefault(anahtar(r), []).append(r)
    out = []
    for g, L in sorted(gruplar.items(), key=lambda x: (x[0] is None, x[0])):
        k = calc(L, today)
        out.append({"grup": g, "adet": k["n"], "hazir": k["hazir"], "acik": k["acik"],
                    "lead": None if k["lead"] is None else round(k["lead"], 1), "lead_n": k["lead_n"],
                    "termin_pct": k["termin_pct"], "ilk_test_pct": k["ilk_test_pct"], "ilk_test_n": k["ilk_test_n"],
                    "test_per_onay": None if k["test_per_onay"] is None else round(k["test_per_onay"], 2),
                    "nok": k["nok"], "gecikmis": k["gecikmis"]})
    return out


def pres_ozet(rows: list[dict], ayir, today: date | None = None) -> list[dict]:
    """Ortak kalıp her presin satırında sayılır; toplam satırı her kalıbı bir kez sayar."""
    gruplar: dict = {}
    for r in rows:
        for p in (ayir(r.get("pres")) or ["(pres girilmemiş)"]):
            gruplar.setdefault(p, []).append(r)
    out = []
    for g, L in sorted(gruplar.items(), key=lambda x: (x[0].startswith("("), x[0])):
        k = calc(L, today)
        out.append({"grup": g, "adet": k["n"], "ortak": sum(1 for r in L if len(ayir(r.get("pres"))) > 1),
                    "acik": k["acik"], "lead": None if k["lead"] is None else round(k["lead"], 1),
                    "ilk_test_pct": k["ilk_test_pct"], "ilk_test_n": k["ilk_test_n"],
                    "test_per_onay": None if k["test_per_onay"] is None else round(k["test_per_onay"], 2),
                    "nok": k["nok"], "gecikmis": k["gecikmis"]})
    k = calc(rows, today)
    out.append({"grup": "TOPLAM (tekil kalıp)", "adet": k["n"],
                "ortak": sum(1 for r in rows if len(ayir(r.get("pres"))) > 1), "acik": k["acik"],
                "lead": None if k["lead"] is None else round(k["lead"], 1), "ilk_test_pct": k["ilk_test_pct"],
                "ilk_test_n": k["ilk_test_n"],
                "test_per_onay": None if k["test_per_onay"] is None else round(k["test_per_onay"], 2),
                "nok": k["nok"], "gecikmis": k["gecikmis"]})
    return out
