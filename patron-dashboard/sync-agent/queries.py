# =============================================================
#  NEBIM Patron Dashboard — SQL Sorguları
#  Tüm metrikler için doğrulanmış sorgular
# =============================================================

# Net ciro: AllInvoices view — iskonto + KDV dahil, iadeler düşülmüş
AYLIK_CIRO = """
SELECT
    YEAR(InvoiceDate)  AS Yil,
    MONTH(InvoiceDate) AS Ay,
    SUM(CASE WHEN IsReturn = 0 THEN Loc_NetAmount ELSE -Loc_NetAmount END) AS NetCiro_KDVDahil,
    SUM(CASE WHEN IsReturn = 0 THEN Loc_TaxBase   ELSE -Loc_TaxBase   END) AS NetCiro_KDVHaric,
    COUNT(DISTINCT CASE WHEN IsReturn = 0 THEN InvoiceHeaderID END) AS SatisFatura,
    COUNT(DISTINCT CASE WHEN IsReturn = 1 THEN InvoiceHeaderID END) AS IadeFatura
FROM AllInvoices
WHERE InvoiceDate >= DATEADD(MONTH, -13, DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1))
    AND TransTypeCode = 2
    AND ProcessCode = 'R'
GROUP BY YEAR(InvoiceDate), MONTH(InvoiceDate)
ORDER BY Yil, Ay
"""

# Açık hesap yaşlandırma (B2B müşteriler)
ACIK_HESAP = """
SELECT
    cb.CurrAccCode,
    ISNULL(LTRIM(RTRIM(cd.CurrAccDescription)), cb.CurrAccCode) AS MusteriAdi,
    SUM(cc.Debit - cc.Credit)                                    AS ToplamBakiye,
    SUM(CASE WHEN DATEDIFF(DAY, cb.DueDate, GETDATE()) BETWEEN 1  AND 30
             THEN cc.Debit - cc.Credit ELSE 0 END)               AS Vade1_30,
    SUM(CASE WHEN DATEDIFF(DAY, cb.DueDate, GETDATE()) BETWEEN 31 AND 60
             THEN cc.Debit - cc.Credit ELSE 0 END)               AS Vade31_60,
    SUM(CASE WHEN DATEDIFF(DAY, cb.DueDate, GETDATE()) BETWEEN 61 AND 90
             THEN cc.Debit - cc.Credit ELSE 0 END)               AS Vade61_90,
    SUM(CASE WHEN DATEDIFF(DAY, cb.DueDate, GETDATE()) > 90
             THEN cc.Debit - cc.Credit ELSE 0 END)               AS Vade90Plus
FROM trCurrAccBook cb
INNER JOIN trCurrAccBookCurrency cc ON cb.CurrAccBookID = cc.CurrAccBookID
LEFT  JOIN cdCurrAccDesc cd ON cb.CurrAccCode = cd.CurrAccCode
WHERE cc.CurrencyCode = 'TRY'
GROUP BY cb.CurrAccCode, cd.CurrAccDescription
HAVING SUM(cc.Debit - cc.Credit) > 0
ORDER BY ToplamBakiye DESC
"""

# En çok satan ürünler (2026 YTD)
EN_COK_SATAN = """
SELECT TOP 10
    l.ItemCode,
    ISNULL(d.ItemDescription, l.ItemCode) AS UrunAdi,
    SUM(l.Qty1)                            AS ToplamAdet,
    SUM(
        l.Price * l.Qty1
        * (1 - l.LDisRate1/100) * (1 - l.LDisRate2/100)
        * (1 - l.LDisRate3/100) * (1 - l.LDisRate4/100)
        * (1 - l.LDisRate5/100)
    )                                      AS NetCiro
FROM trInvoiceHeader h
INNER JOIN trInvoiceLine  l ON h.InvoiceHeaderID = l.InvoiceHeaderID
LEFT  JOIN cdItem         i ON l.ItemCode = i.ItemCode
LEFT  JOIN cdItemDesc     d ON l.ItemCode = d.ItemCode AND d.LangCode = 'TR'
WHERE h.InvoiceDate >= DATEFROMPARTS(YEAR(GETDATE()), 1, 1)
    AND h.TransTypeCode = 2
    AND h.ProcessCode   = 'R'
    AND h.IsReturn      = 0
GROUP BY l.ItemCode, d.ItemDescription
ORDER BY NetCiro DESC
"""

