/**
 * Daily sync from Hong Kong Consumer Council Online Price Watch (DATA.GOV.HK)
 * Endpoint: https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json
 *
 * Filters the broad supermarket feed down to working-mom household staples
 * (excluding medicines, supplements, alcohol, and luxury cosmetics),
 * computes cheapest store & max price spread, and outputs a compact JSON file.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

const SOURCE_URL = 'https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json';
const OUTPUT_PATH = path.resolve('src/data/price-watch.json');

const STORE_LABELS = {
  WELLCOME: '惠康',
  PARKNSHOP: '百佳',
  PARN: '百佳',
  MARKET_PLACE: 'Market Place',
  JASONS: 'Market Place',
  WATSONS: '屈臣氏',
  MANNINGS: '萬寧',
  AEON: 'AEON',
  DCHFOOD: '大昌食品',
  LUNGFUNG: '龍豐',
  SASA: '莎莎',
  HKTVMALL: 'HKTVmall',
  PARKNSHOP_ONLINE: '百佳網店',
};

function pickText(field) {
  if (!field) return '';
  if (typeof field === 'string') return field.trim();
  return (field['zh-Hant'] || field['zh_Hant'] || field.tc || field.en || '').trim();
}

// Exclude health supplements, Chinese medicine, alcohol, and non-essential cosmetics
const EXCLUDE_PATTERN =
  /醫藥|保健|補充劑|維他命|維生素|魚油|肝油|益生菌|安宮|牛黃|止咳|雞精|滴雞精|燕窩|花旗參|人參|靈芝|冬蟲夏草|膠囊|藥丸|藥油|藥膏|止痛|退燒|感冒|傷風|酒類|啤酒|紅酒|白酒|威士忌|清酒|燒酒|護膚油|精華|面霜|防曬|化妝|染髮|香水|避孕/i;

function classifyMomCategory(cat1, cat2, name) {
  const combined = `${cat1} ${cat2} ${name}`;
  if (EXCLUDE_PATTERN.test(combined)) return null;

  // 1. Household cleaning & paper
  if (/家居|清潔|紙巾|廁紙|抹手紙|廚房紙|洗衣|洗潔精|柔順劑|漂白|消毒|垃圾袋|除臭/.test(combined)) {
    return '家居清潔';
  }
  // 2. Personal & family care (excluding makeup/supplements already filtered out)
  if (/個人護理|洗頭|洗髮|護髮|沐浴|牙膏|牙刷|漱口水|洗手液|衛生巾|護墊|尿片|學習褲|嬰兒濕紙巾/.test(combined)) {
    return '個人及護理';
  }
  // 3. Quick dinner & frozen/chilled foods (check before rice/noodles)
  if (/急凍|冷凍|冷藏|冷凍食品|水餃|雲吞|點心|雞扒|雞翼|豬扒|肥牛|魚柳|牛丸|魚蛋|貢丸|香腸|腸仔|火腿|午餐肉|豆腐|罐頭魚|罐頭肉|即食湯/.test(combined)) {
    return '快手晚餐食材';
  }
  // 4. Dairy, eggs & kids snacks/drinks
  if (/乳製品|奶類|鮮奶|牛奶|豆奶|豆漿|燕麥奶|芝士|乳酪|雞蛋|麥片|穀物早餐|餅乾|威化|紫菜|果汁|益力多/.test(combined)) {
    return '奶類及小朋友';
  }
  // 5. Rice, noodles, cooking oil & sauces
  if (/糧油|白米|香米|糙米|即食麵|公仔麵|意粉|通心粉|米粉|烏冬|河粉|拉麵|食油|芥花籽油|粟米油|花生油|橄欖油|豉油|醬油|蠔油|茄汁|調味|咖喱/.test(combined)) {
    return '米麵油鹽';
  }
  return null;
}

async function main() {
  console.log('[sync:pricewatch] Fetching Consumer Council open data...');
  const res = await fetch(SOURCE_URL, { headers: { 'User-Agent': 'olmamahk.com/1.0' } });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} fetching ${SOURCE_URL}`);
  }

  const raw = await res.json();
  const list = Array.isArray(raw) ? raw : Array.isArray(raw.data) ? raw.data : [];

  const buckets = {
    '快手晚餐食材': [],
    '米麵油鹽': [],
    '奶類及小朋友': [],
    '家居清潔': [],
    '個人及護理': [],
  };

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

    buckets[momCategory].push({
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

  // Pick up to 30 best-value items per category so every tab is well-balanced
  const topItems = [];
  let totalMatched = 0;
  for (const cat of Object.keys(buckets)) {
    const arr = buckets[cat];
    totalMatched += arr.length;
    arr.sort((a, b) => b.spread - a.spread || b.offers.length - a.offers.length);
    topItems.push(...arr.slice(0, 30));
  }
  topItems.sort((a, b) => b.spread - a.spread || b.offers.length - a.offers.length);

  if (topItems.length === 0) {
    console.log('[sync:pricewatch] Parsed 0 items — preserving existing seed file.');
    return;
  }

  const payload = {
    sourceName: '香港消費者委員會《網上價格一覽通》(DATA.GOV.HK)',
    sourceUrl: 'https://data.gov.hk/tc-data/dataset/cc-pricewatch-pricewatch',
    lastSyncedAt: new Date().toISOString(),
    isSampleData: false,
    totalMatched,
    items: topItems,
  };

  await fs.writeFile(OUTPUT_PATH, JSON.stringify(payload, null, 2) + '\n', 'utf8');
  console.log(`[sync:pricewatch] Wrote ${topItems.length} balanced items (matched ${totalMatched}) to ${OUTPUT_PATH}`);
}

main().catch((err) => {
  console.error('[sync:pricewatch] Warning:', err.message);
  process.exitCode = 0;
});
