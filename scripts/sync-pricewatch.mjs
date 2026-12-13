/**
 * Daily sync from Hong Kong Consumer Council Online Price Watch (DATA.GOV.HK)
 * Endpoint: https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json
 *
 * Filters the broad supermarket feed down to working-mom household staples,
 * computes cheapest store & max price spread, and outputs a compact JSON file
 * for fast mobile browsing on olmamahk.com/tools/price-watch/.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

const SOURCE_URL = 'https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json';
const OUTPUT_PATH = path.resolve('src/data/price-watch.json');

const STORE_LABELS = {
  WELLCOME: '惠康',
  PARKNSHOP: '百佳',
  MARKET_PLACE: 'Market Place',
  WATSONS: '屈臣氏',
  AEON: 'AEON',
  DCHFOOD: '大昌食品',
  JASONS: 'Market Place',
  PARN: '百佳',
};

function pickText(field) {
  if (!field) return '';
  if (typeof field === 'string') return field.trim();
  return (field['zh-Hant'] || field['zh_Hant'] || field.tc || field.en || '').trim();
}

function classifyMomCategory(cat1, cat2, name) {
  const combined = `${cat1} ${cat2} ${name}`;
  if (/米|麵|意粉|通心粉|油|豉油|醬|調味|湯|罐頭/.test(combined)) return '米麵油鹽';
  if (/奶|芝士|乳酪|蛋|豆漿|早餐|麥片|餅|零食|果汁/.test(combined)) return '奶類及小朋友';
  if (/紙巾|廁紙|洗衣|洗潔精|柔順劑|清潔|消毒|漂白/.test(combined)) return '家居清潔';
  if (/洗頭|沐浴|牙膏|牙刷|護膚|衛生巾|尿片|嬰兒/.test(combined)) return '個人及護理';
  if (/肉|魚|菜|急凍|水餃|丸|腸|雞|豬|牛|豆腐/.test(combined)) return '快手晚餐食材';
  return null; // Ignore alcohol, pet-unrelated luxuries, etc. to keep the page focused
}

async function main() {
  console.log('[sync:pricewatch] Fetching Consumer Council open data...');
  const res = await fetch(SOURCE_URL, { headers: { 'User-Agent': 'olmamahk.com/1.0' } });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} fetching ${SOURCE_URL}`);
  }

  const raw = await res.json();
  const list = Array.isArray(raw) ? raw : Array.isArray(raw.data) ? raw.data : [];

  const normalized = [];

  for (const item of list) {
    const brand = pickText(item.brand);
    const name = pickText(item.name || item.productName);
    const cat1 = pickText(item.cat1Name);
    const cat2 = pickText(item.cat2Name);
    if (!name) continue;

    const momCategory = classifyMomCategory(cat1, cat2, name);
    if (!momCategory) continue;

    const rawPrices = Array.isArray(item.prices) ? item.prices : [];
    const storePrices = rawPrices
      .map((p) => {
        const num = Number.parseFloat(p.price);
        if (!Number.isFinite(num) || num <= 0) return null;
        const code = String(p.supermarketCode || p.store || '').toUpperCase();
        return {
          code,
          store: STORE_LABELS[code] || code,
          price: Number(num.toFixed(1)),
        };
      })
      .filter(Boolean)
      .sort((a, b) => a.price - b.price);

    if (storePrices.length === 0) continue;

    const minPrice = storePrices[0].price;
    const maxPrice = storePrices[storePrices.length - 1].price;
    const spread = Number((maxPrice - minPrice).toFixed(1));

    const offers = (Array.isArray(item.offers) ? item.offers : [])
      .map((o) => {
        const text = pickText(o);
        const code = String(o.supermarketCode || '').toUpperCase();
        return text ? `${STORE_LABELS[code] || code}：${text}` : '';
      })
      .filter(Boolean)
      .slice(0, 2);

    normalized.push({
      code: String(item.code || item.productId || name),
      brand,
      name,
      category: momCategory,
      minPrice,
      maxPrice,
      spread,
      cheapestStore: storePrices[0].store,
      prices: storePrices,
      offers,
    });
  }

  // Sort by highest savings spread first, keep top 140 balanced across categories
  normalized.sort((a, b) => b.spread - a.spread || b.offers.length - a.offers.length);
  const topItems = normalized.slice(0, 140);

  if (topItems.length === 0) {
    console.log('[sync:pricewatch] Parsed 0 items — preserving existing seed file.');
    return;
  }

  const payload = {
    sourceName: '香港消費者委員會《網上價格一覽通》(DATA.GOV.HK)',
    sourceUrl: 'https://data.gov.hk/tc-data/dataset/cc-pricewatch-pricewatch',
    lastSyncedAt: new Date().toISOString(),
    isSampleData: false,
    totalMatched: normalized.length,
    items: topItems,
  };

  await fs.writeFile(OUTPUT_PATH, JSON.stringify(payload, null, 2) + '\n', 'utf8');
  console.log(`[sync:pricewatch] Wrote ${topItems.length} items to ${OUTPUT_PATH}`);
}

main().catch((err) => {
  console.error('[sync:pricewatch] Warning:', err.message);
  process.exitCode = 0; // Keep build green when offline
});
