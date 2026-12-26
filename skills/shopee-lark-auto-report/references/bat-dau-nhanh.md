# Cài đặt cho người không rành kỹ thuật (đọc đầu tiên)

Người dùng là nhân viên shop. Họ chỉ **dán link, bấm nút, đăng nhập**. Mọi việc khác Claude tự làm.

## Cách nói chuyện (bắt buộc)
- **Mỗi tin chỉ nhờ một việc**, 1–3 dòng, nói rõ bấm ở đâu. Họ làm xong → tự kiểm tra → mới sang việc sau.
- Mở đầu "Bước 2/5". Xong thì "✅ Xong bước 2".
- Không dùng từ: API, script, config, JSON, token, webhook, connector, deploy, trigger. Nói "kết nối", "mã bot", "lịch tự chạy".
- Đã có rồi thì bỏ qua, không hỏi lại. Kẹt → xin ảnh chụp màn hình, chỉ đúng nút.

## Câu hỏi đầu tiên (chỉ một câu, dùng câu hỏi chọn)
> Shop có **làm việc trên Lark**, và anh/chị (hoặc đồng nghiệp hỗ trợ được ngay) có **quyền quản trị Lark** không?

| Trả lời | Làm gì |
|---|---|
| Có dùng Lark **và** có quyền quản trị | Cài tiếp bằng skill này |
| Không có một trong hai | Chuyển sang skill `shopee-telegram-auto-report` và làm tiếp luôn: số liệu ở Google Sheet, bot Telegram nhắn |
| Không chắc | Nhờ mở `admin.larksuite.com`: vào được trang quản trị = có quyền; bị chặn = không. Vẫn không rõ → skill Telegram |

Chỉ cài một trong hai cho một shop, không cài cả hai.

## Các bước
Giữ nguyên quy trình trong `SKILL.md` (Bước 1 trở đi), nhưng vẫn theo cách nói chuyện ở trên. Thứ tự việc nhờ người dùng, mỗi tin một việc:
1. Link Lark Sheet của shop. 2. Cho phép một thư mục trên máy. 3. Cài tiện ích Claude, đăng nhập Shopee. 4. Tạo app Lark và bật quyền (`lark-setup.md`). 5. Tự dán App ID/App Secret vào `lark.txt`. 6. Cho phép `open.larksuite.com` trong cài đặt Claude. 7. Thêm bot vào file và nhóm. 8. Bot hỏi đáp: tài khoản Cloudflare (`lark-qa-bot.md`).
Người dùng thấy nhiều bước, muốn nhẹ hơn → nói thật: bản Telegram ít bước hơn (skill `shopee-telegram-auto-report`), hỏi họ có muốn đổi không.

## Kết thúc cài đặt
Gửi đúng mấy dòng này:
> Từ giờ: **1.** Giữ máy tính và trình duyệt mở lúc <08:20> và <13:20>. **2.** Báo cáo tới lúc <09:00>, tin đơn hoàn tới sau mỗi lần đọc. **3.** Muốn hỏi gì cứ nhắn bot, vd "hôm qua bán được bao nhiêu", "đơn hoàn sắp hết hạn". **4.** Kho nhận hàng hoàn thì điền cột **Kho kiểm** trong file đơn hoàn.
