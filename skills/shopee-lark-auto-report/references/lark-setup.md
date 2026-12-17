# Thiết lập Lark (làm thủ công, Claude hướng dẫn từng bước)

**Brand inhouse** (mọi người chung một tổ chức Lark): làm A, B, C, E, F; bỏ qua D.

Những bước này cần tài khoản Lark của người dùng (admin hoặc có quyền tạo app). Claude KHÔNG tự tạo app / nhập mật khẩu / bấm duyệt quyền thay người dùng. Có thể mở trang trong trình duyệt tích hợp để người dùng làm theo.

## A. Tạo Custom App + bot (gửi tin, đọc/ghi sheet)
1. Vào https://open.larksuite.com/app → **Create Custom App**: tên (vd "<Shop> Report Bot"), mô tả, icon.
2. **Add Features** → **Bot** → Add.
3. **Permissions & Scopes** → **Batch import/export scopes** → dán:
   ```json
   {"scopes":{"tenant":["im:message:send_as_bot","im:resource","im:chat","im:chat:readonly","contact:user.id:readonly","contact:user.base:readonly","wiki:wiki","wiki:wiki:readonly","docx:document","drive:drive","sheets:spreadsheet","bitable:app"],"user":[]}}
   ```
   (Tối thiểu cần: im:message:send_as_bot, im:resource, im:chat:readonly, wiki:wiki:readonly, sheets:spreadsheet.)
4. **Version Management & Release** → Create version → Save → Publish (admin duyệt nếu được hỏi).
5. **Credentials & Basic Info** → copy **App ID** và **App Secret** → người dùng TỰ dán vào `lark.txt` (không dán vào chat):
   ```
   APP_ID=cli_...
   APP_SECRET=...
   ```

## B. Cho bot vào file báo cáo
- File nằm trong **Wiki**: Wiki space → Settings → Members/Permissions → thêm app bot làm thành viên có quyền sửa.
- File nằm trong **Drive**: mở file → Share → thêm bot (tên app) quyền "Can edit". Khi đó điền `spreadsheet_token` (phần sau `/sheets/` trong link) vào config, bỏ trống `wiki_token`.

## C. Nhóm nội bộ (nhóm thử)
Tạo nhóm Lark nội bộ (vd "Test <Shop> bot") → ··· → Settings → Bots → Add Bot → chọn app vừa tạo. Lấy `chat_id` bằng `python3 lark_report.py check`. Chưa có bot hỏi đáp thì điền chat_id các nhóm nhận báo cáo vào `config.lark_group_ids`.

## D. Nhóm khách (nhóm ngoài tổ chức) → Custom Bot (webhook)
App bot tự tạo **không** thêm được vào nhóm ngoài trên gói Lark miễn phí (không có tuỳ chọn external sharing). Dùng Custom Bot:
1. Mở nhóm khách bằng **Lark bản máy tính** (điện thoại không thêm được bot vào nhóm ngoài).
2. ··· → Settings → Bots → Add Bot → **Custom Bot** → đặt tên (vd "Báo cáo <Shop>").
3. Bật **Set signature verification** (khuyên dùng).
4. Copy **Webhook URL** và **mã ký** → người dùng TỰ dán vào `lark.txt`:
   ```
   WEBHOOK=https://open.larksuite.com/open-apis/bot/v2/hook/...
   WEBHOOK_SECRET=...
   ```
Custom Bot chỉ gửi được tin (text/ảnh/card), không đọc được tin. Ảnh được tải lên bằng app bot (mục A) rồi gửi `image_key` qua webhook – đã kiểm chứng chạy được.

## E. Cho Claude gọi được Lark API
claude.ai → Settings → Capabilities → danh sách domain được phép → thêm `open.larksuite.com` (gói Team/Enterprise: admin tổ chức thêm). Kiểm tra: `curl -s -o /dev/null -w "%{http_code}" -X POST https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal -d '{}'` phải ra `200` (ra `000`/403 là chưa được phép).

## F. Lấy open_id của quản lý (`config.manager_open_id`)
`POST /contact/v3/users/batch_get_id?user_id_type=open_id` với `{"emails":["<email đăng nhập Lark>"]}` → `user_id` dạng `ou_…`. Dùng số điện thoại thì thay bằng `{"mobiles":["+84…"]}`. open_id chỉ đúng với app đã lấy nó: đổi app phải lấy lại.

## Lỗi thường gặp
| Thông báo | Nguyên nhân / cách sửa |
|---|---|
| `code=99991663/99991661` token | App ID/Secret sai hoặc app chưa publish |
| Đọc node wiki lỗi `131006`/permission | Bot chưa được thêm vào wiki space / file |
| `code=230002` khi gửi | Bot chưa ở trong nhóm đó |
| Gửi theo email lỗi `230013` | Người nhận ngoài phạm vi app (Availability) – thêm người đó vào phạm vi sử dụng app |
| Webhook `19021` sign match fail | Mã ký sai hoặc giờ máy lệch |
| Webhook `19024` keyword | Custom Bot đặt "từ khoá" – bỏ, hoặc đưa từ khoá vào tin |
