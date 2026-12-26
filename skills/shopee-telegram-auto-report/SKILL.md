---
name: "shopee-telegram-auto-report"
description: Báo cáo Shopee tự động bằng Google Sheet và bot Telegram, không cài script lên máy. Có báo cáo chỉ số ngày, theo dõi đơn hoàn và nhắc đơn sắp hết hạn, hỏi đáp chỉ số và đơn hoàn. Đây là lựa chọn mặc định cho shop mới, không cần Lark. Dùng khi nói "cài báo cáo tự động", "setup báo cáo Shopee", "bot Telegram", "theo dõi đơn hoàn", "cập nhật số hôm qua" với file Google Sheet, hoặc khi bàn giao, thêm shop, sửa hệ thống này. Shop dùng bot Lark thì dùng shopee-lark-auto-report.
---

# Báo cáo Shopee tự động: Google Sheet + bot Telegram

Brand chỉ cần cài app Claude, thêm skill này và nói "cài báo cáo tự động cho shop …". Claude dẫn từng bước.

## Mở đầu
1. Đang chạy sẵn rồi → làm đúng việc người dùng nhờ, không cài lại.
2. Chưa cài → đọc `references/bat-dau-nhanh.md` và nói chuyện theo đúng cách ở đó. Câu đầu tiên luôn là hỏi shop có dùng Lark không. **Không dùng Lark thì từ đó không nhắc tới Lark nữa.** Có dùng Lark và có quyền quản trị → chuyển sang skill `shopee-lark-auto-report`.
3. **Tự động tối đa:** việc nào Claude làm được thì làm luôn, không hỏi. Người dùng chỉ làm các việc trong bảng "Người dùng phải tự bấm" của `bat-dau-nhanh.md`.

## Hệ thống chạy ở đâu
| Phần | Chạy ở | Cần máy tính mở? |
|---|---|---|
| Đọc số và đơn hoàn trên Shopee (08:20, 13:20) | Tác vụ hẹn giờ của Claude, qua trình duyệt đã đăng nhập shop | Có, đúng hai khung giờ này |
| Kiểm số, tính, ghi bảng, gửi báo cáo, trả lời câu hỏi | Bot nằm trong chính file Google Sheet | Không |
| Số liệu, cài đặt | File Google Sheet của shop | Không |

Không có script hay thư mục trên máy. Ai có quyền sửa file đều xem và chỉnh cài đặt được.

Phải đủ ba việc mới được bàn giao: (1) báo cáo chỉ số ngày, (2) theo dõi đơn hoàn, (3) hỏi đáp chỉ số và đơn hoàn.

## Nhiều người, nhiều tài khoản Claude cùng một shop
- **Chỉ một tài khoản** đặt tác vụ hẹn giờ. Trước khi tạo, hỏi: "Đã có ai trong nhóm đặt lịch đọc số cho file này chưa?" và đọc ô B4, B7 tab NHẬP (Claude) xem hôm nay đã có lượt đọc chưa. `list_triggers` chỉ thấy lịch của tài khoản đang dùng.
- Người khác muốn đọc bù số thì làm tay theo nội dung tác vụ, khi tác vụ không đang chạy.
- Đổi người phụ trách: người mới tạo tác vụ và chạy thử đạt rồi người cũ mới tắt lịch của mình. Đổi quản lý bot: menu **Tạo lại link quản lý**.

## Tài liệu đi kèm (đọc khi tới bước tương ứng)
- `references/bat-dau-nhanh.md` – đọc đầu tiên: cách nói chuyện, 5 bước cài
- `references/cai-dat.md` – Claude làm từng bước, bot gửi gì, quyền xem, lỗi thường gặp, link file mẫu
- `references/don-hoan.md` – ý nghĩa từng nhóm đơn hoàn
- `references/shopee-doc-so.md` – cách đọc số, dùng khi Shopee đổi giao diện
- `references/huong-dan-nguoi-dung.md` – tờ hướng dẫn gửi người dùng cuối

Script: `scripts/Bot.gs` (mã bot), `scripts/tac-vu-mau.txt` và `scripts/tao_tac_vu.py` (nội dung tác vụ hẹn giờ). Thiếu file nào → dừng, báo người dùng skill chưa đủ file, không tự viết lại.

## Nguyên tắc
- Tiếng Việt, ngắn, từng bước một; người dùng có thể không rành kỹ thuật.
- **Mã bot như mật khẩu:** người dùng tự dán vào ô của menu Bật bot. Không xin dán vào chat, không in ra. Không nhập mật khẩu, OTP, không bấm cho phép thay người dùng.
- **Shopee chỉ đọc:** không bấm nút nào làm thay đổi đơn, quảng cáo hay cài đặt shop.
- **Đúng shop mới ghi:** chọn đúng trình duyệt của shop; bot từ chối chuỗi sai shop. Không tự sửa số cho "khớp".
- File có tên khách hàng: chỉ chia sẻ cho người trong shop, không mở công khai.
- Mỗi shop một file và một bot riêng.

## Bàn giao
Đưa người dùng: lịch chạy, máy và trình duyệt phải mở khung giờ nào, ai xử lý khi Shopee đòi đăng nhập, tờ `huong-dan-nguoi-dung.md` đã điền tên shop, tên bot. Hẹn kiểm tra lại sau 3 ngày chạy.
Mức độ đã kiểm chứng: xem cuối `references/cai-dat.md`. Tác vụ hẹn giờ và chạy liên tục nhiều ngày **chưa** được kiểm chứng.
