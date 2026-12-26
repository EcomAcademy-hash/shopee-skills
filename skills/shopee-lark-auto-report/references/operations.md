# Vận hành hằng ngày: thành công là gì, xử lý sự cố

## 1. Thế nào là chạy thành công
Chỉ tin **nội dung thông báo** (push trên app Claude điện thoại / email). Trạng thái `SUCCEEDED` trong `list_triggers` chỉ nghĩa là phiên đã kết thúc, KHÔNG nghĩa là việc đã làm xong (đã gặp: phiên không lấy được file vẫn báo SUCCEEDED).

| Tác vụ | Thông báo | Ý nghĩa / việc cần làm |
|---|---|---|
| Cập nhật số (08:20) | "…: đã ghi <ngày>" + số liệu | Đạt. Kiểm dòng [LÀM TRÒN]/[CẢNH BÁO] nếu có |
| Cập nhật số | "[CHỜ CẬP NHẬT] … ghi tạm 0" | Đạt. Shopee chưa có số huỷ/hoàn, các hôm sau tự đọc lại |
| Cập nhật số | "…: THIẾU <ngày> – báo cáo 9:00 sẽ không gửi" | Số chưa ghi được → điền tay hoặc nhắn Claude chạy lại trước 9:00 |
| Cập nhật số / Đơn hoàn | "không kết nối được máy" | Mục 3a |
| Cập nhật số / Đơn hoàn | "Edge chưa mở" | Mục 3b |
| Cập nhật số | "SAI SHOP" | Chưa ghi gì. Mở đúng cửa sổ Edge của shop, kiểm `shop_user`, `browser_device_id` |
| Cập nhật số / Đơn hoàn | đòi đăng nhập/OTP/xác minh | Mục 3c |
| Gửi báo cáo (09:00, Windows) | Bot nhắn riêng quản lý "✅ … đã gửi báo cáo" | Đạt |
| Gửi báo cáo | "⚠️ CHƯA gửi vì thiếu số" | Nhóm chưa nhận. Điền đủ số rồi bấm `gui_bu.bat` |
| Gửi báo cáo | "KHÔNG RÕ đã gửi chưa" | Mở nhóm đó xem; chưa có thì gửi tay ảnh trong `gui-bao-cao\anh` |
| Gửi báo cáo | Bot không nhắn gì sau 15 phút | Máy tắt/chưa đăng nhập Windows, hoặc lịch đang tắt: xem `log\`, bấm `gui_bu.bat` |
| Đơn hoàn (09:12) | Bot nhắn nhóm + push số đơn | Đạt |
| Đơn hoàn (13:12) | Không có tin | Bình thường nếu không có đơn gấp/quá hạn |
| Đơn hoàn | "[LỖI] Chưa nhắn được nhóm …" | Bot bị xoá khỏi nhóm hoặc sai chat_id trong `returns.notify_chats` |
| bất kỳ | **không có thông báo nào** sau giờ chạy ~15 phút | Coi như CHƯA chạy được. Kiểm mục 2, rồi nhắn Claude chạy lại (`fire_trigger`) |

## 2. Kênh thông báo
- Push: cài app Claude trên điện thoại, đăng nhập đúng tài khoản, cho phép thông báo. Công cụ chỉ báo "Mobile push requested" – không xác nhận đã tới, nên khi bàn giao phải gửi một thông báo "TEST" và nhờ người dùng xác nhận.
- Email: bật lúc tạo tác vụ (`notifications.email`), hoặc người dùng tự bật trong cài đặt tác vụ trên app (Claude không bật được sau khi đã tạo).

## 3. Sự cố thường gặp
a) **Không kết nối được máy** (phiên không có công cụ `device_*`): máy tắt/ngủ, app Claude Desktop đóng, hoặc lần chạy đó không được gắn với máy (đã gặp dù máy vẫn bật). Kiểm `list_triggers` → `bound_device` và `folders` còn đúng. Mở máy + app, rồi nhắn Claude `fire_trigger` chạy lại. Lặp lại nhiều ngày → kiểm cài đặt "Require this computer" của tác vụ trong app trên chính máy đó.
b) **Edge chưa mở / tiện ích không kết nối:** mở cửa sổ Edge của shop (profile có tiện ích Claude, đã đăng nhập Shopee), giữ mở trong khung giờ chạy; xem `browser-edge-setup.md`.
c) **Shopee đòi đăng nhập/OTP:** người dùng tự đăng nhập trong cửa sổ Edge đó. Claude không bao giờ nhập mật khẩu.
d) **[KHÔNG HỢP LỆ] sau 2 lần:** trang chưa tải đủ hoặc giao diện Shopee đổi. Không tự sửa số. Chạy `todo --date` + xem chuỗi SHOP/ADS; nếu giao diện đổi, sửa phần tạo bước JS trong `shop_daily.py` theo `shopee-read.md`.
e) **Đơn hoàn `LOI_TRANG` hoặc lệch số đơn:** trang chưa tải xong (chạy lại 1 lần) hoặc Shopee đổi giao diện → sửa `don_hoan_read.js`, không tắt bước kiểm tra.
f) **Bot trả lời "SỐ LIỆU CŨ":** lần đọc đơn hoàn gần nhất quá 24 giờ → kiểm tác vụ đơn hoàn.
g) **Nhóm nhận báo cáo hai lần:** đang bật cả Task Scheduler lẫn tác vụ Claude gửi báo cáo → tắt một.
h) **Lượt xem ads làm tròn** ([LÀM TRÒN]): giới hạn của trang Shopee (vd 22.9k). Cần số chính xác → người dùng tải file xuất Quảng cáo.

## 4. Đổi cấu hình tác vụ
| Muốn đổi | Ai làm |
|---|---|
| Giờ, tên, bật/tắt | Claude (`update_trigger`) |
| Prompt | Claude (`update_trigger`), tác vụ gắn máy cần người dùng duyệt trên máy đó |
| Model (khuyên Opus) | Người dùng, trong cài đặt tác vụ trên app (tác vụ gắn máy) |
| Email thông báo, thêm thư mục | Người dùng trong app / tạo tác vụ mới có `folders` rồi tắt tác vụ cũ |
