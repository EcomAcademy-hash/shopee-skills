// Hỏi đáp ĐƠN HOÀN (chỉ đọc) – dữ liệu do don_hoan.py ghi vào Lark Sheet "Theo dõi đơn hoàn".
// Trả null nếu câu hỏi không phải về đơn hoàn -> bot xử lý như cũ.
// Biến trong wrangler.toml [vars]: RETURNS_SPREADSHEET, RETURNS_DON, RETURNS_KHACH, RETURNS_URL (in ra bởi "don_hoan.py init")
const txt = (c) => c == null ? "" : Array.isArray(c) ? c.map((x) => x && x.text || "").join("") : String(c);
const money = (n) => Math.round(+n || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".") + "đ";
const ORDER = /\b(2\d{5}[a-z0-9]{8})\b/i;
// "doanh số sau hoàn huỷ", "đơn thực sau hoàn huỷ" là câu hỏi số liệu bán hàng, không phải đơn hoàn
const SALES = /doanh (số|thu)|roas|\bads\b|quảng cáo|truy cập|chuyển đổi|sau (trừ )?hoàn|trừ hoàn/;
const TOPIC = /đơn hoàn|chờ kiểm|(hàng|đơn)( nào)?( nào)? (đang|chưa|đã) về|hàng hoàn|hoàn hàng|trả hàng|đơn trả|hoàn tiền|khiếu nại|bồi thường|thất lạc|giao (hàng )?(thất bại|không thành công)|khách (hoàn|phá|bom|boom)|(hoàn|bom|boom) nhiều/;
export function isReturnQuestion(q) { return ORDER.test(q) || (TOPIC.test(q) && !SALES.test(q)); }

async function rowsOf(env, lark, sid, rng) {
  const d = await lark(env, `/sheets/v2/spreadsheets/${env.RETURNS_SPREADSHEET}/values/${sid}!${rng}`);
  return (d.valueRange.values || []).map((r) => r.map(txt));
}
// hạn trong sheet là NGÀY cố định; số ngày còn lại luôn tính theo hôm nay
const today0 = () => { const d = new Date(Date.now() + 7 * 3600000); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()); };
const dleft = (c) => { const m = (c || "").match(/(\d\d)\/(\d\d)\/(\d{4})/); return m ? Math.round((Date.UTC(+m[3], +m[2] - 1, +m[1]) - today0()) / 86400000) : null; };
const han = (c) => { const n = dleft(c); return n === null ? c : `${c} (${n < 0 ? `đã qua ${-n} ngày` : n === 0 ? "hết hạn HÔM NAY" : `còn ${n} ngày`})`; };
const line = (r) => `• ${r[3]} · ${money(r[7])}${r[2] ? " · hạn " + han(r[2]) : ""}\n   ${r[8]} → ${r[1]}`;

