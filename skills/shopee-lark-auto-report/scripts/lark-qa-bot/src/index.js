import { answerReturns } from "./donhoan.js";
// Bot hỏi đáp số liệu shop trên Lark + Telegram (Cloudflare Worker, miễn phí 24/7)
// Lark gửi tin nhắn (sự kiện im.message.receive_v1) tới Worker -> hiểu câu hỏi
// (quy tắc tiếng Việt, khi cần mới hỏi Workers AI) -> đọc tab dữ liệu thô qua Lark API
// -> tự tính bằng code -> trả lời. AI chỉ đọc CÂU HỎI, không thấy số liệu, không tự đặt số.
//
// Biến môi trường (Settings > Variables):
//   APP_ID, APP_SECRET, VERIFICATION_TOKEN   (secret)
//   WIKI_TOKEN hoặc SPREADSHEET_TOKEN, SHEET_ID, SHOP_NAME
//   ALLOWED_OPEN_IDS (tuỳ chọn, phân cách dấu phẩy), DEBUG_KEY (tuỳ chọn, để thử /ask)
//   AI_MODEL (tuỳ chọn, mặc định @cf/meta/llama-3.3-70b-instruct-fp8-fast)
// Binding: AI (Workers AI) - tuỳ chọn; không có thì chỉ dùng quy tắc.

const BASE = "https://open.larksuite.com/open-apis";
const DAY = 86400000;
const METRICS = [
  // key, tên, cột (0=A), kiểu, chiều tốt
  ["revenue", "Doanh số", 1, "money", 1],
  ["net_revenue", "Doanh số thực (sau hoàn huỷ)", 2, "money", 1],
  ["orders", "Đơn hàng", 3, "int", 1],
  ["net_orders", "Đơn thực (sau hoàn huỷ)", 4, "int", 1],
  ["cr", "Tỷ lệ chuyển đổi", 5, "pct", 1],
  ["visits", "Lượt truy cập", 6, "int", 1],
  ["clicks", "Lượt nhấp sản phẩm", 7, "int", 1],
  ["ads_revenue", "Doanh số Ads", 8, "money", 1],
  ["ads_cost", "Chi phí Ads", 9, "money", -1],
  ["ads_views", "Lượt xem Ads", 10, "int", 1],
  ["ads_clicks", "Lượt click Ads", 11, "int", 1],
];
const DERIVED = [
  ["roas", "ROAS", "ratio", 1],
  ["ctr", "CTR Ads", "pct", 1],
  ["aov", "Giá trị đơn TB", "money", 1],
  ["cpc", "Chi phí / click Ads", "money", -1],
];
const DEFAULT_KEYS = ["net_revenue", "revenue", "net_orders", "cr", "visits", "ads_cost", "roas"];
const KEYWORDS = [
  [/doanh (số|thu)|doanh số thực|revenue/, ["net_revenue", "revenue"]],
  [/bán (được|thế nào|ra sao|sao)|kết quả|tình hình|tổng quan/, DEFAULT_KEYS],
  [/đơn|order/, ["net_orders", "orders", "aov"]],
  [/chuyển đổi|cr\b|conversion/, ["cr"]],
  [/truy cập|traffic|lượt vào|visit/, ["visits", "clicks"]],
  [/ads|quảng cáo|qc\b|roas|chi phí|cpc|ctr/, ["ads_revenue", "ads_cost", "roas", "ads_views", "ads_clicks", "ctr", "cpc"]],
];

// ---------------- tiện ích ngày ----------------
const vnToday = () => { const d = new Date(Date.now() + 7 * 3600000); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()); };
const fromSerial = (s) => Date.UTC(1899, 11, 30) + Math.round(s) * DAY;
const dmy = (t, year = true) => { const d = new Date(t); const s = `${String(d.getUTCDate()).padStart(2, "0")}/${String(d.getUTCMonth() + 1).padStart(2, "0")}`; return year ? `${s}/${d.getUTCFullYear()}` : s; };
const rangeLabel = (r) => (r.from === r.to ? dmy(r.from) : `${dmy(r.from, false)}–${dmy(r.to)}`);
const mondayOf = (t) => t - ((new Date(t).getUTCDay() + 6) % 7) * DAY;

// ---------------- định dạng số ----------------
const vnInt = (n) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
const vnDec = (n, k = 2) => { const [a, b] = Math.abs(n).toFixed(k).split("."); return (n < 0 ? "-" : "") + vnInt(+a) + "," + b; };
function fmt(n, kind) {
  if (n === null || n === undefined || !isFinite(n)) return "—";
  if (kind === "money") return vnInt(n) + " ₫";
  if (kind === "int") return vnInt(n);
  if (kind === "pct") return vnDec(n) + "%";
  return vnDec(n);
}
function delta(cur, prev, kind, good) {
  if (cur == null || prev == null || !isFinite(cur) || !isFinite(prev)) return "";
  let d, txt;
  if (kind === "pct" || kind === "ratio") { d = cur - prev; txt = vnDec(Math.abs(d)) + (kind === "pct" ? " điểm" : ""); }
  else { if (prev === 0) return cur ? " (mới)" : ""; d = ((cur - prev) / prev) * 100; txt = vnDec(Math.abs(d), 1) + "%"; }
  if (Math.abs(d) < 1e-9) return " (=)";
  const better = (d > 0) === (good > 0);
  return ` (${d > 0 ? "▲" : "▼"} ${txt} ${better ? "🟢" : "🔴"})`;
}

