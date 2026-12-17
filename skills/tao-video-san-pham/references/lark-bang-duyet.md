# Cài bảng duyệt trên Lark (làm 1 lần, dùng chung cho cả 3 skill)

Link là docs.google.com → đọc `google-bang-duyet.md` thay file này.

Đã có thư mục bot với `viec.py` + `config.json` + `lark.txt` (skill khác trong bộ đã cài) → chạy `python3 viec.py check`. OK thì bỏ qua file này.

## Người dùng tự làm (hướng dẫn từng bước, không bấm thay)
1. Mở open.larksuite.com/app → tạo **Custom App** → bật **Bot**. Đã có app bot báo cáo của shop thì dùng lại, không tạo mới.
2. Permissions & Scopes → **Batch import/export scopes** → dán nguyên đoạn này rồi lưu: `{"scopes":{"tenant":["sheets:spreadsheet","wiki:wiki:readonly","drive:drive","im:message:send_as_bot"],"user":[]}}` → Create version → Publish.
3. Cho app quyền **sửa** file Lark của shop: mở file → ··· → Add document app → chọn app. File trong Wiki: thêm bot vào một nhóm, rồi thêm nhóm đó làm thành viên Wiki.
4. Trong thư mục bot: chép `lark.example.txt` thành `lark.txt`, dán App ID và App Secret. **Không dán vào chat.**

## Claude làm
1. Hỏi link file Lark và thư mục bot → `device_request_folder_access` thư mục bot và thư mục tải về.
2. Chép `scripts/` và `references/quy-trinh-*.md` của skill vào thư mục `anh-video` trong thư mục bot, tạo `config.json` với `link` = link file Lark.
3. Chạy `viec.py setup` (tạo tab **DUYỆT ẢNH & VIDEO** ở cuối file, không đụng tab khác) → `viec.py check`.
4. `sheet_id` và `url` vừa tạo phải được lưu lại vào `config.json` trên máy (`device_commit_files`).
5. Kiểm tra quyền chia sẻ: file có đang mở công khai cho người không đăng nhập không. Có thì báo người dùng.

## Bảng hoạt động thế nào
| Cột | Ai điền | Ý nghĩa |
|---|---|---|
| A Mã việc | Claude cấp (A1 ảnh, V1 video, D1 đăng) | Không sửa |
| B–G | Người làm | Loại việc, link ảnh hoặc mã nguồn, sản phẩm, yêu cầu, giờ làm, trần credit |
| **H DUYỆT LÀM** | Người duyệt | Duyệt / Không làm. Trống = chưa làm |
| I–N | Claude | Trạng thái, ảnh xem trước, file kết quả, credit, ghi chú, giờ |
| **O NGHIỆM THU** | Người duyệt | Đạt / Làm lại (kèm cột P Góp ý sửa) |

- Ảnh A1 **Đạt** → dòng Video ghi `A1` ở cột C → V1 **Đạt** → dòng Đăng video ghi `V1` ở cột C.
- Dòng Video duyệt 2 lần ở cột O: lần 1 khi trạng thái **Chờ duyệt kịch bản** (kịch bản nằm ở cột Claude ghi chú), lần 2 khi **Làm xong**.
- Dòng Video phải có **Trần credit**: mức tối đa được tiêu cho dòng đó, kể cả khi làm lại.
- Bảng tạo từ bản cũ chưa có trạng thái "Chờ duyệt kịch bản" → chạy `viec.py setup --lai` (giữ nguyên dữ liệu).
- Lark lưu người sửa từng ô trong lịch sử. Muốn chỉ quản lý được duyệt: bôi cột H, O → Protect range.

## Lỗi hay gặp
| Báo | Xử lý |
|---|---|
| `99991672` | App thiếu quyền: thêm quyền nêu trong lỗi rồi Publish lại |
| `131006` / `1310213` permission | App chưa được thêm vào file/Wiki (bước 3) |
| `Hàng tiêu đề đã bị đổi` | Trả lại tiêu đề hàng 4 như cũ |
| Không gọi được open.larksuite.com | Thêm tên miền này vào phần mạng được phép trong cài đặt Claude |
