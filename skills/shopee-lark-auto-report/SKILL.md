---
name: "shopee-lark-auto-report"
description: Thiết lập và vận hành báo cáo Shopee tự động cho một gian hàng. Khi cài, hỏi shop có quyền quản trị Lark không để chọn bot Lark (Lark Sheet) hoặc bot Telegram (Google Sheet). Cả hai đều có báo cáo chỉ số ngày, theo dõi đơn hoàn và nhắc đơn sắp hết hạn, hỏi đáp chỉ số và đơn hoàn. Claude đọc số trên Kênh Người bán qua Claude in Chrome. Dùng khi nói "cài báo cáo tự động", "setup báo cáo Shopee", "bot Telegram", "bot Lark", "theo dõi đơn hoàn", "cập nhật số hôm qua", hoặc khi bàn giao cho brand, thêm shop, kiểm thử, sửa hệ thống này.
---

# Báo cáo vận hành Shopee tự động (bot Lark hoặc bot Telegram)

Mục tiêu bàn giao: brand chỉ cần cài app Claude, thêm skill này và nói "setup báo cáo tự động cho shop …". Claude tự làm phần tự động được, hướng dẫn từng bước phần cần người dùng duyệt quyền.

## Bước 0 – Chọn đường (luôn làm trước)
Đọc `references/bat-dau-nhanh.md` và nói chuyện theo đúng cách ở đó. Câu hỏi đầu tiên: **shop có làm việc trên Lark và có quyền quản trị Lark không?**
- **Có cả hai → Đường Lark**: làm tiếp từ mục "Hệ thống gồm 4 phần" dưới đây.
- **Không, hoặc không chắc → Đường Telegram + Google Sheet**: chỉ làm theo `references/google-telegram.md`, **bỏ qua** các Bước 1–6 bên dưới (không cần lark.txt, Cloudflare, thư mục trên máy).
- Đang chạy sẵn một đường → không hỏi lại, làm đúng việc người dùng nhờ.

Cả hai đường đều phải đủ: (1) báo cáo chỉ số ngày, (2) theo dõi đơn hoàn, (3) hỏi đáp chỉ số và đơn hoàn. Thiếu một trong ba thì chưa được bàn giao.

| | Đường Lark | Đường Telegram |
|---|---|---|
| Số liệu | Lark Sheet | Google Sheet |
| Bot chạy ở | Cloudflare | Ngay trong file Google Sheet |
| Người dùng làm | 8 việc, cần quản trị Lark | 5 bước, không cần quản trị |
| Báo cáo tuần/tháng dạng ảnh | Có | Chưa (hỏi bot "tuần này so với tuần trước") |
| Hỏi đáp | Trả lời ngay, có AI hiểu câu lạ | Câu đầu chờ tới 1 phút, theo câu mẫu |

## Nguyên tắc chung cho cả hai đường
Mục "Nguyên tắc xuyên suốt" bên dưới áp dụng cho cả hai.

## Đường Lark: hệ thống gồm 4 phần
| Phần | Làm gì | Ai chạy | Bắt buộc? |
|---|---|---|---|
| A. Cập nhật số (vd 08:20) | Đọc Shopee các ngày còn thiếu → ghi tab dữ liệu thô (`shop_daily.py`) | Tác vụ hẹn giờ Claude | Có |
| B. Gửi báo cáo ngày (vd 09:00) | Ảnh so với hôm trước + lũy kế tháng → gửi nhóm; báo quản lý kết quả | **Windows Task Scheduler** (`gui-bao-cao/`), không tốn token. Máy Mac hoặc không cài Python: tác vụ Claude | Có |
| C. Đơn hoàn (vd 09:12 và 13:12) | Đọc đơn hoàn (chỉ đọc) → Lark Sheet riêng → nhắn nhóm đơn sắp hết hạn (`don_hoan.py`) | Tác vụ hẹn giờ Claude | Tuỳ chọn, khuyên dùng |
| D. Bot hỏi đáp 24/7 | Hỏi số bán hàng, quảng cáo, đơn hoàn bằng câu tự nhiên; tự nhận nhóm | Cloudflare Workers, 0 token Claude | Tuỳ chọn, khuyên dùng |