// ---------------- Lark API ----------------
let tokenCache = { v: null, exp: 0 };
let sheetCache = { token: null };
async function tenantToken(env) {
  if (tokenCache.v && Date.now() < tokenCache.exp) return tokenCache.v;
  const r = await fetch(`${BASE}/auth/v3/tenant_access_token/internal`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ app_id: env.APP_ID, app_secret: env.APP_SECRET }),
  });
  const d = await r.json();
  if (d.code !== 0) throw new Error("token: " + d.msg);
  tokenCache = { v: d.tenant_access_token, exp: Date.now() + (d.expire - 300) * 1000 };
  return tokenCache.v;
}
async function lark(env, path, opt = {}) {
  const tok = await tenantToken(env);
  const r = await fetch(BASE + path, { ...opt, headers: { Authorization: `Bearer ${tok}`, "Content-Type": "application/json; charset=utf-8", ...(opt.headers || {}) } });
  const d = await r.json();
  if (d.code !== 0) throw new Error(`${path.split("?")[0]}: ${d.code} ${d.msg}`);
  return d.data;
}
async function spreadsheetToken(env) {
  if (env.SPREADSHEET_TOKEN) return env.SPREADSHEET_TOKEN;
  if (sheetCache.token) return sheetCache.token;
  const d = await lark(env, `/wiki/v2/spaces/get_node?token=${env.WIKI_TOKEN}`);
  sheetCache.token = d.node.obj_token;
  return sheetCache.token;
}
async function loadData(env) {
  const sp = await spreadsheetToken(env);
  const d = await lark(env, `/sheets/v2/spreadsheets/${sp}/values/${env.SHEET_ID}!A2:L1000?valueRenderOption=UnformattedValue`);
  const rows = new Map();
  for (const r of d.valueRange.values || []) {
    if (typeof r[0] !== "number") continue;
    const rec = {};
    for (const [k, , idx, kind] of METRICS) {
      const v = r[idx];
      rec[k] = typeof v === "number" ? (kind === "pct" ? v * 100 : v) : null;
    }
    if (rec.revenue !== null) rows.set(fromSerial(r[0]), rec); // ngày có số shop là đủ; thiếu Ads thì ghi chú
  }
  return rows;
}
async function reply(env, messageId, text) {
  return lark(env, `/im/v1/messages/${messageId}/reply`, { method: "POST", body: JSON.stringify({ msg_type: "text", content: JSON.stringify({ text }) }) });
}

// ---------------- tính tổng một khoảng ----------------
function aggregate(rows, r) {
  const s = Object.fromEntries(METRICS.map(([k]) => [k, 0]));
  const cnt = Object.fromEntries(METRICS.map(([k]) => [k, 0]));
  let n = 0, days = 0;
  for (let t = r.from; t <= r.to; t += DAY) {
    days++;
    const rec = rows.get(t);
    if (!rec) continue;
    n++;
    for (const [k, , , kind] of METRICS) if (kind !== "pct" && rec[k] !== null) { s[k] += rec[k]; cnt[k]++; }
  }
  if (!n) return { n, days };
  for (const [k, , , kind] of METRICS) if (kind !== "pct" && !cnt[k]) s[k] = null;
  // tỷ lệ chuyển đổi cả khoảng = tổng đơn / tổng lượt nhấp (1 ngày: lấy đúng số Shopee)
  s.cr = n === 1 && r.from === r.to ? rows.get(r.from).cr : (s.clicks ? (s.orders / s.clicks) * 100 : null);
  const same = (a, b) => cnt[a] === cnt[b] && cnt[a] > 0;
  s.roas = same("ads_revenue", "ads_cost") && s.ads_cost ? s.ads_revenue / s.ads_cost : null;
  s.ctr = same("ads_clicks", "ads_views") && s.ads_views ? (s.ads_clicks / s.ads_views) * 100 : null;
  s.aov = s.orders ? s.revenue / s.orders : null;
  s.cpc = same("ads_cost", "ads_clicks") && s.ads_clicks ? s.ads_cost / s.ads_clicks : null;
  const missing = {};
  for (const [k, , , kind] of METRICS) if (kind !== "pct" && cnt[k] < n) missing[k] = n - cnt[k];
  if (missing.ads_views) { missing.ctr = missing.ads_views; }
  if (missing.ads_clicks) { missing.ctr = missing.ctr || missing.ads_clicks; missing.cpc = missing.ads_clicks; }
  return { ...s, n, days, missing };
}

