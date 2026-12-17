/**
 * Cầu nối Claude <-> Google Sheet cho bảng "DUYỆT ẢNH & VIDEO".
 * Chỉ làm việc với các file có link trong Script Properties > FILES, và chỉ khi gọi kèm đúng KEY.
 * Không có lệnh xoá file, xoá tab, hay đọc tab khác ngoài tab bảng duyệt.
 */
const TAB = 'DUYỆT ẢNH & VIDEO';

/** Chạy hàm này 1 lần: tạo KEY, xin quyền. Mở Execution log để chép KEY vào google.txt. */
function caiDat() {
  const p = PropertiesService.getScriptProperties();
  if (!p.getProperty('KEY')) p.setProperty('KEY', (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, ''));
  if (p.getProperty('FILES') === null) p.setProperty('FILES', '');
  console.log('KEY=' + p.getProperty('KEY'));
  files_().forEach(id => console.log('Mở được: ' + SpreadsheetApp.openById(id).getName()));
  if (!files_().length) console.log('CHƯA có file nào: vào Project Settings > Script Properties, dán link file vào FILES (nhiều file cách nhau dấu phẩy).');
}
/** Nghi lộ KEY thì chạy hàm này rồi sửa lại google.txt. */
function doiKhoa() { PropertiesService.getScriptProperties().deleteProperty('KEY'); caiDat(); }

function files_() {
  return (PropertiesService.getScriptProperties().getProperty('FILES') || '').split(/[\s,]+/)
    .map(x => (x.match(/\/d\/([\w-]{20,})/) || x.match(/^([\w-]{20,})$/) || [])[1]).filter(Boolean);
}

function doPost(e) {
  let out;
  const lock = LockService.getScriptLock();
  try {
    const b = JSON.parse(e.postData.contents), key = PropertiesService.getScriptProperties().getProperty('KEY');
    if (!key || b.key !== key) throw new Error('SAI_KHOA');
    if (files_().indexOf(b.file) < 0) throw new Error('FILE_CHUA_CHO_PHEP: thêm link file vào Script Properties > FILES');
    if (!Object.prototype.hasOwnProperty.call(LENH, b.lenh)) throw new Error('LENH_LA');
    lock.waitLock(30000);
    out = { ok: true, data: LENH[b.lenh](SpreadsheetApp.openById(b.file), b) };
    SpreadsheetApp.flush();
  } catch (err) { out = { ok: false, loi: String(err && err.message || err) }; }
  finally { try { lock.releaseLock(); } catch (x) {} }
  return ContentService.createTextOutput(JSON.stringify(out)).setMimeType(ContentService.MimeType.JSON);
}

function tab_(ss) { const s = ss.getSheetByName(TAB); if (!s) throw new Error('CHUA_CO_TAB'); return s; }

