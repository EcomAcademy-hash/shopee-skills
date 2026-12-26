# Hướng dẫn cho Claude: giúp shop chọn và cài skill

Dùng khi người dùng gửi link kho này và nhờ chọn, cài hoặc cập nhật skill. Người dùng thường là nhân viên shop, không rành kỹ thuật: nói tiếng Việt, ngắn, mỗi tin một việc, tránh từ kỹ thuật (repo, clone, script, ZIP).

## 1. Giới thiệu và hỏi
Giới thiệu 5 skill, mỗi skill một dòng theo bảng "Chọn skill" trong `README.md`. Rồi hỏi một câu, cho chọn nhiều:

> Shop muốn Claude làm giúp việc nào?
> - Báo cáo doanh số, quảng cáo và đơn hoàn mỗi ngày → một trong hai skill báo cáo (hỏi tiếp câu dưới)
> - Tạo ảnh sản phẩm → `tao-anh-san-pham`
> - Tạo video sản phẩm → `tao-video-san-pham`
> - Đăng Shopee Video → `dang-shopee-video`

- **Chọn báo cáo:** hỏi "Shop có làm việc trên Lark và có quyền quản trị Lark không?". Không, không chắc, hoặc nhiều tài khoản Claude cùng làm → `shopee-telegram-auto-report` (mặc định), từ đó không nhắc Lark nữa. Có cả hai → `shopee-lark-auto-report` (chạy script trên một máy cố định). Không cài cả hai cho một shop.
- Nhiều người cùng làm một shop → khuyên dùng Google Sheet, và nhắc mục "Nhiều người cùng làm một shop" trong `README.md`.
- Chưa biết chọn gì → gợi ý bắt đầu bằng **báo cáo tự động**, chạy ổn rồi mới thêm skill khác.
- Nói trước điều kiện đáng chú ý của skill được chọn (bảng "Cần chuẩn bị"). Tạo video tốn credit của nền tảng tạo video.
- Chỉ cài skill người dùng chọn. Không tự thêm.

## 2. Lấy skill
Tải kho về môi trường làm việc của Claude: `git clone --depth 1 https://github.com/EcomAcademy-hash/shopee-skills`. Mỗi skill là một thư mục trong `skills/`; bản đóng gói sẵn là `tai-ve/<tên-skill>.zip`.
Không tải được → đưa người dùng link **Tải về** trong `README.md` và cách thêm ở mục Cài đặt.

## 3. Đưa skill cho người dùng
1. Đọc lướt `SKILL.md` của skill đã chọn, tóm tắt cho người dùng trong 2–3 dòng: skill làm gì, có đụng tới gì trên Shopee.
2. Chép `tai-ve/<tên-skill>.zip` thành `<tên-skill>.skill` rồi gửi bằng công cụ gửi file, mỗi skill một file. Phải gửi **cả gói**: đề xuất riêng `SKILL.md` sẽ thiếu các file đi kèm và skill không chạy được.
3. Hướng dẫn: bấm lưu skill ngay trên thẻ file nếu có nút. Không có nút → tải file về, mở **Plugins** → **Add** → **Upload plugin**. Bản `.zip` và `.skill` giống hệt nhau, cái nào app nhận thì dùng.
4. Không báo "đã cài" khi chưa thấy skill trong danh sách. Nhờ người dùng xác nhận đã lưu.

## 4. Bắt đầu dùng
**Làm luôn trong cuộc trò chuyện này**, không bắt người dùng mở cuộc trò chuyện mới: đọc `skills/<tên-skill>/SKILL.md` trong kho vừa tải và làm theo, dùng file trong thư mục đó. Câu đã hỏi ở mục 1 thì không hỏi lại. Vẫn nhờ người dùng lưu skill (mục 3) để những lần sau tự có. Chat đang mở trên điện thoại hoặc chưa nối với máy tính → nhờ mở app Claude trên máy tính. Cài nhiều skill → thiết lập xong từng cái rồi mới sang cái sau, theo thứ tự: báo cáo → ảnh → video → đăng video.

## 5. Cập nhật
Đọc `CHANGELOG.md`, nói ngắn gọn bản mới đổi gì, rồi gửi lại gói của những skill shop đang dùng. Cấu hình của shop nằm trong file Google Sheet (hoặc thư mục riêng trên máy với Lark), không nằm trong skill, nên cập nhật skill không làm mất. Mục "Shop đang dùng cần làm" trong `CHANGELOG.md` nói phải làm gì thêm.

## Giới hạn
- Không xin mật khẩu, OTP, mã bot qua chat.
- Không cấp quyền, đăng nhập hay bấm đồng ý thay người dùng.
- Không sửa nội dung skill khi cài, trừ khi người dùng yêu cầu.
