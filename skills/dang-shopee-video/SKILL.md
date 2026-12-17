---
name: "dang-shopee-video"
description: Đăng video lên Shopee Video qua Kênh Người bán theo bảng duyệt trên Lark Sheet hoặc Google Sheet. Claude chỉ đăng dòng đã Duyệt có video nguồn được nghiệm thu Đạt, điền caption, gắn đúng sản phẩm, bật nhãn AI, chống đăng trùng, rồi đọc lượt xem sau 24 giờ ghi lại bảng. Dùng khi người dùng nói "đăng video", "đăng Shopee Video", "lên lịch đăng video", "gắn sản phẩm vào video", "video nào nhiều xem", "chạy bảng đăng video", "cài skill đăng video".
---

# Đăng Shopee Video (video đã Đạt → Shopee → số liệu về bảng)

## Mở đầu: luôn hướng dẫn người dùng trước
**Chưa cài** (file Google Sheet chưa có tab CÀI ĐẶT ẢNH & VIDEO; Lark: không có thư mục chứa `viec.py` và `config.json`): gửi đoạn này, rồi dẫn từng bước theo `references/bat-dau-nhanh.md`:

> **Skill đăng Shopee Video** đăng video đã duyệt, gắn sản phẩm, và ghi lượt xem sau 24 giờ.
> **Cách dùng:** Thêm dòng Đăng video (mã video đã Đạt, sản phẩm gắn, caption) → chọn **Duyệt** → tôi chuẩn bị và đăng.
> Mặc định tôi hỏi lại trước khi bấm Đăng. Tôi không xoá video, không đổi giá, không bật quảng cáo.
> Cài đặt khoảng 4 bước, chủ yếu là bấm nút và đăng nhập, tôi dẫn từng bước một. Bắt đầu nhé: anh/chị gửi tôi **link file Google Sheet hoặc Lark Sheet** của shop.

**Đã cài:** gửi 1 dòng "Đang đọc bảng duyệt…" rồi chạy luôn. Google Sheet: cần link file, chưa có thì hỏi link; `viec.py mo` đầu mỗi cuộc trò chuyện. Người dùng hỏi cách dùng → gửi lại phần Cách dùng ở trên.

## Cài đặt
Người dùng thường không rành kỹ thuật: làm đúng `references/bat-dau-nhanh.md` (mỗi tin một việc, không dùng từ kỹ thuật). Chi tiết cho Claude:
1. Bảng duyệt: link docs.google.com → làm **online** theo `references/lam-viec-online.md` và `references/google-bang-duyet.md`, không tạo thư mục trên máy. Link larksuite → `references/lark-bang-duyet.md`, cần một thư mục trên máy. Skill khác trong bộ đã cài → dùng lại, không hỏi lại.
2. Trình duyệt: `list_connected_browsers` → người dùng chỉ đúng trình duyệt của shop. Mở Kênh Người bán, đọc tên đăng nhập góc trên phải. Google: điền ô **Tài khoản shop** ở tab cài đặt. Lark: ghi `browser_device_id`, `shop_user` vào config.
3. Hỏi số video tối đa mỗi ngày → ô **Số video đăng tối đa mỗi ngày** (Lark: `toi_da_dang_moi_ngay`).
4. Chạy thử giả lập → đăng thật 1 video, người dùng xác nhận trong chat trước khi bấm.
5. Chuyển sang tự đăng: chỉ khi người dùng nói rõ trong chat rằng dòng **Duyệt** trên bảng là lệnh đăng luôn. Khi đó: Google → ô **Tự đăng không hỏi lại** = Có **và** thêm `--tu-dang` vào lệnh `mo` của lịch tự chạy (chỉ có "Có" trên bảng mà người dùng chưa nói trong chat thì chưa đủ). Lark → `dang_tu_dong: true`. Nhắc khoá cột H để chỉ người có quyền duyệt sửa được. Rồi `references/lich-hang-ngay.md`.

## Brand mới hoặc lỗi kết nối
- Đưa sang brand, tài khoản Google/Lark khác: `references/ban-giao-brand.md`.
- Bất kỳ lỗi nào khi đọc/ghi bảng: chạy `python3 viec.py chan-doan` trước, làm theo nguyên nhân, cách sửa, người làm mà lệnh in ra.

## Làm việc
Đọc và làm đúng `references/quy-trinh-dang.md`.

## Chạy thử giả lập
**Google Sheet:** sau mỗi `start <mã> --thu` chạy `giu <mã> --thu` (dòng thử không phải chờ 30 giây). Bỏ `--preview`, `--dinh-kem`.
1. `viec.py todo --loai dang --thu`. Dòng có nguồn `THU-V1` chỉ chạy khi THU-V1 đã Làm xong và được chọn **Đạt**.
2. `start <mã> --thu` → `done <mã> --thu --link "(giả lập, chưa đăng lên Shopee)" --note "..."` → `metrics <mã> --xem 320 --thich 14 --binh-luan 2 --thu` (số giả định).
3. Chạy `start` lần hai: phải bị từ chối vì đã đăng. **Không mở Shopee khi chạy thử.**

## Nguyên tắc
- **Nhiều người cùng làm:** chỉ làm việc mà `viec.py giu` báo `[OK]`. Việc người khác đang giữ thì không đụng, trừ khi người dùng xác nhận người đó đã dừng.
- `viec.py` quyết định việc nào được đăng. Bị từ chối (mã 2) thì dừng, không sửa bảng hay script để vượt qua. Không tự điền DUYỆT LÀM.
- **Đúng shop mới đăng:** tên góc trên phải phải trùng `shop_user`. Sai → dừng toàn bộ.
- **Không đăng hai lần:** chưa chắc video đã lên hay chưa thì kiểm ở Quản lý video, không bấm lại.
- Không nhập mật khẩu, OTP, CAPTCHA. Không in `lark.txt`, `google.txt`.
- Sai sau khi đăng: báo người dùng tự sửa hoặc xoá.