# Stok özeti (negatif veya kritik düzeydekiler dahil)
STOK_OZET = """
SELECT TOP 20
    ItemCode,
    ColorCode,
    ItemDim1Code    AS Beden,
    WarehouseCode,
    SUM(In_Qty1 - Out_Qty1) AS NetStok
FROM trStock
GROUP BY ItemCode, ColorCode, ItemDim1Code, WarehouseCode
HAVING SUM(In_Qty1 - Out_Qty1) > 0
ORDER BY NetStok DESC
"""

# Mağaza listesi
MAGAZA_LISTESI = """
SELECT StoreCode, StoreDescription FROM StoreInfo('TR')
"""

# Mağaza bazlı aylık ciro (son 13 ay)
MAGAZA_AYLIK_CIRO = """
SELECT
    h.StoreCode,
    YEAR(h.InvoiceDate)  AS Yil,
    MONTH(h.InvoiceDate) AS Ay,
    SUM(
        CASE WHEN h.IsReturn = 0
        THEN l.Price * l.Qty1
             * (1 - l.LDisRate1/100) * (1 - l.LDisRate2/100)
             * (1 - l.LDisRate3/100) * (1 - l.LDisRate4/100)
             * (1 - l.LDisRate5/100)
        ELSE l.Price * l.Qty1
        END
    ) AS NetCiro_KDVDahil,
    COUNT(DISTINCT CASE WHEN h.IsReturn = 0 THEN h.InvoiceHeaderID END) AS SatisFatura,
    COUNT(DISTINCT CASE WHEN h.IsReturn = 1 THEN h.InvoiceHeaderID END) AS IadeFatura
FROM trInvoiceHeader h
INNER JOIN trInvoiceLine l ON h.InvoiceHeaderID = l.InvoiceHeaderID
WHERE h.InvoiceDate >= DATEADD(MONTH, -13, DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1))
    AND h.TransTypeCode = 2
    AND h.ProcessCode   = 'R'
GROUP BY h.StoreCode, YEAR(h.InvoiceDate), MONTH(h.InvoiceDate)
ORDER BY h.StoreCode, Yil, Ay
"""

# Mağaza bazlı günlük ciro (son 30 gün)
MAGAZA_GUNLUK_CIRO = """
SELECT
    h.StoreCode,
    CAST(h.InvoiceDate AS DATE) AS Tarih,
    SUM(
        CASE WHEN h.IsReturn = 0
        THEN l.Price * l.Qty1
             * (1 - l.LDisRate1/100) * (1 - l.LDisRate2/100)
             * (1 - l.LDisRate3/100) * (1 - l.LDisRate4/100)
             * (1 - l.LDisRate5/100)
        ELSE l.Price * l.Qty1
        END
    ) AS NetCiro_KDVDahil,
    COUNT(DISTINCT CASE WHEN h.IsReturn = 0 THEN h.InvoiceHeaderID END) AS SatisFatura
FROM trInvoiceHeader h
INNER JOIN trInvoiceLine l ON h.InvoiceHeaderID = l.InvoiceHeaderID
WHERE h.InvoiceDate >= DATEADD(DAY, -30, CAST(GETDATE() AS DATE))
    AND h.TransTypeCode = 2
    AND h.ProcessCode   = 'R'
GROUP BY h.StoreCode, CAST(h.InvoiceDate AS DATE)
ORDER BY h.StoreCode, Tarih
"""

# Bugünkü ciro (günlük takip)
BUGUN_CIRO = """
SELECT
    SUM(CASE WHEN IsReturn = 0 THEN Loc_NetAmount ELSE -Loc_NetAmount END) AS BugunCiro,
    COUNT(DISTINCT CASE WHEN IsReturn = 0 THEN InvoiceHeaderID END) AS SatisFatura
FROM AllInvoices
WHERE CAST(InvoiceDate AS DATE) = CAST(GETDATE() AS DATE)
    AND TransTypeCode = 2
    AND ProcessCode   = 'R'
"""

