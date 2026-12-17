# Đưa sang brand mới và tự sửa lỗi kết nối

## Quy tắc tách brand
- **Google Sheet:** mỗi brand một file Sheet và một thư mục Drive riêng. Cấu hình nằm trong file, không có gì trên máy để chép nhầm.
- **Lark Sheet:** mỗi brand một thư mục riêng trên máy (vd `Documents\<brand>-bot\anh-video`), có `config.json` và `lark.txt` của chính brand. Không đặt trong thư mục của brand khác, vì script có tìm file khoá ở thư mục cha.
- Không chép `lark.txt`, `google.txt`, `config.json` của shop này sang đơn vị khác. Gói skill không chứa khoá của ai.
- Quyền đã cấp cho tài khoản Google/Lark này **không tự chuyển** sang tài khoản khác.

## Mặc định: brand tự chạy
Brand dùng tài khoản Claude, Google hoặc Lark, Shopee, Flow **của chính họ** và cài từ đầu theo `bat-dau-nhanh.md`. Bên bàn giao chỉ gửi bộ skill và hướng dẫn, không cấp khoá hay quyền của mình. Một công ty có nhiều shop: mỗi shop một file Sheet (Google) hoặc một thư mục (Lark), kết nối Google hoặc app Lark dùng chung được.

## Nhiều người, nhiều tài khoản Claude cùng làm một shop (Google Sheet)
- Chia sẻ file Sheet và thư mục Drive quyền **Người chỉnh sửa** cho từng người. Muốn chỉ quản lý được duyệt: Dữ liệu → Bảo vệ trang tính và dải ô → cột H, O và tab cài đặt.
- Mọi người dùng cùng phiên bản skill. Có bản mới thì cả nhóm cập nhật.
- Lịch tự chạy chỉ đặt ở **một** tài khoản, trên máy hay bật nhất. Người khác vẫn chạy tay bình thường.
- Cột Q **Người đang làm** cho biết ai đang giữ việc; không xoá tay khi người đó chưa dừng.

## Claude tự làm được tới đâu
| Việc | Ai làm |
|---|---|
| Tạo tab, thư mục Drive, cài đặt, kiểm tra, dò lỗi, chạy thử | Claude |
| Bấm Kết nối Google Sheets và Drive, cho phép đọc thư mục Tải về, cài tiện ích trình duyệt | Người dùng, mỗi việc một nút |
| Đăng nhập Google/Lark/Shopee/Flow, mã xác minh, CAPTCHA | Người dùng |
| Lark: dán App ID, App Secret vào `lark.txt`; thêm địa chỉ mạng trong cài đặt Claude | Người dùng hoặc quản trị |
Không dùng điều khiển máy tính để làm thay các bước đăng nhập, cấp quyền và giữ khoá.

## Khi kết nối lỗi: luôn theo trình tự này
1. `python3 viec.py chan-doan`. Lệnh kiểm từng mắt xích, dừng ở chỗ hỏng đầu tiên, in **nguyên nhân, cách sửa, ai làm**.
2. Việc của Claude → sửa luôn rồi chạy lại `chan-doan`. Tối đa 2 lần cho cùng một lỗi.
3. Việc của người dùng → gửi đúng **một** việc cần làm, từng bước bấm ở đâu; mở sẵn trang đó trên Chrome nếu được. Người dùng báo xong → chạy lại `chan-doan`.
4. Lỗi lạ → gửi nguyên văn dòng lỗi, không đoán, không sửa script, không đổi sang cách ghi khác.
5. Trong tác vụ tự động: chạy `chan-doan` một lần, thông báo "<brand>: hỏng ở <mắt xích>, cần <cách sửa>", rồi dừng. Không làm việc tạo ảnh/video khi chưa ghi được bảng, tránh tốn credit mà mất kết quả.
6. Tất cả `[OK]` → chạy thử bằng dòng `THU-` trước khi làm việc thật.