// ---------------- hiểu câu hỏi (quy tắc) ----------------
function norm(s) { return s.toLowerCase().replace(/\s+/g, " ").trim(); }
function parseDateToken(tok, today) {
  const m = tok.match(/^(\d{1,2})[\/\-.](\d{1,2})(?:[\/\-.](\d{2,4}))?$/);
  if (!m) return null;
  let y = m[3] ? +m[3] : new Date(today).getUTCFullYear();
  if (y < 100) y += 2000;
  const t = Date.UTC(y, +m[2] - 1, +m[1]);
  if (!m[3] && t > today) return Date.UTC(y - 1, +m[2] - 1, +m[1]);
  return t;
}
function ruleRanges(q, today, latest) {
  const out = [];
  const push = (from, to, pos) => out.push({ from, to, pos });
  const end = Math.min(today - DAY, latest ?? today - DAY);
  let m;
  // khoảng ngày tường minh: "1/12 - 7/12", "từ 1/12 đến 7/12", "01-07/12"
  const reRange = /(?:từ\s*)?(\d{1,2}(?:[\/.]\d{1,2}(?:[\/.]\d{2,4})?)?)\s*(?:-|–|đến|tới|->)\s*(\d{1,2}[\/.]\d{1,2}(?:[\/.]\d{2,4})?)/g;
  const used = [];
  while ((m = reRange.exec(q))) {
    const b = parseDateToken(m[2], today);
    let a = parseDateToken(m[1], today);
    if (!a && /^\d{1,2}$/.test(m[1]) && b) { const bd = new Date(b); a = Date.UTC(bd.getUTCFullYear(), bd.getUTCMonth(), +m[1]); }
    if (a && b) { push(Math.min(a, b), Math.max(a, b), m.index); used.push([m.index, m.index + m[0].length]); }
  }
  const reDate = /\b(\d{1,2}[\/.]\d{1,2}(?:[\/.]\d{2,4})?)\b/g;
  while ((m = reDate.exec(q))) {
    if (used.some(([s, e]) => m.index >= s && m.index < e)) continue;
    const t = parseDateToken(m[1], today);
    if (t) push(t, t, m.index);
  }
  const rel = [
    [/hôm nay/, () => [today, today]],
    [/hôm qua/, () => [today - DAY, today - DAY]],
    [/hôm kia/, () => [today - 2 * DAY, today - 2 * DAY]],
    [/tuần này/, () => [mondayOf(today), mondayOf(today) + 6 * DAY]],
    [/tuần (trước|rồi|vừa rồi)/, () => [mondayOf(today) - 7 * DAY, mondayOf(today) - DAY]],
    [/tháng này/, () => { const d = new Date(today); return [Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1), Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1) - DAY]; }],
    [/tháng (trước|rồi)/, () => { const d = new Date(today); return [Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - 1, 1), Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1) - DAY]; }],
  ];
  for (const [re, f] of rel) { const mm = q.match(re); if (mm) { const [a, b] = f(); push(a, b, mm.index); } }
  const NUM = { một: 1, hai: 2, ba: 3, bốn: 4, năm: 5, sáu: 6, bảy: 7, tám: 8, chín: 9, mười: 10, "mười bốn": 14, "mười lăm": 15, "hai mươi": 20, "ba mươi": 30 };
  if ((m = q.match(/(\d{1,2}|mười bốn|mười lăm|hai mươi|ba mươi|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười) (ngày|hôm) (qua|gần (nhất|đây)|vừa qua|trước|nay)/))) {
    const n = NUM[m[1]] || +m[1];
    if (n) push(end - (n - 1) * DAY, end, m.index);
  }
  const dayMonth = [];
  for (const mm of q.matchAll(/(?:ngày|hôm)?\s*(\d{1,2}) tháng (\d{1,2})(?:(?: năm)? (\d{4}))?/g)) {
    let y = mm[3] ? +mm[3] : new Date(today).getUTCFullYear();
    let t = Date.UTC(y, +mm[2] - 1, +mm[1]);
    if (!mm[3] && t > today) t = Date.UTC(y - 1, +mm[2] - 1, +mm[1]);
    push(t, t, mm.index); dayMonth.push([mm.index, mm.index + mm[0].length]);
  }
  if ((m = q.match(/dạo này|gần đây|thời gian (này|qua)|mấy hôm nay|mấy ngày nay/)) && !out.length) push(end - 6 * DAY, end, m.index);
  if ((m = q.match(/đầu tháng (tới|đến) (giờ|nay)|từ đầu tháng/))) { const d = new Date(today); push(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1), Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1) - DAY, m.index); }
  if ((m = q.match(/đầu tuần (tới|đến) (giờ|nay)|từ đầu tuần/))) push(mondayOf(today), mondayOf(today) + 6 * DAY, m.index);
  for (const mm of q.matchAll(/tháng (\d{1,2})(?:[\/ ](\d{4}))?/g)) {
    if (dayMonth.some(([a, b]) => mm.index >= a && mm.index < b)) continue;
    let y = mm[2] ? +mm[2] : new Date(today).getUTCFullYear(); const mo = +mm[1] - 1;
    if (!mm[2] && Date.UTC(y, mo, 1) > today) y -= 1;
    push(Date.UTC(y, mo, 1), Date.UTC(y, mo + 1, 1) - DAY, mm.index);
  }
  return out.sort((a, b) => a.pos - b.pos).map(({ from, to }) => ({ from, to }));
}

async function aiRanges(env, q, today) {
  if (!env.AI) return null;
  const wd = (new Date(today).getUTCDay() + 6) % 7;
  const sys = `Hôm nay là ${wd < 6 ? "thứ " + (wd + 2) : "Chủ nhật"}, ${dmy(today)}. Người dùng hỏi số liệu bán hàng. Trích các khoảng thời gian trong câu hỏi.
Chỉ trả về JSON, không giải thích: {"ranges":[{"from":"dd/mm/yyyy","to":"dd/mm/yyyy"}],"compare":true|false,"about_data":true|false}
- ranges: theo thứ tự xuất hiện; 1 ngày thì from=to. Tuần bắt đầu thứ Hai.
- compare: true nếu người dùng muốn so sánh.
- about_data: false nếu câu không hỏi về số liệu/bán hàng (chào hỏi, chuyện khác).`;
  try {
    const out = await env.AI.run(env.AI_MODEL || "@cf/meta/llama-3.3-70b-instruct-fp8-fast", {
      messages: [{ role: "system", content: sys }, { role: "user", content: q }], max_tokens: 200, temperature: 0,
    });
    const raw = out?.response ?? out?.choices?.[0]?.message?.content ?? out?.result?.response ?? "";
    let j;
    if (raw && typeof raw === "object") j = raw;
    else { const txt = String(raw); j = JSON.parse(txt.slice(txt.indexOf("{"), txt.lastIndexOf("}") + 1)); }
    const ranges = (j.ranges || []).map((r) => ({ from: parseDateToken(r.from, today + 400 * DAY), to: parseDateToken(r.to, today + 400 * DAY) }))
      .filter((r) => r.from && r.to).map((r) => ({ from: Math.min(r.from, r.to), to: Math.max(r.from, r.to) }));
    return { ranges, compare: !!j.compare, about: j.about_data !== false };
  } catch (e) {
    globalThis.__aiErr = String(e && e.message || e);
    return null;
  }
}

