# Quy trình đăng (dùng cho cả làm tay và tác vụ tự động)

**Bảng là Google Sheet:** đọc `lam-viec-online.md`, chạy `viec.py mo` trước. Mỗi lệnh `viec.py` theo trình tự đọc bảng → chạy → kiểm → ghi; sau `start` phải `giu` thành công. Bỏ `--preview`, `--dinh-kem`.
**Bảng là Lark Sheet:** chạy với `config.json`, `lark.txt` lấy từ thư mục trên máy.

## Đường đi trên Kênh Người bán (đã xem trên shop thật ngày 17/12/2026)
- Menu trái → Kênh Marketing → **Live & Video** → thẻ **Video**: `banhang.shopee.vn/creator-center/insight/video`
- Nút **Tải video lên**: `banhang.shopee.vn/creator-center/video-upload/upload`. Có ô chọn file nhận `.mp4`, tối đa 30 video mỗi lần.
- Điều kiện ghi trên trang: MP4, tối đa 1 GB, 3 giây đến 3 phút, tối đa 4K, video dọc 9:16.
- Nút **Quản lý video**: kiểm video đã lên chưa. Thẻ **Danh sách Video**: lượt xem, lượt thích, bình luận từng video, chọn được ngày.
- **Chưa kiểm chứng:** các bước sau khi chọn file (ô caption, gắn sản phẩm, nhãn AI, nút đăng). Lần đầu đi từng bước, chụp màn hình, ghi lại tên nút vào mục cuối file này.

## Các bước
1. **Quét:** `python3 viec.py todo --loai dang`.
   - `dang_do`: lần trước dừng giữa chừng → mở Quản lý video tìm theo caption. Có rồi → `done` với link/ghi chú; chắc chắn chưa có → `fail`. Không đăng lại khi chưa chắc.
   - `da_dang_hom_nay` là số video cả nhóm đã đăng trong ngày; đủ `toi_da_dang_moi_ngay` thì để lại hôm sau.
2. **Chế độ:** `dang_tu_dong` = false mà đang là tác vụ tự động (không có người) → không đăng; thông báo "Có <n> video chờ đăng: <mã>. Mở chat nói: đăng video". Rồi sang bước 8.
3. **Kiểm file:** Google → `download_file_content` từ `link_nhe` (không có thì `link_nguon`). Lark → `device_stage_files` bản nhẹ `v<n>-dang.mp4` cạnh `file_nguon`. Chép vào thư mục làm việc. `xu_ly.py kiem` phải đạt. Chưa có bản nhẹ → `xu_ly.py nen`.
4. **Kiểm shop:** chọn trình duyệt (Google: `lam-viec-online.md` mục 6; Lark: `browser_device_id`), mở trang tải lên, đọc tên góc trên phải = `shop_user`. Sai, hoặc bị đòi đăng nhập/xác minh → dừng, báo người dùng.
5. **Giữ việc:** `viec.py start <mã>` → (Google) `viec.py giu <mã>`. Mã thoát 2 → bỏ qua. `giu` chưa đạt thì **không đăng**.
6. **Điền:**
   - `find`/`read_page` lấy ô chọn file → `file_upload` (tối đa 3,8 MB mỗi lần). Không bấm "Chọn Video" vì sẽ mở hộp thoại Windows mà Claude không thao tác được. Không tải được → nhờ người dùng kéo thả file, nói rõ đường dẫn.
   - Caption = `yeu_cau`, giữ nguyên chữ người duyệt.
   - Gắn sản phẩm theo `sp`: tìm bằng mã SP, đối chiếu tên. Ra nhiều kết quả hoặc không thấy → không đoán, thoát không đăng, `fail`.
   - Video có cảnh tạo hoặc sửa bằng AI → bật nhãn nội dung AI. Không thấy chỗ bật → dừng, hỏi người dùng.
7. **Đăng:** `dang_tu_dong` = false → gửi người dùng bản tóm tắt (shop, video, caption, sản phẩm, nhãn AI) và chờ "đăng" trong chat. Bấm đăng đúng **một lần** → mở Quản lý video xác nhận đã có.
   - Có → `viec.py done <mã> --link "<link hoặc tên video>" --note "Gắn <mã SP>, nhãn AI: có"`.
   - Shopee báo lỗi và chắc chắn chưa lên → `fail` với nguyên văn lỗi.
   - Không rõ → để nguyên "Đang làm", báo người dùng kiểm.
8. **Số liệu sau 24 giờ** (`can_doc_so`): Danh sách Video → chọn ngày → tìm theo caption → `viec.py metrics <mã> --xem N --thich N --binh-luan N`. Trang chưa có số thì để hôm sau, không điền 0. Bảng từng video không hiện số đơn; đơn và doanh thu chỉ có tổng ở thẻ Tổng Quan.
9. Đóng tab. Báo: "Đã đăng <mã> · chờ: <mã, lý do> · 24 giờ: <mã> <xem> lượt xem".
10. **Thứ Hai:** nêu 3 video nhiều xem nhất và ít nhất trong tuần, điểm chung (độ dài, cảnh mở đầu, loại sản phẩm), đề xuất 1–2 kiểu nên làm thêm. Dưới 5 video thì nói chưa đủ dữ liệu.

## Ghi chép giao diện (Claude bổ sung sau lần đăng thật đầu tiên)
- (chưa có)
