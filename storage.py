"""Veri katmanı. Secrets'ta Supabase bilgisi varsa Supabase, yoksa yerel SQLite (deneme modu)."""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

import streamlit as st

DATE_FIELDS = ["onay", "to_tarih", "gonderim", "termin", "gelis", "numune_termin"]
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
    r["testler"] = [{"tarih": _to_date(x.get("tarih")), "sonuc": x.get("sonuc") or "", "not": x.get("not") or "",
                     "pres": x.get("pres") or ""} for x in t]
    return r


def _encode(fields: dict) -> dict:
    out = {}
    for k, v in fields.items():
        if isinstance(v, date):
            out[k] = v.isoformat()
        elif k == "testler":
            out[k] = [{"tarih": x["tarih"].isoformat() if isinstance(x.get("tarih"), date) else x.get("tarih"),
                       "sonuc": x.get("sonuc") or "", "not": x.get("not") or "", "pres": x.get("pres") or ""} for x in v]
        elif v == "":
            out[k] = None
        else:
            out[k] = v
    return out


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


TRANSIENT = ("pgrst002", "schema cache", "503", "502", "504", "timeout", "timed out",
             "connection reset", "remoteprotocolerror", "temporarily")


def _retry(fn, tries: int = 3, wait: float = 1.5):
    """Geçici Supabase hatalarında (PGRST002, 5xx, zaman aşımı) birkaç kez yeniden dener."""
    import time
    for i in range(tries):
        try:
            return fn()
        except Exception as e:
            if i == tries - 1 or not any(t in str(e).lower() for t in TRANSIENT):
                raise
            time.sleep(wait * (i + 1))


RAPOR, BUCKET = "kalip_rapor", "pixera"
RAPOR_MAX_MB = 10


def rapor_yolu(kod: str, test_no) -> str:
    import uuid
    return f"{kod}/test{test_no or 0}_{datetime.now(timezone.utc):%Y%m%d%H%M%S}_{uuid.uuid4().hex[:6]}.pdf"


class SupabaseStore:
    mode = "Supabase"

    def __init__(self, url: str, key: str):
        from supabase import create_client
        from supabase.lib.client_options import SyncClientOptions
        opts = SyncClientOptions(postgrest_client_timeout=15, postgrest_client_retry=False,
                                 auto_refresh_token=False, persist_session=False)
        self.c = create_client(url, key, options=opts)

    def all(self) -> list[dict]:
        rows, start = [], 0
        while True:
            res = _retry(lambda: self.c.table(TABLE).select("*").order("no", nullsfirst=False)
                         .range(start, start + 999).execute())
            rows += res.data
            if len(res.data) < 1000:
                break
            start += 1000
        sayi = self.rapor_sayilari()
        out = [_decode(r) for r in rows]
        for r in out:
            r["rapor_n"] = sayi.get(r["kod"], 0)
        return out

    # --- Pixera raporları (Supabase Storage, private bucket)
    def rapor_sayilari(self) -> dict:
        try:
            data = _retry(lambda: self.c.table(RAPOR).select("kod").limit(10000).execute()).data
        except Exception:
            return {}
        out: dict = {}
        for d in data:
            out[d["kod"]] = out.get(d["kod"], 0) + 1
        return out

    def raporlar(self, kod: str) -> list[dict]:
        return _retry(lambda: self.c.table(RAPOR).select("*").eq("kod", kod).order("at", desc=True).execute()).data

    def rapor_ekle(self, kod: str, test_no, ad: str, data: bytes, kisi: str) -> None:
        yol = rapor_yolu(kod, test_no)
        _retry(lambda: self.c.storage.from_(BUCKET).upload(yol, data, {"content-type": "application/pdf"}))
        _retry(lambda: self.c.table(RAPOR).insert({"kod": kod, "test_no": test_no, "dosya": yol, "ad": ad,
                                                   "boyut": len(data), "yukleyen": kisi}).execute())

    def rapor_indir(self, yol: str) -> bytes:
        return _retry(lambda: self.c.storage.from_(BUCKET).download(yol))

    def rapor_sil(self, rid: int, yol: str) -> None:
        _retry(lambda: self.c.storage.from_(BUCKET).remove([yol]))
        _retry(lambda: self.c.table(RAPOR).delete().eq("id", rid).execute())

    def exists(self, kod: str) -> bool:
        return bool(_retry(lambda: self.c.table(TABLE).select("kod").eq("kod", kod).execute()).data)

    def insert(self, row: dict) -> None:
        _retry(lambda: self.c.table(TABLE).insert(_encode(row)).execute())

    def update(self, kod: str, fields: dict) -> None:
        _retry(lambda: self.c.table(TABLE).update(_encode(fields)).eq("kod", kod).execute())

    def log(self, kod: str, bolum: str, kisi: str, degisiklik: dict) -> None:
        try:
            self.c.table(LOG).insert({"kod": kod, "bolum": bolum, "kisi": kisi,
                                      "degisiklik": _encode(degisiklik)}).execute()
        except Exception:
            pass

    def history(self, kod: str) -> list[dict]:
        return _retry(lambda: self.c.table(LOG).select("*").eq("kod", kod).order("at", desc=True)
                      .limit(50).execute()).data