export async function answerReturns(env, lark, shop, q) {
  if (!env.RETURNS_SPREADSHEET || !isReturnQuestion(q)) return null;
  const DON = env.RETURNS_DON, KHACH = env.RETURNS_KHACH, URL_ = env.RETURNS_URL || "";
  if (/khách (hoàn|phá|bom|boom)|(hoàn|bom|boom) nhiều|khách nào/.test(q)) {
    const k = (await rowsOf(env, lark, KHACH, "A5:G300")).filter((r) => r[0]);
    if (!k.length) return "Chưa thấy khách nào có từ 2 đơn hoàn trở lên.";
    return [`👤 Khách hoàn/giao thất bại từ 2 đơn (${k.length} khách):`, ...k.slice(0, 10).map((r) => `• ${r[0]}: ${r[1]} đơn, gần nhất ${r[5]}`),
      k.length > 10 ? `… còn ${k.length - 10} khách, xem tab "Khách hoàn nhiều".` : "", "Chỉ để lưu ý, chưa kết luận khách phá.", URL_].filter(Boolean).join("\n");
  }
  const all = (await rowsOf(env, lark, DON, "A5:R2000")).filter((r) => r[3]);
  const upd = all.map((r) => r[17]).filter(Boolean).sort((a, b) => key(b) - key(a))[0] || "?";
  const ageH = key(upd) ? (Date.now() + 7 * 3600000 - stamp(upd)) / 3600000 : 999;
  const foot = (ageH > 24 ? `⚠️ SỐ LIỆU CŨ: lần đọc Shopee gần nhất là ${upd}, đơn có thể đã được xử lý. Kiểm lại trên Shopee trước khi làm.` : `Theo Shopee lúc ${upd}. Đơn xử lý sau giờ này sẽ được cập nhật ở lần đọc kế tiếp.`) + `\n${URL_}`;
  const m = q.match(ORDER);
  if (m) {
    const r = all.find((x) => x[3].toLowerCase() === m[1].toLowerCase());
    if (!r) return `Không thấy đơn ${m[1].toUpperCase()} trong bảng đơn hoàn (bảng chỉ có đơn từ ngày bắt đầu theo dõi).\n${foot}`;
    return [`📦 Đơn ${r[3]} – ${r[0]}`, `• Việc cần làm: ${r[1]}`, r[2] && `• Hạn: ${han(r[2])}`, `• Sản phẩm: ${r[6]}`, `• Tiền hoàn: ${money(r[7])} (${r[4]})`, `• Lý do: ${r[8]}`,
      `• Shopee: ${r[9]}`, `• Chiều về: ${r[10]}${r[11] ? " · " + r[11] : ""}`, `• Kho kiểm: ${r[12] || "chưa có"}`, r[15] && `• Kết quả: ${r[15]}`, foot].filter(Boolean).join("\n");
  }
  const act = all.filter((r) => !r[0].startsWith("✅"));
  const pick = [[/xong|đã xử lý/, ["✅"]], [/quá hạn|trễ hạn/, ["❗"]], [/hết hạn|gấp|khẩn|hạn/, ["🔴", "❗"]], [/khiếu nại|phản hồi/, ["🔴", "🟣", "⏳"]], [/thất lạc|mất/, ["⚫"]], [/chờ kiểm|đã về|về kho|cần kiểm/, ["🟠"]], [/đang về|chưa về/, ["🟡"]], [/bồi thường/, ["🔵"]]].find(([re]) => re.test(q));
  if (pick) {
    const l = (pick[1][0] === "✅" ? all : act).filter((r) => pick[1].some((e) => r[0].startsWith(e)));
    const ten = { "✅": "đã xong", "❗": "quá hạn, cần kiểm lại", "⏳": "chờ Shopee xử lý", "🔴": "sắp hết hạn", "🟣": "cần phản hồi", "⚫": "nghi thất lạc", "🟠": "đã về, chờ kiểm", "🟡": "đang về", "🔵": "cần đòi bồi thường" };
    const nm = pick[1].map((e) => ten[e]).join(" / ");
    if (!l.length) return `Hiện không có đơn hoàn ${nm} của ${shop}.\n${foot}`;
    return [`📦 ${shop} · ${l.length} đơn hoàn ${nm}:`, ...l.slice(0, 12).map(line), l.length > 12 ? `… còn ${l.length - 12} đơn trong bảng.` : "", foot].filter(Boolean).join("\n");
  }
  const g = new Map(); for (const r of act) { const x = g.get(r[0]) || [0, 0]; x[0]++; x[1] += +r[7] || 0; g.set(r[0], x); }
  const red = act.filter((r) => /^(🔴|❗)/u.test(r[0]));
  return [`📦 Đơn hoàn ${shop}: ${act.length} đơn đang theo dõi`, ...[...g].map(([k, [n, t]]) => `• ${k}: ${n} đơn (${money(t)})`), red.length ? "\nCần xử lý trước:" : "", ...red.slice(0, 5).map(line), foot].filter(Boolean).join("\n");
}
const key = (s) => { const m = s.match(/(\d\d)\/(\d\d)\/(\d{4}) (\d\d):(\d\d)/); return m ? +(m[3] + m[2] + m[1] + m[4] + m[5]) : 0; };
const stamp = (s) => { const m = s.match(/(\d\d)\/(\d\d)\/(\d{4}) (\d\d):(\d\d)/); return m ? Date.UTC(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]) : 0; };
