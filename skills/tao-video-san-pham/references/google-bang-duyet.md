# Bảng duyệt trên Google Sheet (cho Claude)

Dùng **kết nối Google Sheets** để đọc, ghi bảng và **kết nối Google Drive** để lưu ảnh, video. Không khoá, không mã, không cài gì trên máy.
Link là file Excel trên Drive → nhờ người dùng mở file → Tệp → Lưu dưới dạng Google Trang tính, gửi link mới.

## Công cụ
ToolSearch "google sheets": `get_spreadsheet`, `get_values`, `update_values`, `update_spreadsheet`; "google drive": `create_file`, `download_file_content`, `search_files` (tên có thể có tiền tố khác). Thiếu → `SearchMcpRegistry` + `SuggestConnectors` để người dùng bấm Kết nối. `spreadsheetId` = phần giữa `/d/` và `/` trong link.

## Mỗi lệnh viec.py: đọc → chạy → kiểm → ghi
Script không tự gọi Google.
1. `get_values` range `'DUYỆT ẢNH & VIDEO'!A4:Q` → ghi **nguyên** mảng `values` vào `bang.json` cạnh `viec.py`. Giữ đúng thứ tự và cả hàng trống `[]`, vì số hàng tính theo vị trí.
2. Chạy lệnh. Mã thoát 2 → không được phép, dừng.
3. Có dòng `[GHI]` → đọc ngay đúng hàng script nêu, so cột A, I, Q. Đúng hết → gọi `update_values` liền với `range` và `values` in ra, chép nguyên văn (`null` = giữ nguyên, `""` = xoá). Khác → có người vừa sửa: làm lại từ bước 1.
4. Script tự xoá `bang.json` sau khi ghi. Báo `[CẦN ĐỌC BẢNG]` → về bước 1. Lệnh chỉ in kết quả mà **chưa ghi xong** thì coi như chưa làm.

## Tạo tab
`viec.py setup` in sẵn yêu cầu cho `update_spreadsheet` và `update_values` để tạo 2 tab **DUYỆT ẢNH & VIDEO** và **CÀI ĐẶT ẢNH & VIDEO**. Làm đúng thứ tự → điền tab cài đặt → chạy lại `mo` → `chan-doan`.
Chỉ thêm tab, không đụng tab có sẵn (tab "CÀI ĐẶT" của bot Telegram là tab khác, không dùng chung).

**Bảng tạo từ bản skill trước 1.1.0** (16 cột): `get_spreadsheet` lấy `sheetId`, `columnCount` → `viec.py nang-cap --sheet-id <S> --so-cot <N>` → làm theo từng bước in ra. Dữ liệu cũ giữ nguyên. Kết quả cũ chỉ có đường dẫn trên máy: nhờ người dùng tải các file còn cần lên thư mục Drive, rồi điền link vào cột K.

## Lỗi hay gặp
| Báo | Làm gì |
|---|---|
| Không có quyền / không tìm thấy file | Tài khoản Google vừa kết nối không mở được file → nhờ chủ file chia sẻ quyền **Người chỉnh sửa**, hoặc kết nối lại bằng tài khoản đúng |
| Không có công cụ `get_values` hoặc `create_file` | Chưa kết nối, hoặc kết nối đang tắt trong cuộc trò chuyện |
| Ô báo giá trị không hợp lệ | Có người gõ tay vào cột có menu chọn → chọn lại từ menu |
| Ảnh tải lên thành tài liệu Docs | Thiếu `disableConversionToGoogleType: true` → tải lại, cho file sai vào thùng rác |

## Dự phòng: cầu nối Apps Script
Chỉ dùng khi tổ chức của brand chặn kết nối Google Sheets. Nhiều bước, cần người rành kỹ thuật, và cần thư mục trên máy để giữ `google.txt` (không làm online được). Mã ở `scripts/google/`:
1. script.google.com/create → dán `Code.gs`, bật và dán `appsscript.json`. 2. Script Properties: `FILES` = link file. 3. Người dùng chạy `caiDat`, bấm Allow. 4. Deploy → Web app, Execute as Me, access Anyone. 5. Người dùng tự điền URL và KEY vào `google.txt`. 6. Cài đặt Claude → phần mạng: thêm `script.google.com`, `script.googleusercontent.com`.

Cách này mới chạy trên máy chủ giả lập, chưa chạy thật.