class SqliteStore:
    """Deneme modu: kalıcıdır ama yalnızca bu makinede. Canlı kullanım için Supabase'i bağlayın."""
    mode = "Yerel deneme (SQLite)"
    problem = ""
    COLS = ["kod", "no", "onay", "to_tarih", "musteri", "firma", "neden", "ebat", "bolster", "pres", "gonderim", "termin", "durum", "gelis",
            "numune_termin", "testler", "numune", "nok_neden", "kh_not", "kaynak", "to_by", "to_at", "kh_by", "kh_at",
            "ts_by", "ts_at", "created_at", "updated_at"]

    def __init__(self, path: str):
        self.path = path
        fresh = not os.path.exists(path)
        with self._con() as c:
            c.execute(f"create table if not exists {TABLE} ({', '.join(self.COLS)}, primary key(kod))")
            c.execute(f"create table if not exists {LOG} (kod, bolum, kisi, degisiklik, at)")
            c.execute(f"create table if not exists {RAPOR} (id integer primary key autoincrement, kod, tur, test_no, "
                      f"dosya, ad, boyut, yukleyen, at)")
            have = {r[1] for r in c.execute(f"pragma table_info({TABLE})")}
            for col in self.COLS:
                if col not in have:
                    c.execute(f"alter table {TABLE} add column {col}")
        seed = HERE / "data" / "seed.json"
        if fresh and seed.exists():
            for r in json.loads(seed.read_text(encoding="utf-8")):
                self.insert(r)

    def _con(self):
        return sqlite3.connect(self.path)

    def all(self) -> list[dict]:
        with self._con() as c:
            c.row_factory = sqlite3.Row
            out = [_decode(dict(r)) for r in c.execute(f"select * from {TABLE} order by coalesce(no, 1e9), created_at")]
        sayi = self.rapor_sayilari()
        for r in out:
            r["rapor_n"] = sayi.get(r["kod"], 0)
        return out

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

    def _rdir(self):
        d = Path(self.path).parent / "pixera"
        d.mkdir(exist_ok=True)
        return d

    def rapor_sayilari(self) -> dict:
        with self._con() as c:
            return dict(c.execute(f"select kod, count(*) from {RAPOR} group by kod").fetchall())

    def raporlar(self, kod: str) -> list[dict]:
        with self._con() as c:
            c.row_factory = sqlite3.Row
            return [dict(r) for r in c.execute(f"select * from {RAPOR} where kod=? order by at desc", (kod,))]

    def rapor_ekle(self, kod: str, test_no, ad: str, data: bytes, kisi: str) -> None:
        yol = rapor_yolu(kod, test_no)
        f = self._rdir() / yol.replace("/", "__")
        f.write_bytes(data)
        with self._con() as c:
            c.execute(f"insert into {RAPOR} (kod, tur, test_no, dosya, ad, boyut, yukleyen, at) values (?,?,?,?,?,?,?,?)",
                      (kod, "pixera", test_no, yol, ad, len(data), kisi, _now()))

    def rapor_indir(self, yol: str) -> bytes:
        return (self._rdir() / yol.replace("/", "__")).read_bytes()

    def rapor_sil(self, rid: int, yol: str) -> None:
        (self._rdir() / yol.replace("/", "__")).unlink(missing_ok=True)
        with self._con() as c:
            c.execute(f"delete from {RAPOR} where id=?", (rid,))

    def history(self, kod: str) -> list[dict]:
        with self._con() as c:
            c.row_factory = sqlite3.Row
            return [dict(r) for r in c.execute(f"select * from {LOG} where kod=? order by at desc limit 50", (kod,))]