// ---------------- trả lời ----------------
const HELP = (shop, ret) => `Mình là bot số liệu ${shop}. Bạn cứ hỏi tự nhiên, ví dụ:

📊 Bán hàng
• Hôm qua bán được bao nhiêu?
• Tuần này so với tuần trước thế nào?
• Doanh số 1/12 đến 7/12
• So sánh 01/12 với 02/12

📣 Quảng cáo
• Quảng cáo 7 ngày qua, ROAS bao nhiêu?
${ret ? `
📦 Đơn hoàn
• Đơn hoàn (tổng quan từng nhóm)
• Đơn hoàn nào sắp hết hạn? / quá hạn?
• Hàng nào đang về? / đã về chờ kiểm?
• Đơn 260101ABCDEFGH (tra 1 đơn, thay bằng mã của bạn)
• Đơn hoàn nghi thất lạc / đã xong
• Khách hoàn nhiều

Đơn hoàn đọc từ Shopee theo lịch mỗi ngày, khi máy bật. Bot chỉ trả lời số liệu, chưa phân tích nguyên nhân và chưa nhận lệnh sửa dữ liệu.
` : ""}
Số liệu cập nhật mỗi sáng cho ngày hôm trước.`;

// opts.returns = true: cho hỏi đơn hoàn (bật cho Lark nội bộ và /ask; KHÔNG bật cho Telegram vì có tên khách hàng). Cần biến RETURNS_SPREADSHEET.
export async function answer(env, question, opts = {}) {
  const shop = env.SHOP_NAME || "shop";
  opts = { ...opts, returns: !!(opts.returns && env.RETURNS_SPREADSHEET) }; // chưa cài đơn hoàn -> không nhắc tới trong hướng dẫn
  const q = norm(question.replace(/@_user_\d+/g, " "));
  if (opts.returns) { const r = await answerReturns(env, lark, shop, q); if (r) return r; }
  if (!q || /^(\/?help|\/?start|hướng dẫn|giúp|menu)$/.test(q)) return HELP(shop, opts.returns);
  const today = vnToday();
  const rows = await loadData(env);
  if (!rows.size) return "Sheet chưa có ngày nào đủ số liệu.";
  const dates = [...rows.keys()].sort((a, b) => a - b);
  const first = dates[0], latest = dates[dates.length - 1];

  let ranges = ruleRanges(q, today, latest);
  // câu có từ bổ nghĩa (đầu/cuối/giữa/nửa/đầu tiên/cuối cùng...) -> quy tắc dễ hiểu quá rộng, để AI hiểu trước
  if (/(^|\s)(đầu|cuối|giữa|nửa|trừ|ngoại trừ)(\s|$)/.test(q.replace(/đầu (tháng|tuần) (tới|đến) (giờ|nay)|từ đầu (tháng|tuần)/g, ""))) {
    const ai = await aiRanges(env, question, today);
    if (ai && !ai.about) return HELP(shop, opts.returns);
    if (ai && ai.ranges.length) ranges = ai.ranges;
  }
  let wantCompare = /so (với|sánh)|\bvs\b|thay đổi|tăng|giảm|chênh/.test(q);
  const hasDataWord = KEYWORDS.some(([re]) => re.test(q)) || wantCompare || /bao nhiêu|số liệu|báo cáo|thế nào|ra sao|kết quả/.test(q);
  if (ranges.length && !hasDataWord && q.split(" ").length > 3) {
    const ai = await aiRanges(env, question, today);
    if (ai && !ai.about) return HELP(shop, opts.returns);
  }
  if (!ranges.length) {
    const ai = await aiRanges(env, question, today);
    if (ai && !ai.about) return HELP(shop, opts.returns);
    if (ai && ai.ranges.length) { ranges = ai.ranges; wantCompare = wantCompare || ai.compare; }
  }
  const notes = [];
  const dataWords = KEYWORDS.some(([re]) => re.test(q)) || wantCompare || /bao nhiêu|số liệu|báo cáo|thế nào|ra sao/.test(q);
  if (!ranges.length) {
    if (!dataWords) return HELP(shop, opts.returns);
    ranges = [{ from: latest, to: latest }]; wantCompare = true; notes.push(`(Mình hiểu là hỏi ngày có số gần nhất: ${dmy(latest)}.)`);
  }
  ranges = ranges.slice(0, 2);
  // 2 khoảng: khoảng mới hơn là chính, khoảng cũ hơn để so sánh
  if (ranges.length === 2 && ranges[1].from > ranges[0].from) ranges.reverse();
  // hôm nay chưa có số
  if (ranges[0].from === today && ranges[0].to === today) {
    notes.push(`Số của hôm nay (${dmy(today)}) chỉ có sau khi cập nhật sáng mai. Dưới đây là ngày gần nhất đã có: ${dmy(latest)}.`);
    ranges[0] = { from: latest, to: latest };
    wantCompare = true;
  }
  // khoảng chưa kết thúc -> cắt tới ngày có số gần nhất
  let cut = 0;
  for (const [i, r] of ranges.entries()) if (r.to > latest && r.from <= latest) { if (i === 0) cut = r.to - latest; r.to = latest; }
  let main = ranges[0];
  let comp = ranges[1] || null;
  // khoảng chính chưa kết thúc (vd tuần này) -> cắt khoảng so sánh cho cùng số ngày
  if (comp && cut && comp.to - comp.from > main.to - main.from) comp = { from: comp.from, to: comp.from + (main.to - main.from) };
  if (!comp && wantCompare) { const len = main.to - main.from + DAY; comp = { from: main.from - len, to: main.to - len }; }

  const A = aggregate(rows, main);
  if (!A.n) return `Chưa có số liệu cho ${rangeLabel(main)}. Sheet hiện có từ ${dmy(first)} đến ${dmy(latest)}.`;
  const B = comp ? aggregate(rows, comp) : null;

  // chỉ số cần hiện
  let keys = [];
  for (const [re, ks] of KEYWORDS) if (re.test(q)) keys.push(...ks);
  keys = [...new Set(keys.length ? keys : DEFAULT_KEYS)];
  const defs = Object.fromEntries([...METRICS.map(([k, n, , kind, g]) => [k, [n, kind, g]]), ...DERIVED.map(([k, n, kind, g]) => [k, [n, kind, g]])]);

  const lines = [];
  lines.push(`📊 ${shop} · ${rangeLabel(main)}${A.n < A.days ? ` (có số ${A.n}/${A.days} ngày)` : ""}`);
  if (B) lines.push(B.n ? `so với ${rangeLabel(comp)}${B.n < B.days ? ` (có số ${B.n}/${B.days} ngày)` : ""}` : `(không có số của ${rangeLabel(comp)} để so sánh)`);
  for (const k of keys) {
    const [name, kind, good] = defs[k];
    const prev = B && B.n ? B[k] : null;
    const miss = A.missing && A.missing[k] ? (A[k] == null ? " (chưa có số)" : ` (thiếu ${A.missing[k]} ngày)`) : "";
    const cmpOk = prev != null && !(B.missing && B.missing[k]) && !(A.missing && A.missing[k]);
    lines.push(`• ${name}: ${fmt(A[k], kind)}${miss}${cmpOk ? delta(A[k], prev, kind, good) : ""}`);
  }
  if (B && B.n && (A.n < A.days || B.n < B.days) && A.n !== B.n) lines.push("⚠️ Hai khoảng có số ngày dữ liệu khác nhau, so sánh chỉ mang tính tham khảo.");
  if (keys.includes("ads_views")) lines.push("Lượt xem Ads có thể là số làm tròn từ trang Shopee.");
  return [...notes, ...lines].join("\n");
}



