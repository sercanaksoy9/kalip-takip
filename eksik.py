"""Eksik veri uyarıları. Her kural bir bölüme aittir; uyarı o bölümün ekranında ve Uyarılar sayfasında görünür.

Eşikleri buradan değiştirin (gün).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

TK = "Teknik Ofis ve Kalıphane"
KA = "Kalite"
BOLUMLER = [TK, KA]

ESIK = {
    "test_bekleme_gun": 3,      # Geliş girildikten bu kadar gün sonra hâlâ Test 1 yoksa uyar
    "numune_bekleme_gun": 7,    # Son testten bu kadar gün sonra numune OK/NOK yoksa uyar
    "numune_termin_gun": 2,     # Geliş girildikten bu kadar gün sonra numune termini yoksa uyar
}

KRITIK, UYARI, BILGI = "Kritik", "Uyarı", "Bilgi"
SIRA = {KRITIK: 0, UYARI: 1, BILGI: 2}


@dataclass
class Eksik:
    kod: str
    bolum: str
    alan: str
    mesaj: str
    seviye: str


def _gun(a: date | None, b: date) -> int | None:
    return (b - a).days if a else None


def kontrol(r: dict, today: date | None = None) -> list[Eksik]:
    today = today or date.today()
    k, out = r["kod"], []

    def add(bolum, alan, mesaj, seviye=UYARI):
        out.append(Eksik(k, bolum, alan, mesaj, seviye))

    tests = r.get("testler") or []
    durum, gelis, termin = r.get("durum"), r.get("gelis"), r.get("termin")
    # --- Teknik Ofis ve Kalıphane
    if not r.get("to_tarih"):
        add(TK, "Teknik ofis işlem tarihi", "Teknik ofis işlem tarihi boş", KRITIK)
    if not r.get("onay"):
        add(TK, "Kalıp onay tarihi", "Kalıp onay tarihi boş", BILGI)
    if not r.get("firma") and r.get("neden") != "MÜŞTERİ KALIBI":
        add(TK, "Yapan firma", "Yapan firma boş (müşteri kalıbı değil)")
    if not r.get("ebat"):
        add(TK, "Kalıp ebatı", "Kalıp ebatı boş")
    if not r.get("pres") and durum != "HAZIR":
        add(TK, "Pres", "Kalıbın çalışacağı pres seçilmemiş")
    if r.get("firma") and not termin:
        add(TK, "Kalıp termini", "Firma var ama kalıp termini boş")
    if durum in ("TEST", "HAZIR") and not gelis:
        add(TK, "Geliş tarihi", f"Durum {durum} ama geliş tarihi boş", KRITIK)
    if not gelis and termin and termin < today and durum == "BİTMEDİ":
        add(TK, "Geliş tarihi", f"Termin {(today - termin).days} gün geçti, geliş girilmedi", KRITIK)
    if gelis and not r.get("numune_termin") and (_gun(gelis, today) or 0) >= ESIK["numune_termin_gun"]:
        add(TK, "Numune termin tarihi", "Kalıp geldi ama numune termini boş")
    # --- Kalite
    if gelis and not tests and (_gun(gelis, today) or 0) >= ESIK["test_bekleme_gun"]:
        add(KA, "Test 1", f"Kalıp {_gun(gelis, today)} gün önce geldi, Test 1 tarihi yok")
    son = max((t["tarih"] for t in tests if t.get("tarih")), default=None)
    if tests and not r.get("numune") and (_gun(son, today) or 0) >= ESIK["numune_bekleme_gun"]:
        add(KA, "Numune durumu", f"Son test {_gun(son, today)} gün önce, numune OK/NOK girilmedi")
    nt = r.get("numune_termin")
    if nt and nt < today and not r.get("numune"):
        add(KA, "Numune durumu", f"Numune termini {(today - nt).days} gün geçti, sonuç yok", KRITIK)
    if r.get("numune") == "OK" and not tests:
        add(KA, "Test 1", "Numune OK ama test tarihi yok", KRITIK)
    if r.get("numune") == "OK" and r.get("ts_at") and not r.get("rapor_n"):
        add(KA, "Pixera raporu", "Numune OK ama Pixera raporu yüklenmemiş")
    if r.get("numune") == "NOK" and not (r.get("nok_neden") or "").strip():
        add(KA, "NOK nedeni", "Numune NOK ama neden yazılmamış")
    if durum == "HAZIR" and not r.get("numune"):
        add(KA, "Numune durumu", "Kalıp HAZIR ama numune durumu boş")
    return out


def tum(rows: list[dict], today: date | None = None, bolum: str | None = None) -> list[Eksik]:
    L = [e for r in rows for e in kontrol(r, today)]
    if bolum:
        L = [e for e in L if e.bolum == bolum]
    return sorted(L, key=lambda e: (SIRA[e.seviye], e.kod))


def ozet(rows: list[dict], today: date | None = None) -> dict:
    """bolum -> {"kalip": eksiği olan kalıp sayısı, "kritik": kritik uyarı sayısı, "toplam": uyarı sayısı}.
    Bilgi seviyesi sayılmaz, yalnızca Uyarılar ekranında listelenir."""
    L = [e for e in tum(rows, today) if e.seviye != BILGI]
    return {b: {"kalip": len({e.kod for e in L if e.bolum == b}),
                "kritik": sum(1 for e in L if e.bolum == b and e.seviye == KRITIK),
                "toplam": sum(1 for e in L if e.bolum == b)} for b in BOLUMLER}
