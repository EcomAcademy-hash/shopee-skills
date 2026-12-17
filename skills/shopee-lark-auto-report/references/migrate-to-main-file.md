# Chuyển từ file thử sang file chính (file nhân sự đang làm việc với nhãn hàng)

Luôn thử trên bản nhân bản trước; chuyển khi đã chạy ổn. Chỉ đọc file chính cho tới khi người dùng đồng ý phương án. Không mở tab có thể chứa tài khoản/mật khẩu (vd "TÀI KHOẢN SHOP").

## 1. Khảo sát (chỉ đọc)
- `GET /wiki/v2/spaces/get_node?token=<wiki>` → obj_token; `GET /sheets/v3/spreadsheets/<token>/sheets/query` → danh sách tab (tên CHÍNH XÁC, kể cả dấu cách thừa ở cuối, vd "Báo cáo doanh số tuần ").
- Đọc tab báo cáo ngày/tuần với `valueRenderOption=Formula` để biết ô nào nhập tay, ô nào công thức, hàng nào thiếu so với mẫu.
- So số nhân sự đã nhập với file thử; khi lệch, ưu tiên số file chính (đã chốt với nhãn hàng) và báo người dùng.
- Báo người dùng: khác biệt + phương án; nhắc nhân sự không gõ đè lên ô công thức sau khi chuyển.

## 2. Thực hiện (sau khi người dùng đồng ý) – POST /sheets/v2/spreadsheets/<token>/sheets_batch_update
1. Sao lưu: `{"copySheet":{"source":{"sheetId":"<tab ngày>"},"destination":{"title":"Bản lưu - ... (dd-mm)"}}}`.
2. Thêm tab "Dữ liệu thô": `{"addSheet":{"properties":{"title":"Dữ liệu thô","index":N}}}`; tab mới chỉ ~200 hàng → thêm hàng `POST .../dimension_range {"dimension":{"sheetId":..,"majorDimension":"ROWS","length":300}}`. Ghi tiêu đề (hoặc `lark_report.py init`) + số các ngày đã có (ngày bằng công thức `=DATE(y,m,d)`).
   Định dạng `PUT .../style`: ngày chỉ nhận `yyyy/MM/dd` (`dd/MM/yyyy` lỗi 90204); số `#,##0`; % `0.00%`; tỉ lệ `#,##0.00` (`0.00` lỗi 90204); phạm vi vượt số hàng → lỗi 90202.
3. Tab ngày: mỗi ô số = `=IFERROR(VLOOKUP(DATE(Y,M,COLUMN()-1),'Dữ liệu thô'!$A:$L,<cột>,FALSE),"")`; tỉ lệ bọc `IFERROR(...,"")`; "Thực đạt" = `SUM(B4:AF4)` (đủ 31 ngày – mẫu cũ thiếu AF). Đọc giá trị trước/sau và so từng ô – phải trùng.
4. Tab tuần (nếu có): đổi tên tab tham chiếu cho đúng tên file chính; tỷ lệ chuyển đổi = đơn hàng / **lượt truy cập** (mẫu cũ chia lượt nhấp – sai); bọc IFERROR các tỉ lệ. **Chỉ ghi đúng các cột tuần** – tab có thể còn bảng cũ ở cột khác (đã gặp cột O–T): xác định cột từ hàng tiêu đề tuần + phạm vi bảng, không lấy mọi ô có chữ ở hàng 3.
5. Chuyển hệ thống: `config.json` (`wiki_token`, `sheet_id` = id tab "Dữ liệu thô" mới) trên máy người dùng; `wrangler.toml` `[vars]` WIKI_TOKEN/SHEET_ID → `wrangler deploy`. Tác vụ hẹn giờ đọc config nên không cần sửa (tác vụ cũ còn trỏ file thử thì đã tắt).
6. Kiểm thử: `check`; `read` ngày đã có; `write` lại đúng số đang có (không đổi dữ liệu); `send --no-send` ngày đã có và ngày chưa có (phải mã 2); hỏi bot `/ask` → số trùng file chính.
