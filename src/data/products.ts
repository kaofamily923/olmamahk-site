export type LaunchStage = 'live' | 'waitlist' | 'coming-soon';

export interface ProductItem {
  id: string;
  phase: 1 | 2 | 3;
  badgePrimary: string;
  badgeSecondary?: string;
  title: string;
  subtitle: string;
  bullets: string[];
  formatNote: string;
  priceText: string;
  priceUnit?: string;
  stage: LaunchStage;
  ctaUrl: string; // Paste Payhip / Gumroad / Google Form link when ready
  featured?: boolean;
  iconCrop?: string;
}

export interface FreebieItem {
  id: string;
  phase: 1 | 2;
  badge: string;
  title: string;
  description: string;
  stage: LaunchStage;
  ctaUrl: string; // Paste Google Drive / Payhip free link / Google Form link
  ctaLabel?: string;
}

/**
 * PIECE-BY-PIECE LAUNCH CONTROL
 * Flip any product's `stage` from 'coming-soon' -> 'waitlist' -> 'live'
 * and paste its `ctaUrl` when that specific product is ready.
 * You do NOT need to launch everything at once!
 */
export const PAID_PRODUCTS: ProductItem[] = [
  {
    id: 'cat-video-prompts',
    phase: 1,
    badgePrimary: 'Phase 1 · 1月中首推',
    badgeSecondary: '最易上手',
    title: '巨貓短片指令包',
    subtitle: '想自己整？將你隻貓變成巨型貓幫手，整一條好似豆腐咁嘅 AI 短片。',
    bullets: [
      '角色設定指令：你隻貓每個鏡頭都一樣',
      '6 個場景分鏡：煮飯、溫書、等門等',
      '圖片變影片嘅步驟，同常見出錯點執',
      '附 AI 標示同私隱提醒',
    ],
    formatNote: 'PDF＋可複製文字版 · 適用即夢、Kling、Gemini 等工具',
    priceText: 'HK$48',
    stage: 'waitlist',
    ctaUrl: '',
  },
  {
    id: 'custom-giant-cat-video',
    phase: 1,
    badgePrimary: 'Phase 1 · 1月中限量試業',
    badgeSecondary: '每批 10 個名額',
    title: '「你隻貓變巨貓」訂製短片',
    subtitle:
      '傳 3 至 5 張你隻貓嘅相，我哋用 AI 整一條 10 秒短片：佢變成 2 米高，喺屋企幫手煮飯、溫書、等門。',
    bullets: [
      '10 秒直度短片（9:16），啱 IG 同 WhatsApp',
      '3 日內交片，包一次修改',
      '新年版：加埋你屋企嘅拜年字句',
      '只傳貓嘅相，唔好有人；交片 30 日後刪除相片',
    ],
    formatNote: '示範片段由 AI 生成，人手剪輯交付',
    priceText: 'HK$128',
    priceUnit: '每條片',
    stage: 'waitlist',
    ctaUrl: '',
    featured: true,
  },
  {
    id: 'master-prompts',
    phase: 2,
    badgePrimary: 'Phase 2 · 1月中預購',
    badgeSecondary: '2月中交付',
    title: '媽媽 Master Prompts 合集',
    subtitle: '由放工前到瞓覺前，6 個場景、50 條即用廣東話指令。',
    bullets: [
      '返工：週報、難寫 email、會議紀錄',
      '學校：通告、手冊、溫習時間表',
      '屋企：雪櫃剩餸晚餐、家務分工',
      '仔女同毛孩：睡前故事、貓保姆交帶、睇獸醫問題清單',
    ],
    formatNote: 'PDF＋可複製文字版 · 每條附「用前檢查」',
    priceText: 'HK$68',
    stage: 'coming-soon',
    ctaUrl: '',
  },
  {
    id: 'chore-chart',
    phase: 3,
    badgePrimary: 'Phase 3 · 之後推出',
    title: '豆腐家務獎勵表',
    subtitle: '同 4 至 8 歲小朋友一齊用：做完家務，就貼一張豆腐貼紙。',
    bullets: [
      '每週獎勵表，A4 PDF',
      '24 款豆腐貼紙，印喺貼紙紙就用得',
      '按年齡分嘅家務建議',
    ],
    formatNote: 'PDF · A4 屋企即印即用',
    priceText: 'HK$28',
    stage: 'coming-soon',
    ctaUrl: '',
  },
  {
    id: 'calendar-2027',
    phase: 3,
    badgePrimary: 'A4 PDF 版已免費開放！',
    badgeSecondary: '桌布加推籌備中',
    title: '2027 豆腐月曆（手機桌布＋A5 座枱版）',
    subtitle: '12 個月手繪豆腐陪你返工到十二月！標準 A4 橫版 PDF 現正限時免費下載。',
    bullets: [
      'A4 橫版 13 頁手繪香港假期月曆 PDF（現已免費！）',
      '籌備中：12 張手機鎖屏桌布＋A5 雙面座枱印製版',
      '附香港公眾假期、廿四節氣及全年請假攻略',
    ],
    formatNote: 'PDF · A4 橫版已開放免費下載',
    priceText: 'HK$28',
    priceUnit: 'A4 PDF 免費',
    stage: 'live',
    ctaUrl: '/calendar/',
  },
];