Thứ Hai có ảnh báo cáo tuần, ngày 1 có ảnh tháng (phần A gửi người quản lý xem trước, không tự gửi nhóm). Thiếu số thì KHÔNG gửi nhóm mà báo quản lý.
Làm lần lượt A → B → D → C. Mỗi phần chạy ổn mới sang phần sau.

## Tài liệu đi kèm (đọc khi tới bước tương ứng)
- `references/bat-dau-nhanh.md` – **đọc đầu tiên**: câu hỏi chọn đường, cách nói với người không rành kỹ thuật
- `references/google-telegram.md` – toàn bộ Đường Telegram

Các tài liệu dưới đây dành cho Đường Lark (riêng `don-hoan.md` phần ý nghĩa nhóm, `shopee-read.md` dùng chung):
- `references/setup-checklist.md` – bảng thành phần, phần nào Claude tự làm được
- `references/browser-edge-setup.md` – Edge riêng cho shop + Claude in Chrome, khoá đúng trình duyệt
- `references/lark-setup.md` – app/bot/quyền/webhook Lark, lấy open_id, bảng lỗi
- `references/shopee-read.md` – cách đọc số Shopee (khi cần sửa vì Shopee đổi giao diện)
- `references/task-templates.md` – prompt NGUYÊN VĂN các tác vụ Claude + cách chạy thử
- `references/gui-bao-cao-windows.md` – phần B bằng Task Scheduler
- `references/don-hoan.md` – phần C: tạo bảng, ý nghĩa nhóm, đổi nơi nhận thông báo
- `references/lark-qa-bot.md`, `references/telegram-bot.md` – phần D
- `references/huong-dan-nguoi-dung.md` – **tờ hướng dẫn đưa cho người dùng cuối**: hỏi bot được gì, các lệnh
- `references/operations.md` – thế nào là chạy thành công, xử lý sự cố
- `references/nang-cap-tu-ban-cu.md` – shop đã cài bản skill trước
- `references/migrate-to-main-file.md`, `references/token-usage.md`

Script: `scripts/` gồm `shop_daily.py`, `lark_report.py`, `don_hoan.py`, `don_hoan_read.js`, `don_hoan_hist.js`, `config.example.json`, `lark.example.txt`, `cloudflare.example.txt`, thư mục `gui-bao-cao/`, `lark-qa-bot/` và `google-telegram/` (`Bot.gs`, `tac-vu-mau.txt`, `tao_tac_vu.py`). Thiếu file nào → dừng, báo người dùng skill chưa đủ file, không tự viết lại.

## Nguyên tắc xuyên suốt
- Tiếng Việt, ngắn, từng bước một; người dùng có thể không rành kỹ thuật.
- **Bí mật** (App Secret, webhook, mã ký, mã bot, mật khẩu Shopee) người dùng tự điền vào `lark.txt`/`cloudflare.txt`, tự dán vào ô của menu Bật bot, hoặc tự gõ trên trang. Không xin dán vào chat, không in ra.
- Không tự nhập mật khẩu/OTP, không tự tạo app/tài khoản, không bấm duyệt quyền thay người dùng.
- **Đúng shop mới ghi:** `shop_user` trong config là bắt buộc. Chuỗi đọc về không có dấu `TK:<shop_user>|` thì không ghi. Luôn chọn trình duyệt theo `browser_device_id`, không dùng trình duyệt khác thay thế.
- **Shopee chỉ đọc:** không bấm nút nào làm thay đổi đơn, quảng cáo hay cài đặt shop.
- Không bao giờ tự sửa số cho "khớp": không hợp lệ thì để trống và báo người dùng.
- Gửi thử vào nhóm nội bộ trước; nhóm thật chỉ khi người dùng đồng ý rõ ràng.
- Bảng đơn hoàn có tên khách hàng → để ở file riêng, không chia sẻ công khai. Bot Telegram gắn Cloudflare (gửi khách ngoài) không hỏi được đơn hoàn; bot của Đường Telegram hỏi được vì chỉ người đã duyệt dùng và tên khách đã che.
- Mỗi lần bàn giao cho một đơn vị: dùng app Lark, Cloudflare, bot và thư mục **của chính đơn vị đó**. Không dùng chung khoá hay file của shop khác.

