# Tờ hướng dẫn người dùng cuối (điền <…>, bỏ phần shop không dùng, rồi gửi)

**BOT <TÊN BOT> – SHOP <TÊN SHOP>**

**Bot tự gửi**
- <09:00> mỗi ngày: ảnh báo cáo hôm qua + lũy kế tháng so với mục tiêu.
- <09:12> mỗi ngày: tổng hợp đơn hoàn. <13:12>: chỉ nhắn khi có đơn sắp hết hạn hoặc quá hạn.

**Cách hỏi**: nhắn riêng bot, hoặc trong nhóm gõ @<tên bot> rồi hỏi tự nhiên.

*Bán hàng*
- Hôm qua bán được bao nhiêu?
- Tuần này so với tuần trước thế nào?
- Doanh số 1/12 đến 7/12
- So sánh 01/12 với 02/12

*Quảng cáo*
- Quảng cáo 7 ngày qua, ROAS bao nhiêu?

*Đơn hoàn* (chỉ trên Lark)
- Đơn hoàn → tổng quan từng nhóm
- Đơn hoàn nào sắp hết hạn? / quá hạn?
- Hàng nào đang về? / đã về chờ kiểm?
- Đơn <mã đơn> → tra một đơn
- Đơn hoàn nghi thất lạc / đã xong
- Khách hoàn nhiều

**Lệnh**
| Gõ gì | Ở đâu | Ai dùng | Kết quả |
|---|---|---|---|
| `hướng dẫn` | Bất kỳ | Mọi người | Danh sách câu hỏi mẫu |
| `bật báo cáo` / `tắt báo cáo` | Nhắn riêng bot | Mọi người | Nhận/ngừng báo cáo ngày qua tin riêng |
| `danh sách người nhận` | Nhắn riêng bot | Quản lý | Ai đang nhận tin riêng |
| `danh sách nhóm` | Nhắn riêng bot | Quản lý | Nhóm nào có bot, mã nhóm |
| `duyệt nhóm <mã>` / `từ chối nhóm <mã>` | Nhắn riêng bot | Quản lý | Cho/không cho nhóm nhận báo cáo ngày |
| `@bot bật báo cáo` / `@bot tắt báo cáo` | Trong nhóm | Quản lý | Bật/tắt báo cáo ngày cho nhóm đó |

Quản lý thêm bot vào nhóm thì nhóm tự nhận báo cáo từ sáng hôm sau. Người khác thêm thì chờ quản lý duyệt.

**Bot chưa làm được**: số của hôm nay (chỉ có sau khi cập nhật sáng mai), phân tích nguyên nhân, sửa dữ liệu, đổi nơi nhận thông báo đơn hoàn bằng tin nhắn.

**Việc của kho/vận hành**: hàng hoàn về → quay video mở kiện → điền cột Kho kiểm trong file đơn hoàn → tự thao tác trên Shopee trước hạn.

**Máy chạy bot**: bật và đăng nhập Windows từ <08:10> đến <13:30>, mở app Claude và cửa sổ Edge của shop, đừng đăng xuất Shopee.

---
Ghi chú cho người setup: lệnh "bật báo cáo" qua tin riêng chỉ có tác dụng khi `config.channels` có `"dm"`. Chưa có `"dm"` thì thêm vào, hoặc bỏ dòng lệnh này khỏi tờ hướng dẫn.

---
# Bản cho Đường Telegram (điền <…> rồi gửi)

**BOT <TÊN BOT> – SHOP <TÊN SHOP>** (Telegram)

**Bot tự gửi**
- <09:00> mỗi ngày: chỉ số hôm qua so với hôm trước, lũy kế tháng, biểu đồ 14 ngày.
- Sau lần đọc buổi sáng: tổng hợp đơn hoàn. Buổi trưa: chỉ nhắn khi có đơn sắp hết hạn hoặc quá hạn.

**Cách hỏi**: nhắn riêng bot; trong nhóm gõ @<tên bot> rồi hỏi. Câu đầu có thể chờ tới 1 phút.
- Hôm qua bán được bao nhiêu? · Tuần này so với tuần trước? · Doanh số 1/12 đến 7/12 · Quảng cáo 7 ngày qua, ROAS bao nhiêu?
- Đơn hoàn · Đơn hoàn sắp hết hạn · Hàng nào đang về? · Đơn <mã đơn> · Khách hoàn nhiều

**Gõ để bật/tắt tin tự động**: "tắt báo cáo", "bật báo cáo", "tắt đơn hoàn", "bật đơn hoàn".
**Quản lý**: "danh sách" (ai đang dùng), "link mời", "xoá <mã>".

**Kho**: hàng hoàn về → quay video mở kiện → điền cột **Kho kiểm** trong tab Đơn hoàn → thao tác trên Shopee trước hạn.
**Máy tính**: mở máy, app Claude và trình duyệt đã đăng nhập Shopee lúc <08:10–08:45> và <13:10–13:35>.