export const BUNDLE_OFFER = {
  badge: 'Phase 2 · 2月推出',
  title: '套裝：巨貓短片指令包＋Master Prompts',
  compareText: '分開買 HK$116',
  priceText: 'HK$98',
  stage: 'coming-soon' as LaunchStage,
  ctaUrl: '',
};

export const FREE_DOWNLOADS: FreebieItem[] = [
  {
    id: 'free-10-cards',
    phase: 1,
    badge: '即時可用',
    title: '10 張 AI 指令卡',
    description: '返工、溫書、屋企雜務，即 copy 即用。喺我哋 Facebook 任何一條片留言「貓」都收到。',
    stage: 'waitlist',
    ctaUrl: '',
    ctaLabel: '免費登記攞 10 張',
  },
  {
    id: 'free-wallpapers',
    phase: 1,
    badge: '12月免費送',
    title: '2027 豆腐手機桌布',
    description: '每月換一張，開電話就見到豆腐提醒你準時放工。',
    stage: 'coming-soon',
    ctaUrl: '',
  },
  {
    id: 'free-cny-pack',
    phase: 2,
    badge: '1月中限定',
    title: '拜年圖文包',
    description: '用 AI 整你屋企同隻貓做主角嘅拜年卡，同 WhatsApp 祝福語（唔使上載真人相）。',
    stage: 'coming-soon',
    ctaUrl: '',
  },
];

export const TONIGHT_PROMPTS = [
  {
    id: 'prompt-report',
    tag: '返工 · 19:00',
    title: '放工前 5 分鐘整好週報',
    prompt: `你係我嘅工作助手。以下係我今個禮拜嘅工作筆記，已經刪走公司名同客戶資料：【貼上筆記】

請整理成一份週報：
1. 三點本週重點成果
2. 進行中嘅事同下一步
3. 需要上司決定嘅事

每點唔超過兩句，用書面語。唔好加入我冇提供嘅數字或資料。`,
    check: '對返每個數字同日期；貼之前刪走公司同客戶名。',
  },
  {
    id: 'prompt-fridge',
    tag: '屋企 · 20:15',
    title: '影張雪櫃相，諗今晚食乜',
    prompt: `我上載咗一張雪櫃相。請先列出你認到嘅食材，再建議 3 個 20 分鐘內煮到、【5】歲小朋友都啱食嘅晚餐，每個寫材料同步驟。

唔肯定係乜嘅食材，請先問我，唔好估。屋企人唔食：【例如：辣、蝦】。`,
    check: '食物敏感同生熟處理，自己再判斷一次。',
  },
  {
    id: 'prompt-story',
    tag: '仔女 · 21:00',
    title: '用今日一件小事，講個睡前故事',
    prompt: `請寫一個 3 分鐘講得完嘅睡前故事。主角係【5】歲嘅【小朋友花名】，同佢隻貓【貓名】。

今日佢【今日嘅小成就，例如：自己執好書包】。故事要溫柔、結局平靜，最後一句講返佢今日做得好嘅地方。用香港小朋友聽得明嘅廣東話口語。`,
    check: '用花名，唔好用全名；講之前自己睇一次。',
  },
];
