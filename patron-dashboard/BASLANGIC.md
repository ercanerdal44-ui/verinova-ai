# NEBIM Patron Dashboard — Başlangıç Kılavuzu

## Proje Yapısı

```
patron-dashboard/
├── sync-agent/          ← Müşteri sunucusuna kurulur
│   ├── config.py        ← Bağlantı ayarları (her müşteri için düzenle)
│   ├── queries.py       ← NEBIM SQL sorguları
│   ├── sync.py          ← Ana senkronizasyon servisi
│   ├── requirements.txt ← Python bağımlılıkları
│   └── kur.bat          ← Windows kurulum scripti
│
├── backend/             ← Bulut sunucusuna kurulur
│   ├── main.py          ← FastAPI uygulaması
│   └── requirements.txt
│
└── frontend/            ← Tarayıcıda açılır
    └── index.html       ← Patron ekranı (tek dosya)
```

---

## Kurulum Adımları

### 1. Müşteri Sunucusu (sync-agent)

1. `sync-agent/` klasörünü müşteri sunucusuna kopyala
2. `config.py` dosyasını düzenle:
   - `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
   - `MUSTERI_KODU` (benzersiz, boşluksuz)
   - `API_URL` (bulut sunucu adresi)
   - `API_KEY` (güvenlik anahtarı)
3. `kur.bat` dosyasını sağ tık > Yönetici olarak çalıştır

### 2. Bulut Sunucusu (backend)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 3. Patron Ekranı (frontend)

`frontend/index.html` dosyasını tarayıcıda aç.

Veya bulut sunucudan `http://SUNUCU_IP:8000` adresine eriş.

---

## Yeni Müşteri Eklemek

1. `sync-agent/config.py` içindeki bilgileri müşteriye göre güncelle
2. `backend/main.py` içindeki `GECERLI_API_ANAHTARLARI` sözlüğüne yeni anahtar ekle
3. `frontend/index.html` içindeki `MUSTERI_KODU` değişkenini güncelle

---

## Doğrulanmış Ciro Formülü

NEBIM'in gösterdiği net ciro ile eşleşen formül:
- **Satışlar**: `Price × Qty1 × (1 - tüm LDisRate'ler)` (iskonto sonrası)
- **İadeler**: `Price × Qty1` (iskonto uygulanmaz, Qty1 zaten negatif)
- **Filtreler**: `TransTypeCode = 2`, `ProcessCode = 'R'`
