# Cài đặt lần đầu cho người không rành kỹ thuật

Người dùng là nhân viên shop. Mục tiêu: họ chỉ **dán link, bấm nút, đăng nhập**. Mọi việc còn lại Claude tự làm.

## Cách nói chuyện (bắt buộc)
- **Mỗi tin chỉ nhờ một việc**, 1–3 dòng, nói rõ bấm ở đâu. Chờ họ làm xong, tự kiểm tra, rồi mới sang việc sau.
- Mở đầu mỗi bước bằng "Bước 2/4". Xong bước nào báo "✅ Xong bước 2".
- Không dùng từ: API, script, config, JSON, token, connector, deploy, terminal, mã thoát. Nói "kết nối", "thư mục", "bảng duyệt".
- Không liệt kê trước toàn bộ việc khó. Không gửi nội dung file hay dòng lệnh.
- Kiểm tra im lặng trước khi hỏi: cái gì đã có thì bỏ qua bước đó, không hỏi lại.
- Người dùng kẹt → xin ảnh chụp màn hình, chỉ đúng nút cần bấm.

## Câu hỏi đầu tiên (chỉ một câu)
> Anh/chị gửi tôi **link file Google Sheet hoặc Lark Sheet** của shop nhé. File trống hay file đang dùng đều được, tôi chỉ thêm một tab mới, không sửa tab cũ.

Chưa có file, chưa quen Lark → gợi ý **Google Sheet** vì cài ít bước nhất.

## Đường Google Sheet: 4 bước
| Bước | Người dùng làm | Claude làm ngay sau đó |
|---|---|---|
| 1 | Bấm **Kết nối** trên thẻ Google Sheets, chọn tài khoản Google mở được file | `SearchMcpRegistry` "google sheets" → `SuggestConnectors` để hiện thẻ. Kết nối xong: đọc thử tên file |
| 2 | Cho phép Claude dùng **một thư mục** trên máy (bấm Cho phép) | Cần app Claude trên máy tính đang mở. Tự đề xuất `Documents\<shop>-claude`; chưa có thư mục thì nhờ họ tạo. Tạo mọi file bên trong, tạo tab, đọc lại kiểm tra |
| 3 | Cài tiện ích **Claude** cho Chrome hoặc Edge và đăng nhập đúng tài khoản Claude | `list_connected_browsers` để kiểm tra, tự ghi trình duyệt |
| 4 | Trong trình duyệt đó, đăng nhập trang cần dùng: Google Flow (ảnh, video), Kênh Người bán Shopee (đăng video) | Mở sẵn trang cho họ. Đọc tên shop góc trên phải và **hỏi lại một câu**: "Đúng shop <tên> không ạ?" |

## Đường Lark Sheet: 4 bước trên + 3 bước riêng của Lark (thay bước 1)
Làm theo `lark-bang-duyet.md`, vẫn mỗi tin một việc. Người làm nên là **quản trị Lark** của công ty. Ba bước này chỉ làm một lần cho cả công ty:
L1. Tạo app Lark và bật quyền (Claude mở sẵn trang, đưa sẵn đoạn để dán).
L2. Thêm app vào file, và tự dán App ID, App Secret vào file `lark.txt` Claude đã tạo sẵn trong thư mục (mở bằng Notepad, không gửi vào chat).
L3. Thêm địa chỉ `open.larksuite.com` vào phần mạng được phép trong cài đặt Claude.
Không có người quản trị Lark, hoặc họ ngại → đề nghị dùng Google Sheet.

## Kết thúc cài đặt
1. Chạy thử bằng các dòng `THU-`, để họ tự chọn **Đạt** một lần trên bảng cho quen tay. Xong hỏi có xoá các dòng thử không.
2. Gửi đúng 3 dòng này, không hơn:
   > Từ giờ chỉ cần: **1.** Thêm dòng vào bảng, chọn **Duyệt**. **2.** Nhắn tôi "chạy bảng duyệt". **3.** Xem kết quả trên bảng, chọn **Đạt** hoặc **Làm lại**.
3. Dùng ổn vài ngày rồi mới hỏi có muốn tự chạy mỗi sáng không (`lich-hang-ngay.md`).

Skill khác trong bộ đã cài rồi (thư mục đã có cấu hình và tab) → **không hỏi lại gì**, chỉ kiểm bước còn thiếu ở bước 4.