def _read_secrets() -> tuple[str, str, str]:
    """(url, key, sorun). Hem [supabase] bölümünü hem düz SUPABASE_URL / SUPABASE_KEY anahtarlarını kabul eder."""
    try:
        sec = st.secrets
        keys = list(sec.keys())
    except Exception as e:  # secrets.toml yok ya da TOML biçimi bozuk
        msg = str(e)
        if "No secrets" in msg or "not found" in msg.lower():
            return "", "", "Secrets tanımlı değil (Streamlit > App settings > Secrets boş)."
        return "", "", f"Secrets okunamadı, TOML biçimi bozuk olabilir: {msg[:200]}"
    sb = {}
    for name in ("supabase", "SUPABASE", "connections.supabase"):
        if name in keys:
            sb = {str(k).lower(): v for k, v in dict(sec[name]).items()}
            break
    url = str(sb.get("url") or sec.get("SUPABASE_URL", "") or "").strip()
    key = str(sb.get("key") or sb.get("service_role") or sec.get("SUPABASE_KEY", "") or "").strip()
    if not sb and not url and not key:
        return "", "", ("Secrets'ta [supabase] bölümü bulunamadı. Bulunan anahtarlar: "
                        + (", ".join(map(str, keys)) or "yok") + ".")
    if not url:
        return "", "", "Secrets'ta supabase url eksik."
    if not key:
        return "", "", "Secrets'ta supabase key eksik."
    if not url.startswith("https://") or ".supabase.co" not in url:
        return "", "", f"Supabase url biçimi hatalı: {url[:60]} (https://xxxx.supabase.co olmalı)."
    if key.startswith("sb_publishable_") or '"role":"anon"' in _jwt_payload(key):
        return "", "", ("Girilen anahtar herkese açık (publishable/anon) anahtar; tablolar RLS ile kapalı olduğu için okunamaz. "
                         "service_role ya da sb_secret_ anahtarı girin.")
    return url, key, ""


def _jwt_payload(key: str) -> str:
    try:
        import base64
        part = key.split(".")[1]
        return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)).decode().replace(" ", "")
    except Exception:
        return ""


def get_store():
    """Secrets değişince (ör. sonradan girilince) önbellek kendiliğinden yenilenir."""
    import hashlib
    url, key, problem = _read_secrets()
    fp = hashlib.sha256(f"{url}|{key}|{problem}".encode()).hexdigest()
    return _store(fp, url, key, problem)


@st.cache_resource(show_spinner=False)
def _store(fp: str, url: str, key: str, problem: str):
    if url and key:
        try:
            store = SupabaseStore(url, key)
            _retry(lambda: store.c.table(TABLE).select("kod", count="exact").limit(1).execute())
            return store
        except Exception as e:
            msg = str(e)
            low = msg.lower()
            if "pgrst002" in low or "schema cache" in low:
                problem = ("Supabase Data API veritabanını okuyamıyor (PGRST002). Supabase panelinde "
                           "Integrations > Data API: 'Enable Data API' açık olmalı ve Exposed schemas listesinde "
                           "'public' bulunmalı. Ayarı kaydedip 1 dakika sonra 'Yeniden dene'ye basın.")
            elif "invalid api key" in low or "401" in low or "jwt" in low or "unauthorized" in low:
                problem = "Supabase anahtarı reddedildi (Invalid API key). Anahtarı yeniden kopyalayın; başında/sonunda boşluk olmasın."
            elif "does not exist" in low or "42p01" in low or "pgrst205" in low:
                problem = "Supabase'e bağlanıldı ama 'kalip' tablosu bulunamadı. URL doğru projeyi (yuda) gösteriyor mu?"
            elif "name or service not known" in low or "nodename" in low or "connecterror" in low or "getaddrinfo" in low:
                problem = "Supabase adresine ulaşılamadı. URL'yi kontrol edin."
            else:
                problem = f"Supabase bağlantı hatası: {msg[:300]}"
    (HERE / "data").mkdir(exist_ok=True)
    store = SqliteStore(str(HERE / "data" / "local.db"))
    store.problem = problem
    return store


@st.cache_data(ttl=300, show_spinner=False)
def _load(mode_fp: str) -> list[dict]:
    return get_store().all()


def load_all() -> list[dict]:
    s = get_store()
    try:
        with st.spinner("Veriler yükleniyor…"):
            return _load(f"{s.mode}|{id(s)}")
    except Exception as e:
        st.error(f"**Veriler okunamadı.** {str(e)[:300]}")
        if st.button("Yeniden dene", key="kt_load_retry"):
            refresh()
            st.rerun()
        st.stop()


@st.cache_data(ttl=300, show_spinner=False)
def _raporlar(mode_fp: str, kod: str) -> list[dict]:
    return get_store().raporlar(kod)


def raporlar(kod: str) -> list[dict]:
    """Açık kartın Pixera listesi; her tıklamada Supabase'e gitmesin diye önbellekte tutulur."""
    s = get_store()
    return _raporlar(f"{s.mode}|{id(s)}", kod)


def refresh() -> None:
    _load.clear()
    _raporlar.clear()
