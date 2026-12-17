# Phần C: theo dõi đơn hoàn

Claude đọc trang Trả hàng/Hoàn tiền/Hủy của Shopee (chỉ đọc), ghi vào một Lark Sheet riêng, bot nhắn nhóm đơn nào cần làm gì, hạn khi nào. Người dùng tự thao tác trên Shopee.

## Cài đặt
1. Người dùng tạo một Lark Sheet **trống, riêng** (tên vd "Theo dõi đơn hoàn – <Shop>"), cho bot quyền sửa (`lark-setup.md` mục B). File có tên khách hàng: chỉ chia sẻ cho người cần xem.
2. Điền `config.returns`: `wiki_token` (hoặc `spreadsheet_token`), `url` là link file.
3. `python3 don_hoan.py init` → tạo 4 tab (Tóm tắt, Đơn hoàn, Khách hoàn nhiều, Mẫu khiếu nại), tiêu đề, danh sách chọn "Kho kiểm", rồi ghi mã file/mã tab vào `config.json`. **Chép `config.json` mới về máy.** Chạy lại không ghi đè tab đã có nội dung.
   Lệnh này mới thử giả lập: sau khi chạy phải mở file xem đủ 4 tab, cột M có danh sách chọn Đủ/Thiếu/Sai/Hỏng/Kiện rỗng. Lark báo lỗi ở bước nào thì sửa đúng bước đó, không xoá file của người dùng.
4. Chọn nơi nhận thông báo (mục dưới).
5. Chạy tay lần đầu theo prompt mục 3 trong `task-templates.md`, so 3–5 đơn với Shopee, `notify --dry-run` xem nội dung. Đúng rồi mới tạo tác vụ.
6. Có bot hỏi đáp: chép 4 biến `RETURNS_…` do `init` in ra vào `wrangler.toml`, deploy lại, đặt `returns.qa_bot: true`.

## Nơi nhận thông báo
Bot phải ở trong nhóm. Lấy `chat_id` bằng `lark_report.py check`.
```json
"notify_chats": [{"id": "oc_…", "name": "Tên nhóm"}],
"notify_manager": false
```
- Chỉ nhắn riêng quản lý: `notify_chats: []`, `notify_manager: true` (nên dùng tuần đầu để duyệt nội dung).
- Đổi nơi nhận là sửa `config.json` trên máy, rồi chạy `notify --dry-run` xem dòng "Sẽ gửi tới". **Chưa có lệnh chat nào để đổi**: lệnh "bật/tắt báo cáo" chỉ áp dụng cho báo cáo ngày.
- Nhóm ngoài tổ chức không nhận được, và không nên vì có tên khách hàng.

## Ý nghĩa các nhóm
| Nhóm | Nghĩa |
|---|---|
| 🔴 Sắp hết hạn | Còn từ 48 giờ trở xuống để thao tác trên Shopee |
| ❗ Quá hạn, cần kiểm lại | Nút xử lý đã mất sau hạn, kiểm tay rồi ghi cột Kết quả |
| 🟣 Cần phản hồi | Khiếu nại/cung cấp bằng chứng nếu không đồng ý |
| 🔵 Kho báo lỗi, đòi bồi thường | Kho chọn Thiếu/Sai/Hỏng/Kiện rỗng |
| 🟢 Kho báo đủ, chờ xác nhận | Bấm "Nhận hàng trong tình trạng tốt" trên Shopee |
| 🟠 Đã về, chờ kiểm | Kiểm hàng, quay video mở kiện |
| ⚫ Nghi thất lạc | Quá `lost_days` ngày không cập nhật hoặc Shopee báo thất lạc |
| 🟡 Đang về · ⏳ Chờ Shopee xử lý · ✅ Xong | Chỉ theo dõi |

Kho/vận hành điền 4 cột M–P (Kho kiểm, Ngày kiểm, Ghi chú kho, Kết quả). Các cột khác do script ghi, không gõ tay. Kết quả kho điền sẽ đổi việc cần làm ở lần đọc kế tiếp.

## An toàn dữ liệu
- Chuỗi đọc về có tên shop, số đơn từng tab và mã kiểm tra; sai một thứ là `[KHÔNG HỢP LỆ]`, không ghi.
- Đơn rời danh sách chờ được tra lại từng mã (tối đa 25 đơn/lần); chưa tra được thì giữ nguyên nhóm cũ, không tự coi là xong.
- Trên khoảng 60 đơn chờ, cách đọc trang tốn nhiều lượt → cân nhắc dùng file xuất.
- Shopee đổi giao diện → `LOI_TRANG` hoặc sai số lượng: sửa `don_hoan_read.js`, không tắt bước kiểm tra.
