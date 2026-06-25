# =============================================================
#  VeriNova AI — Günlük Ciro Bildirimi
#  Her sabah 08:00'de çalışır, e-posta gönderir.
#
#  Kurulum:
#    1. Aşağıdaki ayarları doldurun
#    2. Sunucuya kopyalayın: /opt/verinova/bildirim.py
#    3. systemd timer kurun (komutlar aşağıda)
# =============================================================

import json, smtplib, os
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# ── E-posta ayarları ─────────────────────────────────────────
# Gmail kullanıyorsanız: Gmail > Ayarlar > Google Hesabı > Güvenlik >
# 2 adımlı doğrulama açık → "Uygulama Şifreleri" oluşturun
SMTP_SUNUCU  = "smtp.gmail.com"
SMTP_PORT    = 587
GONDEREN     = "ercanerdal44@gmail.com"
UYGULAMA_SFR = "dxzr vssx dqft xhux"
ALICILAR     = [
    "ercanerdal44@gmail.com",
    # Müşteri eklendiğinde buraya müşteri e-postası eklenir:
    # "musteri@makriyal.com",
]

# ── Veri klasörü ─────────────────────────────────────────────
DATA_DIR = Path("/opt/verinova/data")


def tl(v):
    try:
        v = float(v or 0)
        if v >= 1_000_000: return f"{v/1_000_000:.2f}M ₺"
        if v >= 1_000:     return f"{v/1_000:.0f}K ₺"
        return f"{v:,.0f} ₺"
    except: return "— ₺"


def ozet_hazirla(musteri_kodu, dosya):
    with open(dosya, encoding="utf-8") as f:
        veri = json.load(f)

    musteri_adi = veri.get("musteri_adi", musteri_kodu)
    bugun       = veri.get("bugun_ciro", [{}])
    bugun       = bugun[0] if isinstance(bugun, list) and bugun else (bugun or {})
    aylik       = veri.get("aylik_ciro", [])
    kar_marji   = veri.get("kar_marji", [])
    personel    = veri.get("satis_personeli", [])
    acik_hesap  = veri.get("acik_hesap", [])

    bugun_ciro   = bugun.get("BugunCiro", 0) or 0
    bugun_fatura = bugun.get("SatisFatura", 0) or 0

    # Bu ay
    bugun_dt = datetime.now()
    bu_yil, bu_ay = bugun_dt.year, bugun_dt.month
    bu_ay_veri  = next((r for r in aylik if r.get("Yil")==bu_yil and r.get("Ay")==bu_ay), {})
    gecen_ay    = bu_ay - 1 if bu_ay > 1 else 12
    gecen_yil_m = bu_yil if bu_ay > 1 else bu_yil - 1
    gecen_ay_veri = next((r for r in aylik if r.get("Yil")==gecen_yil_m and r.get("Ay")==gecen_ay), {})

    bu_ay_ciro   = bu_ay_veri.get("NetCiro_KDVDahil", 0) or 0
    gecen_ay_ciro = gecen_ay_veri.get("NetCiro_KDVDahil", 0) or 0
    degisim = ((bu_ay_ciro - gecen_ay_ciro) / gecen_ay_ciro * 100) if gecen_ay_ciro > 0 else 0

    # Kar marjı
    toplam_satis   = sum(k.get("SatisGeliri", 0) or 0 for k in kar_marji)
    toplam_maliyet = sum(k.get("TahminMaliyet", 0) or 0 for k in kar_marji)
    brut_kar       = toplam_satis - toplam_maliyet
    kar_yuzdesi    = (brut_kar / toplam_satis * 100) if toplam_satis > 0 else 0

    # Açık hesap
    toplam_acik = sum(h.get("ToplamBakiye", 0) or 0 for h in acik_hesap)
    kritik_90   = sum(h.get("Vade90Plus", 0) or 0 for h in acik_hesap)

    # En iyi personel
    en_iyi = personel[0] if personel else None

    ok  = "✅"
    uyar = "⚠️"
    isaret = ok if degisim >= 0 else uyar

    return musteri_adi, f"""
<h2 style="color:#6366f1;margin:0 0 4px;">🏪 {musteri_adi}</h2>
<p style="color:#666;margin:0 0 20px;font-size:13px;">
  {bugun_dt.strftime('%d %B %Y %A')} sabah raporu
</p>

<table style="width:100%;border-collapse:collapse;margin-bottom:20px;">
  <tr style="background:#f8f9ff;">
    <td style="padding:12px 14px;border-radius:8px 0 0 8px;">
      <div style="font-size:11px;color:#888;">Bugünkü ciro</div>
      <div style="font-size:20px;font-weight:700;color:#111;">{tl(bugun_ciro)}</div>
      <div style="font-size:11px;color:#888;">{bugun_fatura} fatura</div>
    </td>
    <td style="padding:12px 14px;">
      <div style="font-size:11px;color:#888;">Bu ay toplam</div>
      <div style="font-size:20px;font-weight:700;color:#111;">{tl(bu_ay_ciro)}</div>
      <div style="font-size:11px;color:{"#16a34a" if degisim >= 0 else "#dc2626"};">
        {"▲" if degisim >= 0 else "▼"} %{abs(degisim):.1f} geçen aya göre
      </div>
    </td>
    <td style="padding:12px 14px;border-radius:0 8px 8px 0;">
      <div style="font-size:11px;color:#888;">Brüt kar marjı</div>
      <div style="font-size:20px;font-weight:700;color:#16a34a;">%{kar_yuzdesi:.1f}</div>
      <div style="font-size:11px;color:#888;">{tl(brut_kar)} kar</div>
    </td>
  </tr>
</table>

{"<p style='background:#fef2f2;border-left:3px solid #dc2626;padding:10px 14px;border-radius:4px;font-size:13px;'>" +
 f"⚠️ <strong>Kritik:</strong> 90+ gün vadeli <strong>{tl(kritik_90)}</strong> tahsilat bekliyor.</p>" if kritik_90 > 0 else ""}

{"<p style='font-size:13px;color:#444;'>👑 En çok satan: <strong>" + en_iyi["PersonelAdi"] + "</strong> — " + tl(en_iyi["NetCiro"]) + "</p>" if en_iyi else ""}

<p style="font-size:11px;color:#aaa;border-top:1px solid #eee;padding-top:12px;margin-top:16px;">
  VeriNova AI — Otomatik rapor · <a href="http://49.13.61.41:8000" style="color:#6366f1;">Dashboard'a git</a>
</p>
"""


