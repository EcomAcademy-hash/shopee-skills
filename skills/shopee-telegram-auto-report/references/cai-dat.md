# Cài đặt và vận hành (dành cho Claude)

## Cách chạy
```
Shopee ──(Claude đọc qua trình duyệt, 08:20 và 13:20)──► tab "NHẬP (Claude)"
      ──(bot trong file tự kiểm, tính, ghi)──► các tab số liệu + đơn hoàn ──► Telegram
Người dùng hỏi Telegram ──► bot đọc các tab và trả lời (0 token Claude, máy tắt vẫn trả lời)
```
- Bot là mã Apps Script nằm trong chính file (`scripts/Bot.gs`). Không cần Cloudflare, không cần thư mục trên máy, không cần mở mạng cho Claude, Claude không bao giờ thấy mã bot.
- Claude chỉ chép chuỗi đọc được. Sai shop, sai ngày, chép thiếu một ký tự → bot từ chối, không ghi.
- Bot xem tin mỗi phút: câu đầu chờ tối đa khoảng 1 phút, câu tiếp theo gần như ngay. Đêm (23:00–06:00) 5 phút một lần.

| Tab | Ai ghi |
|---|---|
| CÀI ĐẶT | Người dùng/Claude: tên shop, tài khoản shop, giờ gửi, mục tiêu tháng, ngày bắt đầu. Bot: link, trạng thái |
| Dữ liệu thô | Bot (mỗi ngày 1 hàng, 11 chỉ số, tỷ lệ chuyển đổi ghi theo %, vd 3,88) |
| Đơn hoàn | Bot; riêng cột M–P kho điền |
| Tóm tắt đơn hoàn, Khách hoàn nhiều, Mẫu khiếu nại | Bot |
| NHẬP (Claude), đang ẩn | Claude ghi chuỗi, bot xoá sau khi xử lý |

## Claude làm từng bước
**Bước 3–4 – chuẩn bị file và bật bot**
- **Có file mẫu** (dòng "FILE MẪU" cuối trang này có link): mở link `…/copy` trong trình duyệt của shop (trình duyệt đó phải đang đăng nhập đúng tài khoản Google đã kết nối ở bước 1), người dùng bấm **Tạo bản sao** là file có sẵn bot. Tự lấy địa chỉ file mới từ tab đó; không đọc được mới xin link. Đọc thử bằng kết nối Google Sheets: không mở được → hai tài khoản Google khác nhau, nhờ kết nối lại đúng tài khoản.
- **Chưa có file mẫu, hoặc shop muốn dùng file đang có:** gửi `Bot.gs` dưới dạng `Bot.txt` bằng SendUserFile, rồi nhờ từng việc: (a) mở Bot.txt, Ctrl+A, Ctrl+C; (b) trong file Google Sheet: **Tiện ích mở rộng → Apps Script**, bấm vào khung chữ, Ctrl+A, Ctrl+V, Ctrl+S; (c) quay lại file, tải lại trang (F5), chờ khoảng 10 giây thấy menu **🤖 Bot Shopee**. Bot chỉ thêm tab mới, không đụng tab cũ; tab cũ trùng tên với bảng trên → đổi tên tab cũ trước.
- Nhờ bấm **🤖 Bot Shopee → Bật bot**. Lần đầu Google hỏi quyền: chọn tài khoản → nếu hiện "Google chưa xác minh ứng dụng này" thì **Nâng cao → Đi tới … (không an toàn)** → **Cho phép**. Giải thích: bot là của chính shop, chạy trong file của shop; quyền gồm file này, kết nối ra ngoài (tới Telegram) và lịch tự chạy. Cho phép xong phải **bấm Bật bot lần nữa** rồi mới hiện ô dán mã. Claude không bấm cho phép thay, không xin mã bot.
- Các tab vừa có → Claude điền tab CÀI ĐẶT: B2 tên shop, B3 tài khoản shop (đúng chữ ở góc trên phải Kênh Người bán), B4 giờ gửi, B5 mục tiêu tháng, B6 ngày bắt đầu ghi số (nên là ngày 1 tháng này; bot đọc tối đa 10 ngày/lượt; điền xong chờ tối đa 5 phút để B6 của tab NHẬP cập nhật danh sách ngày). B8, B9 là link riêng: không chép ra chat.
- B10 phải là "✅ Đang chạy… (bản 1.2.0)". Không có số bản, hoặc thấp hơn `PHIEN_BAN` trong `scripts/Bot.gs` → file mẫu chưa cập nhật: làm mục "Cập nhật mã bot" bên dưới rồi mới đi tiếp.

