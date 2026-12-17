---
name: "tao-video-san-pham"
description: Tạo video bán hàng dọc 9:16 từ ảnh sản phẩm theo bảng duyệt trên Lark Sheet hoặc Google Sheet. Claude chỉ làm dòng đã Duyệt và có Trần credit, xem video mẫu từ link, viết kịch bản đưa lên bảng duyệt trước rồi mới tạo, điều khiển nền tảng tạo video (Google Flow/Veo, Kling) qua Claude in Chrome, soát clip, ghép, thêm chữ mở đầu rồi gửi lại bảng để nghiệm thu. Dùng khi người dùng nói "tạo video", "làm video sản phẩm", "biến ảnh thành video", "video Shopee", "chạy bảng duyệt video", "làm video giống link này", "viết kịch bản video", "làm lại video", "kết nối Veo/Kling/Google Flow", "cài skill tạo video".
---

# Tạo video sản phẩm (ảnh đã duyệt → clip AI → video 9:16)

## Mở đầu: luôn hướng dẫn người dùng trước
**Chưa cài** (file Google Sheet chưa có tab CÀI ĐẶT ẢNH & VIDEO; Lark: không có thư mục chứa `viec.py` và `config.json`): gửi đoạn này, rồi dẫn từng bước theo `references/bat-dau-nhanh.md`:

> **Skill tạo video sản phẩm** biến ảnh sản phẩm thành video dọc 8–20 giây.
> **Cách dùng:** Thêm dòng Video (ghi mã ảnh đã Đạt, hoặc link ảnh; muốn giống video nào thì dán link video đó) → chọn **Duyệt** → tôi viết **kịch bản** → chọn **Đạt** → tôi mới tạo video.
> Tạo video tốn credit. Tôi chỉ dùng tới đúng **Trần credit** ghi trên dòng đó và không bao giờ mua thêm.
> Cài đặt khoảng 4 bước, chủ yếu là bấm nút và đăng nhập, tôi dẫn từng bước một. Bắt đầu nhé: anh/chị gửi tôi **link file Google Sheet hoặc Lark Sheet** của shop.

**Đã cài:** gửi 1 dòng "Đang đọc bảng duyệt…" rồi chạy luôn. Google Sheet: cần link file, chưa có thì hỏi link; `viec.py mo` đầu mỗi cuộc trò chuyện. Người dùng hỏi cách dùng → gửi lại phần Cách dùng ở trên.

## Cài đặt
Người dùng thường không rành kỹ thuật: làm đúng `references/bat-dau-nhanh.md` (mỗi tin một việc, không dùng từ kỹ thuật). Chi tiết cho Claude:
1. Bảng duyệt: link docs.google.com → làm **online** theo `references/lam-viec-online.md` và `references/google-bang-duyet.md`, không tạo thư mục trên máy. Link larksuite → `references/lark-bang-duyet.md`, cần một thư mục trên máy. Skill khác trong bộ đã cài → dùng lại, không hỏi lại.
2. Nền tảng video: `references/nen-tang-video.md`.
3. Máy chạy Claude cần `ffmpeg`; môi trường đám mây của Claude thường có sẵn (`which ffmpeg`).
4. Chạy thử giả lập → làm thật 1 video với trần nhỏ nhất → muốn tự chạy mỗi sáng thì `references/lich-hang-ngay.md`.

## Brand mới hoặc lỗi kết nối
- Đưa sang brand, tài khoản Google/Lark khác: `references/ban-giao-brand.md`.
- Bất kỳ lỗi nào khi đọc/ghi bảng: chạy `python3 viec.py chan-doan` trước, làm theo nguyên nhân, cách sửa, người làm mà lệnh in ra.

## Làm việc
Đọc và làm đúng `references/quy-trinh-video.md`.

## Chạy thử giả lập
**Google Sheet:** sau mỗi `start <mã> --thu` chạy `giu <mã> --thu` (dòng thử không phải chờ 30 giây). Bỏ `--preview`, `--dinh-kem`.
1. `viec.py mau` (nếu chưa có dòng THU-) → `viec.py todo --loai video --thu`. Dòng có nguồn `THU-A1` chỉ chạy khi THU-A1 đã Làm xong và được chọn **Đạt**.
2. Bước kịch bản: `start <mã> --thu` → viết `kb.txt` mẫu → `kich-ban <mã> --file kb.txt --credit 20 --thu`. Thử `credit <mã> --them 10 --thu` lúc này: phải bị từ chối. Nhờ người dùng chọn **Đạt**.
   Bước video: `start <mã> --thu` → `xu_ly.py gia_lap v1.mp4 --chu <mã>` → `credit <mã> --them 10 --thu` (số giả định) → `xu_ly.py khung v1.mp4 xem.jpg` → `done <mã> --thu --file "ket-qua\<mã>\v1.mp4" --preview xem.jpg --dinh-kem v1.mp4 --note "..."`.
3. Thử một dòng Video để trống Trần credit: phải ra "Thiếu thông tin".

## Nguyên tắc
- **Không tạo clip khi kịch bản chưa được duyệt**, kể cả khi người dùng vội: đưa kịch bản lên trước.
- **Nhiều người cùng làm:** chỉ làm việc mà `viec.py giu` báo `[OK]`. Việc người khác đang giữ thì không đụng, trừ khi người dùng xác nhận người đó đã dừng.
- `viec.py` quyết định việc nào được làm. Bị từ chối (mã 2) thì dừng, không sửa bảng hay script để vượt qua. Không tự điền DUYỆT LÀM, NGHIỆM THU, Trần credit.
- **Cộng credit ngay sau mỗi lần bấm tạo**, kể cả clip hỏng. Clip kế tiếp làm vượt trần thì không bấm.
- Không mua credit, nâng gói, nhập thẻ. Không nhập mật khẩu, OTP, CAPTCHA. Không in `lark.txt`, `google.txt`.
- Không dùng mặt người thật, nhạc, hình, logo của bên khác khi shop không có quyền.
- Video phải đúng sản phẩm thật. Video do AI tạo phải bật nhãn AI khi đăng.
