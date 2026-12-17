# Cài đặt cho người không rành kỹ thuật (đọc đầu tiên)

Người dùng là nhân viên shop. Họ chỉ **dán link, bấm nút, đăng nhập**. Mọi việc khác Claude tự làm.

## Cách nói chuyện (bắt buộc)
- **Mỗi tin chỉ nhờ một việc**, 1–3 dòng, nói rõ bấm ở đâu. Họ làm xong → tự kiểm tra → mới sang việc sau.
- Mở đầu "Bước 2/5". Xong thì "✅ Xong bước 2".
- Không dùng từ: API, script, config, JSON, token, webhook, connector, deploy, trigger. Nói "kết nối", "mã bot", "lịch tự chạy".
- Đã có rồi thì bỏ qua, không hỏi lại. Kẹt → xin ảnh chụp màn hình, chỉ đúng nút.

## Câu hỏi đầu tiên (chỉ một câu, dùng câu hỏi chọn)
> Shop có **làm việc trên Lark**, và anh/chị (hoặc đồng nghiệp hỗ trợ được ngay) có **quyền quản trị Lark** không?

| Trả lời | Đi đường nào |
|---|---|
| Có dùng Lark **và** có quyền quản trị | **Đường Lark**: số liệu ở Lark Sheet, bot Lark nhắn trong Lark |
| Có Lark, **không** có quyền quản trị | **Đường Telegram**: số liệu ở Google Sheet, bot Telegram nhắn |
| Không dùng Lark | **Đường Telegram** |
| Không chắc | Nhờ mở `admin.larksuite.com`: vào được trang quản trị = có quyền; bị chặn = không. Vẫn không rõ → Đường Telegram |

Nói lại một dòng: "Vậy tôi cài bot Telegram cho mình nhé, báo cáo và đơn hoàn đầy đủ như bản Lark." Hai đường đều có **báo cáo chỉ số ngày**, **theo dõi đơn hoàn**, **hỏi đáp chỉ số và đơn hoàn**. Chỉ cài một đường cho một shop, không cài cả hai.

## Đường Telegram: 5 bước
Chi tiết phần Claude làm: `google-telegram.md`.
| Bước | Người dùng làm | Claude làm ngay sau đó |
|---|---|---|
| 1 | Bấm **Kết nối** trên thẻ Google Sheets, chọn tài khoản Google của shop | Hiện thẻ (`SearchMcpRegistry` "google sheets" → `SuggestConnectors`) |
| 2 | Cài tiện ích **Claude** cho Chrome/Edge, đăng nhập Claude, rồi đăng nhập **Kênh Người bán Shopee** | `list_connected_browsers`; đọc tên shop góc trên phải, hỏi: "Đúng shop <tên> không ạ?" |
| 3 | Trên điện thoại, mở Telegram, tìm **@BotFather** (có dấu tích xanh), gửi `/newbot`, đặt tên bot, đặt tên đăng nhập kết thúc bằng `bot` | Nhắc: mã bot như mật khẩu, **không gửi vào chat này** |
| 4 | Bấm link file mẫu → **Tạo bản sao** (Make a copy), **phóng to cửa sổ**, rồi bấm menu **🤖 Bot Shopee → Bật bot**, cho phép, dán mã bot | Gửi link "FILE MẪU" ở cuối `google-telegram.md`, xin lại link bản sao; điền tên shop, giờ gửi vào tab CÀI ĐẶT; kiểm ô "Trạng thái bot" |
| 5 | Trong tab CÀI ĐẶT bấm **Link cho quản lý** → **START**; thêm bot vào nhóm Telegram của shop nếu muốn cả nhóm nhận | Đọc số lần đầu, tạo lịch tự chạy, gửi thử |

## Đường Lark
Giữ nguyên quy trình trong `SKILL.md` (Bước 1 trở đi), nhưng vẫn theo cách nói chuyện ở trên. Thứ tự việc nhờ người dùng, mỗi tin một việc:
1. Link Lark Sheet của shop. 2. Cho phép một thư mục trên máy. 3. Cài tiện ích Claude, đăng nhập Shopee. 4. Tạo app Lark và bật quyền (`lark-setup.md`). 5. Tự dán App ID/App Secret vào `lark.txt`. 6. Cho phép `open.larksuite.com` trong cài đặt Claude. 7. Thêm bot vào file và nhóm. 8. Bot hỏi đáp: tài khoản Cloudflare (`lark-qa-bot.md`).
Người dùng thấy nhiều bước, muốn nhẹ hơn → nói thật: đường Telegram ít bước hơn, hỏi họ có muốn đổi không.

## Kết thúc cài đặt
Gửi đúng mấy dòng này:
> Từ giờ: **1.** Giữ máy tính và trình duyệt mở lúc <08:20> và <13:20>. **2.** Báo cáo tới lúc <09:00>, tin đơn hoàn tới sau mỗi lần đọc. **3.** Muốn hỏi gì cứ nhắn bot, vd "hôm qua bán được bao nhiêu", "đơn hoàn sắp hết hạn". **4.** Kho nhận hàng hoàn thì điền cột **Kho kiểm** trong tab Đơn hoàn.
