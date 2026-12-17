# Phần D: bot hỏi đáp trên Lark (nội bộ) – Cloudflare Workers, miễn phí 24/7

**Hỏi được:** doanh số/đơn/truy cập/chuyển đổi theo ngày, tuần, tháng, khoảng bất kỳ và so sánh; quảng cáo, ROAS; đơn hoàn (tổng quan, sắp hết hạn, quá hạn, đang về, chờ kiểm, thất lạc, đã xong, tra mã đơn, khách hoàn nhiều). **Lệnh:** xem `huong-dan-nguoi-dung.md`. **Chưa làm được:** số hôm nay, phân tích nguyên nhân, sửa dữ liệu.

Người dùng nhắn riêng app bot (hoặc @bot trong nhóm NỘI BỘ) câu hỏi tự nhiên → Lark gửi sự kiện `im.message.receive_v1` tới Worker → Worker hiểu câu hỏi (quy tắc tiếng Việt; câu khó / có "đầu, cuối, giữa…" thì hỏi Workers AI) → đọc tab dữ liệu thô qua Lark API → tự tính bằng code → trả lời. AI chỉ đọc câu hỏi, không thấy số liệu, không tự đặt số. **0 token Claude mỗi câu.**

Giới hạn: chỉ người trong tổ chức Lark. App bot tự tạo không vào được nhóm ngoài (gói miễn phí), Custom Bot (webhook) chỉ gửi được không đọc được → khách bên ngoài hỏi đáp thì dùng Telegram: `references/telegram-bot.md` (cùng Worker). Số "hôm nay" chưa có (dữ liệu cập nhật sáng hôm sau) – bot trả ngày gần nhất và nói rõ.

## Chuẩn bị (người dùng làm, Claude hướng dẫn)
1. Tài khoản Cloudflare miễn phí (dash.cloudflare.com), bấm Workers & Pages một lần để có địa chỉ `<sub>.workers.dev`.
2. API token: My Profile → API tokens → Create token. Giao diện mới: chỉnh **Account policy** (bút chì) → giữ quyền Workers có sẵn, thêm **AI & Machine Learning → Workers AI → Edit**; **xoá Zone policy** (thùng rác) – không cần vì dùng workers.dev (nếu để sẽ báo "Choose a zone resource"); hạn 1 năm. Account ID không cần – Claude lấy qua `GET /accounts`.
3. Lark Developer Console → app → Events & Callbacks → Encryption Strategy: copy **Verification Token**, **Encrypt Key để trống**.
4. Người dùng tự dán vào `<thư mục bot>\cloudflare.txt`: `CF_API_TOKEN=...` và `VERIFICATION_TOKEN=...`.
5. Domain được phép của Claude: `api.cloudflare.com`. (Gọi thử `*.workers.dev` từ môi trường Claude thường bị chặn – thử qua trình duyệt tích hợp bằng fetch cùng nguồn tới `/ask`.)

## Triển khai (Claude làm)
```
npm i -D wrangler
npx wrangler kv namespace create KV                         # bắt buộc, kể cả không dùng Telegram: điền id vào wrangler.toml và config.json (tg_kv_namespace_id)
export CLOUDFLARE_API_TOKEN=... CLOUDFLARE_ACCOUNT_ID=...   # account id từ GET /client/v4/accounts
npx wrangler deploy                                         # thư mục scripts/lark-qa-bot, đã điền wrangler.toml
printf '%s' "<APP_ID>"  | npx wrangler secret put APP_ID      # tương tự APP_SECRET, VERIFICATION_TOKEN, DEBUG_KEY (tự sinh)
```
Thử trước khi nối Lark: mở `https://<bot>.workers.dev/` trong trình duyệt tích hợp, javascript:
`await (await fetch('/ask',{method:'POST',body:JSON.stringify({key:'<DEBUG_KEY>',q:'hôm qua bán được bao nhiêu',debug:1})})).text()` – dòng cuối `[ai] ok` là AI chạy được.

## Bật hỏi đơn hoàn
Sau `don_hoan.py init`: điền `RETURNS_SPREADSHEET`, `RETURNS_DON`, `RETURNS_KHACH`, `RETURNS_URL` vào `[vars]` rồi deploy lại. Bỏ trống `RETURNS_SPREADSHEET` → bot không trả lời và không nhắc tới đơn hoàn. Telegram luôn không hỏi được đơn hoàn. `SEND_TIME` = giờ gửi báo cáo, hiện trong tin nhắn của bot.

