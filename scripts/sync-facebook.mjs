/**
 * Auto-sync latest Facebook Page posts/Reels into src/data/facebook-feed.json
 *
 * Supports THREE modes (easiest first!):
 * 1. Make.com Push Mode (NO Meta Developer App needed!):
 *    Make.com watches @mama.tofu.family and triggers GitHub repository_dispatch
 *    with client_payload { id, message, permalink_url, full_picture, created_time }.
 *    GitHub Actions passes it via DISPATCH_PAYLOAD_JSON and we prepend it instantly!
 * 2. Meta Graph API Mode:
 *    Set FB_PAGE_ID and FB_PAGE_ACCESS_TOKEN in GitHub Secrets.
 * 3. Safe Fallback Mode:
 *    Keeps existing src/data/facebook-feed.json intact if neither is configured yet.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

const OUTPUT_PATH = path.resolve('src/data/facebook-feed.json');
const PAGE_ID = process.env.FB_PAGE_ID;
const ACCESS_TOKEN = process.env.FB_PAGE_ACCESS_TOKEN;
const DISPATCH_PAYLOAD_RAW = process.env.DISPATCH_PAYLOAD_JSON;

// Brand Brain guardrail: automatically exclude off-brand generic tool promos from homepage showcase
const EXCLUDE_KEYWORDS = ['邀請碼', '限時倒數', 'Manus', 'Muse by Meta', '10億Token'];

function detectCategory(message = '') {
  if (message.includes('豆腐小廚房')) return '豆腐小廚房';
  if (message.includes('阿晴媽媽小學堂')) return '阿晴媽媽小學堂';
  if (message.includes('樂樂小學堂')) return '樂樂小學堂';
  if (message.includes('豆腐唱兒歌')) return '豆腐唱兒歌';
  return '豆腐一家';
}

function splitTitleAndSummary(message = '') {
  const cleaned = message
    .replace(/#\S+/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  if (!cleaned) {
    return { title: '豆腐最新短片', summary: '去 Facebook 睇最新一集豆腐日常。' };
  }
  const firstSentence = cleaned.split(/[。！!\n]/)[0].trim();
  const title = firstSentence.slice(0, 34) + (firstSentence.length > 34 ? '…' : '');
  const summary = cleaned.slice(0, 72) + (cleaned.length > 72 ? '…' : '');
  return { title, summary };
}

function toFeedItem(raw) {
  const message = raw.message || raw.description || '';
  const { title, summary } = splitTitleAndSummary(message);
  return {
    id: String(raw.id || Date.now()),
    title: raw.title || title,
    summary: raw.summary || summary,
    url: raw.permalink_url || raw.url || 'https://www.facebook.com/mama.tofu.family',
    thumbnail: raw.full_picture || raw.thumbnail || '/images/hero-family.jpg',
    category: raw.category || detectCategory(message),
    duration: raw.duration || '短片',
    aiLabeled: true,
    publishedAt: String(raw.created_time || raw.publishedAt || new Date().toISOString()).slice(0, 10),
  };
}

async function handleMakeDispatch(rawJson) {
  const incoming = JSON.parse(rawJson);
  const message = incoming.message || incoming.description || incoming.title || '';
  if (EXCLUDE_KEYWORDS.some((kw) => message.includes(kw))) {
    console.log('[sync:fb] Incoming Make.com post skipped by Brand Brain filter.');
    return true;
  }

  const existing = JSON.parse(await fs.readFile(OUTPUT_PATH, 'utf8'));
  const newItem = toFeedItem(incoming);
  const deduped = [newItem, ...(existing.items || []).filter((i) => i.id !== newItem.id && i.url !== newItem.url)].slice(0, 6);

  const payload = {
    ...existing,
    lastSyncedAt: new Date().toISOString(),
    syncSource: 'make-instant-webhook',
    items: deduped,
  };

  await fs.writeFile(OUTPUT_PATH, JSON.stringify(payload, null, 2) + '\n', 'utf8');
  console.log(`[sync:fb] Prepended new post from Make.com: ${newItem.title}`);
  return true;
}

async function main() {
  if (
    DISPATCH_PAYLOAD_RAW &&
    DISPATCH_PAYLOAD_RAW.trim() &&
    DISPATCH_PAYLOAD_RAW.trim() !== '{}' &&
    DISPATCH_PAYLOAD_RAW.trim() !== 'null'
  ) {
    const handled = await handleMakeDispatch(DISPATCH_PAYLOAD_RAW);
    if (handled) return;
  }

  if (!PAGE_ID || !ACCESS_TOKEN) {
    console.log('[sync:fb] No Make.com payload or FB Graph API secrets set — keeping existing feed.');
    return;
  }

  const fields = 'id,message,permalink_url,full_picture,created_time';
  const url = `https://graph.facebook.com/v21.0/${encodeURIComponent(PAGE_ID)}/posts?fields=${fields}&limit=15&access_token=${encodeURIComponent(ACCESS_TOKEN)}`;

  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Meta Graph API responded with HTTP ${res.status}: ${await res.text()}`);
  }

  const json = await res.json();
  const rawPosts = Array.isArray(json.data) ? json.data : [];

  const filtered = rawPosts
    .filter((p) => p.message && !EXCLUDE_KEYWORDS.some((kw) => p.message.includes(kw)))
    .slice(0, 6)
    .map(toFeedItem);

  if (filtered.length === 0) {
    console.log('[sync:fb] No matching on-brand posts returned — keeping existing feed.');
    return;
  }

  const payload = {
    pageName: '職場媽媽與毛孩童 Mama & Tofu Family',
    pageUrl: 'https://www.facebook.com/mama.tofu.family',
    lastSyncedAt: new Date().toISOString(),
    syncSource: 'meta-graph-api',
    items: filtered,
  };

  await fs.writeFile(OUTPUT_PATH, JSON.stringify(payload, null, 2) + '\n', 'utf8');
  console.log(`[sync:fb] Updated ${filtered.length} Facebook items in ${OUTPUT_PATH}`);
}

main().catch((err) => {
  console.error('[sync:fb] Warning:', err.message);
  process.exitCode = 0;
});