## Bước 1 (Đường Lark) – Thu thập thông tin
Hỏi gọn (AskUserQuestion), bỏ qua những gì đã biết:
1. Tên shop; **tên đăng nhập shop** (hiện góc trên Seller Centre); máy chạy (Windows/Mac), giờ máy bật.
2. Ai nhận báo cáo:
   - **Brand inhouse** (mọi người chung một tổ chức Lark) → `channels: ["nhom_lark"]`, không cần webhook. Đây là trường hợp đơn giản nhất.
   - Agency gửi nhóm khách **ngoài** tổ chức → thêm `"webhook"`. Muốn Telegram → thêm `"telegram"`. Cho từng người tự bật nhận riêng → thêm `"dm"`.
3. Link Lark Sheet + tab dữ liệu thô. Chưa có → người dùng tạo một Lark Sheet trống.
4. Giờ gửi (mặc định 09:00); giờ cập nhật số (mặc định trước 40 phút, sau giờ máy bật ≥ 10 phút).
5. Mục tiêu doanh số tháng. Thư mục bot (mặc định `Documents\<shop>-bot`).
6. Có làm đơn hoàn và bot hỏi đáp không; thông báo đơn hoàn gửi nhóm nào (nhóm có kho thì tốt nhất).

Từ link: `wiki_token` = phần sau `/wiki/` trước `?`; `sheet_id` = giá trị `sheet=`. Link `/sheets/<token>` → `spreadsheet_token`.

## Bước 2 (Đường Lark) – Bảng thành phần + xin đồng ý
1. Kiểm tra im lặng: `get_device_info`/`device_list_dir`, domain Lark gọi được chưa, `list_triggers`, ToolSearch `mcp__claude-in-chrome__`.
2. Gửi bảng rút gọn từ `setup-checklist.md`: thành phần · đã có/chưa · ai làm.
3. Hỏi một lần phần Claude được tự làm: tạo thư mục + script + config; ghi tiêu đề nếu tab trống; tạo tác vụ; gửi thử nhóm nội bộ.
4. Phần thủ công: hướng dẫn **từng việc một**, kiểm tra ngay sau mỗi việc.

## Bước 3 (Đường Lark) – Cài đặt
1. `device_request_folder_access` thư mục bot.
2. Tạo `config.json` từ `config.example.json`. `first_date` = ngày của hàng `first_row`; tab mới thì đặt là **ngày 1 của tháng trước** (cần có ngày trước đó để so sánh). Shop không dùng kênh/phần nào thì để trống đúng như file mẫu.
3. Đưa các script lên thư mục bot bằng `device_commit_files` (giữ nguyên thư mục con `gui-bao-cao`). Người dùng tự sao `lark.example.txt` → `lark.txt` và điền.
4. Mỗi lần Claude chạy: `device_stage_files` → copy vào thư mục làm việc riêng → chạy. Thiếu thư viện: `pip install --break-system-packages requests pillow`.
5. `python3 lark_report.py check` OK hết; `init` nếu tab trống. Điền `lark_group_ids` (chat_id do `check` in ra) nếu chưa làm phần D.
6. Lấy `browser_device_id` và `manager_open_id` theo `browser-edge-setup.md`, `lark-setup.md`.

## Bước 4 – Phần A và B
- A: `create_trigger` theo `task-templates.md` mục 1.
- B trên Windows: theo `gui-bao-cao-windows.md`. B bằng Claude: `task-templates.md` mục 2. **Chỉ bật một trong hai**, nếu không nhóm nhận hai lần.
- Tác vụ Claude: `requires_local_device: true`, `folders: [thư mục bot]`, `CRON_TZ=Asia/Saigon`, `notifications: {push:true}`. Báo người dùng `permission_mode` (phải auto để chạy khi vắng người). Dùng Opus; model của tác vụ gắn máy chỉ người dùng đổi được trong app.

## Bước 5 – Phần D rồi phần C
- D: `lark-qa-bot.md` (Lark nội bộ), `telegram-bot.md` (nếu cần). Xong thì điền `cf_account_id`, `tg_kv_namespace_id` vào config: từ đó danh sách nhóm nhận báo cáo do bot quản lý, không còn dùng `lark_group_ids`.
- C: `don-hoan.md`.