**Cập nhật mã bot (shop đang chạy bản cũ)**: gửi `Bot.txt` và làm đúng việc (a), (b) ở trên, tải lại trang, bấm **Bật bot** → hỏi dùng mã khác thì chọn **Không**. Số liệu, người dùng, mã bot giữ nguyên. Sau đó tạo lại nội dung tác vụ bằng `tao_tac_vu.py` và cập nhật lịch đang chạy.

**Bước 5 – chạy thật**
1. Người dùng bấm link quản lý (B8) → START → bot chào "Bạn là quản lý".
2. `python3 scripts/tao_tac_vu.py --shop … --user … --sheet … --browser …` in ra nội dung tác vụ. Làm theo chính nội dung đó một lần ngay trong cuộc trò chuyện: Phần 1 chỉ ngày hôm qua, rồi Phần 2. B7 và B4 báo OK. Cho người dùng đối chiếu doanh số hôm qua và 3 đơn hoàn với Shopee.
3. Menu **Gửi thử cho quản lý** → người dùng xác nhận nhận được. Nhờ hỏi bot 3 câu: một câu bán hàng, một câu quảng cáo, "đơn hoàn".
4. `list_triggers`, hỏi trong nhóm đã có ai đặt lịch cho file này chưa, rồi `create_trigger`: tên "<máy> – <Shop>: đọc số và đơn hoàn Shopee", `CRON_TZ=Asia/Saigon 20 8,13 * * *`, `requires_local_device: true`, không cần `folders`, `notifications {push:true}`, prompt = nội dung ở mục 2 nguyên văn. Giờ sáng phải sau giờ mở máy ≥ 10 phút và trước giờ gửi báo cáo ≥ 30 phút. Hỏi người dùng đồng ý trước khi tạo; xem `derived_state.permission_mode`: không phải `auto` → nhờ người dùng mở cài đặt của lịch, bật tự động duyệt, nếu không lịch sẽ đứng chờ.
5. `fire_trigger` một lần, B4/B7 có giờ mới = đạt.

## Bot gửi gì
- **Báo cáo ngày** (giờ ở B4): 11 chỉ số + ROAS + CTR so với hôm trước, lũy kế tháng so với mục tiêu, kèm biểu đồ 14 ngày. Shopee còn hiện "-" ở huỷ/hoàn → ghi tạm 0, vẫn gửi, kèm dòng "Hủy/hoàn ngày … đang chờ Shopee cập nhật (số tạm tính)"; bot tự xếp ngày đó vào lượt đọc của các hôm sau (tối đa 7 ngày). Thiếu số → **không gửi nhóm**, chỉ báo quản lý một lần; đủ số (trước 21:00) là tự gửi. Không gửi trùng.
- **Đơn hoàn**: sau lượt sáng nhắn tổng hợp; lượt trưa chỉ nhắn khi có đơn sắp hết hạn hoặc quá hạn. Ý nghĩa từng nhóm: `don-hoan.md`.
- **11:00 chưa có dữ liệu đơn hoàn hôm nay** → báo quản lý kiểm máy.
- **Hỏi đáp**: cùng quy tắc hiểu câu hỏi với bot Lark, không có phần AI đoán câu lạ → câu lạ thì bot đưa danh sách câu mẫu.

