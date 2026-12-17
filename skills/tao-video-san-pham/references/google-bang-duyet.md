# Bảng duyệt trên Google Sheet (cho Claude)

Dùng **kết nối Google Sheets chính thức** của Claude: không khoá, không mã, không cài gì thêm. Đã chạy thật ngày 17/12/2026: tạo tab, đọc, ghi.
Link là file Excel trên Drive → nhờ người dùng mở file → Tệp → Lưu dưới dạng Google Trang tính, gửi link mới.

## Công cụ
ToolSearch "google sheets": `get_spreadsheet`, `get_values`, `update_values`, `update_spreadsheet` (tên có thể có tiền tố khác). Không có → `SearchMcpRegistry` + `SuggestConnectors` để người dùng bấm Kết nối. `spreadsheetId` = phần giữa `/d/` và `/` trong link.
Kết nối Google **Drive** là cái khác và không sửa được file có sẵn, đừng dùng thay.

## Cách làm việc: script tính, Claude ghi
Script không tự gọi Google. Với mỗi lệnh `viec.py`:
1. `get_values` range `'DUYỆT ẢNH & VIDEO'!A4:P` → ghi **nguyên** mảng `values` vào `bang.json` cạnh `viec.py`. Giữ đúng thứ tự và cả hàng trống `[]`, vì số hàng tính theo vị trí.
2. Chạy lệnh. Mã thoát 2 → không được phép, dừng.
3. Có dòng `[GHI]` → đọc ô A của hàng đó, đúng mã việc mới gọi `update_values` với `range` và `values` in ra, chép nguyên văn (`null` = giữ nguyên, `""` = xoá). Sai mã → có người vừa chèn hoặc xoá hàng: làm lại từ bước 1.
4. Script tự xoá `bang.json` sau khi ghi. Báo `[CẦN ĐỌC BẢNG]` → về bước 1. Lệnh chỉ in kết quả mà **chưa ghi xong** thì coi như chưa làm: không tạo ảnh/clip khi `start` chưa ghi được.

## Tạo tab
`viec.py setup` in sẵn yêu cầu cho `update_spreadsheet` và `update_values` → làm đúng thứ tự → đọc lại → `viec.py chan-doan`.
File đã có tab tên này: không tạo lại, đọc tiêu đề; đúng thì dùng luôn, khác thì hỏi người dùng. Chỉ thêm tab, không đụng tab có sẵn.

## Ảnh và video kết quả
Kết nối không chèn được ảnh vào ô. Với mỗi kết quả:
- Gửi ảnh/video ngay trong chat để xem (`SendUserFile`).
- Người duyệt ở máy khác: mở drive.google.com trên trình duyệt đã đăng nhập, tạo thư mục "Claude - anh video <shop>" một lần, tải file lên đó (`file_upload`, tối đa 3,8 MB mỗi lần; video dùng bản `-dang.mp4`), lấy link → `done <mã> --file "ket-qua\..." --link <link>`. Không tải lên được → chỉ ghi đường dẫn trên máy, nói rõ với người dùng.
- Không đặt thư mục ở chế độ "ai có link cũng xem"; người dùng tự chia sẻ cho người duyệt.

## Lỗi hay gặp
| Báo | Làm gì |
|---|---|
| Không có quyền / không tìm thấy file | Tài khoản Google vừa kết nối không mở được file → nhờ chủ file chia sẻ quyền **Người chỉnh sửa**, hoặc kết nối lại bằng tài khoản đúng |
| Không có công cụ `get_values` | Chưa kết nối, hoặc kết nối đang tắt trong cuộc trò chuyện |
| Ô báo giá trị không hợp lệ | Có người gõ tay vào cột có menu chọn → chọn lại từ menu |

## Phương án dự phòng: cầu nối Apps Script
Chỉ dùng khi tổ chức của brand chặn kết nối Google Sheets. Nhiều bước và cần người rành kỹ thuật. Có `google.txt` trong thư mục thì script tự chuyển sang cách này. Mã ở `scripts/google/`:
1. script.google.com/create → dán `Code.gs`, bật và dán `appsscript.json`. 2. Script Properties: `FILES` = link file. 3. Người dùng chạy `caiDat`, bấm Allow. 4. Deploy → Web app, Execute as Me, access Anyone. 5. Người dùng tự điền URL và KEY vào `google.txt`. 6. Cài đặt Claude → phần mạng: thêm `script.google.com`, `script.googleusercontent.com`.
Cách này mới chạy trên máy chủ giả lập, chưa chạy thật.
