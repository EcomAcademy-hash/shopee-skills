/**
 * Bot Telegram báo cáo Shopee, chạy ngay trong file Google Sheet này (không cần máy tính bật).
 * - Mỗi phút: đọc tin nhắn Telegram và trả lời; tới giờ thì gửi báo cáo ngày; có dữ liệu đơn hoàn mới thì cập nhật bảng và nhắn.
 * - Chỉ đọc/ghi đúng file này. Không đụng Shopee.
 * Cài: dán mã, lưu, tải lại file Google Sheet -> menu "🤖 Bot Shopee" > "Bật bot" -> cho phép -> dán mã bot Telegram.
 * @OnlyCurrentDoc
 */
function onOpen() {
  SpreadsheetApp.getUi().createMenu('🤖 Bot Shopee').addItem('▶️ Bật bot', 'batBot').addItem('📨 Gửi thử cho quản lý', 'guiThu').addSeparator()
    .addItem('🔗 Đổi link mời (khi lộ link)', 'doiLinkMoi').addItem('🔑 Tạo lại link quản lý', 'doiQuanLy').addItem('⏸ Tắt bot', 'tatBot').addToUi();
}
/** Menu "Bật bot": hỏi mã bot (người dùng tự dán), rồi cài hết. */
function batBot() {
  const ui = SpreadsheetApp.getUi(); taoTab_(ss_());
  if (P_().getProperty('TG_TOKEN') && ui.alert('Bot đã có mã Telegram. Dùng mã khác?', ui.ButtonSet.YES_NO) !== ui.Button.YES) { caiDat(); return ui.alert(cai_(8)); }
  const r = ui.prompt('Dán mã bot Telegram', 'Mã do @BotFather gửi, dạng 123456789:AA…  Mã được cất riêng trong file này, không hiện trên bảng.', ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  const m = r.getResponseText().match(/\d{6,}:[\w-]{30,}/); if (!m) return ui.alert('Mã chưa đúng dạng. Vào lại @BotFather, chạm vào dòng mã để copy, rồi bấm "Bật bot" lần nữa.');
  P_().setProperty('TG_TOKEN', m[0]); P_().deleteProperty('TG_OFF'); caiDat();
  ui.alert(cai_(8) + (quanLy_().length ? '' : '\n\nViệc cuối: mở tab CÀI ĐẶT, bấm "Link cho quản lý", rồi bấm START trong Telegram.'));
}
const PHIEN_BAN = '1.2.0';                                       // hiện ở ô Trạng thái bot để biết file đang chạy mã nào
const TAB = { cai: 'CÀI ĐẶT', so: 'Dữ liệu thô', nhap: 'NHẬP (Claude)', tom: 'Tóm tắt đơn hoàn', don: 'Đơn hoàn', khach: 'Khách hoàn nhiều', mau: 'Mẫu khiếu nại' };
const SO_HEAD = ['Ngày', 'Doanh số', 'DS sau trừ hoàn huỷ', 'Đơn hàng', 'Đơn sau trừ hoàn huỷ', 'Tỷ lệ chuyển đổi (%)', 'Lượt truy cập', 'Lượt nhấp', 'Doanh số Ads', 'Chi phí Ads', 'Lượt xem ads', 'Lượt click ads'];
const CAI = [ // ô B của tab CÀI ĐẶT; hàng = vị trí + 2
  ['Tên shop', '', 'Hiện trong tin nhắn'], ['Tài khoản shop', '', 'Tên đăng nhập góc trên phải Kênh Người bán, để chặn nhầm shop'],
  ['Giờ gửi báo cáo ngày', '09:00', 'Giờ Việt Nam'], ['Mục tiêu doanh số tháng', '', 'Số, có thể để trống'], ['Ngày bắt đầu ghi số', '', 'dd/mm/yyyy'],
  ['Số ngày coi là nghi thất lạc', '7', ''], ['Link cho quản lý (bấm 1 lần)', '', 'Chỉ dùng được một lần'], ['Link mời nhân viên', '', 'Ai có link đều xem được số liệu'], ['Trạng thái bot', 'Chưa cài', 'Bot tự ghi']];
const NHAP = [['Đơn hoàn: chuỗi đọc từ Shopee', ''], ['Đơn hoàn: lượt (sang / trua)', ''], ['Khách hoàn nhiều: chuỗi lịch sử (tuỳ chọn)', ''], ['Đơn hoàn: kết quả gần nhất', ''], ['Đơn hoàn: mã cần tra lại', ''],
  ['Số bán hàng: ngày cần đọc (ngày|mốc)', ''], ['Số bán hàng: kết quả gần nhất', ''], ['', ''], ['CHUỖI TRANG TỔNG QUAN (mỗi ngày 1 hàng, từ hàng 10)', 'CHUỖI TRANG QUẢNG CÁO']];
const NHAP_SO = [10, 31];                                        // hàng bắt đầu, số hàng

const ss_ = () => SpreadsheetApp.getActiveSpreadsheet();
const P_ = () => PropertiesService.getScriptProperties();
const tab_ = (n) => { const s = ss_().getSheetByName(n); if (!s) throw new Error('Thiếu tab ' + n + ': chạy lại caiDat'); return s; };
let CAI_ = null;                                                  // nhớ tạm trong 1 lượt chạy
const cai_ = (i) => { if (!CAI_) CAI_ = tab_(TAB.cai).getRange(2, 2, CAI.length, 1).getDisplayValues().map((r) => String(r[0]).trim()); return CAI_[i]; };
const ghiCai_ = (i, v) => { tab_(TAB.cai).getRange(i + 2, 2).setValue(v); CAI_ = null; };
const ghiNhap_ = (i, v) => tab_(TAB.nhap).getRange(i + 1, 2).setValue(v);
const linkTab_ = (n) => ss_().getUrl().replace(/#.*$/, '') + '#gid=' + tab_(n).getSheetId();
const shop_ = () => cai_(0) || 'shop';
const che_ = (u) => u.length < 4 ? u[0] + '***' : u.slice(0, 2) + '***' + u.slice(-1);      // Telegram không hiện đủ tên khách
const p2_ = (n) => String(n).padStart(2, '0');
const now_ = () => new Date(Date.now() + 7 * 3600000);       // đọc bằng getUTC...: luôn là giờ Việt Nam
const gioPhut_ = (d) => p2_(d.getUTCHours()) + ':' + p2_(d.getUTCMinutes());
const luc_ = () => { const d = now_(); return dmy(d.getTime()) + ' ' + gioPhut_(d); };
const ngay_ = (s) => { const m = String(s || '').match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/); return m ? Date.UTC(+m[3], +m[2] - 1, +m[1]) : null; };
const num_ = (v) => { if (typeof v === 'number') return v; let s = String(v == null ? '' : v).replace(/[₫đ%\s]/g, ''); if (!s) return null; if (/^-?\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, ''); const n = +s.replace(',', '.'); return isFinite(n) ? n : null; };

/** Các hàng dữ liệu (từ hàng 5) của bảng đơn hoàn / khách, dạng chữ như đang hiện. */
function bang_(ten, cot) {
  const s = tab_(ten), n = s.getLastRow() - 4;
  return n < 1 ? [] : s.getRange(5, 1, n, cot).getDisplayValues().map((r) => ten === TAB.don ? r.map((c, i) => i === 7 ? c.replace(/\D/g, '') : c) : r);
}
/** Số liệu ngày: Map ngày -> chỉ số. */
function docSo() {
  const s = tab_(TAB.so), n = s.getLastRow() - 1, rows = new Map();
  if (n < 1) return rows;
  const v = s.getRange(2, 1, n, 12).getValues(), a = s.getRange(2, 1, n, 1).getDisplayValues();
  v.forEach((r, i) => {
    const t = ngay_(a[i][0]); if (t === null) return;
    const rec = {}; for (const [k, , idx] of METRICS) rec[k] = num_(r[idx]);
    if (rec.revenue !== null) rows.set(t, rec);
  });
  return rows;
}

// ================= cài đặt =================
function caiDat() {
  const tk = P_().getProperty('TG_TOKEN');
  const ss = ss_(); ss.setSpreadsheetTimeZone('Asia/Ho_Chi_Minh');
  taoTab_(ss);
  if (!tk) { ghiCai_(8, '⚠️ Chưa có mã bot: bấm menu 🤖 Bot Shopee > Bật bot'); return; }
  const me = tg_('getMe', {});
  if (!me.ok) { ghiCai_(8, '⚠️ Mã bot Telegram không đúng, bấm Bật bot và dán lại mã từ BotFather'); return; }
  tg_('deleteWebhook', { drop_pending_updates: true });
  tg_('setMyCommands', { commands: [{ command: 'start', description: 'Bắt đầu' }, { command: 'help', description: 'Cách hỏi bot' }] });
  const p = P_(), ma = () => Utilities.getUuid().replace(/-/g, '').slice(0, 16);
  p.setProperty('TG_ME', me.result.username);
  if (!p.getProperty('MA_MOI')) p.setProperty('MA_MOI', 'nv' + ma());
  if (!quanLy_().length) { p.setProperty('MA_QL', 'ql' + ma()); ghiCai_(6, 'https://t.me/' + me.result.username + '?start=' + p.getProperty('MA_QL')); }
  ghiCai_(7, 'https://t.me/' + me.result.username + '?start=' + p.getProperty('MA_MOI'));
  ScriptApp.getProjectTriggers().forEach((t) => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('nhip').timeBased().everyMinutes(1).create();
  ghiCai_(8, '✅ Đang chạy từ ' + luc_() + ' (bản ' + PHIEN_BAN + ')');
}
/** Nghi lộ link mời: chạy hàm này để đổi link (người đã vào vẫn dùng được). */
function doiLinkMoi() { P_().deleteProperty('MA_MOI'); caiDat(); }
/** Đổi người quản lý: tạo link quản lý mới, quản lý cũ giữ quyền tới khi bị xoá. */
function doiQuanLy() { const m = 'ql' + Utilities.getUuid().replace(/-/g, '').slice(0, 16); P_().setProperty('MA_QL', m); ghiCai_(6, 'https://t.me/' + P_().getProperty('TG_ME') + '?start=' + m); }
/** Tắt bot. Bấm "Bật bot" để bật lại. */
function tatBot() { ScriptApp.getProjectTriggers().forEach((t) => ScriptApp.deleteTrigger(t)); ghiCai_(8, '⏸ Đã tắt lúc ' + luc_()); }

function taoTab_(ss) {
  const moi = (n) => { if (ss.getSheetByName(n)) return null; return ss.insertSheet(n, ss.getSheets().length); };
  const dam = (r, mau) => r.setFontWeight('bold').setBackground(mau || '#E8EEF5').setWrap(true).setVerticalAlignment('middle');
  let s = moi(TAB.cai);
  if (s) {
    s.getRange(1, 1, CAI.length + 1, 3).setNumberFormat('@').setValues([['Mục', 'Giá trị', 'Ghi chú']].concat(CAI)); dam(s.getRange(1, 1, 1, 3));
    const n = now_(); s.getRange(6, 2).setValue('01/' + p2_(n.getUTCMonth() + 1) + '/' + n.getUTCFullYear());
    s.setColumnWidth(1, 240).setColumnWidth(2, 380).setColumnWidth(3, 380);
  }
  s = moi(TAB.so);
  if (s) {
    s.getRange(1, 1, 1, 12).setValues([SO_HEAD]); dam(s.getRange(1, 1, 1, 12)); s.setFrozenRows(1); s.setFrozenColumns(1);
    s.getRange('A2:A').setNumberFormat('@'); s.getRange('B2:L').setNumberFormat('#,##0'); s.getRange('F2:F').setNumberFormat('0.00');
  }
  s = moi(TAB.nhap);
  if (s) { s.getRange(1, 1, 40, 2).setNumberFormat('@').setWrap(false); s.getRange(1, 1, NHAP.length, 2).setValues(NHAP).setWrap(false); s.setColumnWidth(1, 300).setColumnWidth(2, 500); dam(s.getRange(1, 1, NHAP.length, 1)); s.hideSheet(); }
  const bang = (n, tieu, ghi, head) => {
    const t = moi(n); if (!t) return null;
    t.getRange(1, 1).setValue(tieu).setFontWeight('bold').setFontSize(14); t.getRange(2, 1).setValue(ghi); t.getRange(4, 1, 1, head.length).setValues([head]); dam(t.getRange(4, 1, 1, head.length)); t.setFrozenRows(4); return t;
  };
  s = bang(TAB.tom, 'ĐƠN HOÀN', 'Chưa có dữ liệu', ['Nhóm', 'Số đơn', 'Tiền hoàn cho khách (đ)']);
  if (s) { s.getRange(15, 1).setValue('Đơn cần xử lý trước (sắp hết hạn, cần phản hồi)').setFontWeight('bold'); s.getRange(16, 1, 1, 5).setValues([['Mã đơn', 'Hạn xử lý', 'Lý do', 'Tiền hoàn (đ)', 'Việc cần làm']]); dam(s.getRange(16, 1, 1, 5)); s.getRange('C5:C13').setNumberFormat('#,##0'); s.getRange('D17:D26').setNumberFormat('#,##0'); s.setColumnWidth(1, 240).setColumnWidth(2, 200).setColumnWidth(3, 220).setColumnWidth(5, 380); }
  s = bang(TAB.don, 'DANH SÁCH ĐƠN HOÀN', 'Cột M–P (đầu cột xanh) để kho điền, bot không ghi đè. Các cột khác do bot ghi, không gõ tay. "Đã về" là theo Shopee báo.', DH_HEAD);
  if (s) {
    s.getRange('A5:R').setNumberFormat('@'); s.getRange('H5:H').setNumberFormat('#,##0'); dam(s.getRange('M4:P4'), '#D9F2E0'); s.setColumnWidth(1, 190).setColumnWidth(2, 340);
    s.getRange('M5:M').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(['Đủ', 'Thiếu', 'Sai', 'Hỏng', 'Kiện rỗng'], true).build());
  }
  s = bang(TAB.khach, 'KHÁCH HOÀN / GIAO THẤT BẠI NHIỀU LẦN', 'Chỉ để lưu ý, chưa kết luận khách phá. Nhiều đơn cùng 1 ngày có thể là một lần mua bị tách đơn.', ['Khách', 'Số đơn', 'Mức', 'Các mã đơn', 'Đơn đầu', 'Đơn gần nhất', 'Ghi chú']);
  if (s) s.getRange('A5:G').setNumberFormat('@');
  s = bang(TAB.mau, 'MẪU KHIẾU NẠI GỢI Ý', 'Thay phần trong <…>. Chỉ dùng khi đúng sự việc và có bằng chứng. Bot không tự gửi khiếu nại.', ['Tình huống', 'Khi nào dùng', 'Nội dung mẫu', 'Bằng chứng cần kèm']);
  if (s) { s.getRange(5, 1, MAU_KN.length, 4).setValues(MAU_KN).setWrap(true).setVerticalAlignment('top'); [220, 260, 520, 320].forEach((w, i) => s.setColumnWidth(i + 1, w)); }
}

// ================= nhịp mỗi phút =================
function nhip() {
  const lock = LockService.getScriptLock();
  const n = now_(), h = n.getUTCHours();
  if ((h < 6 || h >= 23 || daChay_(0) > 65 * 60) && n.getUTCMinutes() % 5) return;   // đêm, hoặc sắp hết hạn mức chạy trong ngày: 5 phút một lần
  if (!lock.tryLock(0)) return;                                   // lượt trước chưa xong
  const t0 = Date.now();
  try {
    // đọc tab NHẬP một lần; không có gì mới thì bỏ qua các bước nặng (Google giới hạn tổng thời gian chạy mỗi ngày)
    const o = tab_(TAB.nhap).getRange(1, 1, NHAP_SO[0] + NHAP_SO[1] - 1, 2).getValues(), co1 = o.slice(NHAP_SO[0] - 1).some((r) => String(r[0]).trim() || String(r[1]).trim());
    if (co1 || n.getUTCMinutes() % 5 === 0 || !P_().getProperty('NGAY_DS')) thu_('cập nhật số', soMoi_);
    thu_('báo cáo ngày', baoCaoNgay_);
    if (String(o[0][1]).trim()) thu_('đơn hoàn', donHoanMoi_);
    thu_('nhắc thiếu đơn hoàn', nhacDonHoan_);
    let co = docTin_(0);
    // vừa có người hỏi -> nghe thêm để trả lời gần như ngay, có giới hạn tổng thời gian chạy mỗi ngày
    while (co && Date.now() - t0 < 40000 && daChay_(0) < 55 * 60) co = docTin_(12);
  } finally { daChay_((Date.now() - t0) / 1000); lock.releaseLock(); }
}
function thu_(ten, f) { try { f(); } catch (e) { console.log('LỖI ' + ten + ': ' + e.message); loiMoiNgay_(ten, e.message); } }
/** Báo lỗi cho quản lý, mỗi loại tối đa 1 lần/ngày. */
function loiMoiNgay_(ten, msg) {
  const k = 'LOI_' + ten, h = dmy(now_().getTime()); if (P_().getProperty(k) === h) return;
  P_().setProperty(k, h); quanLy_().forEach((id) => gui_(id, `⚠️ ${shop_()}: lỗi ${ten}\n${msg}`));
}
/** Số giây đã chạy hôm nay (Google giới hạn tổng thời gian tự chạy mỗi ngày). */
function daChay_(them) {
  const h = dmy(now_().getTime()), [d, s] = (P_().getProperty('DA_CHAY') || '|0').split('|'), x = (d === h ? +s : 0) + them;
  if (them) P_().setProperty('DA_CHAY', h + '|' + x.toFixed(1)); return x;
}

// ================= Telegram =================
function tg_(m, body) {
  const r = UrlFetchApp.fetch('https://api.telegram.org/bot' + P_().getProperty('TG_TOKEN').trim() + '/' + m, { method: 'post', contentType: 'application/json', payload: JSON.stringify(body), muteHttpExceptions: true });
  try { return JSON.parse(r.getContentText()); } catch (e) { return { ok: false, description: 'HTTP ' + r.getResponseCode() }; }
}
function gui_(id, text, them) {
  let r; const t = String(text);
  for (let i = 0; i < t.length; i += 4000) r = tg_('sendMessage', Object.assign({ chat_id: id, text: t.slice(i, i + 4000), disable_web_page_preview: true }, them || {}));
  return r;
}
const ng_ = (id) => JSON.parse(P_().getProperty('u:' + id) || 'null');
const luuNg_ = (id, u) => P_().setProperty('u:' + id, JSON.stringify(u));
const moiNguoi_ = () => { const a = P_().getProperties(); return Object.keys(a).filter((k) => k.startsWith('u:')).map((k) => Object.assign({ id: k.slice(2) }, JSON.parse(a[k]))); };
const quanLy_ = () => moiNguoi_().filter((u) => u.admin).map((u) => u.id);
const ten_ = (u, c) => c && c.type !== 'private' ? `nhóm "${c.title}"` : [u && u.first_name, u && u.last_name].filter(Boolean).join(' ') + (u && u.username ? ` (@${u.username})` : '');
const HD_THEM = `\n\nNhận tin tự động: gõ "tắt báo cáo" / "bật báo cáo", "tắt đơn hoàn" / "bật đơn hoàn".`;

/** Đọc tin mới. cho = số giây chờ tin. Trả true nếu có tin. */
function docTin_(cho) {
  const r = tg_('getUpdates', { offset: +(P_().getProperty('TG_OFF') || 0), timeout: cho, limit: 30, allowed_updates: ['message', 'callback_query', 'my_chat_member'] });
  if (!r.ok) { if (r.error_code === 409) tg_('deleteWebhook', {}); throw new Error('Telegram: ' + r.description); }
  for (const u of r.result) {
    P_().setProperty('TG_OFF', String(u.update_id + 1));           // đánh dấu trước: lỗi 1 tin không làm kẹt các tin sau
    try { xuLyTin_(u); } catch (e) {
      console.log('LỖI tin: ' + e.message); const c = u.message && u.message.chat.id;
      if (c && ng_(c)) gui_(c, 'Xin lỗi, mình gặp lỗi khi lấy số liệu. Thử lại sau ít phút nhé.');
    }
  }
  return r.result.length > 0;
}

function xuLyTin_(upd) {
  const shop = shop_();
  if (upd.my_chat_member) return nhomMoi_(upd.my_chat_member, shop);
  if (upd.callback_query) {                                        // nút Duyệt / Từ chối
    const q = upd.callback_query, me = ng_(q.from.id);
    if (!me || !me.admin) return tg_('answerCallbackQuery', { callback_query_id: q.id, text: 'Bạn không phải quản lý.' });
    const [act, id] = String(q.data || '').split(':'), rq = P_().getProperty('r:' + id);
    if (rq) {
      if (act === 'ok') { luuNg_(id, { name: rq, bc: true, dh: true }); gui_(id, '✅ Đã được duyệt.\n\n' + HELP(shop, true) + HD_THEM); } else gui_(id, 'Yêu cầu xem số liệu chưa được chấp thuận.');
      P_().deleteProperty('r:' + id);
      tg_('editMessageText', { chat_id: q.message.chat.id, message_id: q.message.message_id, text: (act === 'ok' ? '✅ Đã duyệt: ' : '❌ Đã từ chối: ') + rq });
    }
    return tg_('answerCallbackQuery', { callback_query_id: q.id });
  }
  const m = upd.message; if (!m || !m.text) return;
  const c = m.chat, id = c.id, nhom = c.type !== 'private', me = '@' + P_().getProperty('TG_ME'); let t = m.text.trim();
  if (nhom) { const goi = t.toLowerCase().includes(me.toLowerCase()), tl = m.reply_to_message && m.reply_to_message.from && '@' + m.reply_to_message.from.username === me; if (!goi && !tl) return; }
  t = t.replace(new RegExp(me, 'ig'), ' ').replace(/\s+/g, ' ').trim();
  const st = t.match(/^\/start(?:\s+(\S+))?/), ql = P_().getProperty('MA_QL'); let u = ng_(id);
  if (!nhom && st && st[1] && ql && st[1] === ql) {                // link quản lý: dùng một lần
    P_().deleteProperty('MA_QL'); luuNg_(id, { name: ten_(m.from), bc: true, dh: true, admin: true }); ghiCai_(6, '(đã dùng bởi ' + ten_(m.from) + ')');
    return gui_(id, `🔑 Chào ${m.from.first_name || 'bạn'}! Bạn là quản lý bot của ${shop}.\n• Mỗi ngày ${cai_(2)} bạn nhận báo cáo, kèm tin đơn hoàn khi có dữ liệu mới.\n• Thêm bot vào nhóm: nhóm cũng nhận.\n• Mời nhân viên: gửi họ link trong tab CÀI ĐẶT, hoặc gõ "link mời".\n• Gõ "danh sách" để xem ai đang dùng.\n\n` + HELP(shop, true) + HD_THEM);
  }
  if (!u && !nhom && st && st[1] && st[1] === P_().getProperty('MA_MOI')) {
    luuNg_(id, { name: ten_(m.from), bc: true, dh: true }); quanLy_().forEach((a) => gui_(a, `ℹ️ ${ten_(m.from)} vừa vào bot bằng link mời.`));
    return gui_(id, 'Chào bạn 👋\n' + HELP(shop, true) + HD_THEM);
  }
  if (!u) {                                                        // người lạ: hỏi quản lý một lần, không trả số
    if (!P_().getProperty('r:' + id)) {
      const n = ten_(m.from, c); P_().setProperty('r:' + id, n);
      quanLy_().forEach((a) => gui_(a, `🔔 ${n} xin quyền xem số liệu ${shop}.`, { reply_markup: { inline_keyboard: [[{ text: '✅ Duyệt', callback_data: 'ok:' + id }, { text: '❌ Từ chối', callback_data: 'no:' + id }]] } }));
    }
    return gui_(id, 'Chào bạn 👋 Bot chỉ dành cho người được mời. Mình đã gửi yêu cầu tới quản lý.');
  }
  const q = norm(t), ad = ng_(m.from.id); let k;
  if ((k = q.match(/^(tắt|bật) (nhận )?(báo cáo|đơn hoàn)$/))) {
    if (nhom && !(ad && ad.admin)) return gui_(id, 'Trong nhóm, chỉ quản lý bot đổi được mục này.');
    u[k[3] === 'báo cáo' ? 'bc' : 'dh'] = k[1] === 'bật'; luuNg_(id, u); return gui_(id, `Đã ${k[1]} ${k[3] === 'báo cáo' ? 'báo cáo ngày' : 'tin đơn hoàn'} cho ${nhom ? 'nhóm này' : 'bạn'}.`);
  }
  if (!nhom && u.admin) {
    if (q === 'link mời') return gui_(id, 'Gửi link này cho nhân viên. Ai có link đều xem được số liệu:\n' + cai_(7));
    if (q === 'danh sách') return gui_(id, 'Đang dùng bot:\n' + moiNguoi_().map((x) => `• ${x.name}${x.admin ? ' 🔑' : ''} – báo cáo ${x.bc ? 'bật' : 'tắt'}, đơn hoàn ${x.dh ? 'bật' : 'tắt'} (mã ${x.id})`).join('\n') + '\n\nXoá quyền: gõ "xoá <mã>".');
    if ((k = q.match(/^xo[áa] (-?\d+)$/))) { const x = ng_(k[1]); if (!x || k[1] === String(id)) return gui_(id, 'Không xoá được mã này.'); P_().deleteProperty('u:' + k[1]); return gui_(id, 'Đã xoá quyền của ' + x.name); }
  }
  if (/^\/(start|help)/.test(t)) return gui_(id, HELP(shop, true) + HD_THEM);
  tg_('sendChatAction', { chat_id: id, action: 'typing' });
  gui_(id, answer(null, t), nhom ? { reply_to_message_id: m.message_id } : {});
}
function nhomMoi_(e, shop) {
  const id = e.chat.id; if (e.chat.type === 'private') return;
  if (/left|kicked/.test(e.new_chat_member.status)) { P_().deleteProperty('u:' + id); P_().deleteProperty('r:' + id); return; }
  if (!/left|kicked/.test(e.old_chat_member.status) || ng_(id)) return;
  const ad = ng_(e.from.id), n = `nhóm "${e.chat.title}"`;
  if (ad && ad.admin) { luuNg_(id, { name: n, bc: true, dh: true }); return gui_(id, `👋 Chào cả nhóm! Nhóm sẽ nhận báo cáo ${shop} lúc ${cai_(2)} mỗi ngày và tin đơn hoàn.\nMuốn hỏi: gõ @${P_().getProperty('TG_ME')} rồi hỏi tự nhiên, vd "tuần này so với tuần trước".`); }
  P_().setProperty('r:' + id, n);
  quanLy_().forEach((a) => gui_(a, `🔔 Có người vừa thêm bot vào ${n}.`, { reply_markup: { inline_keyboard: [[{ text: '✅ Duyệt', callback_data: 'ok:' + id }, { text: '❌ Từ chối', callback_data: 'no:' + id }]] } }));
}

// ================= báo cáo ngày =================
const BC_TEN = { revenue: 'DS đơn đã phát sinh', net_revenue: 'DS sau trừ hoàn huỷ', orders: 'Đơn đã phát sinh', net_orders: 'Đơn sau trừ hoàn huỷ', clicks: 'Lượt nhấp' };
const thieu_ = (r) => METRICS.filter(([k]) => !r || r[k] === null).map(([, n]) => n);
function noiDungNgay_(rows, t) {
  const cur = rows.get(t), prev = rows.get(t - DAY), d2 = (r) => r && Object.assign({}, r, { roas: r.ads_cost ? r.ads_revenue / r.ads_cost : null, ctr: r.ads_views ? r.ads_clicks / r.ads_views * 100 : null });
  const A = d2(cur), B = d2(prev) || {};
  const L = [`📊 ${shop_()} - Báo cáo ngày ${dmy(t)}`, prev ? `so sánh với ${dmy(t - DAY, false)}` : '(chưa có số hôm trước để so sánh)'];
  const tam = Object.keys(cho_()).map(Number).filter((x) => x === t || x === t - DAY || (x < t && new Date(x).getUTCMonth() === new Date(t).getUTCMonth())).sort((a, b) => a - b);
  if (tam.length) L.push(`⚠️ Hủy/hoàn ngày ${tam.map((x) => dmy(x, false)).join(', ')} đang chờ Shopee cập nhật (số tạm tính)`);
  [...METRICS.map(([k, n, , kind, g]) => [k, BC_TEN[k] || n, kind, g]), ['roas', 'ROAS', 'ratio', 1], ['ctr', 'CTR Ads', 'pct', 1]].forEach(([k, n, kind, g]) => L.push(`• ${n}: ${fmt(A[k], kind)}${delta(A[k], B[k], kind, g)}`));
  const mt = num_(cai_(3)), d = new Date(t), dau = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1);
  let a = 0, b = 0, co = 0; for (let x = dau; x <= t; x += DAY) { const r = rows.get(x); if (r) { a += r.revenue || 0; b += r.net_revenue || 0; co++; } }
  const pc = (x) => mt ? ` (${vnDec(x / mt * 100, 1)}% mục tiêu)` : '';
  L.push('', `📅 Lũy kế tháng ${p2_(d.getUTCMonth() + 1)}${mt ? `, mục tiêu ${fmt(mt, 'money')}` : ''}${co < d.getUTCDate() ? ` (có số ${co}/${d.getUTCDate()} ngày)` : ''}:`, `• DS đơn đã phát sinh: ${fmt(a, 'money')}${pc(a)}`, `• DS sau trừ hoàn huỷ: ${fmt(b, 'money')}${pc(b)}`);
  return L.join('\n');
}
function bieuDo_(rows, t) {
  const dt = Charts.newDataTable().addColumn(Charts.ColumnType.STRING, 'Ngày').addColumn(Charts.ColumnType.NUMBER, 'DS đã phát sinh').addColumn(Charts.ColumnType.NUMBER, 'DS sau hoàn huỷ');
  for (let x = t - 13 * DAY; x <= t; x += DAY) { const r = rows.get(x); dt.addRow([dmy(x, false), r ? r.revenue : 0, r ? r.net_revenue || 0 : 0]); }
  return Charts.newColumnChart().setDataTable(dt.build()).setTitle(`${shop_()}: doanh số 14 ngày`).setDimensions(1000, 500).setColors(['#9DB7DB', '#1F4E79']).setLegendPosition(Charts.Position.BOTTOM).build().getAs('image/png').setName('bao-cao.png');
}
/** Gửi báo cáo của ngày hôm qua khi tới giờ và đủ số. Thiếu số thì KHÔNG gửi nhóm, chỉ báo quản lý. */
function baoCaoNgay_() {
  const n = now_(), hom = Date.UTC(n.getUTCFullYear(), n.getUTCMonth(), n.getUTCDate()), t = hom - DAY, k = dmy(t), g = gioPhut_(n); if (P_().getProperty('BC_XONG') === k || g > '21:00') return;
  const [h, m] = (cai_(2).match(/(\d{1,2}):(\d{2})/) || [0, 9, 0]).slice(1).map(Number), gio = p2_(h) + ':' + p2_(m);
  if (g < gio) return;
  const nhan = moiNguoi_().filter((u) => u.bc); if (!nhan.length) return;
  const rows = docSo(), th = thieu_(rows.get(t));
  if (th.length) {
    if (P_().getProperty('BC_THIEU') !== k) { P_().setProperty('BC_THIEU', k); quanLy_().forEach((a) => gui_(a, `⚠️ ${shop_()}: chưa gửi báo cáo ngày ${k} vì thiếu số (${th.length === METRICS.length ? 'cả ngày' : th.join(', ')}).\nMở máy tính của shop rồi nhắn Claude "cập nhật số hôm qua". Đủ số là bot tự gửi.`)); }
    return;
  }
  P_().setProperty('BC_XONG', k);                                  // đánh dấu trước khi gửi: thà thiếu một nơi còn hơn gửi trùng
  const chu = noiDungNgay_(rows, t), loi = []; let anh = null; try { anh = bieuDo_(rows, t); } catch (e) { console.log('Không vẽ được biểu đồ: ' + e.message); }
  nhan.forEach((u) => {
    const r = gui_(u.id, chu); if (!r.ok) { loi.push(u.name + ': ' + r.description); return; }
    if (anh) UrlFetchApp.fetch('https://api.telegram.org/bot' + P_().getProperty('TG_TOKEN').trim() + '/sendPhoto', { method: 'post', payload: { chat_id: String(u.id), photo: anh }, muteHttpExceptions: true });
  });
  if (loi.length) quanLy_().forEach((a) => gui_(a, '⚠️ Chưa gửi được báo cáo tới: ' + loi.join('; ')));
}
/** Gửi thử cho riêng quản lý: báo cáo của ngày gần nhất đủ số. */
function guiThu() {
  const rows = docSo(), t = [...rows.keys()].filter((x) => !thieu_(rows.get(x)).length).sort((a, b) => b - a)[0];
  quanLy_().forEach((id) => gui_(id, t ? '[GỬI THỬ]\n' + noiDungNgay_(rows, t) : '[GỬI THỬ] Bot chạy tốt. Chưa có ngày nào đủ số để làm báo cáo.'));
}