// ================= LARK: tự nhận nhóm =================
// Bot được thêm vào nhóm -> lưu nhóm vào KV "larkgroup:<chat_id>".
// Người thêm là quản lý (LARK_ADMIN_OPEN_ID) -> tự vào danh sách nhận báo cáo 9:00.
// Người khác thêm -> chờ quản lý nhắn riêng bot "duyệt nhóm <mã>" / "từ chối nhóm <mã>".
// Quản lý nhắn riêng bot: "danh sách nhóm". Trong nhóm, quản lý @bot "tắt báo cáo" / "bật báo cáo".
const gio = (env) => env.SEND_TIME || "9:00"; // giờ gửi báo cáo, chỉ để hiện trong tin nhắn
const shortCode = (chatId) => chatId.slice(-6);
const larkSend = (env, chatId, text) => lark(env, `/im/v1/messages?receive_id_type=chat_id`, { method: "POST", body: JSON.stringify({ receive_id: chatId, msg_type: "text", content: JSON.stringify({ text }) }) });
const larkSendUser = (env, openId, text) => lark(env, `/im/v1/messages?receive_id_type=open_id`, { method: "POST", body: JSON.stringify({ receive_id: openId, msg_type: "text", content: JSON.stringify({ text }) }) });
async function chatName(env, chatId, fallback) {
  try { return (await lark(env, `/im/v1/chats/${chatId}`)).name || fallback; } catch { return fallback || chatId; }
}
async function larkGroupEvent(env, type, ev) {
  const chatId = ev.chat_id;
  if (!chatId || !env.KV) return;
  const key = `larkgroup:${chatId}`;
  if (type === "im.chat.member.bot.deleted_v1") { await env.KV.delete(key); return; }
  const by = ev.operator_id?.open_id;
  const name = ev.name || await chatName(env, chatId, chatId);
  const isAdmin = env.LARK_ADMIN_OPEN_ID && by === env.LARK_ADMIN_OPEN_ID;
  await kvPut(env, key, { name, added_by: by, approved: !!isAdmin, subscribed: true, at: Date.now() });
  const shop = env.SHOP_NAME || "shop";
  if (isAdmin) {
    await larkSend(env, chatId, `👋 Chào cả nhóm! Từ sáng mai nhóm sẽ nhận báo cáo ${shop} lúc ${gio(env)} mỗi ngày.\nMuốn hỏi số liệu, @bot rồi hỏi tự nhiên, vd: "@bot tuần này so với tuần trước".`);
  } else {
    await larkSend(env, chatId, `👋 Bot đã vào nhóm. Bạn có thể @bot để hỏi số liệu ${shop}. Báo cáo tự động ${gio(env)} sẽ bật khi quản lý duyệt nhóm.`);
    if (env.LARK_ADMIN_OPEN_ID) await larkSendUser(env, env.LARK_ADMIN_OPEN_ID, `🔔 Có người vừa thêm bot vào nhóm "${name}".\nNhắn "duyệt nhóm ${shortCode(chatId)}" để nhóm nhận báo cáo ${gio(env)} hằng ngày, hoặc "từ chối nhóm ${shortCode(chatId)}".`);
  }
}
async function larkAdminCommand(env, text, msg, sender) {
  const q = norm(text.replace(/@_user_\d+/g, " "));
  const isCmd = /^(danh sách nhóm|(duyệt|từ chối) nhóm \S+|(tắt|bật) báo cáo)$/.test(q);
  if (!isCmd || !env.KV) return null;
  if (!env.LARK_ADMIN_OPEN_ID || sender !== env.LARK_ADMIN_OPEN_ID) return "Chỉ quản lý bot mới làm được việc này.";
  let m;
  if (/^danh sách nhóm$/.test(q)) {
    const list = await env.KV.list({ prefix: "larkgroup:" });
    if (!list.keys.length) return "Chưa có nhóm nào.";
    const lines = [];
    for (const k of list.keys) {
      const g = await kvGet(env, k.name); const id = k.name.split(":")[1];
      lines.push(`• ${g?.name || id} – ${g?.approved ? (g.subscribed === false ? "đã duyệt, đang tắt báo cáo" : "✅ nhận báo cáo") : "⏳ chờ duyệt"} (mã ${shortCode(id)})`);
    }
    return "Các nhóm Lark có bot:\n" + lines.join("\n");
  }
  if ((m = q.match(/^(duyệt|từ chối) nhóm (\S+)$/))) {
    const list = await env.KV.list({ prefix: "larkgroup:" });
    const k = list.keys.find((x) => x.name.endsWith(m[2]));
    if (!k) return `Không tìm thấy nhóm có mã ${m[2]}. Gõ "danh sách nhóm" để xem.`;
    const g = (await kvGet(env, k.name)) || {}; const id = k.name.split(":")[1];
    if (m[1] === "duyệt") {
      await kvPut(env, k.name, { ...g, approved: true, subscribed: true });
      await larkSend(env, id, `✅ Nhóm đã được duyệt. Từ sáng mai nhóm nhận báo cáo lúc ${gio(env)}.`);
      return `Đã duyệt nhóm "${g.name || id}".`;
    }
    await kvPut(env, k.name, { ...g, approved: false });
    return `Đã từ chối nhóm "${g.name || id}" (nhóm vẫn hỏi số được nhưng không nhận báo cáo tự động).`;
  }
  if (msg.chat_type === "group" && (m = q.match(/^(tắt|bật) báo cáo$/))) {
    const key = `larkgroup:${msg.chat_id}`; const g = (await kvGet(env, key)) || { name: await chatName(env, msg.chat_id, msg.chat_id), approved: true };
    await kvPut(env, key, { ...g, approved: true, subscribed: m[1] === "bật" });
    return m[1] === "bật" ? `Đã bật báo cáo ${gio(env)} cho nhóm này.` : `Đã tắt báo cáo ${gio(env)} cho nhóm này.`;
  }
  return null;
}

