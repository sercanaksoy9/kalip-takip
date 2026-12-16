"""Veri katmanı. Secrets'ta Supabase bilgisi varsa Supabase, yoksa yerel SQLite (deneme modu)."""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

import streamlit as st

DATE_FIELDS = ["onay", "to_tarih", "termin", "gelis", "numune_termin"]
TABLE, LOG = "kalip", "kalip_log"
HERE = Path(__file__).parent


def _to_date(v):
    if v in (None, ""):
        return None
    if isinstance(v, date):
        return v
    return date.fromisoformat(str(v)[:10])


def _decode(row: dict) -> dict:
    r = dict(row)
    for f in DATE_FIELDS:
        r[f] = _to_date(r.get(f))
    t = r.get("testler") or []
    if isinstance(t, str):
        t = json.loads(t)
    r["testler"] = [{"tarih": _to_date(x.get("tarih")), "sonuc": x.get("sonuc") or "", "not": x.get("not") or ""} for x in t]
    return r


def _encode(fields: dict) -> dict:
    out = {}
    for k, v in fields.items():
        if isinstance(v, date):
            out[k] = v.isoformat()
        elif k == "testler":
            out[k] = [{"tarih": x["tarih"].isoformat() if isinstance(x.get("tarih"), date) else x.get("tarih"),
                       "sonuc": x.get("sonuc") or "", "not": x.get("not") or ""} for x in v]
        elif v == "":
            out[k] = None
        else:
            out[k] = v
    return out


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SupabaseStore:
    mode = "Supabase"

    def __init__(self, url: str, key: str):
        from supabase import create_client
        self.c = create_client(url, key)

    def all(self) -> list[dict]:
        rows, start = [], 0
        while True:
            res = self.c.table(TABLE).select("*").order("no", nullsfirst=False).range(start, start + 999).execute()
            rows += res.data
            if len(res.data) < 1000:
                return [_decode(r) for r in rows]
            start += 1000

    def exists(self, kod: str) -> bool:
        return bool(self.c.table(TABLE).select("kod").eq("kod", kod).execute().data)

    def insert(self, row: dict) -> None:
        self.c.table(TABLE).insert(_encode(row)).execute()

    def update(self, kod: str, fields: dict) -> None:
        self.c.table(TABLE).update(_encode(fields)).eq("kod", kod).execute()

    def log(self, kod: str, bolum: str, kisi: str, degisiklik: dict) -> None:
        try:
            self.c.table(LOG).insert({"kod": kod, "bolum": bolum, "kisi": kisi,
                                      "degisiklik": _encode(degisiklik)}).execute()
        except Exception:
            pass

    def history(self, kod: str) -> list[dict]:
        return self.c.table(LOG).select("*").eq("kod", kod).order("at", desc=True).limit(50).execute().data


class SqliteStore:
    """Deneme modu: kalıcıdır ama yalnızca bu makinede. Canlı kullanım için Supabase'i bağlayın."""
    mode = "Yerel deneme (SQLite)"
    COLS = ["kod", "no", "onay", "to_tarih", "musteri", "firma", "neden", "ebat", "bolster", "termin", "durum", "gelis",
            "numune_termin", "testler", "numune", "nok_neden", "kh_not", "kaynak", "to_by", "to_at", "kh_by", "kh_at",
            "ts_by", "ts_at", "created_at", "updated_at"]

    def __init__(self, path: str):
        self.path = path
        fresh = not os.path.exists(path)
        with self._con() as c:
            c.execute(f"create table if not exists {TABLE} ({', '.join(self.COLS)}, primary key(kod))")
            c.execute(f"create table if not exists {LOG} (kod, bolum, kisi, degisiklik, at)")
        seed = HERE / "data" / "seed.json"
        if fresh and seed.exists():
            for r in json.loads(seed.read_text(encoding="utf-8")):
                self.insert(r)

    def _con(self):
        return sqlite3.connect(self.path)

    def all(self) -> list[dict]:
        with self._con() as c:
            c.row_factory = sqlite3.Row
            return [_decode(dict(r)) for r in c.execute(f"select * from {TABLE} order by coalesce(no, 1e9), created_at")]

    def exists(self, kod: str) -> bool:
        with self._con() as c:
            return c.execute(f"select 1 from {TABLE} where kod=?", (kod,)).fetchone() is not None

    def insert(self, row: dict) -> None:
        r = _encode(row)
        r.setdefault("created_at", _now())
        r["updated_at"] = _now()
        r["testler"] = json.dumps(r.get("testler") or [], ensure_ascii=False)
        keys = [k for k in r if k in self.COLS]
        with self._con() as c:
            c.execute(f"insert into {TABLE} ({','.join(keys)}) values ({','.join('?' * len(keys))})", [r[k] for k in keys])

    def update(self, kod: str, fields: dict) -> None:
        r = _encode(fields)
        r["updated_at"] = _now()
        if "testler" in r:
            r["testler"] = json.dumps(r["testler"], ensure_ascii=False)
        keys = [k for k in r if k in self.COLS]
        with self._con() as c:
            c.execute(f"update {TABLE} set {', '.join(k + '=?' for k in keys)} where kod=?", [r[k] for k in keys] + [kod])

    def log(self, kod: str, bolum: str, kisi: str, degisiklik: dict) -> None:
        with self._con() as c:
            c.execute(f"insert into {LOG} values (?,?,?,?,?)",
                      (kod, bolum, kisi, json.dumps(_encode(degisiklik), ensure_ascii=False), _now()))

    def history(self, kod: str) -> list[dict]:
        with self._con() as c:
            c.row_factory = sqlite3.Row
            return [dict(r) for r in c.execute(f"select * from {LOG} where kod=? order by at desc limit 50", (kod,))]


@st.cache_resource
def get_store():
    try:
        sb = st.secrets.get("supabase", {})
    except Exception:
        sb = {}
    if sb.get("url") and sb.get("key"):
        return SupabaseStore(sb["url"], sb["key"])
    (HERE / "data").mkdir(exist_ok=True)
    return SqliteStore(str(HERE / "data" / "local.db"))


@st.cache_data(ttl=20, show_spinner=False)
def load_all() -> list[dict]:
    return get_store().all()


def refresh() -> None:
    load_all.clear()
