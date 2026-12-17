# Phần B: gửi báo cáo ngày bằng Windows Task Scheduler (không cần Claude)

Vì sao dùng cách này: đúng giờ hơn, không tốn token, vẫn gửi được khi app Claude đóng. Claude chỉ cần chạy trước đó để có số (phần A).

`scripts/gui-bao-cao/` đặt trong thư mục bot, cạnh `lark_report.py` và `config.json`:
| File | Dùng để |
|---|---|
| `gui_bao_cao.py` | Dựng ảnh + gửi theo `config.channels`, ghi trạng thái từng nơi nhận |
| `kiem_tra_may.bat` | Cài `requests`, `pillow` và kiểm tra máy, chỉ đọc → `ket_qua_kiem_tra.txt` |
| `thu_nghiem.bat` | 25 tình huống giả lập + tạo ảnh hôm qua + 1 tin thử cho riêng quản lý → `ket_qua_thu.txt` |
| `bat_lich.bat` / `tat_lich.bat` | Bật/tắt lịch → `ket_qua_lich.txt` |
| `gui_bu.bat` | Gửi bù, nơi đã nhận không bị gửi lại |
| `HUONG_DAN.txt` | Tờ hướng dẫn để lại trên máy |

## Cách hoạt động
- Giờ lấy từ `config.send_time`. Thiếu số: chờ tối đa 30 phút, vẫn thiếu → không gửi, báo quản lý ô nào thiếu.
- Mỗi nơi nhận có trạng thái `ok` / `loi` (chắc chắn chưa gửi → thử lại 1 lần) / `khong_ro` (có thể đã gửi → **không bao giờ** tự gửi lại). Nhờ vậy máy tắt giữa chừng cũng không gửi trùng.
- Máy bật muộn thì chạy bù; quá 3 tiếng sau giờ gửi chỉ báo quản lý.
- Luôn nhắn riêng `manager_open_id` kết quả sau mỗi lần chạy.
- Không có file `DA_DUYET.txt` thì không gửi gì.

## Cài đặt (từng bước, người dùng bấm, Claude đọc kết quả qua `device_stage_files`)
1. Python trên máy: `winget install -e --id Python.Python.3.13` (người dùng tự cài, bản cho người dùng hiện tại).
2. Config đủ: `channels`, `send_time`, `manager_open_id`; có webhook thì `lark.txt` có `WEBHOOK`.
3. Người dùng bấm đúp `kiem_tra_may.bat` → Claude đọc `ket_qua_kiem_tra.txt`, mọi dòng phải `[OK]`.
4. Người dùng bấm `thu_nghiem.bat` → 25/25 đạt, có ảnh, có dòng "Sẽ gửi tới: …" đúng số nơi nhận, quản lý nhận tin thử. Claude xem ảnh trong `thu\`.
5. Đang có tác vụ Claude gửi báo cáo (mục 2 `task-templates.md`) → tắt trước để không gửi trùng.
6. Người dùng xác nhận rõ cho gửi thật → tạo `DA_DUYET.txt`, dòng đầu là ngày đầu tiên được gửi `dd/mm/yyyy`. Claude không tự tạo file này khi chưa có xác nhận.
7. Người dùng bấm `bat_lich.bat` → `ket_qua_lich.txt` có `[OK] Da BAT lich` và "Lan toi" đúng ngày giờ. Lịch bắt đầu từ **ngày mai**.
8. Sáng hôm sau đọc `log\<ngày>.log` và `trang_thai\<ngày báo cáo>.json`: mỗi nơi chỉ gửi 1 lần, không có `khong_ro`.

## Lưu ý
- Máy phải bật và **đã đăng nhập Windows**.
- Đổi `send_time` → bấm lại `bat_lich.bat`.
- Muốn quay về tác vụ Claude: `tat_lich.bat` trước, rồi mới bật tác vụ Claude.
- Máy Mac: chưa có bản đặt lịch riêng → dùng tác vụ Claude.