// ================= LARK: nhắn riêng – đăng ký / huỷ nhận báo cáo =================
// Mỗi người tự quyết trong chat riêng với bot: "bật báo cáo" / "tắt báo cáo". Lưu KV "larkuser:<open_id>".
// Mặc định KHÔNG nhận (chỉ hỏi đáp). lark_report.py --dm gửi cho mọi larkuser đang subscribed.
// Quản lý nhắn riêng "danh sách người nhận" để xem.
const larkDmHint = (env) => `Muốn nhận báo cáo tự động ${gio(env)} mỗi sáng qua tin nhắn riêng, gõ "bật báo cáo" (gõ "tắt báo cáo" để huỷ).`;
async function larkUserName(env, openId) {
  try { const u = (await lark(env, `/contact/v3/users/${openId}?user_id_type=open_id`)).user; if (u?.name) return u.name; } catch {}
  return "";
}
async function larkUserCommand(env, text, msg, sender) {
  if (msg.chat_type !== "p2p" || !env.KV || !sender) return null;
  const q = norm(text.replace(/@_user_\d+/g, " "));
  if (/^danh sách người nhận$/.test(q)) {
    if (!env.LARK_ADMIN_OPEN_ID || sender !== env.LARK_ADMIN_OPEN_ID) return "Chỉ quản lý bot mới xem được danh sách này.";
    const list = await env.KV.list({ prefix: "larkuser:" });
    const on = [], off = [];
    for (const k of list.keys) {
      const u = await kvGet(env, k.name); const id = k.name.split(":")[1];
      const label = (u?.name || `mã …${id.slice(-6)}`) + (id === env.LARK_ADMIN_OPEN_ID ? " (bạn)" : "");
      (u?.subscribed ? on : off).push(label);
    }
    return `Nhắn riêng Lark – đang nhận báo cáo ${gio(env)} (${on.length}):\n` + (on.length ? on.map((x) => "• " + x).join("\n") : "• (chưa có ai)") +
      (off.length ? `\nĐã tắt (${off.length}):\n` + off.map((x) => "• " + x).join("\n") : "");
  }
  let m = q.match(/^(bật|mở|đăng ký|nhận|tắt|huỷ|hủy|dừng|ngừng)( nhận)? báo cáo( hằng ngày| hàng ngày| \d{1,2}:\d{2}| tự động)?$/);
  if (!m) return null;
  const on = /^(bật|mở|đăng ký|nhận)$/.test(m[1]);
  const key = `larkuser:${sender}`;
  const u = (await kvGet(env, key)) || { at: Date.now() };
  if (!u.name) u.name = await larkUserName(env, sender);
  await kvPut(env, key, { ...u, subscribed: on, updated_at: Date.now() });
  return on ? `✅ Đã bật: từ sáng mai bạn nhận báo cáo lúc ${gio(env)} qua tin nhắn riêng. Gõ "tắt báo cáo" bất cứ lúc nào để huỷ.`
            : "Đã tắt báo cáo tự động qua tin nhắn riêng. Bạn vẫn hỏi số liệu bình thường. Gõ \"bật báo cáo\" để nhận lại.";
}

// ================= TELEGRAM =================
// Biến: TG_BOT_TOKEN, TG_WEBHOOK_SECRET, TG_ADMIN_CODE, TG_INVITE_CODE (secret); KV binding: KV
// Người dùng: mở link mời t.me/<bot>?start=<TG_INVITE_CODE> -> được duyệt luôn.
// Người lạ nhắn bot -> bot báo quản lý (nút Duyệt / Từ chối).
// Quản lý: gửi "/admin <TG_ADMIN_CODE>" một lần để nhận quyền quản lý.
// Lệnh người dùng: "tắt báo cáo" / "bật báo cáo" (nhận ảnh báo cáo 9:00 hằng ngày).
const TG = (env, method, body) => fetch(`https://api.telegram.org/bot${env.TG_BOT_TOKEN}/${method}`, {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
}).then((r) => r.json());
const kvGet = async (env, k) => { const v = await env.KV.get(k); return v ? JSON.parse(v) : null; };
const kvPut = (env, k, v) => env.KV.put(k, JSON.stringify(v));
const who = (u, chat) => chat && chat.type !== "private" ? `nhóm "${chat.title}"` : [u?.first_name, u?.last_name].filter(Boolean).join(" ") + (u?.username ? ` (@${u.username})` : "");
const TG_HELP = (shop) => HELP(shop).replace("Số liệu cập nhật", "Gõ \"tắt báo cáo\" nếu không muốn nhận ảnh báo cáo mỗi sáng.\nSố liệu cập nhật");

