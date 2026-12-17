# Quy trình làm ảnh (dùng cho cả làm tay và tác vụ tự động)

**Bảng là Google Sheet:** mỗi lệnh `viec.py` dưới đây đều theo trình tự đọc bảng → chạy → ghi trong `google-bang-duyet.md`. Bỏ `--preview`, `--dinh-kem`; thêm `--link` nếu có link Drive.

Mọi lệnh chạy trong thư mục có `viec.py`, `xu_ly.py`, `config.json`, `lark.txt` hoặc `google.txt`.

1. **Quét:** `python3 viec.py todo --loai anh`. Làm lần lượt từng việc trong `lam`. Việc trong `dang_do` (lần trước dừng giữa chừng) → báo người dùng, không tự chạy lại.
2. **Giữ việc:** `viec.py start <mã>`. Mã thoát 2 → bỏ qua việc này.
3. **Lấy ảnh gốc** từ `nguon`:
   - `select_browser` đúng `browser_device_id` trong config (chưa có thì hỏi người dùng), mở tab mới tới link.
   - Link là trang sản phẩm: chọn ảnh chính lớn nhất, rõ sản phẩm nhất. Link là ảnh: dùng luôn.
   - Link là ảnh: mở ảnh trong tab rồi chạy JS vẽ ảnh ra canvas, tạo blob JPEG và bấm thẻ `a` có `download='<mã>-goc.jpg'`. Tải liên tiếp nhiều ảnh dễ bị trình duyệt chặn: ảnh mẫu bố cục có thể lấy bằng screenshot `save_to_disk`.
   - Tải về máy, lấy từ `thu_muc_tai_ve` hoặc thư mục Downloads (file mới nhất, đúng giờ vừa tải) bằng `device_stage_files`, chép vào thư mục làm việc.
   - Link hỏng, đòi đăng nhập, ảnh dưới 500 px → `viec.py fail <mã> --note "<lý do, cần người dùng làm gì>"`.
   - **Đối chiếu sản phẩm:** `sp` có mã Shopee và ảnh cần ghi thông số → mở `banhang.shopee.vn/portal/product/<mã>` (chỉ đọc, không bấm Cập nhật) lấy kích thước, chất liệu. Ảnh gốc khác hẳn sản phẩm của mã đó → hỏi người dùng; không có người thì chỉ ghi tên, bỏ thông số và ghi chú. Không tự nghĩ ra thông số.
4. **Tạo ảnh** trên `nen_tang_anh` (cách thao tác: `nen-tang-anh.md`). Một lệnh chỉ một thay đổi, dựa theo `yeu_cau`; có `gop_y` thì sửa đúng ý đó, bắt đầu từ bản gần nhất.
5. **Soát bằng mắt**, so với ảnh gốc: đúng màu, hình dáng, số lượng, hoạ tiết; không chữ lạ, không méo tay hay mắt xích. Sai → tạo lại tối đa 2 lần; vẫn sai → `fail` kèm lỗi cụ thể.
6. **Hoàn thiện:** `xu_ly.py anh <ảnh> v<n>.jpg [--logo logo.png]` → vuông 1080x1080.
7. **Lưu máy:** `device_commit_files` vào `<thu_muc>\ket-qua\<mã>\v<n>.jpg` (n tăng dần, không đè bản cũ) và ảnh gốc vào `goc.jpg`.
8. **Trả bảng:** `viec.py done <mã> --file "ket-qua\<mã>\v<n>.jpg" --preview v<n>.jpg --dinh-kem v<n>.jpg --note "<đã làm gì, nền tảng nào>"`.
9. Đóng tab đã mở. Báo: "Xong <n> ảnh: <mã>… Chờ nghiệm thu ở cột O. Lỗi: <mã> (<lý do>)".
