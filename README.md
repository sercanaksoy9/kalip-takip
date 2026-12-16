# Kalıp Takip Sistemi (Streamlit)

Yeni kalıp sürecinde üç bölümün veri girdiği, verinin Supabase'de (Postgres) kalıcı tutulduğu ve ortak KPI panosunda raporlandığı uygulama.

| Bölüm | Sayfa | Link sonu | Girdiği veri |
|---|---|---|---|
| Teknik Ofis | Teknik Ofis | `/teknik-ofis` | Kod, müşteri, neden, firma, ebat, bolster, onay / işlem / termin tarihi |
| Kalıphane | Kalıphane | `/kaliphane` | Geliş tarihi, kalıp durumu, bolster, not |
| Pres ve Kalite | Pres ve Kalite | `/test-numune` | Test 1-6 (tarih, sonuç, not), numune termini, numune OK/NOK, NOK nedeni |
| Yönetim | KPI panosu / Kalıp listesi | `/rapor`, `/liste` | Rapor ve Excel'e aktarma |

## Doğrulama kuralları (rules.py)
- Kod `A01106` veya `A00423-1` biçiminde olmalı ve benzersiz olmalı.
- Müşteri ve neden zorunlu. Firma, müşteri kalıbı dışında zorunlu. Firma varsa termin de zorunlu.
- Ebat `260X160X2` biçiminde olmalı. Tarihler gelecekte olamaz.
- Geliş tarihi teknik ofis tarihinden önce olamaz. TEST veya HAZIR durumu için geliş tarihi zorunlu.
- Testler sıralı olmalı ve ilk test gelişten önce olamaz. Kalıphane gelişi girmeden test girilemez.
- Numune OK için en az bir test gerekir ve son test OK olmalı. NOK için neden zorunlu.
- Durum kendiliğinden ilerler: test girilince TEST olur, numune OK olunca HAZIR olur.
- Her kayıtta giren kişi ve zaman saklanır. Her değişiklik `kalip_log` tablosuna yazılır.

## Veri
- Supabase projesi: `yuda`, tablolar `public.kalip` ve `public.kalip_log` (şema: `supabase/schema.sql`).
- RLS açık ve politika yok. Yalnızca sunucu tarafındaki service_role anahtarı okuyup yazabilir, tarayıcıdan doğrudan erişim yoktur.
- Excel'deki 100 kalıp Supabase'e aktarıldı (müşteri verisi repoya konmaz) (`kaynak = 'excel-import'`). Metin girilmiş "01.10.206" gibi tarihler 2026 olarak düzeltildi.
- Secrets girilmezse uygulama boş bir yerel SQLite deneme moduna geçer (`data/local.db`). Bu mod Streamlit Cloud'da kalıcı değildir.

## Yayınlama (Streamlit Community Cloud)
1. https://share.streamlit.io adresine **GitHub ile** giriş yapın (`sercanaksoy9`). Özel repoya erişim izni isterse onaylayın.
2. **Create app → Deploy a public app from GitHub** seçin:
   - Repository: `sercanaksoy9/kalip-takip`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL: örn. `yuda-kalip`
3. **Advanced settings → Python 3.12** seçin ve **Secrets** alanına `.streamlit/secrets.toml.example` içeriğini yapıştırın. `url` için Supabase → Project Settings → API → Project URL; `key` değerine Supabase'deki **service_role** anahtarını yazın: Supabase → Project `yuda` → Project Settings → API Keys → `service_role` → Reveal.
4. **Deploy**'a basın. Bölüm linkleri şöyle olur: `https://yuda-kalip.streamlit.app/kaliphane` vb.
5. Erişim: App → Settings → Sharing. Uygulamayı "Only specific people" yapıp e-posta ekleyebilirsiniz. Ya da herkese açık bırakıp `[pins]` ile bölüm şifresi kullanabilirsiniz.

## Yerelde çalıştırma
```bash
pip install -r requirements.txt
streamlit run app.py      # secrets yoksa SQLite deneme modu
pytest                    # kural ve KPI testleri
```
