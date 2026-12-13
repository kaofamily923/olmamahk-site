/**
 * Sync Hong Kong EDB SSPA School Net Information (DATA.GOV.HK)
 * Endpoint: https://www.edb.gov.hk/attachment/datagovhk/SSPA_SchServingNet_tc.csv
 *
 * Parses the official CSV columns (Net, Dist, Sch_Code, Sch_Name, HK1..NT9)
 * into src/data/sspa-schools.json for olmamahk.com/tools/sspa-schools/.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

const SOURCE_URL = 'https://www.edb.gov.hk/attachment/datagovhk/SSPA_SchServingNet_tc.csv';
const OUTPUT_PATH = path.resolve('src/data/sspa-schools.json');

export const NET_NAMES = {
  HK1: '中西區',
  HK2: '灣仔區',
  HK3: '香港東區',
  HK4: '香港南區',
  KL1: '油尖旺區',
  KL2: '深水埗區',
  KL3: '九龍城區',
  KL4: '黃大仙區',
  KL5: '觀塘區',
  NT1: '葵青區',
  NT2: '荃灣區',
  NT3: '屯門區',
  NT4: '元朗區',
  NT5: '北區',
  NT6: '大埔區',
  NT7: '沙田區',
  NT8: '西貢區',
  NT9: '離島區',
};

const ALL_NET_CODES = Object.keys(NET_NAMES);

function parseCsvLine(line) {
  const result = [];
  let cur = '';
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === ',' && !inQuotes) {
      result.push(cur.trim());
      cur = '';
    } else {
      cur += ch;
    }
  }
  result.push(cur.trim());
  return result;
}

async function main() {
  console.log('[sync:sspa] Fetching EDB SSPA School Net CSV...');
  const res = await fetch(SOURCE_URL, { headers: { 'User-Agent': 'olmamahk.com/1.0' } });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} fetching ${SOURCE_URL}`);
  }

  const csvText = (await res.text()).replace(/^\uFEFF/, '');
  const lines = csvText.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) {
    throw new Error('CSV appears empty');
  }

  const headers = parseCsvLine(lines[0]);
  const idxNet = headers.findIndex((h) => /^net$|所屬.*網/i.test(h));
  const idxCode = headers.findIndex((h) => /^sch_?code$|^sch_?no$|編號/i.test(h));
  const idxName = headers.findIndex((h) => /^sch_?name$|學校名稱/i.test(h));

  const schools = [];
  for (let i = 1; i < lines.length; i++) {
    const cols = parseCsvLine(lines[i]);
    const homeNet = (cols[idxNet] || '').toUpperCase();
    const rawCode = idxCode >= 0 ? (cols[idxCode] || '').trim() : '';
    const code = rawCode || `SCH-${i}`;
    const name = cols[idxName] || '';
    if (!homeNet || !name) continue;

    const servingNets = [];
    for (const netCode of ALL_NET_CODES) {
      const colIdx = headers.findIndex((h) => h.toUpperCase() === netCode);
      if (colIdx >= 0) {
        const val = (cols[colIdx] || '').trim();
        if (val && val !== '0' && val.toUpperCase() !== 'N' && val !== '否' && val !== '-') {
          servingNets.push(netCode);
        }
      }
    }
    if (!servingNets.includes(homeNet)) {
      servingNets.unshift(homeNet);
    }

    schools.push({
      code,
      name,
      homeNet,
      district: NET_NAMES[homeNet] || homeNet,
      servingNets,
    });
  }

  if (schools.length === 0) {
    console.log('[sync:sspa] Parsed 0 rows — preserving existing seed file.');
    return;
  }

  const payload = {
    sourceName: '香港教育局《中學學位分配辦法學校網資料》(DATA.GOV.HK)',
    sourceUrl: 'https://data.gov.hk/tc-data/dataset/hk-edb-sspa-sspa-schservingnet',
    lastSyncedAt: new Date().toISOString(),
    isSampleData: false,
    nets: NET_NAMES,
    schools,
  };

  await fs.writeFile(OUTPUT_PATH, JSON.stringify(payload, null, 2) + '\n', 'utf8');
  console.log(`[sync:sspa] Wrote ${schools.length} schools to ${OUTPUT_PATH}`);
}

main().catch((err) => {
  console.error('[sync:sspa] Warning:', err.message);
  process.exitCode = 0; // Keep build green when offline
});