def bildirim_gonder():
    print(f"[{datetime.now().strftime('%H:%M')}] Bildirim gönderiliyor...")
    ozet_listesi = []

    for dosya in DATA_DIR.glob("*.json"):
        musteri_kodu = dosya.stem
        try:
            musteri_adi, icerik = ozet_hazirla(musteri_kodu, dosya)
            ozet_listesi.append((musteri_adi, icerik))
        except Exception as e:
            print(f"  Hata ({musteri_kodu}): {e}")

    if not ozet_listesi:
        print("  Gönderilecek veri yok.")
        return

    # E-posta oluştur
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"📊 VeriNova Sabah Raporu — {datetime.now().strftime('%d.%m.%Y')}"
    msg["From"]    = GONDEREN
    msg["To"]      = ", ".join(ALICILAR)

    html_body = f"""
    <html><body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
                        background:#f5f5f5;padding:20px;">
      <div style="max-width:560px;margin:0 auto;background:#fff;border-radius:12px;
                  padding:24px;border:1px solid #e5e5e5;">
        <h1 style="font-size:18px;margin:0 0 20px;color:#1a1a1a;">
          📊 VeriNova AI — Günlük Özet
        </h1>
        {"<hr style='border:none;border-top:1px solid #eee;margin:20px 0;'>".join(
            icerik for _, icerik in ozet_listesi
        )}
      </div>
    </body></html>
    """

    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP(SMTP_SUNUCU, SMTP_PORT) as server:
            server.starttls()
            server.login(GONDEREN, UYGULAMA_SFR)
            server.sendmail(GONDEREN, ALICILAR, msg.as_string())
        print(f"  ✓ E-posta gönderildi → {', '.join(ALICILAR)}")
    except Exception as e:
        print(f"  ✗ E-posta hatası: {e}")


if __name__ == "__main__":
    bildirim_gonder()
