# Cài đặt cho người không rành kỹ thuật (đọc đầu tiên)

Người dùng là nhân viên shop. Họ chỉ **dán link, bấm nút, đăng nhập**. Mọi việc khác Claude tự làm.

## Cách nói chuyện (bắt buộc)
- **Mỗi tin chỉ nhờ một việc**, 1–3 dòng, nói rõ bấm ở đâu. Họ làm xong → tự kiểm tra → mới sang việc sau.
- Mở đầu "Bước 2/5". Xong thì "✅ Xong bước 2".
- Không dùng từ: API, script, config, JSON, token, webhook, connector, deploy, trigger. Nói "kết nối", "mã bot", "lịch tự chạy".
- Đã có rồi thì bỏ qua, không hỏi lại. Kẹt → xin ảnh chụp màn hình, chỉ đúng nút.

## Câu hỏi đầu tiên (chỉ một câu)
> Shop tên gì, và tài khoản Google nào sẽ giữ file báo cáo ạ?

## 5 bước cài
Chi tiết phần Claude làm: `cai-dat.md`.
| Bước | Người dùng làm | Claude làm ngay sau đó |
|---|---|---|
| 1 | Bấm **Kết nối** trên thẻ Google Sheets, chọn tài khoản Google của shop | Hiện thẻ (`SearchMcpRegistry` "google sheets" → `SuggestConnectors`) |
| 2 | Cài tiện ích **Claude** cho Chrome/Edge, đăng nhập Claude, rồi đăng nhập **Kênh Người bán Shopee** | `list_connected_browsers`; đọc tên shop góc trên phải, hỏi: "Đúng shop <tên> không ạ?" |
| 3 | Trên điện thoại, mở Telegram, tìm **@BotFather** (có dấu tích xanh), gửi `/newbot`, đặt tên bot, đặt tên đăng nhập kết thúc bằng `bot` | Nhắc: mã bot như mật khẩu, **không gửi vào chat này** |
| 4 | Bấm link file mẫu → **Tạo bản sao** (Make a copy), **phóng to cửa sổ**, rồi bấm menu **🤖 Bot Shopee → Bật bot**, cho phép, dán mã bot | Gửi link "FILE MẪU" ở cuối `cai-dat.md`, xin lại link bản sao; điền tên shop, giờ gửi vào tab CÀI ĐẶT; kiểm ô "Trạng thái bot" |
| 5 | Trong tab CÀI ĐẶT bấm **Link cho quản lý** → **START**; thêm bot vào nhóm Telegram của shop nếu muốn cả nhóm nhận | Đọc số lần đầu, tạo lịch tự chạy, gửi thử |

## Kết thúc cài đặt
Gửi đúng mấy dòng này:
> Từ giờ: **1.** Giữ máy tính và trình duyệt mở lúc <08:20> và <13:20>. **2.** Báo cáo tới lúc <09:00>, tin đơn hoàn tới sau mỗi lần đọc. **3.** Muốn hỏi gì cứ nhắn bot, vd "hôm qua bán được bao nhiêu", "đơn hoàn sắp hết hạn". **4.** Kho nhận hàng hoàn thì điền cột **Kho kiểm** trong tab Đơn hoàn.
