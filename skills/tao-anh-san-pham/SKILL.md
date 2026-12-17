---
name: "tao-anh-san-pham"
description: Tạo ảnh sản phẩm cho shop TMĐT từ một link ảnh bất kỳ, theo bảng duyệt trên Lark Sheet hoặc Google Sheet. Claude đọc tab "DUYỆT ẢNH & VIDEO", chỉ làm dòng đã Duyệt, điều khiển nền tảng tạo ảnh (Google Flow, ChatGPT) qua Claude in Chrome, soát lỗi, xuất ảnh vuông 1080 có logo rồi gửi lại bảng để nghiệm thu. Dùng khi người dùng nói "tạo ảnh", "làm ảnh sản phẩm", "xoá chữ trên ảnh", "đổi nền ảnh", "ảnh bìa Shopee", "chạy bảng duyệt ảnh", "làm lại ảnh theo góp ý", "cài skill tạo ảnh".
---

# Tạo ảnh sản phẩm (link ảnh → duyệt trên bảng → ảnh hoàn chỉnh)

## Mở đầu: luôn hướng dẫn người dùng trước
**Chưa cài** (file Google Sheet chưa có tab CÀI ĐẶT ẢNH & VIDEO; Lark: không có thư mục chứa `viec.py` và `config.json`): gửi đoạn này, rồi dẫn từng bước theo `references/bat-dau-nhanh.md`:

> **Skill tạo ảnh sản phẩm** biến một link ảnh thành ảnh đăng Shopee.
> **Cách dùng:** Dán link ảnh vào bảng → chọn **Duyệt** → tôi làm → xem ảnh, chọn **Đạt** hoặc **Làm lại**.
> Tôi không đăng nhập thay, không mua credit, không đăng ảnh lên sàn.
> Cài đặt khoảng 4 bước, chủ yếu là bấm nút và đăng nhập, tôi dẫn từng bước một. Bắt đầu nhé: anh/chị gửi tôi **link file Google Sheet hoặc Lark Sheet** của shop.

**Đã cài:** gửi 1 dòng "Đang đọc bảng duyệt…" rồi chạy luôn. Google Sheet: cần link file, chưa có thì hỏi link; `viec.py mo` đầu mỗi cuộc trò chuyện. Người dùng hỏi cách dùng → gửi lại phần Cách dùng ở trên.

## Cài đặt
Người dùng thường không rành kỹ thuật: làm đúng `references/bat-dau-nhanh.md` (mỗi tin một việc, không dùng từ kỹ thuật). Chi tiết cho Claude:
1. Bảng duyệt: link docs.google.com → làm **online** theo `references/lam-viec-online.md` và `references/google-bang-duyet.md`, không tạo thư mục trên máy. Link larksuite → `references/lark-bang-duyet.md`, cần một thư mục trên máy. Skill khác trong bộ đã cài → dùng lại, không hỏi lại.
2. Nền tảng tạo ảnh: `references/nen-tang-anh.md`.
3. Hỏi logo (file PNG), có/không. Google: tải lên thư mục Drive, điền link vào tab cài đặt. Lark: ghi `logo` vào config.
4. Chạy thử giả lập (dưới) → làm thật 1 ảnh, người dùng xem → muốn tự chạy mỗi sáng thì `references/lich-hang-ngay.md`.

## Brand mới hoặc lỗi kết nối
- Đưa sang brand, tài khoản Google/Lark khác: `references/ban-giao-brand.md`.
- Bất kỳ lỗi nào khi đọc/ghi bảng: chạy `python3 viec.py chan-doan` trước, làm theo nguyên nhân, cách sửa, người làm mà lệnh in ra.

## Làm việc
Đọc và làm đúng `references/quy-trinh-anh.md`.

## Chạy thử giả lập
**Google Sheet:** sau mỗi `start <mã> --thu` chạy `giu <mã> --thu` (dòng thử không phải chờ 30 giây). Bỏ `--preview`, `--dinh-kem`.
Không mở nền tảng nào, mọi dòng mã `THU-`, ghi chú tự gắn `[GIẢ LẬP]`.
1. `viec.py mau` (nếu chưa có dòng THU-) → `viec.py todo --loai anh --thu`.
2. Mỗi việc trong `lam`: `start <mã> --thu` → `xu_ly.py gia_lap v1.jpg --chu <mã>` → `done <mã> --thu --file "ket-qua\<mã>\v1.jpg" --preview v1.jpg --dinh-kem v1.jpg --note "..."`.
3. Nhờ người dùng chọn Đạt hoặc Làm lại trên bảng, chạy `todo` lần nữa để thấy bảng phản hồi. Thử `start` một dòng chưa duyệt: phải bị từ chối.

## Nguyên tắc
- **Nhiều người cùng làm:** chỉ làm việc mà `viec.py giu` báo `[OK]`. Việc người khác đang giữ thì không đụng, trừ khi người dùng xác nhận người đó đã dừng.
- `viec.py` quyết định việc nào được làm. Bị từ chối (mã 2) thì dừng, không sửa bảng hay script để vượt qua. Không tự điền cột DUYỆT LÀM và NGHIỆM THU.
- Không in `lark.txt`, `google.txt`. Không nhập mật khẩu, OTP, CAPTCHA.
- Chỉ dùng ảnh shop có quyền dùng. Ảnh có logo, watermark hãng khác hoặc mặt người thật không thuộc shop → `fail` và nêu lý do, không xoá dấu để dùng lại.
- Ảnh phải đúng sản phẩm thật: không đổi màu, kiểu dáng, số lượng, không thêm chi tiết không có.
