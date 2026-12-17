# Lịch sử phiên bản

## v1.1.0 (17/12/2026)

**Ảnh, video, đăng video: làm online trên Google Sheet**
- Không cần thư mục hay script trên máy. Cài đặt shop nằm ở tab **CÀI ĐẶT ẢNH & VIDEO**, kết quả nằm ở thư mục Google Drive chung.
- Nhiều tài khoản Claude cùng làm một shop: thêm cột **Người đang làm**, giữ việc có xác nhận, nhận tiếp việc dở của người khác khi được đồng ý.
- Vẫn cần bấm cho phép Claude **đọc** thư mục Tải về của máy đang dùng, để lấy ảnh/video vừa tải từ Google Flow.
- Lark Sheet chạy như cũ, vẫn cần thư mục trên máy.

**Báo cáo: tách làm hai skill**
- `shopee-lark-auto-report`: chỉ còn bản Lark, cách chạy không đổi.
- `shopee-telegram-auto-report` (mới): Google Sheet + bot Telegram, không cài script lên máy.

**Đã kiểm chứng:** chạy thật trên file Google Sheet và thư mục Drive thử (tạo tab cài đặt, nâng cấp bảng cũ, giữ việc, tải ảnh/video lên và lấy về); giả lập 39 tình huống, gồm hai tài khoản tranh một việc. **Chưa chạy thật:** hai tài khoản Claude khác nhau cùng lúc, lịch tự chạy bản online.

**Shop đang dùng cần làm**
- Bảng ảnh/video trên Google Sheet từ bản cũ: cài bản mới rồi nhắn Claude "nâng cấp bảng ảnh video" kèm link file. Dữ liệu cũ giữ nguyên.
- Bảng trên Lark, báo cáo Lark: không phải làm gì, đang chạy thế nào cứ để vậy.
- Đang dùng bản Telegram: cài thêm `shopee-telegram-auto-report`. Bot và lịch đang chạy không bị ảnh hưởng.

## v1.0.0 (17/12/2026)

Bản đầu tiên đưa lên kho.

| Skill | Có gì | Đã kiểm chứng tới đâu |
|---|---|---|
| `shopee-lark-auto-report` | Báo cáo chỉ số ngày, theo dõi đơn hoàn, bot hỏi đáp; chọn bot Lark hoặc bot Telegram | Đường Lark chạy thật hằng ngày ở 1 shop. Đường Telegram đã chạy thật ở 1 shop, riêng lịch tự chạy chưa |
| `tao-anh-san-pham` | Tạo ảnh theo bảng duyệt Google Sheet hoặc Lark Sheet | Xem phần chạy thử giả lập trong skill, làm thật 1 ảnh trước |
| `tao-video-san-pham` | Duyệt kịch bản trước, có trần credit, làm theo video mẫu | Xem phần chạy thử giả lập trong skill, làm thật 1 video trước |
| `dang-shopee-video` | Đăng video đã duyệt, gắn sản phẩm, ghi lượt xem sau 24 giờ | Xem phần chạy thử giả lập trong skill, đăng thật 1 video trước |

**Shop đang dùng cần làm:** shop đã cài bot Lark trước 17/12/2026 nhờ Claude cập nhật lại bot hỏi đáp, vì cách tính tỷ lệ chuyển đổi nhiều ngày đã được sửa.
