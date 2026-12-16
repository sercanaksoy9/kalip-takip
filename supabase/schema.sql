-- Kalıp takip şeması (Supabase / Postgres)
create table if not exists public.kalip (
  kod text primary key check (kod ~ '^A[0-9]{5}(-[0-9]{1,2})?$'),
  no integer,
  onay date,
  to_tarih date,
  musteri text not null,
  firma text,
  neden text not null check (neden in ('YENİ KALIP','YEDEK KALIP','REVİZE','MÜŞTERİ KALIBI','KAPAK')),
  ebat text,
  bolster text,
  pres text,
  gonderim date,
  termin date,
  durum text not null default 'BİTMEDİ' check (durum in ('BİTMEDİ','TEST','HAZIR')),
  gelis date,
  numune_termin date,
  testler jsonb not null default '[]'::jsonb,
  numune text check (numune in ('OK','NOK') or numune is null),
  nok_neden text,
  kh_not text,
  kaynak text default 'portal',
  to_by text, to_at timestamptz,
  kh_by text, kh_at timestamptz,
  ts_by text, ts_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.kalip_log (
  id bigint generated always as identity primary key,
  kod text not null,
  bolum text not null,
  kisi text,
  degisiklik jsonb,
  at timestamptz not null default now()
);
alter table public.kalip enable row level security;
alter table public.kalip_log enable row level security;
create or replace function public.kalip_touch() returns trigger language plpgsql set search_path = '' as $$
begin new.updated_at = now(); return new; end $$;
drop trigger if exists kalip_touch on public.kalip;
create trigger kalip_touch before update on public.kalip for each row execute function public.kalip_touch();
