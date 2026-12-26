# Bộ skill Claude vận hành shop Shopee

5 skill giúp Claude làm thay các việc lặp lại hằng ngày của shop. Chọn skill nào cần thì cài skill đó.

## Cài đặt

1. Mở **app Claude trên máy tính**, đăng nhập tài khoản Claude của shop.
2. Dán nguyên câu này vào một cuộc trò chuyện mới:

   > Đọc https://github.com/EcomAcademy-hash/shopee-skills rồi giúp tôi chọn và cài skill phù hợp với shop.

3. Claude giới thiệu từng skill, hỏi shop cần gì, rồi gửi lại file để bạn bấm lưu.
4. Claude cài đặt tiếp ngay tại đó. Bạn chỉ đăng nhập và bấm đồng ý khi được nhờ. Lần sau muốn dùng, nhắn câu bắt đầu ở bảng dưới.

**Claude không đọc được link?** Bấm **Tải về** ở bảng dưới. Trong Claude mở **Plugins** → **Add** → **Upload plugin**, chọn file vừa tải (không cần giải nén).

## Chọn skill

| Shop cần | Skill | Câu bắt đầu | File |
|---|---|---|---|
| Báo cáo doanh số, quảng cáo, đơn hoàn mỗi ngày qua **Telegram**, số liệu ở Google Sheet | **Báo cáo Telegram** `shopee-telegram-auto-report` | "Cài báo cáo tự động, shop dùng Google Sheet" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/shopee-telegram-auto-report.zip) |
| Báo cáo như trên nhưng trong **Lark**, có ảnh tuần/tháng | **Báo cáo Lark** `shopee-lark-auto-report` | "Cài báo cáo Lark cho shop" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/shopee-lark-auto-report.zip) |
| Làm ảnh sản phẩm từ một link ảnh, duyệt trên bảng | **Tạo ảnh** `tao-anh-san-pham` | "Cài skill tạo ảnh" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/tao-anh-san-pham.zip) |
| Biến ảnh sản phẩm thành video dọc, duyệt kịch bản trước khi làm | **Tạo video** `tao-video-san-pham` | "Cài skill tạo video" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/tao-video-san-pham.zip) |
| Đăng video đã duyệt lên Shopee Video, gắn sản phẩm, xem lại lượt xem | **Đăng video** `dang-shopee-video` | "Cài skill đăng video" | [Tải về](https://github.com/EcomAcademy-hash/shopee-skills/raw/main/tai-ve/dang-shopee-video.zip) |

**Báo cáo:** chọn một trong hai. Không có quyền quản trị Lark thì chọn bản Telegram.
**Ảnh, video, đăng video:** dùng chung một bảng duyệt và nối tiếp nhau, nhưng cài riêng từng cái vẫn được.

## Cần chuẩn bị

| | Báo cáo Telegram | Báo cáo Lark | Ảnh | Video | Đăng video |
|---|:-:|:-:|:-:|:-:|:-:|
| Bảng làm việc | Google Sheet | Lark Sheet | Google Sheet hoặc Lark Sheet | như Ảnh | như Ảnh |
| Cài script lên máy | Không | **Có, một máy cố định** | Không (Lark: có) | Không (Lark: có) | Không (Lark: có) |
| Nhiều tài khoản cùng làm | Được | Không | Được (Google Sheet) | Được (Google Sheet) | Được (Google Sheet) |
| Đăng nhập Kênh Người bán Shopee | ✅ | ✅ | | | ✅ |
| Tài khoản tạo ảnh/video (vd Google Flow) | | | ✅ | ✅ tốn credit | |
| Quyền quản trị Lark | | ✅ | | | |

Skill nào cũng cần app Claude trên máy tính và Chrome hoặc Edge có tiện ích Claude, **mở vào lúc Claude làm việc**. Với Google Sheet, máy nào cũng được, không cố định.

## Nhiều người cùng làm một shop (Google Sheet)

1. Mỗi người cài cùng skill, cùng phiên bản.
2. Chia sẻ file Google Sheet và thư mục Drive kết quả cho mọi người, quyền **Người chỉnh sửa**.
3. Mỗi người gửi Claude của mình link file rồi nhắn "chạy bảng duyệt". Cột **Người đang làm** cho biết ai đang giữ việc để không làm trùng.
4. Lịch tự chạy chỉ đặt ở **một** tài khoản.

## An toàn

- Kho này không chứa mật khẩu, mã bot hay số liệu của shop nào. Mỗi shop dùng tài khoản của chính mình.
- Không gửi mật khẩu, mã OTP, mã bot vào khung chat với Claude.
- Skill chỉ đọc số trên Shopee. Riêng **Đăng video** có đăng bài, và mặc định hỏi lại trước khi bấm Đăng.

## Cập nhật

Xem thay đổi ở [CHANGELOG.md](CHANGELOG.md). Muốn lên bản mới, nhắn Claude:

> Đọc https://github.com/EcomAcademy-hash/shopee-skills và cập nhật các skill shop đang dùng lên bản mới.

---

*Claude: khi người dùng nhờ chọn, cài hoặc cập nhật skill từ kho này, xem [HUONG-DAN-CHO-CLAUDE.md](HUONG-DAN-CHO-CLAUDE.md).*
