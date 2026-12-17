# Ước tính token

## Cách tính
Mỗi lần Claude gọi công cụ là một "lượt", và mỗi lượt đọc lại toàn bộ ngữ cảnh (hướng dẫn hệ thống, công cụ, lịch sử). Phần đọc lại phần lớn được cache nên rẻ:
- quy đổi ≈ input + cacheRead × 0,1 + cacheWrite × 2 + output × 5 (đơn vị: "token input tương đương")
- Thứ tốn nhất: số lượt × độ dài ngữ cảnh. Giảm lượt (gộp thao tác bằng browser_batch, đọc số bằng 1 lệnh javascript, ghi sheet bằng 1 lệnh API) là cách tiết kiệm chính. Screenshot tốn nhiều – tránh.

## Số đo thực tế (một phiên thiết lập + kiểm thử phần A, B)
75 lượt · cacheRead 15,7 triệu · cacheWrite 148 nghìn · output 68 nghìn · ≈ 2,2 triệu token quy đổi. 62% là phần hướng dẫn hệ thống đọc lại mỗi lượt (phiên dài nên ngữ cảnh lớn). Đây là chi phí **một lần** khi setup.

## Ước tính cho tác vụ hằng ngày (phiên mới, ngữ cảnh nhỏ ~50–60 nghìn token/lượt)
| Tác vụ | Số lượt | Quy đổi / lần (ước tính) |
|---|---|---|
| Chuẩn bị số liệu (đọc Shopee + ghi API) | ~12–20 | ~200–300 nghìn |
| Gửi báo cáo bằng Claude (bỏ được nếu dùng Task Scheduler: 0 token) | ~6–10 | ~120–200 nghìn |
| Đơn hoàn, mỗi lần (2 lần/ngày) | chưa đo | chưa đo – xem bằng explain-usage sau lần chạy đầu |
| Bot hỏi đáp | 0 | 0 |
| **Một ngày** (chưa tính đơn hoàn) | | **~0,3–0,5 triệu** |
| **Một tuần** (7 ngày + báo cáo tuần thứ Hai ~0,3 triệu) | | **~2,5–3,8 triệu** |
| Nhiều shop | | nhân theo số shop (gộp nhiều shop trong 1 tác vụ rẻ hơn vì dùng chung ngữ cảnh) |

## Quy ra % hạn mức ngày/tuần của người dùng
Anthropic không công bố hạn mức bằng số token; claude.ai → Settings → Usage chỉ hiện thanh % cho **phiên 5 giờ** và **tuần**. Claude không đăng nhập claude.ai thay người dùng, nên làm theo cách hiệu chỉnh:
1. Cuối phiên setup (đã biết lượng token quy đổi X của phiên, đo bằng skill explain-usage), nhờ người dùng đọc **% tuần** (W) và **% phiên** (S) trên trang Usage. Nếu trong tuần họ còn dùng Claude việc khác, hỏi thêm % tuần trước khi bắt đầu phiên setup để trừ ra.
2. 1% tuần ≈ X ÷ W token quy đổi. Mỗi ngày chạy tự động ≈ (token/ngày ÷ (X ÷ W))% tuần; × 7 cho cả tuần. Tương tự với % phiên 5 giờ (hai tác vụ sáng thường nằm chung một khung 5 giờ).
3. Sáng hôm sau, sau khi 2 tác vụ chạy xong, nhờ người dùng xem lại % tuần: phần tăng thêm (trừ việc khác họ đã làm) là % thật của một ngày → chốt con số, báo lại cho người dùng và ghi vào bảng trên.
Ví dụ: phiên setup 2,2 triệu, thanh tuần 20% → 1% ≈ 110 nghìn → một ngày 0,3–0,4 triệu ≈ 3–4% tuần, một tuần ≈ 20–25%.

Đây là ước tính, cần đối chiếu với số đo thật: sau 2–3 ngày chạy, mở phiên của tác vụ (lịch sử tác vụ hẹn giờ) và hỏi "phiên này tốn bao nhiêu token" (skill explain-usage), rồi cập nhật bảng trên. Mức trừ hạn mức thực tế tuỳ gói Claude của người dùng – xem trang Usage trong cài đặt claude.ai.