// ================= số bán hàng: kiểm chuỗi Claude đọc từ Shopee rồi mới ghi =================
// Cùng quy tắc với shop_daily.py (bản Lark).
const SO_TRUONG = { 'Doanh số': 'revenue', 'Đơn hàng': 'orders', 'Đơn đã hủy': 'cancel_orders', 'Tỷ lệ chuyển đổi đơn hàng': 'cr', 'Lượt truy cập': 'visits', 'Lượt nhấp vào sản phẩm': 'clicks', 'Doanh số đơn hủy': 'cancel_rev', 'Đơn đã hoàn trả / hoàn tiền': 'refund_orders', 'Doanh số các đơn Trả hàng/Hoàn tiền': 'refund_rev' };
function soShopee_(x) {                                            // [giá trị, có làm tròn không]
  const s = x.trim().replace(/[₫\s]/g, ''), l = s.slice(-1).toLowerCase(); let n, tron = false;
  if (l === 'k' || l === 'm') { n = Math.round(+s.slice(0, -1).replace(',', '.') * (l === 'k' ? 1e3 : 1e6)); tron = true; }
  else if (s.includes('%')) n = +s.replace('%', '').replace(',', '.'); else n = +s.replace(/[.,]/g, '');
  if (!s || !isFinite(n)) throw new Error('không đọc được số "' + x + '"'); return [n, tron];
}
function boDau_(s) { const d = `TK:${cai_(1)}|`; s = s.trim(); if (!cai_(1) || !s.startsWith(d)) throw new Error('SAI SHOP hoặc chưa tải xong: ' + s.slice(0, 80)); return s.slice(d.length); }
// Shopee hiện "-" ở ô huỷ/hoàn (chưa có số): ghi tạm 0, nhớ ngày đó, mỗi hôm sau đọc lại (tối đa 7 ngày).
const HUY_HOAN = ['cancel_orders', 'cancel_rev', 'refund_orders', 'refund_rev'];
/** {ngày (ms): hôm đã đọc gần nhất} của các ngày đang chờ số huỷ/hoàn. */
function cho_() {
  const a = JSON.parse(P_().getProperty('CHO_HH') || '{}'), hom = ngay_(dmy(now_().getTime()));
  return Object.fromEntries(Object.entries(a).filter(([t]) => +t >= hom - 8 * DAY));
}
function datCho_(t, cho) { const a = cho_(); if (cho) a[t] = dmy(now_().getTime()); else delete a[t]; P_().setProperty('CHO_HH', JSON.stringify(a)); }
function docShop_(raw) {
  const s = boDau_(raw), m = s.match(/(\d\d)-(\d\d)-(\d{4})/); if (!m) throw new Error('không thấy ngày: ' + s.slice(0, 80));
  if (!s.includes('Đơn hàng đã đặt')) throw new Error('trang Tổng quan chưa ở chế độ "Đơn hàng đã đặt"');
  const p = s.split('|').map((x) => x.trim()), g = {}, cho = [];
  p.slice(0, -1).forEach((x, i) => { const k = SO_TRUONG[x]; if (!k || k in g) return; if (HUY_HOAN.includes(k) && p[i + 1] === '-') { g[k] = 0; cho.push(x); return; } const v = p.slice(i + 1, i + 3).find((y) => /^₫?[\d.,]+%?$/.test(y)); if (v === undefined) throw new Error(`không đọc được số của "${x}"`); g[k] = soShopee_(v)[0]; });
  const th = Object.keys(SO_TRUONG).filter((k) => !(SO_TRUONG[k] in g)); if (th.length) throw new Error('thiếu: ' + th.join(', '));
  return [Date.UTC(+m[3], +m[2] - 1, +m[1]), g, cho];
}
function docAds_(raw, t) {
  const p = boDau_(raw).split('|').map((x) => x.trim()); if (p.length !== 5 || !p[0].startsWith(dmy(t, false))) throw new Error('chuỗi quảng cáo không đúng ngày ' + dmy(t, false) + ': ' + p.join('|').slice(0, 60));
  const v = p.slice(1).map(soShopee_); return { ads_revenue: v[2][0], ads_cost: v[3][0], ads_views: v[0][0], ads_clicks: v[1][0], tron: v[0][1] || v[1][1] };
}
/** Hàng của một ngày; tự nối thêm ngày mới. Cột Ngày lệch -> dừng, không ghi nhầm hàng. */
function hangNgay_(s, t) {
  const n = s.getLastRow() - 1, a = n > 0 ? s.getRange(2, 1, n, 1).getDisplayValues().map((r) => ngay_(r[0])) : [], i = a.indexOf(t);
  if (i >= 0) { if (a.indexOf(t, i + 1) >= 0) throw new Error(`ngày ${dmy(t)} có 2 hàng trong tab ${TAB.so}`); return i + 2; }
  const co = a.filter((x) => x !== null), cuoi = co.length ? Math.max(...co) : null;
  if (cuoi !== null && t < cuoi) { let r = 2; a.forEach((x, k) => { if (x !== null && x < t) r = k + 3; }); s.insertRowBefore(r); s.getRange(r, 1).setValue(dmy(t)); return r; }
  if (s.getMaxRows() < n + 2) s.insertRowsAfter(s.getMaxRows(), 400);
  s.getRange(n + 2, 1).setValue(dmy(t)); return n + 2;
}
function soMoi_() {
  const nh = tab_(TAB.nhap), o = nh.getRange(NHAP_SO[0], 1, NHAP_SO[1], 2), v = o.getValues().filter((r) => String(r[0]).trim() || String(r[1]).trim()), h = dmy(now_().getTime());
  if (v.length) {
    o.clearContent(); const s = tab_(TAB.so), kq = [], hom = ngay_(h);
    v.forEach(([sh, ad]) => {
      let t = null;
      try {
        let g, q, cho; [t, g, cho] = docShop_(String(sh)); if (t >= hom) throw new Error('ngày này chưa kết thúc'); const r = hangNgay_(s, t);
        try { q = docAds_(String(ad), t); } catch (e) {            // không đọc được Ads nhưng 4 ô Ads đã gõ tay: giữ nguyên số gõ tay
          const c = s.getRange(r, 9, 1, 4).getValues()[0].map(num_); if (c.some((x) => x === null)) throw e; q = { ads_revenue: c[0], ads_cost: c[1], ads_views: c[2], ads_clicks: c[3] };
        }
        const nr = g.revenue - g.cancel_rev - g.refund_rev, no = g.orders - g.cancel_orders - g.refund_orders; if (nr < 0 || no < 0) throw new Error('số sau hoàn huỷ bị âm');
        if (cho.length) {                                          // còn "-": không đè lên hàng đã có số huỷ/hoàn thật
          const c = s.getRange(r, 2, 1, 11).getValues()[0].map(num_);
          if (c.every((x) => x !== null) && (c[1] < nr || c[3] < no)) { datCho_(t, true); kq.push(`OK ${dmy(t)} (CHỜ CẬP NHẬT: Shopee vẫn hiện "-" ở huỷ/hoàn, giữ nguyên số đang có)`); return; }
        }
        const hang = [g.revenue, nr, g.orders, no, g.cr, g.visits, g.clicks, q.ads_revenue, q.ads_cost, q.ads_views, q.ads_clicks];
        s.getRange(r, 2, 1, 11).setValues([hang]); SpreadsheetApp.flush();
        const lai = s.getRange(r, 1, 1, 12).getValues()[0]; if (ngay_(s.getRange(r, 1).getDisplayValue()) !== t || hang.some((x, i) => num_(lai[i + 1]) !== x)) throw new Error('đọc lại không khớp');
        datCho_(t, cho.length > 0);
        kq.push(`OK ${dmy(t)}` + (cho.length ? ' (CHỜ CẬP NHẬT: Shopee hiện "-" ở huỷ/hoàn, ghi tạm 0, hôm sau đọc lại)' : '') + (q.tron ? ' (lượt xem/click ads là số Shopee làm tròn)' : '') + (g.orders && !(g.clicks && Math.abs(g.orders / g.clicks * 100 - g.cr) <= 0.05) ? ' (tỷ lệ chuyển đổi lệch đơn/lượt nhấp, nên xem lại)' : ''));
      } catch (e) { kq.push(`LỖI ${t === null ? '' : dmy(t)}: ${e.message}. KHÔNG ghi.`); }
    });
    ghiNhap_(6, `${luc_()}\n` + kq.join('\n'));
  }
  const k = h + cai_(1) + cai_(4); if (v.length || P_().getProperty('NGAY_DS') !== k) { P_().setProperty('NGAY_DS', k); ngayCanDien_(); }
}
/** Danh sách ngày còn thiếu rồi tới ngày chờ số huỷ/hoàn chưa đọc lại hôm nay (mới nhất trước, tối đa 10) kèm mốc giờ cho đường dẫn trang Quảng cáo. */
function ngayCanDien_() {
  const hom = ngay_(dmy(now_().getTime())), dau = ngay_(cai_(4)), rows = docSo(), ds = [];
  if (dau !== null) for (let t = hom - DAY; t >= Math.max(dau, hom - 62 * DAY) && ds.length < 10; t -= DAY) if (thieu_(rows.get(t)).length) ds.push(`${dmy(t)}|${t / 1000 - 7 * 3600}`);
  const h = dmy(hom); Object.entries(cho_()).map(([t, l]) => [+t, l]).sort((a, b) => b[0] - a[0]).forEach(([t, l]) => { const k = `${dmy(t)}|${t / 1000 - 7 * 3600}`; if (dau !== null && l !== h && t < hom && ds.length < 10 && !ds.includes(k)) ds.push(k); });
  ghiNhap_(5, dau === null ? 'CHƯA ĐIỀN "Ngày bắt đầu ghi số" trong CÀI ĐẶT' : ds.join(', ') || 'ĐỦ SỐ');
}