## Nối Lark (người dùng làm, Claude hướng dẫn)
1. Events & Callbacks → Event configuration → chọn **Send notifications to developer's server** (KHÔNG chọn "persistent connection" dù có nhãn Recommended) → Request URL `https://<bot>.workers.dev/` → Save (bot tự trả lời bước xác minh).
2. Add Events → **Message received** (im.message.receive_v1) → bật 2 quyền: **Receive users' mentions** và **Get direct messages sent to bot**. Không thêm quyền đọc mọi tin trong nhóm.
3. Add Events thêm **Bot added to group** (`im.chat.member.bot.added_v1`) và **Bot removed from group** (`im.chat.member.bot.deleted_v1`) – để bot tự nhận nhóm nhận báo cáo (mục dưới).
4. Version Management & Release → tạo version → Publish.
5. Thử: nhắn riêng bot "hôm qua bán được bao nhiêu"; trong nhóm nội bộ "@bot tuần này so với tuần trước". Đối chiếu số với sheet.

## Tự nhận nhóm nội bộ nhận báo cáo hằng ngày
- Cần: KV binding `KV` (dùng chung với Telegram) + secret `LARK_ADMIN_OPEN_ID` = open_id của quản lý. Lấy open_id: `POST /contact/v3/users/batch_get_id?user_id_type=open_id {"emails":["<email Lark>"]}` (quyền contact:user.id:readonly) → `wrangler secret put LARK_ADMIN_OPEN_ID`.
- Bot được thêm vào nhóm → lưu `larkgroup:<chat_id>` {name, approved, subscribed}. Quản lý thêm → duyệt ngay + chào nhóm. Người khác thêm → bot nhắn riêng quản lý; quản lý trả lời `duyệt nhóm <6 ký tự cuối chat_id>` / `từ chối nhóm <mã>`. Bot bị xoá → tự gạch.
- Lệnh chỉ quản lý (người khác nhận "Chỉ quản lý bot mới làm được việc này."): nhắn riêng `danh sách nhóm`; trong nhóm @bot `tắt báo cáo` / `bật báo cáo`.
- Nhắn riêng bot `bật báo cáo` / `tắt báo cáo`: mỗi người tự đăng ký nhận báo cáo qua tin riêng (KV `larkuser:<open_id>`, mặc định tắt); cần kênh `"dm"` trong `config.channels`. Quản lý xem bằng `danh sách người nhận`.
- Các lệnh này chỉ cho báo cáo ngày; thông báo đơn hoàn đổi trong `config.returns` (`don-hoan.md`).
- Nhóm đã có bot từ trước khi bật tính năng: ghi tay vào KV qua Cloudflare API `PUT /accounts/<acc>/storage/kv/namespaces/<ns>/values/larkgroup:<chat_id>` (body JSON trên, approved/subscribed = true).
- `lark_report.py send --group` gửi tới mọi nhóm approved + subscribed (đọc KV qua Cloudflare API, cần `cloudflare.txt` + `cf_account_id`, `tg_kv_namespace_id` trong config); `--chat <id>` gửi 1 nhóm. Lỗi nhóm in `[LỖI NHÓM LARK]`, không chặn kênh khác.
- Nhóm khách bên ngoài KHÔNG có trong danh sách (app bot không vào được nhóm ngoài) – nhóm khách vẫn nhận qua `--webhook`.

## Ghi chú kỹ thuật (đã gặp khi kiểm thử)
- Mô hình `@cf/meta/llama-3.1-8b-instruct` đã ngừng (lỗi 5028). Dùng `@cf/meta/llama-3.3-70b-instruct-fp8-fast`: hiểu tiếng Việt tốt, ~7–15 neurons/câu → 10.000 neurons miễn phí/ngày ≈ 650–1.300 câu. Gemma 4 (mô hình suy luận) trả rỗng khi max_tokens nhỏ – tránh. Kiểm tra danh mục: `GET /accounts/{id}/ai/models/search?task=Text Generation`.
- Workers AI có thể trả `response` là object JSON hoặc dạng `choices[0].message.content` – code đã xử lý cả hai.
- Regex `\b` trong JS không coi chữ có dấu (đ, ư…) là chữ → dùng `(^|\s)…(\s|$)`.
- Lark cần phản hồi < 3 giây: Worker trả `ok` ngay, xử lý bằng `ctx.waitUntil`, bỏ sự kiện trùng theo `event_id`.
- Giới hạn người hỏi: đặt biến `ALLOWED_OPEN_IDS`; người chưa được phép sẽ nhận mã open_id để gửi quản lý.
