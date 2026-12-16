# tcmb-mcp-server

Türkiye'ye özgü finansal hesapları Claude'a (ve diğer MCP istemcilerine) **araç** olarak sunan bir [Model Context Protocol](https://modelcontextprotocol.io) sunucusu.

- **TCMB döviz kurları:** günlük gösterge niteliğindeki kurlar, geçmiş tarih desteği, hafta sonu/tatilde önceki iş gününe otomatik düşme
- **Para birimi çevirme:** TRY ↔ döviz ve çapraz kur (ör. EUR → USD), 100 birim üzerinden yayımlanan kurlar (JPY) dahil
- **Resmi tatiller:** sabit bayramlar, Ramazan ve Kurban bayramları, yarım gün arifeler
- **İş günü hesapları:** iş günü ekleme/çıkarma, iki tarih arası iş günü sayısı
- **Vergi hesapları:** KDV (dahil/hariç), KDV tevkifatı, gelir vergisi stopajı (serbest meslek makbuzu, kira, telif)

Tüm para hesapları `Decimal` ile yapılır ve kuruşa yuvarlanır.

## Kurulum

```bash
git clone https://github.com/CumaDogangithub/tcmb-mcp-server.git
cd tcmb-mcp-server
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Python 3.10+ ve `mcp` 2.x gerekir.

## Claude Desktop'a ekleme

`claude_desktop_config.json` dosyasına:

```json
{
  "mcpServers": {
    "tcmb": {
      "command": "/tam/yol/tcmb-mcp-server/.venv/bin/tcmb-mcp"
    }
  }
}
```

Claude Code için:

```bash
claude mcp add tcmb -- /tam/yol/tcmb-mcp-server/.venv/bin/tcmb-mcp
```

## Araçlar

| Araç | Ne yapar |
| --- | --- |
| `get_exchange_rates` | Bir günün kurlarını getirir (`date`, `currencies`) |
| `convert_currency` | Tutarı TCMB kuruyla çevirir (`rate_type`: forex/banknote alış-satış) |
| `list_currencies` | Bültendeki para birimlerini listeler |
| `list_holidays` | Yılın resmi tatilleri |
| `check_date` | Gün iş günü mü, tatil mi, arife mi? |
| `add_business_days` | Tarihe iş günü ekler/çıkarır |
| `count_business_days` | İki tarih arası iş günü sayısı |
| `calculate_vat` | KDV ekler ya da içinden ayırır |
| `calculate_vat_withholding` | KDV tevkifatı (2/10 … 10/10) |
| `calculate_withholding` | Stopaj; nette brüte çevirme ve KDV dahil toplam |
| `list_tax_rates` | Bilinen oranlar |

### Örnek sorular

- "11 Aralık 2026'da 2.500 dolar kaç TL ediyordu?"
- "Bugünden 10 iş günü sonrası hangi tarih?"
- "Elime net 15.000 TL geçmesi için serbest meslek makbuzunu brüt kaç keseyim, KDV dahil toplam ne olur?"
- "2027'deki resmi tatilleri listele, hangileri hafta içine denk geliyor?"

## Notlar

- Kurlar `https://www.tcmb.gov.tr/kurlar/` adresindeki XML bültenlerinden okunur. Bülten olmayan günlerde (hafta sonu, tatil) bir önceki iş gününün bülteni döner ve yanıtta `is_fallback: true` olur.
- Geçmiş bültenler 24 saat, bugünkü bülten 15 dakika önbellekte tutulur.
- Dini bayram tarihleri Diyanet takviminden alınan bir tablodadır (şu an 2024–2027). Yeni yıllar için `holidays.py` içindeki `RELIGIOUS_HOLIDAYS` tablosuna ekleme yapın.
- KDV ve stopaj oranları mevzuatla değişebilir. Bu araçlar bilgi amaçlıdır; resmi beyanlar için güncel oranları doğrulayın.

## Geliştirme

```bash
pytest -q
```

Testler ağa çıkmaz; TCMB yanıtları `httpx.MockTransport` ile taklit edilir.

## Proje yapısı

```
src/tcmb_mcp/
├── models.py         # Bulletin, CurrencyRate
├── parser.py         # TCMB XML ayrıştırıcı
├── client.py         # HTTP istemci, önceki iş gününe düşme, önbellek
├── cache.py          # TTL önbellek
├── holidays.py       # resmi tatiller
├── business_days.py  # iş günü hesapları
├── tax.py            # KDV, tevkifat, stopaj
├── server.py         # MCP sunucusu
└── tools/            # araç grupları (rates, calendar, tax)
```
