# =============================================================
#  NEBIM Patron Dashboard — Bulut API
#  Sync agent'tan veri alır, saklar, dashboard'a sunar.
#
#  Kurulum:
#    pip install fastapi uvicorn python-jose[cryptography] passlib[bcrypt]
#  Çalıştırma:
#    uvicorn main:app --host 0.0.0.0 --port 8000
# =============================================================

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Optional
import json, os, secrets, hashlib
from datetime import datetime, timedelta
from pathlib import Path
import anthropic

CLAUDE_API_KEY = "BURAYA_API_ANAHTARINIZI_YAZIN"  # Gerçek anahtar sunucudaki .env dosyasında
claude = anthropic.Anthropic(api_key=CLAUDE_API_KEY)

app = FastAPI(title="NEBIM Patron Dashboard API", version="2.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Veri klasörü
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

# ── Kullanıcılar (şifre: sha256 hash) ───────────────────────
# Yeni müşteri eklemek için: python3 -c "import hashlib; print(hashlib.sha256('SIFRE'.encode()).hexdigest())"
KULLANICILAR = {
    "makriyal": {
        "sifre_hash" : hashlib.sha256("Makriyal2024!".encode()).hexdigest(),
        "musteri_kodu": "MAKRIYAL",
        "musteri_adi" : "Makriyal Optik",
    },
}

# Oturum token'ları (bellekte, sunucu yeniden başlayınca sıfırlanır)
AKTIF_TOKENLAR: dict[str, dict] = {}


# ── Sync API anahtarları ─────────────────────────────────────
GECERLI_API_ANAHTARLARI = {
    "MAKRIYAL-SECRET-KEY-001": "MAKRIYAL",
}


def api_key_kontrol(x_api_key: str = Header(...)):
    if x_api_key not in GECERLI_API_ANAHTARLARI:
        raise HTTPException(status_code=401, detail="Geçersiz API anahtarı")
    return GECERLI_API_ANAHTARLARI[x_api_key]


def token_kontrol(authorization: str = Header(...)):
    """Bearer token doğrulama."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Geçersiz token formatı")
    token = authorization[7:]
    if token not in AKTIF_TOKENLAR:
        raise HTTPException(status_code=401, detail="Oturum süresi dolmuş, tekrar giriş yapın")
    bilgi = AKTIF_TOKENLAR[token]
    if datetime.now() > bilgi["gecerlilik"]:
        del AKTIF_TOKENLAR[token]
        raise HTTPException(status_code=401, detail="Oturum süresi dolmuş")
    return bilgi


# ── Login endpoint ───────────────────────────────────────────

@app.post("/api/login")
async def giris(bilgi: dict):
    """Kullanıcı adı ve şifre ile giriş."""
    kullanici_adi = bilgi.get("kullanici_adi", "").lower().strip()
    sifre         = bilgi.get("sifre", "")

    if kullanici_adi not in KULLANICILAR:
        raise HTTPException(status_code=401, detail="Kullanıcı adı veya şifre hatalı")

    kullanici = KULLANICILAR[kullanici_adi]
    sifre_hash = hashlib.sha256(sifre.encode()).hexdigest()

    if sifre_hash != kullanici["sifre_hash"]:
        raise HTTPException(status_code=401, detail="Kullanıcı adı veya şifre hatalı")

    token = secrets.token_hex(32)
    AKTIF_TOKENLAR[token] = {
        "kullanici_adi": kullanici_adi,
        "musteri_kodu" : kullanici["musteri_kodu"],
        "musteri_adi"  : kullanici["musteri_adi"],
        "gecerlilik"   : datetime.now() + timedelta(hours=12),
    }

    return {
        "token"       : token,
        "musteri_kodu": kullanici["musteri_kodu"],
        "musteri_adi" : kullanici["musteri_adi"],
    }


@app.post("/api/sifre-degistir")
async def sifre_degistir(bilgi: dict, oturum: dict = Depends(token_kontrol)):
    """Kullanıcı kendi şifresini değiştirir."""
    eski_sifre = bilgi.get("eski_sifre", "")
    yeni_sifre = bilgi.get("yeni_sifre", "")
    kullanici_adi = oturum["kullanici_adi"]
    kullanici = KULLANICILAR[kullanici_adi]

    eski_hash = hashlib.sha256(eski_sifre.encode()).hexdigest()
    if eski_hash != kullanici["sifre_hash"]:
        raise HTTPException(status_code=400, detail="Mevcut şifre hatalı")
    if len(yeni_sifre) < 8:
        raise HTTPException(status_code=400, detail="Yeni şifre en az 8 karakter olmalı")

    KULLANICILAR[kullanici_adi]["sifre_hash"] = hashlib.sha256(yeni_sifre.encode()).hexdigest()
    return {"durum": "ok"}


@app.post("/api/logout")
async def cikis(bilgi: dict = Depends(token_kontrol)):
    """Oturumu kapat."""
    # Token'ı bul ve sil
    for t, b in list(AKTIF_TOKENLAR.items()):
        if b == bilgi:
            del AKTIF_TOKENLAR[t]
            break
    return {"durum": "ok"}


# ── Sync endpoint ────────────────────────────────────────────

@app.post("/api/sync")
async def veri_al(veri: dict, musteri_kodu: str = Depends(api_key_kontrol)):
    dosya = DATA_DIR / f"{musteri_kodu}.json"
    with open(dosya, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, default=str)
    return {"durum": "ok", "zaman": datetime.now().isoformat()}


# ── Dashboard endpoint ───────────────────────────────────────

@app.get("/api/dashboard/{musteri_kodu}")
async def dashboard_ozet(musteri_kodu: str, oturum: dict = Depends(token_kontrol)):
    # Kullanıcı sadece kendi müşteri verisine erişebilir
    if oturum["musteri_kodu"] != musteri_kodu:
        raise HTTPException(status_code=403, detail="Bu veriye erişim yetkiniz yok")

    dosya = DATA_DIR / f"{musteri_kodu}.json"
    if not dosya.exists():
        raise HTTPException(status_code=404, detail="Müşteri verisi bulunamadı")

    with open(dosya, encoding="utf-8") as f:
        veri = json.load(f)

    return {
        "musteri_adi"       : veri.get("musteri_adi"),
        "sync_zamani"       : veri.get("sync_zamani"),
        "aylik_ciro"        : veri.get("aylik_ciro", []),
        "acik_hesap"        : veri.get("acik_hesap", []),
        "en_cok_satan"      : veri.get("en_cok_satan", []),
        "stok_ozet"         : veri.get("stok_ozet", []),
        "bugun_ciro"        : veri.get("bugun_ciro", [{}])[0] if veri.get("bugun_ciro") else {},
        "magaza_listesi"    : veri.get("magaza_listesi", []),
        "magaza_aylik_ciro" : veri.get("magaza_aylik_ciro", []),
        "magaza_gunluk_ciro": veri.get("magaza_gunluk_ciro", []),
        "satis_personeli"   : veri.get("satis_personeli", []),
        "stok_devir_hizi"   : veri.get("stok_devir_hizi", []),
        "kar_marji"         : veri.get("kar_marji", []),
        "odeme_sekli"       : veri.get("odeme_sekli", []),
    }


@app.post("/api/soru")
async def soru_cevapla(istek: dict, oturum: dict = Depends(token_kontrol)):
    """Kullanıcı sorusunu dashboard verisiyle birlikte Claude'a gönderir."""
    soru = istek.get("soru", "").strip()
    if not soru:
        raise HTTPException(status_code=400, detail="Soru boş olamaz")

    musteri_kodu = oturum["musteri_kodu"]
    dosya = DATA_DIR / f"{musteri_kodu}.json"
    if not dosya.exists():
        raise HTTPException(status_code=404, detail="Veri bulunamadı")

    with open(dosya, encoding="utf-8") as f:
        veri = json.load(f)

    # Token tasarrufu için özet veri
    ozet = {
        "musteri_adi"    : veri.get("musteri_adi"),
        "sync_zamani"    : veri.get("sync_zamani"),
        "bugun_ciro"     : (veri.get("bugun_ciro") or [{}])[0] if veri.get("bugun_ciro") else {},
        "aylik_ciro"     : veri.get("aylik_ciro", [])[-6:],
        "kar_marji"      : veri.get("kar_marji", [])[:8],
        "en_cok_satan"   : veri.get("en_cok_satan", [])[:5],
        "satis_personeli": veri.get("satis_personeli", []),
        "stok_devir_hizi": veri.get("stok_devir_hizi", [])[:8],
        "acik_hesap"     : veri.get("acik_hesap", [])[:5],
    }

    sistem = f"""Sen VeriNova AI'sın — NEBIM V3 perakende verilerini analiz eden Türkçe iş zekası asistanısın.
Mağaza: {ozet['musteri_adi']}
Veri tarihi: {ozet['sync_zamani']}
Güncel veriler (JSON):
{json.dumps(ozet, ensure_ascii=False, default=str)}

Kullanıcının sorusunu şu kurallara göre yanıtla:
- Türkçe, kısa ve net (2-4 cümle)
- Rakamları TL veya % formatında ver
- Somut öneri veya uyarı ekle
- Resmi değil, samimi bir dil kullan"""

    try:
        yanit = claude.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            system=sistem,
            messages=[{"role": "user", "content": soru}]
        )
        return {"cevap": yanit.content[0].text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI hatası: {str(e)}")


@app.get("/api/saglik")
async def saglik():
    return {"durum": "çalışıyor", "zaman": datetime.now().isoformat()}


# ── Frontend ─────────────────────────────────────────────────

FRONTEND_DIR = Path("frontend")
ICONS_DIR    = FRONTEND_DIR / "icons"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    if ICONS_DIR.exists():
        app.mount("/icons", StaticFiles(directory=str(ICONS_DIR)), name="icons")

    @app.get("/manifest.json")
    async def manifest():
        return FileResponse(str(FRONTEND_DIR / "manifest.json"), media_type="application/manifest+json")

    @app.get("/sw.js")
    async def service_worker():
        return FileResponse(str(FRONTEND_DIR / "sw.js"), media_type="application/javascript")

    @app.get("/")
    async def anasayfa():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
