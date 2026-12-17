# Kết nối nền tảng tạo video

Claude điều khiển nền tảng trên trình duyệt của người dùng qua tiện ích **Claude in Chrome** (chạy được trên Chrome và Edge). Không cần API, không đưa mật khẩu.

## Người dùng làm một lần
1. Cài tiện ích **Claude** từ Chrome Web Store, đăng nhập cùng tài khoản Claude đang dùng.
2. Trong chính cửa sổ đó, tự đăng nhập **một** nền tảng (đăng ký, chọn gói, trả tiền do người dùng tự làm):

| | Google Flow (Veo) | Kling |
|---|---|---|
| Địa chỉ | flow.google.com | kling.ai |
| Hợp khi | Muốn một nơi cho cả ảnh lẫn video, thử ít tốn | Cần chuyển động người mẫu, đồ mặc |
| Credit (tra 17/12/2026, **có thể đổi**) | Tài khoản thường có 50 credit/ngày. Veo 3.1 Lite: 10 credit cho 1 clip 4, 6 hoặc 8 giây, 720p | Tuỳ gói và chế độ, xem số hiện trên nút tạo |
| Lưu ý | Credit ngày không cộng dồn | Quyền dùng thương mại và bỏ watermark tuỳ gói |

3. Cho phép tiện ích trên trang nền tảng để chạy được khi vắng người.
4. Đọc điều khoản của nền tảng về dùng thương mại và điều khiển tự động trước khi chạy hằng ngày.

Claude kiểm tra: `list_connected_browsers` → người dùng chỉ đúng trình duyệt → ghi `browser_device_id`; mở nền tảng, xác nhận đã đăng nhập và **đọc số credit còn lại**. Chưa đăng nhập → dừng, nhờ người dùng tự đăng nhập.

Gợi ý Trần credit: `số cảnh × credit mỗi clip × 2` (dự phòng làm lại). Ví dụ 2 cảnh × 10 × 2 = 40.

## Thao tác chung
1. Tab mới, dự án mới đặt tên theo mã việc. Flow: Agent settings → *Confirm before generating* để **Always**; Video defaults: 9:16, 1 output.
2. Chế độ **ảnh thành video** (Frames/Ingredients to Video, Image to Video), tỉ lệ **9:16**, **1 kết quả mỗi lần** (mặc định nhiều kết quả sẽ tốn gấp bội).
3. Tải ảnh (Flow: trang không có sẵn ô chọn file, chạy JS giữ ô đó lại trước khi bấm Upload media: tạm thay `HTMLInputElement.prototype.click` để ô file được gắn vào trang thay vì bật hộp thoại, nạp xong thì trả lại như cũ. Đã chạy được 17/12/2026). Hộp xác nhận quyền dùng ảnh: hỏi người dùng rồi mới bấm. Cách chung: `find`/`read_page` lấy ô chọn file → `file_upload` (tối đa 3,8 MB mỗi lần, file nằm trong thư mục làm việc). Không bấm nút mở hộp thoại Windows. Không được → nhờ người dùng kéo thả, nói rõ file nào.
4. Dán lệnh, **đọc credit hiển thị**, đối chiếu `credit_con`, rồi mới bấm tạo.
5. Chờ xong (thường vài phút), xem, tải bản cao nhất gói cho phép mà không tốn thêm credit ngoài trần.

Flow có thể bắt buộc gắn dấu nhận biết AI lên video ở một số khu vực, có Việt Nam: không xoá, không cắt né, ghi chú cho người duyệt.

Giao diện hay đổi: tìm nút theo chữ và vai trò, không theo vị trí.

## Mẫu lệnh (thêm cuối mỗi lệnh phần khoá)
Khoá: *"Keep the product exactly identical to the reference image: shape, color, material, pattern. No text, no logo, no flicker, no deformation, no camera shake."*
- **Mở đầu:** "Camera tiến rất chậm về phía sản phẩm, ánh sáng dịu, vệt sáng nhẹ chạy qua bề mặt."
- **Cận chất liệu:** "Camera cố định, cận cảnh bề mặt sản phẩm, lấy nét chuyển chậm."
- **Xoay nhẹ:** "Sản phẩm xoay chậm khoảng 30 độ trên nền trơn." Không xoay 360 độ vì dễ biến dạng.
- **Người mẫu:** "Camera cố định. Người mẫu chuyển động nhẹ, khung từ cằm đến ngực." Tránh tay chạm sản phẩm vì dễ méo.
