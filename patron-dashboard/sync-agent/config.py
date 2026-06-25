# =============================================================
#  NEBIM Patron Dashboard — Senkronizasyon Konfigürasyonu
#  Bu dosyayı her müşteri için doldurun.
# =============================================================

# --- NEBIM SQL Server Bağlantısı ---
DB_SERVER   = "GM"           # Sunucu adı (örn: GM, localhost, 192.168.1.10)
DB_NAME     = "MAKRIYAL_"    # Veritabanı adı
DB_USER     = "SA"           # SQL kullanıcı adı
DB_PASSWORD = "abc.,123"     # SQL şifresi

# --- Müşteri Kimliği ---
MUSTERI_KODU = "MAKRIYAL"    # Her müşteri için benzersiz kod (boşluksuz)
MUSTERI_ADI  = "Güneş & Mira"

# --- Bulut API ---
API_URL      = "http://49.13.61.41:8000"  # Bulut sunucu
API_KEY      = "MAKRIYAL-SECRET-KEY-001" # Güvenlik anahtarı

# --- Senkronizasyon ---
SYNC_INTERVAL_DAKIKA = 1    # Kaç dakikada bir veri gönderilsin