async function tgAdmins(env) { return (await kvGet(env, "admins")) || []; }

async function tgHandle(env, upd) {
  // nút Duyệt / Từ chối của quản lý
  if (upd.callback_query) {
    const cq = upd.callback_query;
    const admins = await tgAdmins(env);
    if (!admins.includes(cq.from.id)) return TG(env, "answerCallbackQuery", { callback_query_id: cq.id, text: "Bạn không phải quản lý." });
    const [act, id] = String(cq.data || "").split(":");
    const req = (await kvGet(env, `req:${id}`)) || { name: id };
    if (act === "ok") {
      await kvPut(env, `user:${id}`, { name: req.name, subscribed: true, approved_at: Date.now() });
      await TG(env, "sendMessage", { chat_id: id, text: "✅ Bạn đã được cấp quyền.\n\n" + TG_HELP(env.SHOP_NAME || "shop") });
    } else {
      await TG(env, "sendMessage", { chat_id: id, text: "Yêu cầu xem số liệu chưa được chấp thuận." });
    }
    await env.KV.delete(`req:${id}`);
    await TG(env, "editMessageText", { chat_id: cq.message.chat.id, message_id: cq.message.message_id, text: `${act === "ok" ? "✅ Đã duyệt" : "❌ Đã từ chối"}: ${req.name}` });
    return TG(env, "answerCallbackQuery", { callback_query_id: cq.id });
  }
  const m = upd.message;
  if (!m || !m.text) return;
  const chat = m.chat, isGroup = chat.type !== "private";
  let text = m.text.trim();
  const me = env.TG_BOT_USERNAME ? "@" + env.TG_BOT_USERNAME.replace(/^@/, "") : null;
  if (isGroup) {
    const mentioned = me && text.toLowerCase().includes(me.toLowerCase());
    const replyToBot = m.reply_to_message?.from?.is_bot;
    if (!mentioned && !replyToBot && !text.startsWith("/")) return;
  }
  if (me) text = text.replace(new RegExp(me.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "ig"), " ").trim();
  text = text.replace(/^\/(\w+)@\w+/, "/$1");
  const id = chat.id;
  const shop = env.SHOP_NAME || "shop";

  // nhận quyền quản lý
  if (/^\/admin\s+/.test(text)) {
    if (!isGroup && env.TG_ADMIN_CODE && text.split(/\s+/)[1] === env.TG_ADMIN_CODE) {
      const admins = await tgAdmins(env);
      if (!admins.includes(id)) admins.push(id);
      await kvPut(env, "admins", admins);
      await kvPut(env, `user:${id}`, { name: who(m.from), subscribed: true, approved_at: Date.now(), admin: true });
      return TG(env, "sendMessage", { chat_id: id, text: "🔑 Bạn đã là quản lý bot. Khi có người lạ xin quyền, bot sẽ hỏi bạn ở đây." });
    }
    return TG(env, "sendMessage", { chat_id: id, text: "Mã quản lý không đúng." });
  }
  let user = await kvGet(env, `user:${id}`);
  // link mời: /start <mã mời>
  const sm = text.match(/^\/start(?:\s+(\S+))?/);
  if (!user && sm && sm[1] && env.TG_INVITE_CODE && sm[1] === env.TG_INVITE_CODE) {
    user = { name: who(m.from, chat), subscribed: true, approved_at: Date.now(), via: "invite" };
    await kvPut(env, `user:${id}`, user);
    for (const a of await tgAdmins(env)) await TG(env, "sendMessage", { chat_id: a, text: `ℹ️ ${user.name} vừa vào bot bằng link mời.` });
    return TG(env, "sendMessage", { chat_id: id, text: `Chào bạn 👋\n` + TG_HELP(shop) });
  }
  if (!user) {
    const pending = await kvGet(env, `req:${id}`);
    if (!pending) {
      const name = who(m.from, chat);
      await kvPut(env, `req:${id}`, { name, at: Date.now() });
      const admins = await tgAdmins(env);
      for (const a of admins) await TG(env, "sendMessage", {
        chat_id: a, text: `🔔 ${name} xin quyền xem số liệu ${shop}.`,
        reply_markup: { inline_keyboard: [[{ text: "✅ Duyệt", callback_data: `ok:${id}` }, { text: "❌ Từ chối", callback_data: `no:${id}` }]] },
      });
    }
    return TG(env, "sendMessage", { chat_id: id, text: "Chào bạn 👋 Bot chỉ dành cho người được mời. Mình đã gửi yêu cầu tới quản lý, bạn sẽ nhận thông báo khi được duyệt." });
  }
  if (/^\/(start|help)$/.test(text) || /^(hướng dẫn|giúp|menu)$/i.test(text)) return TG(env, "sendMessage", { chat_id: id, text: TG_HELP(shop) });
  if (/^(tắt|dừng|ngừng) (nhận )?báo cáo/i.test(text)) { user.subscribed = false; await kvPut(env, `user:${id}`, user); return TG(env, "sendMessage", { chat_id: id, text: "Đã tắt ảnh báo cáo hằng ngày. Gõ \"bật báo cáo\" để nhận lại." }); }
  if (/^(bật|mở) (nhận )?báo cáo/i.test(text)) { user.subscribed = true; await kvPut(env, `user:${id}`, user); return TG(env, "sendMessage", { chat_id: id, text: `Đã bật ảnh báo cáo hằng ngày lúc ${gio(env)}.` }); }
  await TG(env, "sendChatAction", { chat_id: id, action: "typing" });
  const ans = await answer(env, text);
  return TG(env, "sendMessage", { chat_id: id, text: ans, ...(isGroup ? { reply_to_message_id: m.message_id } : {}) });
}

