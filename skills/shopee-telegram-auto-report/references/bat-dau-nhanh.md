# Cài đặt cho người không rành kỹ thuật (đọc đầu tiên)

Người dùng là nhân viên shop. Họ chỉ **bấm nút, đăng nhập, bấm đồng ý**. Mọi việc khác Claude tự làm.

## Cách nói chuyện (bắt buộc)
- **Mỗi tin chỉ nhờ một việc**, 1–3 dòng, nói rõ bấm ở đâu. Họ làm xong → tự kiểm tra → mới sang việc sau.
- Mở đầu "Bước 2/5". Xong thì "✅ Xong bước 2".
- Không dùng từ: API, script, config, JSON, token, webhook, connector, deploy, trigger. Nói "kết nối", "mã bot", "lịch tự chạy".
- Đã có rồi thì bỏ qua, không hỏi lại. Kẹt → xin ảnh chụp màn hình, chỉ đúng nút.
- Không hỏi thứ tự đọc được: tên shop và tài khoản shop đọc trên Kênh Người bán; giờ gửi mặc định 09:00; mục tiêu tháng để trống, hỏi sau khi chạy ổn.

## Câu hỏi đầu tiên (chỉ một câu, dùng câu hỏi chọn)
> Shop có đang làm việc trên Lark không ạ?

| Trả lời | Làm gì |
|---|---|
| Không dùng Lark | Cài tiếp bằng skill này: số liệu ở Google Sheet, báo cáo gửi qua Telegram. Không nhắc tới Lark nữa |
| Có dùng Lark | Hỏi thêm: "Có ai vào được trang quản trị Lark (admin.larksuite.com) không ạ?" Có → nói một câu: bản Lark nhiều bước hơn và chạy trên một máy cố định; họ vẫn muốn báo cáo trong Lark thì dùng skill `shopee-lark-auto-report`. Không có, hoặc muốn nhẹ hơn → cài tiếp bằng skill này |
| Không chắc | Cài tiếp bằng skill này |

Người dùng đã nói rõ từ đầu (đưa link Google Sheet, nói dùng Telegram, nói không có Lark) → không hỏi câu này.

## 5 bước cài
Chi tiết phần Claude làm: `cai-dat.md`.
| Bước | Người dùng làm | Claude tự làm |
|---|---|---|
| 1 | Bấm **Kết nối** trên thẻ Google Sheets, chọn tài khoản Google của shop | Hiện thẻ (`SearchMcpRegistry` "google sheets" → `SuggestConnectors`) |
| 2 | Cài tiện ích **Claude** cho Chrome/Edge, đăng nhập Claude, rồi đăng nhập **Kênh Người bán Shopee** | `list_connected_browsers`; mở sẵn trang Kênh Người bán; đọc tên shop góc trên phải, hỏi: "Đúng shop <tên> không ạ?" |
| 3 | Bấm **Tạo bản sao** (Make a copy) trên trang Claude vừa mở | Mở link "FILE MẪU" (cuối `cai-dat.md`) trong trình duyệt của shop; sau khi họ bấm, tự đọc địa chỉ file mới trên thanh địa chỉ, không bắt họ gửi lại link |
| 4 | Trên điện thoại, mở https://t.me/BotFather, gửi `/newbot`, đặt tên bot, đặt tên đăng nhập kết thúc bằng `bot`, copy mã bot. Rồi trong file: **phóng to cửa sổ** → menu **🤖 Bot Shopee → Bật bot** → cho phép → bấm **Bật bot** lần nữa → dán mã bot | Nhắc: mã bot như mật khẩu, **không gửi vào chat này**. Tách thành từng tin. Bot tự tạo đủ các tab; Claude điền tab CÀI ĐẶT, kiểm ô "Trạng thái bot" |
| 5 | Trong tab CÀI ĐẶT bấm **Link cho quản lý** → **START**; thêm bot vào nhóm Telegram của shop nếu muốn cả nhóm nhận; bấm đồng ý tạo lịch tự chạy | Đọc số lần đầu, tạo lịch tự chạy, gửi thử |

## Người dùng phải tự bấm (Claude không được làm thay)
| Quyền | Bấm ở đâu | Để làm gì |
|---|---|---|
| Google Sheets | Thẻ **Kết nối** → chọn tài khoản → **Cho phép** | Claude ghi số vào file |
| Tiện ích Claude vào trang Shopee | Khi tiện ích hỏi quyền ở `banhang.shopee.vn` → chọn **luôn cho phép** | Lịch tự chạy đọc được số khi không có người ngồi máy |
| Bot trong file | "Google chưa xác minh ứng dụng này" → **Nâng cao → Đi tới … → Cho phép** | Bot chạy trong file của chính shop, gửi tin Telegram, tự chạy theo giờ |
| Mã bot | Tự dán vào ô của menu Bật bot | Nối bot Telegram |
| Quản lý bot | Link cho quản lý → **START** | Nhận báo cáo, duyệt người xem |
| Lịch tự chạy | Bấm đồng ý khi Claude hỏi; lịch báo "chờ duyệt" thì mở cài đặt của lịch → bật tự động duyệt | Chạy 08:20 và 13:20 mà không hỏi lại |
| Đăng nhập, OTP, CAPTCHA | Người dùng tự làm trên trang | |

## Kết thúc cài đặt
Gửi đúng mấy dòng này:
> Từ giờ: **1.** Giữ máy tính, app Claude và trình duyệt mở lúc <08:20> và <13:20>. **2.** Báo cáo tới lúc <09:00>, tin đơn hoàn tới sau mỗi lần đọc. **3.** Muốn hỏi gì cứ nhắn bot, vd "hôm qua bán được bao nhiêu", "đơn hoàn sắp hết hạn". **4.** Kho nhận hàng hoàn thì điền cột **Kho kiểm** trong tab Đơn hoàn.