// Hỏi đáp số liệu + đơn hoàn. Cùng logic với bot Lark (lark-qa-bot/src), bỏ phần AI: chỉ hiểu theo quy tắc.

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

Đơn hoàn đọc từ Shopee mỗi ngày, khi máy tính của shop bật. Bot chỉ trả lời số liệu, chưa phân tích nguyên nhân và chưa nhận lệnh sửa dữ liệu.
` : ""}
Số liệu cập nhật mỗi sáng cho ngày hôm trước.`;

function answer(env, question, opts = {}) {
  const shop = shop_();
  opts = { ...opts, returns: true }; // chưa cài đơn hoàn -> không nhắc tới trong hướng dẫn
  const q = norm(question.replace(/@_user_\d+/g, " "));
  if (opts.returns) { const r = hoiDonHoan(shop, q); if (r) return r; }
  if (!q || /^(\/?help|\/?start|hướng dẫn|giúp|menu)$/.test(q)) return HELP(shop, opts.returns);
  const today = vnToday();
  const rows = docSo();
  if (!rows.size) return "Sheet chưa có ngày nào đủ số liệu.";
  const dates = [...rows.keys()].sort((a, b) => a - b);
  const first = dates[0], latest = dates[dates.length - 1];

  let ranges = ruleRanges(q, today, latest);
  // câu có từ bổ nghĩa (đầu/cuối/giữa/nửa/đầu tiên/cuối cùng...) -> quy tắc dễ hiểu quá rộng, để AI hiểu trước
  if (/(^|\s)(đầu|cuối|giữa|nửa|trừ|ngoại trừ)(\s|$)/.test(q.replace(/đầu (tháng|tuần) (tới|đến) (giờ|nay)|từ đầu (tháng|tuần)/g, ""))) {
    const ai = null;
    if (ai && !ai.about) return HELP(shop, opts.returns);
    if (ai && ai.ranges.length) ranges = ai.ranges;
  }
  let wantCompare = /so (với|sánh)|\bvs\b|thay đổi|tăng|giảm|chênh/.test(q);
  const hasDataWord = KEYWORDS.some(([re]) => re.test(q)) || wantCompare || /bao nhiêu|số liệu|báo cáo|thế nào|ra sao|kết quả/.test(q);
  if (ranges.length && !hasDataWord && q.split(" ").length > 3) {
    const ai = null;
    if (ai && !ai.about) return HELP(shop, opts.returns);
  }
  if (!ranges.length) {
    const ai = null;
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

// ---------------- đơn hoàn ----------------
const money = (n) => Math.round(+n || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".") + "đ";
const ORDER = /\b(2\d{5}[a-z0-9]{8})\b/i;
// "doanh số sau hoàn huỷ", "đơn thực sau hoàn huỷ" là câu hỏi số liệu bán hàng, không phải đơn hoàn
const SALES = /doanh (số|thu)|roas|\bads\b|quảng cáo|truy cập|chuyển đổi|sau (trừ )?hoàn|trừ hoàn/;
const TOPIC = /đơn hoàn|chờ kiểm|(hàng|đơn)( nào)?( nào)? (đang|chưa|đã) về|hàng hoàn|hoàn hàng|trả hàng|đơn trả|hoàn tiền|khiếu nại|bồi thường|thất lạc|giao (hàng )?(thất bại|không thành công)|khách (hoàn|phá|bom|boom)|(hoàn|bom|boom) nhiều/;
function isReturnQuestion(q) { return ORDER.test(q) || (TOPIC.test(q) && !SALES.test(q)); }

// hạn trong sheet là NGÀY cố định; số ngày còn lại luôn tính theo hôm nay
const today0 = () => { const d = new Date(Date.now() + 7 * 3600000); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()); };
const dleft = (c) => { const m = (c || "").match(/(\d\d)\/(\d\d)\/(\d{4})/); return m ? Math.round((Date.UTC(+m[3], +m[2] - 1, +m[1]) - today0()) / 86400000) : null; };
const han = (c) => { const n = dleft(c); return n === null ? c : `${c} (${n < 0 ? `đã qua ${-n} ngày` : n === 0 ? "hết hạn HÔM NAY" : `còn ${n} ngày`})`; };
const line = (r) => `• ${r[3]} · ${money(r[7])}${r[2] ? " · hạn " + han(r[2]) : ""}\n   ${r[8]} → ${r[1]}`;

function hoiDonHoan(shop, q) {
  if (!isReturnQuestion(q)) return null;
  const URL_ = linkTab_(TAB.don);
  if (/khách (hoàn|phá|bom|boom)|(hoàn|bom|boom) nhiều|khách nào/.test(q)) {
    const k = bang_(TAB.khach, 7).filter((r) => r[0]);
    if (!k.length) return "Chưa thấy khách nào có từ 2 đơn hoàn trở lên.";
    return [`👤 Khách hoàn/giao thất bại từ 2 đơn (${k.length} khách):`, ...k.slice(0, 10).map((r) => `• ${che_(r[0])}: ${r[1]} đơn, gần nhất ${r[5]}`),
      k.length > 10 ? `… còn ${k.length - 10} khách, xem tab "Khách hoàn nhiều".` : "", "Chỉ để lưu ý, chưa kết luận khách phá. Tên đầy đủ xem trong file.", linkTab_(TAB.khach)].filter(Boolean).join("\n");
  }
  const all = bang_(TAB.don, 18).filter((r) => r[3]);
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

// ================= đơn hoàn: kiểm chuỗi, phân loại, ghi bảng, nhắn =================
// Cùng quy tắc với don_hoan.py (bản Lark).
const DH_HEAD = ['Nhóm', 'Việc cần làm', 'Hạn xử lý', 'Mã đơn', 'Hình thức', 'Khách', 'Sản phẩm', 'Tiền hoàn', 'Lý do', 'Trạng thái Shopee', 'Vận chuyển chiều về', 'Mã vận đơn về', 'Kho kiểm', 'Ngày kiểm', 'Ghi chú kho', 'Kết quả / tiền đền', 'Phát hiện lúc', 'Cập nhật lúc'];
const DH_NHOM = ['🔴 Sắp hết hạn', '❗ Quá hạn, cần kiểm lại', '🟣 Cần phản hồi', '🔵 Kho báo lỗi, đòi bồi thường', '🟢 Kho báo đủ, chờ xác nhận', '🟠 Đã về, chờ kiểm', '⚫ Nghi thất lạc', '🟡 Đang về', '⏳ Chờ Shopee xử lý', '✅ Xong'];
const DH_MAU = { '🔴': '#FBDCDC', '❗': '#F7C4C4', '⏳': '#E8EEF5', '🟣': '#EADCF8', '🔵': '#DCE9FB', '🟢': '#D9F2E0', '🟠': '#FDE6CF', '⚫': '#DADDE2', '🟡': '#FFF3CC', '✅': '#FFFFFF' };
const GIO = 3600000, icon_ = (g) => g.split(' ')[0];
const ddmm_ = (t) => dmy(t, false);

function docChuoi_(raw, taiKhoan) {
  raw = raw.replace(/\r/g, '').replace(/^\n+|\n+$/g, '');
  if (raw.startsWith('LOI')) throw new Error('Trang Shopee lỗi: ' + raw.slice(0, 80));
  const i = raw.indexOf('\n'), p = (i < 0 ? raw : raw.slice(0, i)).split('|'), body = i < 0 ? '' : raw.slice(i + 1);
  if (p[0] !== 'DH' || !taiKhoan || p[1] !== taiKhoan) throw new Error('Sai shop hoặc sai chuỗi');
  let c = 0; for (const ch of body) c = (c * 31 + ch.codePointAt(0)) % 1000003;
  if (c !== +p[3]) throw new Error('Chuỗi chép thiếu hoặc sai (mã kiểm tra không khớp)');
  const N = {}; for (const m of p[4].matchAll(/(\w+):(-?\d+)/g)) N[m[1]] = +m[2];
  const K = ['src', 'oid', 'user', 'prod', 'refund', 'comp', 'reason', 'sol', 'status', 'kd', 'go', 'back', 'track', 'act', 'left'];
  const out = (body ? body.split('\n') : []).map((l) => { const f = l.split('~'); if (f.length !== 15) throw new Error('Sai số cột: ' + l.slice(0, 60)); return Object.fromEntries(K.map((k, j) => [k, f[j]])); });
  if (out.length !== +p[2] || N.loi) throw new Error('Thiếu dòng so với Shopee');
  for (const k of 'RKPETX') if (k in N) { const n = out.filter((o) => o.src.includes(k)).length; if (n !== N[k]) throw new Error(`Nhóm ${k}: Shopee báo ${N[k]} đơn, đọc được ${n}`); }
  return out;
}

/** t = bây giờ (ms, giờ VN). old = dòng cũ. Trả [nhóm, việc, hạn, mốc hạn, kết quả]. */
function phanLoai_(o, kho, old, t, lostDays) {
  const a = o.act, s = o.status, k = kho.trim(), kl = k.toLowerCase(); let due = null, dl = '', kq = '', g, v;
  let m = o.left.match(/^(\d+) (ngày|giờ|phút)/);
  if (m) { due = t + m[1] * { 'ngày': DAY, 'giờ': GIO, 'phút': 60000 }[m[2]]; dl = 'khoảng ' + dmy(due); }
  if (a && o.kd.startsWith('<') && ngay_(o.kd) !== null) { const d = ngay_(o.kd), e = d + DAY; due = due !== null ? Math.min(due, e) : e; dl = 'trước ' + dmy(d); }
  const back = ngay_(o.back), last = back !== null ? back : ngay_(o.go), age = last !== null ? Math.floor((t - last) / DAY) : 0;
  const came = o.back.startsWith('Đã giao'), lost = o.back.includes('Thất lạc'), has = (x) => a.includes(x), o0 = old ? old[0] : '';
  if (has('N') || has('B')) {
    if (kl.startsWith('đủ')) { g = '🟢'; v = 'Kho báo đủ: bấm "Nhận hàng trong tình trạng tốt" trên Shopee'; }
    else if (k) { g = '🔵'; v = `Kho báo ${kl}: bấm "Yêu cầu bồi thường", dùng tab Mẫu khiếu nại`; }
    else { g = '🟠'; v = back !== null ? `Shopee báo đã về ${ddmm_(back)}: kiểm hàng, quay video mở kiện` : 'Kiểm hàng hoàn, quay video mở kiện'; if (age > 30) v += ` (đã ${age} ngày)`; }
  } else if (has('K') || has('C') || has('E') || /[PET]/.test(o.src)) {
    g = '🟣'; v = 'Phản hồi trên Shopee: khiếu nại nếu không đồng ý' + (came ? '' : '. Hàng chưa về'); if (k && !kl.startsWith('đủ')) v += `. Kho báo ${kl}`;
  } else if (!['-', '', '0'].includes(o.comp)) { g = '✅'; v = `Shopee đã bồi thường ${money(o.comp)}`; kq = `Được đền ${money(o.comp)}`; }
  else if (s.includes('từ chối')) { g = '✅'; v = 'Khiếu nại bị Shopee từ chối'; kq = 'Khiếu nại bị từ chối'; }
  else if (/bị hu[ỷỳy]|bị hủy/.test(s)) { g = '✅'; v = 'Yêu cầu hoàn đã bị hủy, không phải hoàn'; kq = 'Yêu cầu bị hủy'; }
  else if (s.includes('xem xét') || o.src.includes('X')) { if (o.reason.includes('Chưa nhận')) { g = '⚫'; v = 'Khách báo chưa nhận hàng: tra vận đơn chiều đi, theo dõi Shopee xét'; } else { g = '⏳'; v = 'Shopee đang xem xét: theo dõi, chuẩn bị bằng chứng'; } }
  else if (s.includes('hiếu nại')) { g = '⏳'; v = 'Đã gửi khiếu nại, chờ Shopee trả lời'; }
  else if (lost) { g = '⚫'; v = 'Shopee báo thất lạc, chưa thấy tiền đền: theo dõi bồi thường'; }
  else if (came) {
    const od = old ? ngay_(old[2]) : null, hom = Math.floor(t / DAY) * DAY, oi = old ? icon_(o0) : '';
    if (!old) { g = '✅'; v = 'Không còn nút xử lý trên Shopee (đơn cũ)'; }
    else if (oi === '✅') { g = '✅'; v = old[1]; }
    else if (old[15].trim()) { g = '✅'; v = 'Đã xong theo cột Kết quả'; }
    else if (od !== null && hom > od) { g = '❗'; v = `Hết nút xử lý sau hạn ${ddmm_(od)}: kiểm lại đã xử lý chưa, rồi ghi vào cột Kết quả`; }
    else if (oi === '❗' || (od === null && ['🟠', '🟢', '🔵'].includes(oi) && age > 7)) { g = '❗'; v = `Hết nút xử lý, hàng về đã ${age} ngày: kiểm lại đã xử lý chưa, rồi ghi vào cột Kết quả`; }
    else if (old[2] || ['🟠', '🟢', '🔵', '🟣', '🔴'].includes(oi)) { g = '✅'; v = 'Đã xử lý trên Shopee, không còn nút thao tác'; }
    else { g = '✅'; v = 'Hàng đã về, Shopee không yêu cầu thao tác'; }
  } else {
    g = '🟡'; v = 'Chờ hàng về'; const cb = o.back.startsWith('Đang chuẩn bị');
    if (cb) { const d = ngay_(o.kd); v = 'Khách chưa gửi hàng' + (d !== null && d + DAY < t ? `, đã quá hạn ${ddmm_(d)}` : ''); }
    else if (!o.back && s.includes('Đã hoàn tiền')) v = 'Khách hủy sau khi giao hãng, hàng đang quay về';
    if (age > lostDays && !cb) { g = '⚫'; v = `${age} ngày không cập nhật: tra vận đơn, hỏi hãng vận chuyển`; }
  }
  if (due !== null && a && due - t <= 48 * GIO) g = '🔴';
  if (g === '❗') dl = old[2];                                      // giữ hạn cũ để lần sau vẫn nhận ra là quá hạn
  return [DH_NHOM.find((x) => icon_(x) === g), v, dl, due, kq];
}

/** Gộp đơn vừa đọc với bảng cũ -> bảng mới đã sắp xếp. */
function gopDon_(cur, cu, t, st, lostDays) {
  const old = new Map(cu.filter((r) => r[3]).map((r) => [r[3], r])), rows = [], seen = new Set(); let moi = 0, xong = 0, giu = 0;
  for (const o of cur) {
    const p = old.get(o.oid), kho = p ? p.slice(12, 16) : ['', '', '', ''], [g, v, dl, due, kq] = phanLoai_(o, kho[0], p, t, lostDays), X = DH_NHOM[9];
    seen.add(o.oid); if (!p && g !== X) moi++; if (p && g === X && !p[0].startsWith('✅')) xong++; if (kq && !kho[3].trim()) kho[3] = kq;
    rows.push([[g, v, dl, o.oid, { HT: 'Hoàn tiền ngay', TH: 'Trả hàng & hoàn tiền' }[o.sol], o.user, o.prod, +o.refund || 0, o.reason, o.status, o.back || o.go + ' (chiều đi)', o.track, ...kho, p ? p[16] : st, st], due === null ? Infinity : due]);
  }
  for (const [id, p] of old) { if (seen.has(id)) continue; if (!p[0].startsWith('✅')) giu++; const q = p.slice(); q[7] = +String(p[7]).replace(/\D/g, '') || 0; rows.push([q, Infinity]); }  // chưa tra được: giữ nguyên, không tự coi là xong
  const ve = (r) => { const m = r[10].match(/(\d\d)\/(\d\d)\/(\d{4})$/); return m ? m[3] + m[2] + m[1] : ''; }, ss = (a, b) => a < b ? -1 : a > b ? 1 : 0;
  rows.sort(([a, x], [b, y]) => DH_NHOM.indexOf(a[0]) - DH_NHOM.indexOf(b[0]) || ss(x, y) || ss(ve(a), ve(b)) || ss(a[3], b[3]));
  return { rows: rows.map((r) => r[0]), moi, xong, giu };
}

/** Claude vừa dán chuỗi mới vào tab NHẬP -> kiểm, ghi bảng, nhắn. Sai thì không ghi gì, báo quản lý. */
function donHoanMoi_() {
  const nh = tab_(TAB.nhap), raw = String(nh.getRange(1, 2).getValue()); if (!raw.trim()) return;
  const luot = nh.getRange(2, 2).getDisplayValue().trim(), hist = String(nh.getRange(3, 2).getValue());
  nh.getRange(1, 2, 3, 1).setValues([[''], [''], ['']]);            // lấy xong xoá ngay: không xử lý hai lần
  let cur; try { cur = docChuoi_(raw, cai_(1)); } catch (e) { ghiNhap_(3, `LỖI ${luc_()}: ${e.message}. KHÔNG ghi gì.`); return; }
  const t = now_().getTime(), st = luc_(), s = tab_(TAB.don), cu = bang_(TAB.don, 18), K = gopDon_(cur, cu, t, st, num_(cai_(5)) || 7), n = K.rows.length;
  if (n) {
    if (s.getMaxRows() < n + 4) s.insertRowsAfter(s.getMaxRows(), n + 54 - s.getMaxRows());
    s.getRange(5, 1, n, 18).setValues(K.rows); s.getRange(5, 1, n, 3).setBackgrounds(K.rows.map((r) => Array(3).fill(DH_MAU[icon_(r[0])])));
  }
  khachNhieu_(K.rows, hist); tomTat_(K, st); SpreadsheetApp.flush();
  const cho = K.rows.filter((r) => !r[0].startsWith('✅'));
  ghiNhap_(4, cho.map((r) => r[3]).join(','));
  ghiNhap_(3, `OK ${st}: ${cur.length} đơn đọc từ Shopee, mới ${K.moi}, vừa xong ${K.xong}, chưa tra được ${K.giu}, đang theo dõi ${cho.length}`);
  P_().setProperty('DH_OK', dmy(t)); nhanDonHoan_(K.rows, luot === 'trua');
}
/** 11:00 mà hôm nay chưa có dữ liệu đơn hoàn (máy tắt, Shopee đòi đăng nhập...) -> báo quản lý một lần. */
function nhacDonHoan_() {
  const n = now_(), h = dmy(n.getTime()), ok = P_().getProperty('DH_OK'); if (!ok || ok === h || n.getUTCHours() < 11 || P_().getProperty('DH_NHAC') === h) return;
  P_().setProperty('DH_NHAC', h); quanLy_().forEach((a) => gui_(a, `⚠️ ${shop_()}: hôm nay chưa đọc được đơn hoàn (lần gần nhất ${ok}).\nKiểm tra máy tính của shop đang bật, trình duyệt đang mở và Shopee còn đăng nhập.`));
}
function khachNhieu_(rows, hist) {
  const M = new Map(), ghi = {}, them = (u, o) => { if (!M.has(u)) M.set(u, new Set()); M.get(u).add(o); };
  bang_(TAB.khach, 7).forEach((r) => { if (r[0]) { r[3].split(',').map((x) => x.trim()).filter(Boolean).forEach((o) => them(r[0], o)); ghi[r[0]] = r[6]; } });
  if (hist.trim() && !hist.startsWith('LOI')) hist.trim().split('\n').slice(1).forEach((l) => { const [u, x] = l.split('~'); if (x) x.split(',').forEach((z) => them(u, z.slice(0, -1))); });
  rows.forEach((r) => them(r[5], r[3]));
  const d = (o) => `${o.slice(4, 6)}/${o.slice(2, 4)}/20${o.slice(0, 2)}`;
  const v = [...M].filter(([u, x]) => u && x.size > 1).map(([u, x]) => [u, [...x].sort()]).sort((a, b) => b[1].length - a[1].length || (a[1][a[1].length - 1] < b[1][b[1].length - 1] ? -1 : 1))
    .map(([u, x]) => { const c = x[x.length - 1]; return [u, String(x.length), x.length > 2 ? '🔴 Chú ý' : '🟡 Theo dõi', x.join(', '), d(x[0]), d(c) + (x[0].slice(0, 6) === c.slice(0, 6) ? ' (cùng 1 ngày)' : ''), ghi[u] || '']; });
  if (v.length) { const s = tab_(TAB.khach); if (s.getMaxRows() < v.length + 4) s.insertRowsAfter(s.getMaxRows(), v.length + 4 - s.getMaxRows()); s.getRange(5, 1, v.length, 7).setValues(v); }
}
const hanCon_ = (c) => { const d = ngay_(c); if (d === null) return c; const n = Math.round((d - Math.floor(now_().getTime() / DAY) * DAY) / DAY); return `${c} (${n < 0 ? 'đã quá hạn' : n === 0 ? 'hết hạn hôm nay' : `còn ${n} ngày`})`; };
function tomTat_(K, st) {
  const s = tab_(TAB.tom), v = DH_NHOM.slice(0, 9).map((g) => { const k = K.rows.filter((r) => r[0] === g); return [g, k.length, k.reduce((a, r) => a + r[7], 0)]; });
  s.getRange(2, 1).setValue(`Cập nhật lúc ${st} · ${v.reduce((a, x) => a + x[1], 0)} đơn đang theo dõi · mới ${K.moi} · vừa xong ${K.xong}`); s.getRange(5, 1, 9, 3).setValues(v);
  const u = K.rows.filter((r) => DH_NHOM.slice(0, 3).includes(r[0])).slice(0, 10).map((r) => [r[3], hanCon_(r[2]), r[8], r[7], r[1]]); while (u.length < 10) u.push(['', '', '', '', '']);
  s.getRange(17, 1, 10, 5).setValues(u);
}
/** chiGap = lượt trưa: chỉ nhắn khi có đơn sắp hết hạn hoặc quá hạn. */
function tinDonHoan_(rows, chiGap) {
  const act = rows.filter((r) => !r[0].startsWith('✅')), g = (p) => act.filter((r) => icon_(r[0]) === p), u = g('🔴'), q = g('❗');
  if (chiGap && !u.length && !q.length) return '';
  const L = [`📦 Đơn hoàn ${shop_()} · ${luc_().replace(/\/\d{4}/, '')}`, `${act.length} đơn đang theo dõi` + (u.length ? ` · ${u.length} đơn SẮP HẾT HẠN` : ' · không có đơn sắp hết hạn')];
  u.slice(0, 8).forEach((r) => L.push('', `🔴 ${r[3]} · ${money(r[7])} · ${hanCon_(r[2])}`, `   Lý do: ${r[8]}`, `   → ${r[1]}`));
  q.slice(0, 5).forEach((r) => L.push('', `❗ ${r[3]} · ${money(r[7])}`, `   → ${r[1]}`));
  const c = DH_NHOM.slice(2, 9).filter((x) => g(icon_(x)).length).map((x) => `${x}: ${g(icon_(x)).length}`); if (c.length) L.push('', ...c);
  L.push('', 'Xem bảng: ' + linkTab_(TAB.don), 'Hỏi thêm: "đơn hoàn", "đơn hoàn sắp hết hạn", "đơn <mã đơn>", "khách hoàn nhiều"');
  return L.join('\n');
}
function nhanDonHoan_(rows, chiGap) { const t = tinDonHoan_(rows, chiGap); if (t) moiNguoi_().filter((u) => u.dh).forEach((u) => gui_(u.id, t)); }

const MAU_KN = [
 [
  "Kiện hoàn rỗng",
  "Kho mở kiện hoàn, bên trong không có hàng",
  "Đơn <mã đơn>, vận đơn hoàn <mã vận đơn>. Shop nhận kiện ngày <ngày>, mở kiện có quay video, bên trong không có sản phẩm. Giá trị hàng <số tiền>đ. Shop đề nghị Shopee bồi thường giá trị đơn hàng.",
  "Video mở kiện liền mạch thấy rõ mã vận đơn, ảnh kiện, ảnh cân nặng nếu có"
 ],
 [
  "Hàng hoàn thiếu",
  "Nhận về ít hơn số đã gửi",
  "Đơn <mã đơn>, vận đơn hoàn <mã vận đơn>. Shop gửi <số lượng> <sản phẩm>, kiện hoàn chỉ có <số lượng nhận>, thiếu <số lượng thiếu>. Giá trị phần thiếu <số tiền>đ. Shop đề nghị bồi thường phần thiếu.",
  "Video mở kiện, ảnh đóng gói lúc gửi, phiếu giao hàng"
 ],
 [
  "Hàng hoàn bị tráo / sai",
  "Sản phẩm trả về không phải hàng của shop",
  "Đơn <mã đơn>. Sản phẩm shop gửi là <tên, phân loại>, sản phẩm nhận về là <mô tả>, khác ở <điểm khác>. Shop không đồng ý hoàn tiền cho đơn này và đề nghị Shopee xem xét lại.",
  "Video mở kiện, ảnh so sánh hàng gửi và hàng nhận, ảnh đóng gói lúc gửi"
 ],
 [
  "Hàng hoàn hư hỏng / đã sử dụng",
  "Trầy xước, đứt gãy, mất tem, có dấu hiệu đã dùng",
  "Đơn <mã đơn>. Sản phẩm hoàn về ngày <ngày> bị <mô tả hư hỏng>, không còn nguyên trạng để bán lại. Lúc gửi đi sản phẩm nguyên vẹn. Shop đề nghị bồi thường <số tiền>đ.",
  "Ảnh cận vị trí hỏng, video mở kiện, ảnh hàng lúc đóng gói"
 ],
 [
  "Chưa nhận được hàng hoàn",
  "Shopee báo đã trả nhưng kho chưa có, hoặc quá lâu không cập nhật",
  "Đơn <mã đơn>, vận đơn hoàn <mã vận đơn>. Hệ thống ghi <trạng thái> ngày <ngày> nhưng shop chưa nhận được kiện. Shop đề nghị kiểm tra với đơn vị vận chuyển và bồi thường nếu thất lạc.",
  "Ảnh màn hình hành trình vận đơn, sổ hoặc camera nhận hàng ngày đó"
 ],
 [
  "Khách báo \"Người bán gửi sai hàng\"",
  "Shop kiểm lại thấy đã gửi đúng",
  "Đơn <mã đơn>. Shop đã gửi đúng <sản phẩm, phân loại> theo đơn, có ảnh/video đóng gói ngày <ngày>. Ảnh khách gửi cho thấy <nhận xét>. Shop không đồng ý với lý do này và đề nghị Shopee xem xét.",
  "Ảnh/video đóng gói thấy mã đơn và sản phẩm, ảnh phân loại trên trang bán"
 ],
 [
  "Khách báo \"Hàng giả, nhái\"",
  "Shop có giấy tờ chứng minh nguồn gốc",
  "Đơn <mã đơn>. Sản phẩm là hàng do <thương hiệu> cung cấp, có <giấy tờ>. Mô tả trên trang bán đúng với sản phẩm đã gửi. Shop không đồng ý với lý do hàng giả, nhái và đề nghị Shopee xem xét.",
  "Giấy tờ thương hiệu, hóa đơn nhập, ảnh tem nhãn. Không có giấy tờ thì không dùng mẫu này"
 ],
 [
  "Khách báo \"Hàng lỗi\" hoặc \"Khác với mô tả\"",
  "Shop kiểm thấy hàng đúng mô tả, không lỗi",
  "Đơn <mã đơn>. Sản phẩm đã được kiểm trước khi gửi, đúng mô tả về <chất liệu, kích thước, màu>. Hàng nhận lại ngày <ngày> hoạt động bình thường. Shop đề nghị Shopee xem xét lại yêu cầu hoàn tiền.",
  "Ảnh/video kiểm hàng trước khi gửi và sau khi nhận lại, ảnh mô tả trên trang bán"
 ]
];
