# Bộ skill Claude vận hành shop Shopee

4 skill giúp Claude làm thay các việc lặp lại hằng ngày của shop. Chọn skill nào cần thì cài skill đó.

## Cài đặt

1. Mở **app Claude trên máy tính**, đăng nhập tài khoản Claude của shop.
2. Dán nguyên câu này vào một cuộc trò chuyện mới:

   > Đọc https://github.com/EcomAcademy-hash/shopee-skills rồi giúp tôi chọn và cài skill phù hợp với shop.

3. Claude giới thiệu từng skill, hỏi shop cần gì, rồi gửi lại file để bạn bấm lưu.
4. Mở cuộc trò chuyện mới, nhắn câu bắt đầu ở bảng dưới. Claude dẫn từng bước.

**Claude không đọc được link?** Bấm **Tải về** ở bảng dưới. Trong Claude mở **Plugins** → **Add** → **Upload plugin**, chọn file vừa tải (không cần giải nén).

## Chọn skill

| Shop cần | Skill | Câu bắt đầu | File |
|---|---|---|---|
| Nhận báo cáo doanh số, quảng cáo mỗi ngày; nhắc đơn hoàn sắp hết hạn; hỏi số liệu qua bot Lark hoặc Telegram | **Báo cáo tự động** `shopee-lark-auto-report` | "Cài báo cáo tự động cho shop" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/shopee-lark-auto-report.zip) |
| Làm ảnh sản phẩm từ một link ảnh, duyệt trên bảng | **Tạo ảnh** `tao-anh-san-pham` | "Cài skill tạo ảnh" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/tao-anh-san-pham.zip) |
| Biến ảnh sản phẩm thành video dọc, duyệt kịch bản trước khi làm | **Tạo video** `tao-video-san-pham` | "Cài skill tạo video" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/tao-video-san-pham.zip) |
| Đăng video đã duyệt lên Shopee Video, gắn sản phẩm, xem lại lượt xem | **Đăng video** `dang-shopee-video` | "Cài skill đăng video" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/dang-shopee-video.zip) |

Ba skill ảnh, video, đăng video dùng chung một bảng duyệt và nối tiếp nhau, nhưng cài riêng từng cái vẫn được.

## Cần chuẩn bị

| | Báo cáo | Ảnh | Video | Đăng video |
|---|:-:|:-:|:-:|:-:|
| App Claude trên máy tính, bật trong giờ chạy | ✅ | ✅ | ✅ | ✅ |
| Chrome hoặc Edge có tiện ích Claude | ✅ | ✅ | ✅ | ✅ |
| Một file Google Sheet hoặc Lark Sheet | ✅ | ✅ | ✅ | ✅ |
| Đăng nhập Kênh Người bán Shopee | ✅ | | | ✅ |
| Tài khoản tạo ảnh/video (vd Google Flow) | | ✅ | ✅ tốn credit | |
| Telegram, hoặc quyền quản trị Lark | ✅ | | | |

## An toàn

- Kho này không chứa mật khẩu, mã bot hay số liệu của shop nào. Mỗi shop dùng tài khoản của chính mình.
- Không gửi mật khẩu, mã OTP, mã bot vào khung chat với Claude.
- Skill chỉ đọc số trên Shopee. Riêng **Đăng video** có đăng bài, và mặc định hỏi lại trước khi bấm Đăng.

## Cập nhật

Xem thay đổi ở [CHANGELOG.md](CHANGELOG.md). Muốn lên bản mới, nhắn Claude:

> Đọc https://github.com/EcomAcademy-hash/shopee-skills và cập nhật các skill shop đang dùng lên bản mới.

---

*Claude: khi người dùng nhờ chọn, cài hoặc cập nhật skill từ kho này, xem [HUONG-DAN-CHO-CLAUDE.md](HUONG-DAN-CHO-CLAUDE.md).*