## Quyền xem
- Chỉ người/nhóm đã duyệt mới xem được. Link quản lý dùng một lần. Link mời: ai có link đều vào được, lộ thì bấm menu **Đổi link mời**.
- Người lạ nhắn → quản lý nhận nút Duyệt/Từ chối. Quản lý thêm bot vào nhóm → nhóm nhận tin luôn.
- Gõ "tắt báo cáo"/"bật báo cáo", "tắt đơn hoàn"/"bật đơn hoàn" (trong nhóm: chỉ quản lý). Quản lý gõ "danh sách", "link mời", "xoá <mã>".
- Telegram không hiện đủ tên khách (ho***a); tên đầy đủ chỉ có trong file. File có tên khách và link mời → chỉ chia sẻ cho người trong shop, không đặt "ai có link cũng xem được".

## Lỗi thường gặp
| Thấy gì | Làm gì |
|---|---|
| Không có menu 🤖 Bot Shopee | Cửa sổ hẹp thì menu bị ẩn: phóng to cửa sổ. Tải lại trang, chờ 10 giây. Vẫn không: mã chưa dán/chưa lưu. Mở trên máy tính, điện thoại không có menu này |
| B10 "Mã bot Telegram không đúng" | @BotFather → `/mybots` → chọn bot → **API Token**, rồi Bật bot và dán lại |
| Bot không trả lời | Chờ 1–2 phút. Xem B10. Vẫn không → Bật bot lại (không mất người dùng). Trong nhóm phải gõ @tên_bot |
| Một bot cài ở hai file | Hai file giành tin của nhau. Mỗi file một bot riêng |
| B7/B4 "SAI SHOP hoặc sai chuỗi" | B3 khác tên ở góc Kênh Người bán, hoặc trình duyệt đang mở shop khác |
| B7 "không đúng ngày" / "không đọc được số" | Trang chưa tải xong: đọc lại. Lặp lại nhiều ngày: Shopee đổi giao diện → `shopee-doc-so.md`, sửa JS trong tác vụ |
| Chuỗi nằm yên trong tab NHẬP quá 4 phút | Bot đang tắt hoặc hết hạn mức chạy trong ngày của Google: Bật bot lại; nếu chuỗi vẫn nằm yên thì chờ sang hôm sau |
| Google báo mail "Summary of failures" | Đọc nội dung lỗi; thường là Telegram/Google gián đoạn vài phút, lượt sau tự chạy lại |
| Mất quyền quản lý (đổi người) | Menu **Tạo lại link quản lý** |

## Mức độ đã kiểm chứng (17/12/2026)
- **Đã thử trên máy giả lập**, so với bản Lark đang chạy thật: phân loại 6.000 đơn hoàn giả trùng 100%; bảng, tóm tắt, khách hoàn nhiều và nội dung tin đơn hoàn trùng; báo cáo ngày trùng số với bản Lark trên số thật; 34 câu hỏi trả lời trùng. Chặn đúng: sai shop, sai ngày, chuỗi thiếu, gửi trùng, người lạ, nhân viên bấm duyệt.
- **Đã chạy thật (17/12/2026, một shop):** tạo bản sao từ file mẫu, Bật bot, đọc Shopee → bot kiểm và ghi số 1 ngày đúng 11/11 chỉ số, 29 đơn hoàn vào bảng đúng nhóm. Lượt rảnh 1,5–2,5 giây (có lượt 4,5 giây), ước khoảng 40 phút/ngày, dưới hạn mức 90 phút của tài khoản Google thường.
- **26/12/2026, bản 1.2.0:** thêm quy tắc "-" ở huỷ/hoàn (đang chạy thật ở bản Lark của một shop từ 22/12). Bản trong Bot.gs đã thử giả lập, chưa chạy thật trên Google.
- **Chưa chạy thật:** tác vụ hẹn giờ bản này và chạy liên tục nhiều ngày. Lần cài đầu phải đi hết Bước 5 và theo dõi 3 ngày.

FILE MẪU: https://docs.google.com/spreadsheets/d/1aeotl32bRk8vRPJ15kAf09C9vDZPr437sqEb-TpVzKY/copy
(Link mở bị từ chối hoặc file mẫu đã xoá → dùng cách dán Bot.gs ở trên. `scripts/Bot.gs` là bản gốc: sửa Bot.gs thì phải cập nhật lại file mẫu.)
