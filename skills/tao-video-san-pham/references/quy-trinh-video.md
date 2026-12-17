# Quy trình làm video (dùng cho cả làm tay và tác vụ tự động)

**Bảng là Google Sheet:** đọc `lam-viec-online.md`, chạy `viec.py mo` trước. Mỗi lệnh `viec.py` theo trình tự đọc bảng → chạy → kiểm → ghi; sau `start` phải `giu` thành công. Bỏ `--preview`, `--dinh-kem`.
**Bảng là Lark Sheet:** chạy với `config.json`, `lark.txt` lấy từ thư mục trên máy.

Video làm 2 bước, mỗi bước người duyệt chọn **Đạt** một lần: **kịch bản** (không tốn credit) → **video** (tốn credit).

## Bắt đầu mỗi việc
1. `python3 viec.py todo --loai video`. Xem `buoc` của từng việc: `kich_ban` hoặc `tao_video`. Việc trong `dang_do` → xem trên nền tảng đã có clip nào, báo người dùng (kèm tên người đang giữ), không tự tạo lại.
2. `viec.py start <mã>` → (Google) `viec.py giu <mã>`. Mã thoát 2 → bỏ qua.
3. Ảnh sản phẩm: có `link_nguon` → `download_file_content` từ Drive. Lark có `file_nguon` → `device_stage_files` file `<thu_muc>\<file_nguon>`. Nguồn là link → mở trên Chrome, tải về, lấy từ thư mục tải về. **Nhìn ảnh trước khi viết kịch bản.**

## Bước kich_ban
4. Có `video_mau` → đọc `xem-video-mau.md`, viết kịch bản bám theo mẫu. Không có → cấu trúc mặc định 2–3 cảnh: gây chú ý (sản phẩm rõ ngay giây đầu) · cận chất liệu, chi tiết · đang dùng hoặc toàn cảnh.
   Có `gop_y` → sửa từ `kich_ban` cũ, đúng ý góp ý, giữ phần còn lại.
5. Viết vào `kb.txt`, dưới 1500 ký tự, người không chuyên đọc hiểu ngay:
   ```
   Mẫu: <link, 1 câu: mẫu có mấy cảnh, nhịp thế nào>   (bỏ dòng này nếu không có mẫu)
   Cảnh 1 (0-4s): <nội dung> | <khung, camera>
   Cảnh 2 (4-8s): ...
   Chữ đầu: <tối đa 8 từ>
   Khác mẫu: <cảnh bỏ hoặc đổi, vì sao>
   Caption gợi ý: <1 câu + 2-3 hashtag>
   ```
   Không hứa hẹn sai (rẻ nhất, số 1, cam kết…), không ghi thông số chưa kiểm chứng.
6. `viec.py kich-ban <mã> --file kb.txt --credit <số clip x credit mỗi clip>`. Vượt trần → bớt cảnh. Lưu thêm bản sao: Google → thư mục Drive, tên `<mã>-kich-ban-v<n>.txt`; Lark → `<thu_muc>\ket-qua\<mã>\kich-ban-v<n>.txt`.
7. Báo người dùng: "Kịch bản <mã> đã lên bảng, duyệt ở cột NGHIỆM THU". **Dừng ở đây, không tạo clip.** Người dùng đang trong chat và nói duyệt → họ tự chọn Đạt trên bảng, hoặc nhờ Claude chọn hộ bằng lời nói rõ ràng.

## Bước tao_video
8. Làm đúng `kich_ban` đã duyệt. `gop_y` của video đòi đổi nội dung cảnh (không chỉ sáng tối, tốc độ, chữ) → quay lại bước 4 và gửi duyệt lại kịch bản.
9. **Tính credit trước khi bấm:** `số clip × credit hiện trên trang` ≤ `credit_con`. Không đủ → `fail` ghi rõ cần bao nhiêu.
10. Tạo từng clip theo `nen-tang-video.md`: 9:16, mỗi cảnh một lệnh. Sau mỗi lần bấm tạo: `viec.py credit <mã> --them <số>`. In `[DỪNG]` → không tạo thêm.
11. **Soát clip:** `xu_ly.py tach_canh clip.mp4 soat`, xem các khung: sản phẩm không biến dạng, đổi màu, mọc thêm chi tiết; tay không méo; không chữ lạ. Hỏng → chỉ làm lại khi còn credit trong trần; không còn thì bỏ cảnh đó và ghi chú.
12. **Ghép:** `xu_ly.py ghep v<n>.mp4 c1.mp4 c2.mp4 --hook "<chữ đầu>"` (thêm `--nhac` chỉ khi người dùng đưa file nhạc có quyền dùng) → `xu_ly.py kiem v<n>.mp4` phải đạt.
13. `xu_ly.py nen v<n>.mp4 v<n>-dang.mp4`, `xu_ly.py khung v<n>.mp4 xem.jpg`. Lệnh `nen` báo quá dài → bỏ bản nhẹ, ghi chú để người dùng tự tải lên khi đăng.
14. **Lưu kết quả:** Google → tải `<mã>-v<n>.mp4` (trên 7,5 MB thì `nen --mb 7` trước) và `<mã>-v<n>-dang.mp4` lên thư mục Drive. Lark → `device_commit_files` cả hai bản vào `<thu_muc>\ket-qua\<mã>\`, không đè bản cũ.
15. Google → `viec.py done <mã> --file "<mã>-v<n>.mp4" --link <link Drive> --link-nhe <link bản -dang> --note "<số cảnh, giây, nền tảng>"` và gửi video trong chat. Lark → `viec.py done <mã> --file "ket-qua\<mã>\v<n>.mp4" --preview xem.jpg --dinh-kem v<n>-dang.mp4 --note "<số cảnh, giây, nền tảng>"`. Không làm được → `viec.py fail <mã> --note "<lý do>"` (credit đã cộng và kịch bản vẫn giữ).
16. Đóng tab. Báo: "Kịch bản chờ duyệt: <mã>. Video xong: <mã> (<credit> credit). Lỗi: …".