const LENH = {
  info: (ss) => { const s = ss.getSheetByName(TAB); return { ten: ss.getName(), tab: s ? String(s.getSheetId()) : '' }; },

  /** Đọc từ hàng tiêu đề tới hết. Ngày -> chữ dd/MM/yyyy HH:mm; link ẩn sau chữ/chip -> trả về link. */
  doc: (ss, b) => {
    const s = tab_(ss), n = s.getLastRow() - b.hr + 1;
    if (n < 1) return [];
    const r = s.getRange(b.hr, 1, n, Math.min(b.cot, s.getMaxColumns())), v = r.getValues(), rich = s.getRange(b.hr, b.cot_link, n, 1).getRichTextValues(), tz = ss.getSpreadsheetTimeZone();
    return v.map((row, i) => row.map((c, j) => {
      if (c instanceof Date) return Utilities.formatDate(c, tz, 'dd/MM/yyyy HH:mm');
      if (c !== null && typeof c === 'object') return '';            // ảnh trong ô
      if (j === b.cot_link - 1 && c !== '' && !/^https?:/.test(c) && rich[i][0]) return rich[i][0].getLinkUrl() || String(c);
      return String(c);
    }));
  },

  ghi: (ss, b) => { tab_(ss).getRange(b.o).setValues(b.gia_tri); return b.o; },

  anh: (ss, b) => {
    tab_(ss).getRange(b.o).setValue(SpreadsheetApp.newCellImage().setSourceUrl('data:' + b.mime + ';base64,' + b.b64).setAltTextTitle(b.ten).build());
    return b.o;
  },

  /** Lưu file vào thư mục Drive riêng (không mở công khai), gắn link vào ô. */
  file: (ss, b) => {
    const H = { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() }, p = PropertiesService.getScriptProperties(), k = 'FOLDER_' + b.file;
    const meta = (m) => JSON.parse(UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/files?fields=id,webViewLink', { method: 'post', contentType: 'application/json', headers: H, payload: JSON.stringify(m) }).getContentText());
    let fd = p.getProperty(k);
    if (fd) {
      const g = UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/files/' + fd + '?fields=trashed', { headers: H, muteHttpExceptions: true });
      if (g.getResponseCode() !== 200 || JSON.parse(g.getContentText()).trashed) fd = null;
    }
    if (!fd) { fd = meta({ name: 'Claude - ảnh video - ' + ss.getName(), mimeType: 'application/vnd.google-apps.folder' }).id; p.setProperty(k, fd); }
    const f = meta({ name: b.ten, parents: [fd], mimeType: b.mime });
    UrlFetchApp.fetch('https://www.googleapis.com/upload/drive/v3/files/' + f.id + '?uploadType=media', { method: 'patch', contentType: b.mime, headers: H, payload: Utilities.base64Decode(b.b64) });
    const t = b.chu + '\n' + b.ten;
    tab_(ss).getRange(b.o).setRichTextValue(SpreadsheetApp.newRichTextValue().setText(t).setLinkUrl(b.chu.length + 1, t.length, f.webViewLink).build());
    return 'https://drive.google.com/drive/folders/' + fd;
  },

  /** Tạo tab ở cuối file. Đã có tab thì chỉ định dạng lại, không xoá dữ liệu. */
  tao: (ss, b) => {
    let s = ss.getSheetByName(TAB);
    if (!s) s = ss.insertSheet(TAB, ss.getSheets().length);
    const C = b.tieu_de.length, hr = b.hr, r0 = hr + 1;
    if (s.getMaxColumns() < C) s.insertColumnsAfter(s.getMaxColumns(), C - s.getMaxColumns());
    if (s.getMaxRows() < r0 + 200) s.insertRowsAfter(s.getMaxRows(), r0 + 200 - s.getMaxRows());
    const n = s.getMaxRows() - hr, col = (i) => s.getRange(r0, i, n, 1);
    b.dau.forEach((t, i) => s.getRange(i + 1, 1).setValue(t).setWrap(false).setVerticalAlignment('middle').setFontColor(i ? '#4B5563' : '#111827').setFontSize(i ? 10 : 14).setFontWeight(i ? 'normal' : 'bold'));
    s.getRange(hr, 1, 1, C).setValues([b.tieu_de]).setFontWeight('bold').setFontColor('#FFFFFF').setHorizontalAlignment('center').setVerticalAlignment('middle').setWrap(true)
      .setBackgrounds([b.tieu_de.map((_, i) => b.cot_claude.indexOf(i + 1) >= 0 ? '#5F6B7A' : '#1F4E79')]);
    s.getRange(r0, 1, n, C).setVerticalAlignment('middle').setWrap(true).setFontSize(10).setBorder(true, true, true, true, true, true, '#D5DAE1', SpreadsheetApp.BorderStyle.SOLID);
    for (let i = 1; i <= C; i++) {
      col(i).setBackground(b.cot_duyet.indexOf(i) >= 0 ? '#FFF8DC' : b.cot_claude.indexOf(i) >= 0 || i === 1 ? '#F5F6F8' : '#F1F7FD');
      s.setColumnWidth(i, b.rong[i - 1]);
    }
    b.giua.forEach(i => col(i).setHorizontalAlignment('center'));
    b.cot_chu.forEach(i => col(i).setNumberFormat('@'));
    const rules = [];
    b.chon.forEach(d => {
      col(d.cot).setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(d.gia_tri, true).setAllowInvalid(false).build());
      d.gia_tri.forEach((x, i) => rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo(x).setBackground(d.mau[i]).setRanges([col(d.cot)]).build()));
    });
    s.setConditionalFormatRules(rules);
    s.setRowHeight(1, 34); s.setRowHeight(2, 44); s.setRowHeight(3, 24); s.setRowHeight(hr, 46); s.setRowHeights(r0, n, 96);
    s.setFrozenRows(hr); s.setFrozenColumns(2);
    return String(s.getSheetId());
  }
};