## Bước 6 – Kiểm thử (bắt buộc trước khi bàn giao)
1. `lark_report.py check` OK; trình duyệt đúng `browser_device_id`.
2. `shop_daily.py todo --date <ngày đã có số>` → browser_batch 4 bước → `save … --dry-run` → `[THỬ] … khớp sheet`. Tab mới chưa có số → `save` thật 1 ngày, người dùng đối chiếu với Seller Centre.
3. Chặn nhầm shop: chuỗi đọc về bắt đầu đúng `TK:<shop_user>|`.
4. Chặn thiếu số: `lark_report.py send --date <ngày chưa có số> --no-send` → mã thoát 2.
5. Gửi thử vào nhóm nội bộ → người dùng xác nhận nhận được ảnh.
6. Phần B Windows: `thu_nghiem.bat` đạt hết, quản lý nhận tin thử.
7. Đơn hoàn: `save` xong `notify --dry-run` đúng nơi nhận, so 3 đơn bất kỳ với Shopee.
8. Bot: hỏi 1 câu bán hàng, 1 câu quảng cáo, 1 câu đơn hoàn, đối chiếu với sheet.
9. Tác vụ chạy độc lập: `fire_trigger` theo mục "Chạy thử". **Không nhận được thông báo = chưa đạt** (SUCCEEDED trong `list_triggers` không đủ).

## Bước 7 – Bàn giao (cả hai đường)
Đưa người dùng: lịch chạy, nơi gửi, máy + Edge phải mở khung giờ nào, ai xử lý khi Shopee đòi đăng nhập, cách đọc thông báo (`operations.md` mục 1) và tờ `huong-dan-nguoi-dung.md` đã điền tên shop/tên bot. Hẹn kiểm tra lại sau 3 ngày chạy.

## Lệnh (tóm tắt)
`shop_daily.py`
- `todo [--date d]` → JSON các ngày cần điền, mỗi ngày 4 bước trình duyệt dán nguyên văn.
- `save --date d --shop '<SHOP>' [--ads '<ADS>'] [--dry-run]` → kiểm đúng shop, đúng ngày, "Đơn hàng đã đặt", đủ chỉ số rồi ghi và đọc lại. `[KHÔNG HỢP LỆ]` (mã 2) = chưa ghi gì. Bỏ `--ads` → dùng 4 ô Ads gõ tay sẵn.
- `summary [--out dir]` → xem trước nội dung báo cáo, không gửi.

`lark_report.py check | init | read | write | send` – `send [--date d] [--period day|week|month] [--group] [--webhook] [--telegram] [--dm] [--no-send] [--out dir]`; mã 2 = thiếu số, không gửi. `--group` = mọi nhóm đã duyệt (hoặc `lark_group_ids`); `--dm` = người đã tự nhắn bot "bật báo cáo".

`don_hoan.py init | js | save --data F [--hist F] | notify [--only-urgent] [--dry-run]`

`gui-bao-cao/gui_bao_cao.py --thu [--date d] | --canh-bao-thu | --tu-dong | --bu`

## Mức độ đã kiểm chứng (16/12/2026)
- **Đã chạy thật hằng ngày ở shop đầu tiên:** đọc Shopee + ghi sheet, ảnh ngày/tuần/tháng, gửi nhóm Lark/webhook/Telegram, bot hỏi đáp, đọc đơn hoàn 2 lần/ngày.
- **Đã thử giả lập với bản tổng quát này:** gửi báo cáo 25/25 tình huống (mất mạng, gửi dở, thiếu số, đổi giờ…); tạo bảng đơn hoàn → ghi → nhắn nhóm; bot trả lời đơn hoàn. Kết quả trùng khớp bản đang chạy thật trên cùng dữ liệu.
- **Đường Telegram + Google Sheet:** đã chạy thật ở 1 shop (tạo bản sao, bật bot, đọc số, đơn hoàn, hỏi đáp); tác vụ hẹn giờ chưa chạy thật. Xem cuối `google-telegram.md`.
- **17/12/2026, sửa bot Lark:** tỷ lệ chuyển đổi khi hỏi nhiều ngày nay tính đơn / lượt nhấp như Shopee (trước đó chia cho lượt truy cập nên cao hơn thật). Shop đã cài bot trước ngày này phải deploy lại `lark-qa-bot`.
- **Chưa chạy thật, phải kiểm kỹ ở lần setup đầu:** `don_hoan.py init` trên Lark thật; `lich.ps1` và các file `.bat` bản tổng quát trên Windows; phần B bằng Task Scheduler chưa có lần gửi tự động nào được xác nhận.
