# =============================================================
#  NEBIM Patron Dashboard — Senkronizasyon Servisi
#  Müşteri sunucusunda çalışır. Her SYNC_INTERVAL_DAKIKA'da bir
#  NEBIM verilerini çekip bulut API'ye gönderir.
#
#  Kurulum:
#    pip install pyodbc requests schedule
#  Çalıştırma:
#    python sync.py
# =============================================================

import pyodbc
import requests
import schedule
import time
import json
import logging
from datetime import datetime
from decimal import Decimal

import config
import queries

# --- Loglama ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("sync.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)


def db_baglan():
    """SQL Server bağlantısı açar."""
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={config.DB_SERVER};"
        f"DATABASE={config.DB_NAME};"
        f"UID={config.DB_USER};"
        f"PWD={config.DB_PASSWORD};"
        f"TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, timeout=30)


def sorgu_calistir(cursor, sql):
    """Sorgu çalıştırır, sonucu dict listesi olarak döner."""
    cursor.execute(sql)
    kolonlar = [col[0] for col in cursor.description]
    satirlar = cursor.fetchall()
    sonuclar = []
    for satir in satirlar:
        satir_dict = {}
        for i, kolon in enumerate(kolonlar):
            deger = satir[i]
            # Decimal ve özel tipleri JSON'a çevir
            if isinstance(deger, Decimal):
                deger = float(deger)
            satir_dict[kolon] = deger
        sonuclar.append(satir_dict)
    return sonuclar


def veri_topla():
    """Tüm metrikleri NEBIM'den çeker."""
    log.info("NEBIM'e bağlanılıyor...")
    try:
        conn   = db_baglan()
        cursor = conn.cursor()

        veri = {
            "musteri_kodu"      : config.MUSTERI_KODU,
            "musteri_adi"       : config.MUSTERI_ADI,
            "sync_zamani"       : datetime.now().isoformat(),
            "aylik_ciro"        : sorgu_calistir(cursor, queries.AYLIK_CIRO),
            "acik_hesap"        : sorgu_calistir(cursor, queries.ACIK_HESAP),
            "en_cok_satan"      : sorgu_calistir(cursor, queries.EN_COK_SATAN),
            "stok_ozet"         : sorgu_calistir(cursor, queries.STOK_OZET),
            "bugun_ciro"        : sorgu_calistir(cursor, queries.BUGUN_CIRO),
            "magaza_listesi"    : sorgu_calistir(cursor, queries.MAGAZA_LISTESI),
            "magaza_aylik_ciro" : sorgu_calistir(cursor, queries.MAGAZA_AYLIK_CIRO),
            "magaza_gunluk_ciro": sorgu_calistir(cursor, queries.MAGAZA_GUNLUK_CIRO),
            "satis_personeli"   : sorgu_calistir(cursor, queries.SATIS_PERSONELI),
            "stok_devir_hizi"   : sorgu_calistir(cursor, queries.STOK_DEVIR_HIZI),
            "kar_marji"         : sorgu_calistir(cursor, queries.KAR_MARJI),
            "odeme_sekli"       : sorgu_calistir(cursor, queries.ODEME_SEKLI),
        }

        conn.close()
        log.info(f"Veri toplandı — {len(veri['aylik_ciro'])} aylık kayıt")
        return veri

    except Exception as e:
        log.error(f"Veritabanı hatası: {e}")
        return None


def buluta_gonder(veri):
    """Toplanan veriyi bulut API'ye gönderir."""
    try:
        headers = {
            "Content-Type" : "application/json",
            "X-API-Key"    : config.API_KEY,
        }
        yanit = requests.post(
            f"{config.API_URL}/api/sync",
            data=json.dumps(veri, default=str),
            headers=headers,
            timeout=30
        )
        if yanit.status_code == 200:
            log.info("✓ Veri buluta gönderildi")
        else:
            log.error(f"API hatası: {yanit.status_code} — {yanit.text}")

    except requests.exceptions.ConnectionError:
        log.warning("Bulut sunucusuna bağlanılamadı, sonraki senkronizasyonda tekrar denenecek")
    except Exception as e:
        log.error(f"Gönderim hatası: {e}")


def senkronize_et():
    """Ana senkronizasyon döngüsü."""
    log.info("=" * 50)
    log.info(f"Senkronizasyon başladı — {config.MUSTERI_ADI}")
    veri = veri_topla()
    if veri:
        buluta_gonder(veri)
    log.info("Senkronizasyon tamamlandı")


if __name__ == "__main__":
    log.info(f"NEBIM Patron Dashboard Sync Servisi başlatıldı")
    log.info(f"Müşteri  : {config.MUSTERI_ADI}")
    log.info(f"Veritabanı: {config.DB_SERVER} / {config.DB_NAME}")
    log.info(f"Bulut API : {config.API_URL}")

    senkronize_et()

    schedule.every(config.SYNC_INTERVAL_DAKIKA).minutes.do(senkronize_et)

    log.info(f"Zamanlayıcı aktif — her {config.SYNC_INTERVAL_DAKIKA} dakikada bir çalışacak")
    while True:
        schedule.run_pending()
        time.sleep(60)
