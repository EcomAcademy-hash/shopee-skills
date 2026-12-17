# Làm việc online trên Google Sheet (cho Claude)

Mặc định khi bảng là Google Sheet. Không cài script, không tạo thư mục trên máy người dùng. Tài khoản Claude nào có skill và có quyền sửa file đều làm tiếp được việc của nhau.

| Thứ gì | Nằm ở đâu |
|---|---|
| Việc, duyệt, trạng thái, credit, ai đang làm | Tab **DUYỆT ẢNH & VIDEO** |
| Tên shop, thư mục Drive, logo, nền tảng, giới hạn đăng | Tab **CÀI ĐẶT ẢNH & VIDEO** |
| Ảnh, video, kịch bản | Thư mục Google Drive chung |
| Script | Trong skill, chép ra môi trường của Claude mỗi cuộc trò chuyện |

**Vẫn cần một máy tính đang mở** app Claude và Chrome/Edge đã đăng nhập Google Flow (ảnh, video) hoặc Kênh Người bán (đăng video). Máy nào cũng được.

## 1. Mở bảng (đầu mỗi cuộc trò chuyện)
1. Cần link file. Người dùng chưa gửi → hỏi link, không đoán file.
2. Tạo thư mục làm việc **trong thư mục khởi đầu của phiên** (`pwd`, vd `/home/claude/av`), không dùng `/tmp`: trình duyệt chỉ nhận file tải lên từ đây. Chép `scripts/*.py` của skill vào.
3. `python3 viec.py mo --link "<link>" --ten "<tên người đang nhắn>"` → báo `[CẦN ĐỌC CÀI ĐẶT]` → `get_values` `'CÀI ĐẶT ẢNH & VIDEO'!A1:C30`, ghi nguyên `values` vào `caidat.json` → chạy lại lệnh `mo`.
4. `[THIẾU]` → nhờ người dùng thông tin đó, Claude điền vào đúng ô script nêu, đọc lại và chạy lại `mo`. `[CẦN CẬP NHẬT SKILL]` → dừng, nhờ người dùng cập nhật skill.
5. Mọi lệnh sau: đọc bảng → chạy → kiểm → ghi, theo `google-bang-duyet.md`.

Chưa có tab → `viec.py setup`. Đã có bảng từ bản skill cũ → `viec.py nang-cap`.

## 2. Giữ việc (chống hai tài khoản làm trùng)
1. `start <mã>` → kiểm hàng → ghi → chờ 30 giây → đọc lại bảng → `giu <mã>`.
2. Chỉ khi `giu` báo `[OK]` mới được tạo ảnh, tạo clip hay đăng. Mã thoát 2 → người khác đã giữ, sang việc khác.
3. Đang làm mà lệnh báo việc do người khác giữ → dừng ngay việc đó, không tạo thêm, không đăng.
4. Việc trong `dang_do`: nói cho người dùng biết ai giữ, từ lúc nào. Chỉ `nhan <mã> --dong-y` khi người dùng xác nhận người kia đã dừng, rồi `giu` như trên. Video: xem trên nền tảng đã có clip chưa trước khi tạo thêm. Đăng video: kiểm Quản lý video trước.

## 3. Lấy file từ nền tảng về môi trường của Claude
Ảnh, clip tải từ Flow rơi vào thư mục Tải về (Downloads) của máy đang mở trình duyệt.
1. `get_device_info` → thư mục Downloads của máy đó. Chưa có quyền → `device_request_folder_access` đúng thư mục này, `read_only: true`, lý do "lấy ảnh/video vừa tải từ Google Flow".
2. `device_list_dir` lấy file mới nhất đúng giờ vừa tải → `device_stage_files` → chép vào thư mục làm việc.

Trình duyệt và thư mục Downloads phải cùng một máy. Không sửa, không xoá gì trong thư mục đó.

## 4. Lưu kết quả lên Drive
ID thư mục là phần lệnh `mo` in ra. Đặt tên `<mã>-v<n>.jpg`, `<mã>-v<n>.mp4`, `<mã>-v<n>-dang.mp4`, `<mã>-kich-ban-v<n>.txt`. n tăng dần, không đè bản cũ: `search_files` với `parentId = '<ID>' and title contains '<mã>-v'` để biết n.

**Cách chính, kết nối Google Drive** (`create_file`, đã chạy thật 17/12/2026):
- `parentId` = ID thư mục. `contentMimeType` = `image/jpeg` hoặc `video/mp4`.
- **`disableConversionToGoogleType: true`** – thiếu là Google đổi ảnh thành tài liệu Docs.
- `base64Content` = tham chiếu `sha256:<mã sha256sum>:<đường dẫn tuyệt đối>`, không dán nội dung file.
- Tối đa khoảng **7,5 MB** mỗi file. Video lớn hơn → `xu_ly.py nen v<n>.mp4 <mã>-v<n>.mp4 --mb 7`; gửi bản gốc trong chat cho ai cần.
- `viewUrl` trả về là link để ghi vào bảng.

**Dự phòng**, khi không có kết nối Drive hoặc kết nối không nhận tham chiếu file: mở thư mục trên drive.google.com bằng trình duyệt, `file_upload` (tối đa 3,8 MB mỗi lần).
Cả hai đều không được → gửi file trong chat, nhờ người dùng kéo vào thư mục Drive và gửi lại link. Giữ nguyên "Đang làm" tới khi có link.

Ghi bảng: `done <mã> --file "<tên file>" --link <viewUrl>` (video thêm `--link-nhe <viewUrl bản -dang>`). Đồng thời `SendUserFile` để người đang nhắn xem ngay.
Không bật "ai có link cũng xem" cho thư mục; người dùng tự chia sẻ cho người làm chung.

## 5. Lấy file từ Drive (ảnh nguồn, logo, bản nhẹ)
`todo` trả `link_nguon`, `link_nhe`. Gọi `download_file_content` với ID trong link → kết quả nêu đường dẫn file đã lưu → chép vào thư mục làm việc với đúng tên. Logo lấy cùng cách từ link trong tab cài đặt.
Không mở được → thư mục chưa chia sẻ cho tài khoản Google của người đang dùng: nhờ chủ thư mục chia sẻ quyền **Người chỉnh sửa**.

## 6. Chọn trình duyệt
Mỗi người một máy nên không lưu trình duyệt vào file. `list_connected_browsers`: có một → dùng luôn; có nhiều → hỏi người dùng chọn. Đăng video: luôn đọc tên góc trên phải Kênh Người bán, phải trùng **Tài khoản shop**. Tác vụ tự chạy: truyền `--trinh-duyet <deviceId>` cho lệnh `mo`.

## Đã kiểm chứng tới đâu (17/12/2026)
- Chạy thật trên file và thư mục Drive thử: tạo tab cài đặt, nâng cấp bảng cũ, đọc, ghi, giữ việc, tải ảnh và video lên Drive rồi lấy về đúng từng byte.
- Giả lập: hai tài khoản cùng giữ một việc, người này làm tiếp việc của người kia, chặn đăng hai lần.
- **Chưa chạy thật:** hai tài khoản Claude khác nhau cùng lúc; lịch tự chạy bản online; tải lên bằng cách dự phòng.
