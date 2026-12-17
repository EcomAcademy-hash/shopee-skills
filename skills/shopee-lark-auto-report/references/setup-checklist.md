# Bảng thành phần cần có

Cột "Claude tự làm?": **Tự động** = Claude làm hết · **Bán tự động** = Claude chuẩn bị/mở trang, người dùng bấm 1 lần · **Thủ công** = người dùng tự làm theo hướng dẫn (tài khoản, mật khẩu, bí mật, cài đặt chỉ chủ tài khoản đổi được).

| # | Thành phần | Dùng để | Claude tự làm? | Kiểm tra bằng |
|---|---|---|---|---|
| 1 | App Claude Desktop trên máy làm việc, mở và online | Truy cập file trên máy, tác vụ gắn máy | Thủ công (tải ở claude.ai/download) | gọi `get_device_info` / `device_list_dir` thành công |
| 2 | Liên kết cuộc trò chuyện với máy + quyền thư mục bot (vd `Documents\<shop>-bot`) | Lưu script, config, bí mật trên máy người dùng | Bán tự động (`device_request_folder_access`, người dùng bấm Cho phép) | `device_list_dir` thư mục đó |
| 3 | Cho phép domain `open.larksuite.com` | Claude gọi Lark API | Thủ công (claude.ai → Settings → Capabilities; gói Team: admin) | curl token endpoint ra 200 |
| 4 | Lark Custom App + Bot + quyền + phát hành | Đọc/ghi sheet, gửi tin | Thủ công, có hướng dẫn (references/lark-setup.md mục A) | `lark_report.py check` dòng 1 OK |
| 5 | `lark.txt` (APP_ID, APP_SECRET, WEBHOOK, WEBHOOK_SECRET) | Bí mật | Thủ công – Claude tạo file mẫu, người dùng tự điền, KHÔNG dán vào chat | `check` OK, webhook "đã có" |
| 6 | Bot được thêm vào wiki space / file báo cáo | Đọc/ghi sheet | Thủ công (mục B) | `check` dòng 2–3 OK |
| 7 | Tab dữ liệu thô đúng mẫu cột A–L | Chỗ ghi số | Tự động nếu tab trống (ghi hàng tiêu đề qua API, cần đồng ý); có dữ liệu thì chỉ kiểm tra | `check` in đúng 12 tiêu đề |
| 8 | Nhóm thử nội bộ có bot | Kiểm thử, nhận bản sao | Thủ công (mục C) | `check` liệt kê nhóm |
| 9 | (Chỉ khi gửi nhóm **ngoài** tổ chức) Custom Bot (webhook) | Gửi báo cáo cho khách | Thủ công, phải dùng Lark bản máy tính (mục D) | gửi thử 1 tin |
| 10 | Cửa sổ **Edge riêng của shop** + tiện ích Claude in Chrome, đã đăng nhập Shopee (KHÔNG dùng trình duyệt tích hợp) | Đọc số liệu | Thủ công, có hướng dẫn (`browser-edge-setup.md`); người dùng tự đăng nhập/OTP | `tabs_context_mcp` có tab; `save --dry-run` khớp |
| 11 | Script + `config.json` trong thư mục bot (có thư mục con `gui-bao-cao`) | Công cụ chạy | Tự động (`device_commit_files`) | `device_list_dir` |
| 12 | Thư viện Python `requests`, `pillow` (môi trường của Claude) | Chạy script | Tự động (pip) | `python3 -c "import requests, PIL"` |
| 13 | Python trên máy Windows | Phần B gửi báo cáo bằng Task Scheduler | Thủ công: `winget install -e --id Python.Python.3.13` (Claude không cài phần mềm lên máy người dùng) | `kiem_tra_may.bat` toàn `[OK]` |
| 14 | Tác vụ Claude: cập nhật số, đơn hoàn (+ gửi báo cáo nếu không dùng Task Scheduler), model **Opus** | Chạy tự động | Tự động (`create_trigger`); đổi model sau khi tạo: người dùng làm trong app | `list_triggers` (model, `bound_device`, `folders`) |
| 15 | Chế độ tự duyệt của tác vụ | Chạy khi không có người | Thường tự bật; nếu không: người dùng bật "Automatically approve" trong cài đặt tác vụ | `permission_mode` = auto |
| 16 | App Claude trên điện thoại (cho phép thông báo) và/hoặc email thông báo | Nhận kết quả mỗi sáng | Thủ công; email bật lúc tạo tác vụ hoặc trong cài đặt tác vụ | Người dùng xác nhận nhận thông báo "TEST" |
| 17 | (Tuỳ chọn) Tài khoản Cloudflare + API token, `cloudflare.txt` | Bot hỏi đáp 24/7 miễn phí | Thủ công, có hướng dẫn (lark-qa-bot.md) | `GET /user/tokens/verify` |
| 18 | (Tuỳ chọn) Bot Telegram từ @BotFather, domain `api.telegram.org` | Gửi khách ngoài tổ chức + hỏi đáp | Thủ công ~3 phút; Claude deploy + webhook | `getMe`, `getWebhookInfo` |
| 19 | Lịch Windows gửi báo cáo + `DA_DUYET.txt` | Gửi đúng giờ, không cần Claude | Bán tự động: Claude chuẩn bị, người dùng xác nhận và bấm `bat_lich.bat` | `ket_qua_lich.txt` |
| 20 | `browser_device_id`, `shop_user`, `manager_open_id` trong config | Chống nhầm shop, báo kết quả cho quản lý | Tự động, người dùng xác nhận đúng shop | `shop_daily.py todo`, `kiem_tra_may.bat` |
| 21 | (Tuỳ chọn) Lark Sheet trống riêng cho đơn hoàn + nhóm nhận thông báo | Phần C | Người dùng tạo file, cho bot quyền sửa; Claude chạy `don_hoan.py init` | Đủ 4 tab, `notify --dry-run` đúng nhóm |

Máy phải **bật, mở app Claude Desktop và cửa sổ Edge của shop** trong khung giờ chạy (từ giờ cập nhật số đến sau lần đọc đơn hoàn cuối ~15 phút); phần gửi báo cáo chỉ cần máy bật và đã đăng nhập Windows. Ngoài giờ đó tắt máy bình thường.
