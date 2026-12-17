# Telegram: báo cáo hằng ngày + hỏi đáp cho khách (ngoài tổ chức)

> Tài liệu này là bot Telegram **phụ** cho khách ngoài tổ chức, đi kèm hệ thống Lark. Shop không có quyền quản trị Lark thì dùng skill `shopee-telegram-auto-report`.

Dùng chung Worker Cloudflare với bot hỏi đáp Lark (`references/lark-qa-bot.md` – làm phần Cloudflare ở đó trước). Đường `/tg` nhận tin Telegram; phần hiểu câu hỏi + tính số dùng chung → số trên Lark và Telegram luôn giống nhau, **0 token Claude/câu**. Telegram KHÔNG hỏi được đơn hoàn (có tên khách hàng). Telegram cho bot vào mọi nhóm (kể cả có người ngoài) → hợp để phục vụ khách.

## Trải nghiệm người dùng cuối (tư vấn khi setup)
- Khuyên dùng **chat riêng với bot**: quản lý gửi **link mời** qua Zalo → khách bấm → **Start** → hỏi bằng câu tự nhiên. Không cần nhớ lệnh, không cần @bot.
- Nhóm Telegram: bot chỉ thấy tin có @bot / trả lời bot (privacy mode mặc định) → người không rành hay quên. Dùng nhóm khi bên khách nhiều người cùng xem báo cáo; nhóm cũng phải được duyệt.
- Bảo mật: chỉ người đã duyệt mới xem số. Link mời → tự duyệt (bot báo quản lý). Người lạ nhắn → bot gửi quản lý nút **Duyệt / Từ chối**. Ai giữ link mời đều vào được → nếu lộ, đổi `TG_INVITE_CODE` (người đã vào giữ quyền).
- Người đã duyệt nhận ảnh báo cáo ngày mỗi sáng; gõ "tắt báo cáo" / "bật báo cáo" để ngừng/nhận lại; vẫn hỏi số được.

## Người dùng làm (~3 phút)
1. Telegram → **@BotFather** (tích xanh) → `/newbot` → tên hiển thị (vd "<Shop> Báo cáo") → username kết thúc bằng `bot`.
2. Tự thêm vào `<thư mục bot>\cloudflare.txt`: `TG_BOT_TOKEN=<token>` – đúng một dấu `:` (đã gặp: dán thừa phần số + `:` ở đầu → getMe 404; lark_report.py tự bỏ phần thừa, nhưng secret của Worker phải là token đúng).
3. claude.ai → Settings → Capabilities: thêm `api.telegram.org`.
4. Gửi Claude username bot.

## Claude làm
1. Kiểm tra token: `GET https://api.telegram.org/bot<token>/getMe` → đúng username. Không in token.
2. `npx wrangler kv namespace create KV` → điền id vào `wrangler.toml` (`[[kv_namespaces]]`) và `config.json` (`tg_kv_namespace_id`); thêm `cf_account_id` vào config.json; `TG_BOT_USERNAME` vào `[vars]`.
3. Sinh và đặt secret: `TG_WEBHOOK_SECRET` (chuỗi ngẫu nhiên dài), `TG_ADMIN_CODE` (vd `QL-XXXXXX`), `TG_INVITE_CODE` (vd `<shop><8 hex>`), `TG_BOT_TOKEN`. `npx wrangler deploy`.
4. Đăng ký webhook (từ môi trường Claude, cần api.telegram.org):
   ```
   POST /bot<token>/setWebhook {"url":"https://<bot>.workers.dev/tg","secret_token":"<TG_WEBHOOK_SECRET>","allowed_updates":["message","callback_query"],"drop_pending_updates":true}
   POST /bot<token>/setMyCommands  (start, help)   ·   POST /bot<token>/setMyDescription
   GET  /bot<token>/getWebhookInfo  → url đúng, last_error rỗng
   ```
   (Hoặc gọi `POST /tg-setup {"key":"<DEBUG_KEY>"}` của Worker qua trình duyệt tích hợp.)
5. Đưa cho người dùng: mã quản lý → họ gửi bot `/admin <TG_ADMIN_CODE>` một lần (chat riêng); link mời `https://t.me/<username>?start=<TG_INVITE_CODE>` để gửi khách.
6. Báo cáo ngày: thêm `"telegram"` vào `config.channels` (gửi bằng Claude thì stage thêm `cloudflare.txt` và thêm cờ `--telegram`) (danh sách người nhận đọc từ KV qua Cloudflare API; lỗi Telegram không chặn Lark).

## Kiểm thử
- Người dùng nhắn bot: "hôm qua bán được bao nhiêu", "so sánh <ngày> với <ngày>" → đối chiếu sheet.
- `lark_report.py send --date <ngày đã có số> --telegram` → người dùng nhận ảnh.
- Thử bằng tài khoản Telegram thứ hai: mở link mời → được duyệt; tìm bot không qua link → quản lý nhận nút Duyệt/Từ chối.
- Đã kiểm thử giả lập: sai secret webhook → 403; link mời tự duyệt + báo quản lý; người lạ chỉ báo quản lý 1 lần; người không phải quản lý bấm nút bị chặn; nhóm: tin không @bot bị bỏ qua; tắt/bật báo cáo.
