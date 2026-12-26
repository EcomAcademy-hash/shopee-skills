# Nâng cấp shop đã cài bản skill trước

Đang chạy ổn thì không bắt buộc đổi. Sao lưu thư mục bot trước, làm ngoài giờ gửi.

| Bản cũ | Bản này |
|---|---|
| `kuu_daily.py` | `shop_daily.py`, bắt buộc `config.shop_user` |
| `--dm` gửi `report_email` | `--dm` gửi người tự nhắn bot "bật báo cáo"; quản lý luôn được báo kết quả qua `manager_open_id` |
| Tác vụ Claude gửi 9:00 | Task Scheduler (`gui-bao-cao/`), tác vụ Claude làm dự phòng |
| Không có đơn hoàn | `don_hoan.py` + mục `returns` trong config |
| Đơn hoàn dùng `don-hoan/don_hoan_config.json` | Chuyển `spreadsheet_token`, `sheets`, `url`, `notify_chats`, `notify_manager` vào `config.returns`; `manager_open_id`, `shop_user` ra ngoài |
| Bot chỉ hỏi bán hàng | Thêm đơn hoàn + lệnh bật/tắt tin riêng |

Thứ tự: cập nhật config → chép script mới (giữ file cũ) → `todo`, `notify --dry-run`, `send --no-send` phải ra đúng như bản cũ → đổi prompt tác vụ (người dùng duyệt trên máy) → deploy bot → theo dõi 3 ngày rồi mới bỏ file cũ.
Shop đang có bảng đơn hoàn thì KHÔNG cần `init`. Bot đang có phần riêng (vd công cụ MCP, quản lý công việc) thì ghép tay, đừng deploy đè.

## Lên bản 1.2.0 (26/12/2026)
Thay `shop_daily.py`, `lark_report.py` trong thư mục bot, rồi cập nhật nội dung tác vụ cập nhật số theo `task-templates.md` mục 1. `config.json`, `lark.txt` giữ nguyên.
