"""Doğrulama kuralları. Saf fonksiyonlar: her biri {alan: hata mesajı} sözlüğü döner."""
from __future__ import annotations

import re
from datetime import date

NEDENLER = ["YENİ KALIP", "YEDEK KALIP", "REVİZE", "MÜŞTERİ KALIBI", "KAPAK"]
DURUMLAR = ["BİTMEDİ", "TEST", "HAZIR"]
TEST_SONUC = ["", "OK", "DÜZELTME", "REVİZE", "HURDA"]

RX_KOD = re.compile(r"^A\d{5}(-\d{1,2})?$")
RX_EBAT = re.compile(r"^\d{3}X\d{2,3}X\d{1,2}$")


def _fmt(d: date | None) -> str:
    return d.strftime("%d.%m.%Y") if d else ""


def norm_ebat(s: str) -> str:
    return re.sub(r"[\s*xX×]+", "X", (s or "").strip().upper())


def validate_to(v: dict, existing_codes: set[str], editing: bool, today: date | None = None) -> dict:
    today = today or date.today()
    e: dict[str, str] = {}
    kod = v.get("kod") or ""
    if not kod:
        e["kod"] = "Kalıp kodu zorunlu"
    elif not RX_KOD.match(kod):
        e["kod"] = "Biçim: A + 5 rakam, gerekirse -1 (örn. A01106-1)"
    elif not editing and kod in existing_codes:
        e["kod"] = "Bu kod zaten kayıtlı"
    if not v.get("musteri"):
        e["musteri"] = "Müşteri zorunlu"
    if v.get("neden") not in NEDENLER:
        e["neden"] = "Yapılış nedeni seçin"
    if not v.get("firma") and v.get("neden") and v.get("neden") != "MÜŞTERİ KALIBI":
        e["firma"] = "Yapan firma zorunlu (müşteri kalıbı hariç)"
    if v.get("ebat") and not RX_EBAT.match(v["ebat"]):
        e["ebat"] = "Biçim: 260X160X2 (çap X boy X göz)"
    to = v.get("to_tarih")
    if not to:
        e["to_tarih"] = "Teknik ofis işlem tarihi zorunlu"
    elif to > today:
        e["to_tarih"] = "Gelecek tarih olamaz"
    if v.get("onay") and v["onay"] > today:
        e["onay"] = "Gelecek tarih olamaz"
    if v.get("firma") and not v.get("termin"):
        e["termin"] = "Firma verildiyse termin zorunlu"
    elif v.get("termin") and to and v["termin"] < to:
        e["termin"] = "Termin işlem tarihinden önce olamaz"
    return e


def validate_kh(v: dict, r: dict, today: date | None = None) -> dict:
    today = today or date.today()
    e: dict[str, str] = {}
    g, durum, to = v.get("gelis"), v.get("durum"), r.get("to_tarih")
    if g and g > today:
        e["gelis"] = "Gelecek tarih olamaz"
    elif g and to and g < to:
        e["gelis"] = f"Geliş, teknik ofis tarihinden ({_fmt(to)}) önce olamaz"
    if durum not in DURUMLAR:
        e["durum"] = "Durum seçin"
    elif durum != "BİTMEDİ" and not g:
        e["gelis"] = f"{durum} için geliş tarihi zorunlu"
    elif durum == "BİTMEDİ" and g:
        e["durum"] = "Geliş tarihi var: durum TEST veya HAZIR olmalı"
    return e


def validate_ts(v: dict, r: dict, today: date | None = None) -> dict:
    today = today or date.today()
    e: dict[str, str] = {}
    tests = v.get("testler") or []
    prev = r.get("gelis")
    if tests and not r.get("gelis"):
        e["testler"] = "Kalıphane geliş tarihini girmeden test girilemez"
    if len(tests) > 6:
        e["testler"] = "En fazla 6 test"
    for i, t in enumerate(tests):
        d = t.get("tarih")
        if not d:
            e[f"t{i}"] = f"Test {i+1}: tarih zorunlu"
        elif d > today:
            e[f"t{i}"] = f"Test {i+1}: gelecek tarih olamaz"
        elif prev and d < prev:
            e[f"t{i}"] = (f"Test {i+1}: önceki testten önce olamaz" if i
                          else f"Test 1: geliş tarihinden ({_fmt(prev)}) önce olamaz")
        if d:
            prev = d
    num = v.get("numune") or ""
    if num and not tests:
        e["numune"] = "Numune sonucu için en az bir test girin"
    elif num == "OK" and tests and tests[-1].get("sonuc") not in ("", "OK", None):
        e["numune"] = "Son test OK değil"
    if num == "NOK" and not (v.get("nok_neden") or "").strip():
        e["nok_neden"] = "NOK nedeni zorunlu"
    if v.get("numune_termin") and r.get("to_tarih") and v["numune_termin"] < r["to_tarih"]:
        e["numune_termin"] = "Teknik ofis tarihinden önce olamaz"
    return e


def next_durum(current: str, numune: str, n_tests: int) -> str:
    if numune == "OK":
        return "HAZIR"
    if n_tests:
        return "TEST"
    return current