# Satış personeli performansı (YTD) — SalespersonCode trInvoiceLine'dan alınır
SATIS_PERSONELI = """
SELECT
    l.SalespersonCode,
    LTRIM(RTRIM(ISNULL(s.FirstLastName, l.SalespersonCode))) AS PersonelAdi,
    COUNT(DISTINCT h.InvoiceHeaderID) AS FaturaAdedi,
    SUM(
        CASE WHEN h.IsReturn = 0
        THEN l.Price * l.Qty1
             * (1-l.LDisRate1/100)*(1-l.LDisRate2/100)
             *(1-l.LDisRate3/100)*(1-l.LDisRate4/100)
             *(1-l.LDisRate5/100)
        ELSE l.Price * l.Qty1 END
    ) AS NetCiro,
    SUM(CASE WHEN h.IsReturn = 1 THEN 1 ELSE 0 END) AS IadeSatirAdedi,
    COUNT(DISTINCT CASE WHEN h.IsReturn = 0 THEN h.InvoiceHeaderID END) AS SatisFaturaAdedi,
    CASE
        WHEN COUNT(DISTINCT CASE WHEN h.IsReturn = 0 THEN h.InvoiceHeaderID END) > 0
        THEN SUM(
            CASE WHEN h.IsReturn = 0
            THEN l.Price * l.Qty1
                 * (1-l.LDisRate1/100)*(1-l.LDisRate2/100)
                 *(1-l.LDisRate3/100)*(1-l.LDisRate4/100)
                 *(1-l.LDisRate5/100)
            ELSE 0 END
        ) / COUNT(DISTINCT CASE WHEN h.IsReturn = 0 THEN h.InvoiceHeaderID END)
        ELSE 0
    END AS OrtalamaFaturaTutari
FROM trInvoiceHeader h
INNER JOIN trInvoiceLine l ON h.InvoiceHeaderID = l.InvoiceHeaderID
LEFT  JOIN cdSalesperson s ON l.SalespersonCode = s.SalespersonCode
WHERE h.InvoiceDate >= DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1)
    AND h.TransTypeCode = 2
    AND h.ProcessCode   = 'R'
    AND l.SalespersonCode IS NOT NULL
    AND l.SalespersonCode != ''
GROUP BY l.SalespersonCode, s.FirstLastName
ORDER BY NetCiro DESC
"""

# Stok devir hızı (kaç günde bir satılıyor)
STOK_DEVIR_HIZI = """
WITH StokOzet AS (
    SELECT
        ItemCode,
        SUM(In_Qty1 - Out_Qty1) AS MevcutStok
    FROM trStock
    GROUP BY ItemCode
    HAVING SUM(In_Qty1 - Out_Qty1) > 0
),
SatisOzet AS (
    SELECT
        l.ItemCode,
        SUM(l.Qty1)                                     AS YTDSatis,
        SUM(l.Price * l.Qty1 * (1-l.LDisRate3/100))    AS YTDCiro
    FROM trInvoiceHeader h
    INNER JOIN trInvoiceLine l ON h.InvoiceHeaderID = l.InvoiceHeaderID
    WHERE h.InvoiceDate >= DATEFROMPARTS(YEAR(GETDATE()),1,1)
        AND h.TransTypeCode = 2
        AND h.ProcessCode   = 'R'
        AND h.IsReturn      = 0
    GROUP BY l.ItemCode
    HAVING SUM(l.Qty1) > 0
)
SELECT TOP 20
    st.ItemCode,
    ISNULL(d.ItemDescription, st.ItemCode) AS UrunAdi,
    st.MevcutStok,
    sa.YTDSatis,
    sa.YTDCiro,
    CAST(
        st.MevcutStok
        / (sa.YTDSatis * 1.0
           / NULLIF(DATEDIFF(DAY, DATEFROMPARTS(YEAR(GETDATE()),1,1), GETDATE()), 0))
    AS INT) AS StokYeterliligiGun
FROM StokOzet st
INNER JOIN SatisOzet sa ON st.ItemCode = sa.ItemCode
LEFT  JOIN cdItemDesc d  ON st.ItemCode = d.ItemCode AND d.LangCode = 'TR'
ORDER BY StokYeterliligiGun ASC
"""