async function tgSetup(env, origin) {
  const me = await TG(env, "getMe", {});
  const hook = await TG(env, "setWebhook", { url: origin + "/tg", secret_token: env.TG_WEBHOOK_SECRET, allowed_updates: ["message", "callback_query"], drop_pending_updates: true });
  await TG(env, "setMyCommands", { commands: [{ command: "start", description: "Bắt đầu" }, { command: "help", description: "Cách hỏi bot" }] });
  return { bot: me.result?.username, webhook: hook };
}

// ---------------- Worker ----------------
const seen = new Map(); // chống xử lý trùng khi Lark gửi lại
export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (req.method === "GET" && url.pathname === "/ask") {
      if (!env.DEBUG_KEY || url.searchParams.get("key") !== env.DEBUG_KEY) return new Response("forbidden", { status: 403 });
      try { return new Response(await answer(env, url.searchParams.get("q") || "", { returns: true }), { headers: { "content-type": "text/plain; charset=utf-8" } }); }
      catch (e) { return new Response("LỖI: " + e.message, { status: 500 }); }
    }
    if (req.method === "POST" && url.pathname === "/ask") {
      const b = await req.json().catch(() => ({}));
      if (!env.DEBUG_KEY || b.key !== env.DEBUG_KEY) return new Response("forbidden", { status: 403 });
      try { globalThis.__aiErr = ""; const ans = await answer(env, b.q || "", { returns: b.returns !== false }); return new Response(ans + (b.debug ? "\n[ai] " + (globalThis.__aiErr || "ok") : ""), { headers: { "content-type": "text/plain; charset=utf-8" } }); }
      catch (e) { return new Response("LỖI: " + e.message, { status: 500 }); }
    }
    if (req.method === "POST" && url.pathname === "/tg-setup") {
      const b = await req.json().catch(() => ({}));
      if (!env.DEBUG_KEY || b.key !== env.DEBUG_KEY) return new Response("forbidden", { status: 403 });
      return Response.json(await tgSetup(env, url.origin));
    }
    if (req.method === "POST" && url.pathname === "/tg") {
      if (!env.TG_WEBHOOK_SECRET || req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.TG_WEBHOOK_SECRET) return new Response("forbidden", { status: 403 });
      const upd = await req.json().catch(() => null);
      if (upd) ctx.waitUntil(tgHandle(env, upd).catch(async (e) => {
        console.log("TG ERR", e.message);
        const cid = upd.message?.chat?.id;
        if (cid) await TG(env, "sendMessage", { chat_id: cid, text: "Xin lỗi, mình gặp lỗi khi lấy số liệu. Thử lại sau ít phút nhé." }).catch(() => {});
      }));
      return new Response("ok");
    }
    if (req.method !== "POST") return new Response(`Bot số liệu ${env.SHOP_NAME || ""} đang chạy.`, { headers: { "content-type": "text/plain; charset=utf-8" } });
    let body;
    try { body = await req.json(); } catch { return new Response("bad json", { status: 400 }); }
    if (body.encrypt) return new Response("Hãy để trống Encrypt Key trong Events & Callbacks", { status: 400 });
    // xác minh địa chỉ khi cấu hình
    if (body.type === "url_verification") {
      if (body.token !== env.VERIFICATION_TOKEN) return new Response("bad token", { status: 403 });
      return Response.json({ challenge: body.challenge });
    }
    const h = body.header || {};
    if (h.token !== env.VERIFICATION_TOKEN) return new Response("bad token", { status: 403 });
    if (h.event_type === "im.chat.member.bot.added_v1" || h.event_type === "im.chat.member.bot.deleted_v1") {
      if (seen.has(h.event_id)) return new Response("dup");
      seen.set(h.event_id, Date.now());
      ctx.waitUntil(larkGroupEvent(env, h.event_type, body.event || {}).catch((e) => console.log("GROUP ERR", e.message)));
      return new Response("ok");
    }
    if (h.event_type !== "im.message.receive_v1") return new Response("ignored");
    if (seen.has(h.event_id)) return new Response("dup");
    seen.set(h.event_id, Date.now());
    if (seen.size > 500) for (const [k, t] of seen) if (Date.now() - t > 3600000) seen.delete(k);

    const ev = body.event || {};
    const msg = ev.message || {};
    const sender = ev.sender?.sender_id?.open_id;
    if (ev.sender?.sender_type === "app") return new Response("self");
    // trả lời nhanh cho Lark (<3 giây), xử lý phía sau
    ctx.waitUntil((async () => {
      try {
        const allowed = (env.ALLOWED_OPEN_IDS || "").split(",").map((s) => s.trim()).filter(Boolean);
        if (allowed.length && !allowed.includes(sender)) {
          await reply(env, msg.message_id, `Bạn chưa được cấp quyền xem số liệu. Gửi mã này cho người quản lý: ${sender}`);
          return;
        }
        if (msg.message_type !== "text") { await reply(env, msg.message_id, "Mình chỉ đọc được tin nhắn chữ. " + HELP(env.SHOP_NAME || "shop").split("\n")[0]); return; }
        const text = JSON.parse(msg.content || "{}").text || "";
        const usr = await larkUserCommand(env, text, msg, sender);
        const adm = usr ?? await larkAdminCommand(env, text, msg, sender);
        let out = adm ?? await answer(env, text, { returns: true });
        if (adm == null && msg.chat_type === "p2p" && out.startsWith("Mình là bot số liệu")) out = out.replace("Số liệu cập nhật", larkDmHint(env) + "\nSố liệu cập nhật");
        await reply(env, msg.message_id, out);
      } catch (e) {
        try { await reply(env, msg.message_id, "Xin lỗi, mình gặp lỗi khi lấy số liệu. Thử lại sau ít phút nhé."); } catch {}
        console.log("ERR", e.message);
      }
    })());
    return new Response("ok");
  },
};
