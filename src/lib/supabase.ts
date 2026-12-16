import { createClient } from '@supabase/supabase-js';

export const SUPABASE_URL = 'https://hvppnkqqvweyqcvnqpoq.supabase.co';
export const SUPABASE_PUBLISHABLE_KEY = 'sb_publishable_Xn2TG9EWzlHSXie7aIkkdQ_YwlhWIkj';

export const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
  auth: {
    persistSession: true,
    autoRefreshToken: true,
  },
});

export interface CmsVideo {
  id: string;
  title: string;
  summary: string;
  platform: 'youtube' | 'facebook';
  video_url: string;
  thumbnail_url: string;
  category: string;
  duration: string;
  ai_labeled: boolean;
  sort_order: number;
  is_published: boolean;
  created_at?: string;
}

export interface CmsArticle {
  id: string;
  slug: string;
  title: string;
  excerpt: string;
  category: string;
  content_md: string;
  gemini_prompt: string;
  human_check_note: string;
  cover_image: string;
  sort_order: number;
  is_published: boolean;
  created_at?: string;
  updated_at?: string;
}

/** Extract YouTube video ID from standard watch, share, shorts, or embed URLs */
export function extractYouTubeId(url: string): string | null {
  try {
    const u = new URL(url.trim());
    if (u.hostname.includes('youtu.be')) {
      return u.pathname.replace('/', '').split('/')[0] || null;
    }
    if (u.hostname.includes('youtube.com')) {
      if (u.searchParams.get('v')) return u.searchParams.get('v');
      const parts = u.pathname.split('/').filter(Boolean);
      const idx = parts.findIndex((p) => ['shorts', 'embed', 'live'].includes(p));
      if (idx >= 0 && parts[idx + 1]) return parts[idx + 1];
    }
  } catch {
    return null;
  }
  return null;
}

/** Auto-pick thumbnail: custom thumbnail -> YouTube HD thumb -> local Tofu fallback */
export function resolveVideoThumb(video: Pick<CmsVideo, 'video_url' | 'thumbnail_url'>): string {
  if (video.thumbnail_url && video.thumbnail_url.trim()) {
    return video.thumbnail_url.trim();
  }
  const ytId = extractYouTubeId(video.video_url);
  if (ytId) {
    return `https://i.ytimg.com/vi/${ytId}/hqdefault.jpg`;
  }
  return '/images/hero-family.jpg';
}

/** Escape HTML before safe lightweight Markdown rendering */
export function escapeHtml(str: string): string {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/** Lightweight, XSS-safe Markdown renderer for Cantonese CMS articles */
export function renderSafeMarkdown(md: string): string {
  const lines = String(md || '').replace(/\r\n/g, '\n').split('\n');
  const out: string[] = [];
  let inList = false;

  const formatInline = (text: string) =>
    escapeHtml(text)
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/`([^`]+)`/g, '<code>$1</code>');

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      if (inList) {
        out.push('</ul>');
        inList = false;
      }
      continue;
    }
    if (line.startsWith('### ')) {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<h3>${formatInline(line.slice(4))}</h3>`);
    } else if (line.startsWith('## ')) {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<h2>${formatInline(line.slice(3))}</h2>`);
    } else if (line.startsWith('- ') || line.startsWith('* ')) {
      if (!inList) { out.push('<ul>'); inList = true; }
      out.push(`<li>${formatInline(line.slice(2))}</li>`);
    } else if (line.startsWith('> ')) {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<blockquote>${formatInline(line.slice(2))}</blockquote>`);
    } else {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<p>${formatInline(line)}</p>`);
    }
  }
  if (inList) out.push('</ul>');
  return out.join('\n');
}

/** Build an Astro-compatible .md file with YAML frontmatter (Lecturer Step 5!) */
export function articleToAstroMarkdown(article: CmsArticle): string {
  const safeTitle = String(article.title || '').replace(/"/g, '\\"');
  const safeExcerpt = String(article.excerpt || '').replace(/"/g, '\\"');
  const date = (article.updated_at || article.created_at || new Date().toISOString()).slice(0, 10);
  return `---
title: "${safeTitle}"
slug: "${article.slug}"
category: "${article.category}"
excerpt: "${safeExcerpt}"
sort_order: ${article.sort_order}
is_published: ${article.is_published}
updated_at: "${date}"
---

${article.content_md}
${article.gemini_prompt ? `\n## 即用 Gemini 指令\n\n\`\`\`text\n${article.gemini_prompt}\n\`\`\`\n` : ''}${article.human_check_note ? `\n> **用前檢查：** ${article.human_check_note}\n` : ''}`;
}