# Günlük ödeme şekli dökümü
ODEME_SEKLI = """
SELECT
    CASE
        WHEN p.CashLineID IS NOT NULL             THEN 'Nakit'
        WHEN p.CreditCardPaymentLineID IS NOT NULL THEN 'Kredi Kartı'
        WHEN p.BankLineID IS NOT NULL             THEN 'Havale/EFT'
        WHEN p.OtherPaymentLineID IS NOT NULL     THEN 'Diğer'
        ELSE 'Diğer'
    END AS OdemeSekli,
    SUM(p.Loc_Payment)                           AS Tutar,
    COUNT(DISTINCT p.PaymentHeaderID)            AS IslemSayisi
FROM AllPayments p
WHERE CAST(p.DocumentDate AS DATE) = CAST(GETDATE() AS DATE)
    AND p.ApplicationCode = 'Invoi'
    AND p.IsCompleted = 1
GROUP BY
    CASE
        WHEN p.CashLineID IS NOT NULL             THEN 'Nakit'
        WHEN p.CreditCardPaymentLineID IS NOT NULL THEN 'Kredi Kartı'
        WHEN p.BankLineID IS NOT NULL             THEN 'Havale/EFT'
        WHEN p.OtherPaymentLineID IS NOT NULL     THEN 'Diğer'
        ELSE 'Diğer'
    END
ORDER BY Tutar DESC
"""

# Kar marjı analizi — ürün bazında YTD brüt kar (alış faturasından maliyet)
KAR_MARJI = """
WITH SatisOzet AS (
    SELECT
        l.ItemCode,
        SUM(l.Qty1) AS SatisMiktari,
        SUM(
            l.Price * l.Qty1
            * (1-l.LDisRate1/100)*(1-l.LDisRate2/100)
            * (1-l.LDisRate3/100)*(1-l.LDisRate4/100)
            * (1-l.LDisRate5/100)
        ) AS SatisGeliri
    FROM trInvoiceHeader h
    INNER JOIN trInvoiceLine l ON h.InvoiceHeaderID = l.InvoiceHeaderID
    WHERE h.InvoiceDate >= DATEFROMPARTS(YEAR(GETDATE()),1,1)
      AND h.TransTypeCode = 2 AND h.ProcessCode = 'R' AND h.IsReturn = 0
    GROUP BY l.ItemCode
),
AlisOzet AS (
    SELECT
        l.ItemCode,
        SUM(l.Price * l.Qty1) / NULLIF(SUM(l.Qty1), 0) AS OrtAlisFiyati
    FROM trInvoiceHeader h
    INNER JOIN trInvoiceLine l ON h.InvoiceHeaderID = l.InvoiceHeaderID
    WHERE h.InvoiceDate >= DATEFROMPARTS(YEAR(GETDATE()),1,1)
      AND h.TransTypeCode = 1 AND h.ProcessCode = 'BP'
    GROUP BY l.ItemCode
)
SELECT TOP 15
    s.ItemCode,
    ISNULL(d.ItemDescription, s.ItemCode)          AS UrunAdi,
    s.SatisMiktari,
    ROUND(s.SatisGeliri, 2)                        AS SatisGeliri,
    ROUND(ISNULL(a.OrtAlisFiyati, 0), 2)           AS OrtAlisFiyati,
    ROUND(ISNULL(a.OrtAlisFiyati, 0) * s.SatisMiktari, 2) AS TahminMaliyet,
    ROUND(s.SatisGeliri - ISNULL(a.OrtAlisFiyati, 0) * s.SatisMiktari, 2) AS BrutKar,
    ROUND(
        CASE WHEN s.SatisGeliri > 0
        THEN (s.SatisGeliri - ISNULL(a.OrtAlisFiyati, 0) * s.SatisMiktari)
             / s.SatisGeliri * 100
        ELSE 0 END, 1
    ) AS BrutKarMarji
FROM SatisOzet s
LEFT JOIN AlisOzet  a ON s.ItemCode = a.ItemCode
LEFT JOIN cdItemDesc d ON s.ItemCode = d.ItemCode AND d.LangCode = 'TR'
WHERE s.SatisGeliri > 0
ORDER BY BrutKar DESC
"""
