# Trình duyệt đọc Shopee: Edge + tiện ích Claude in Chrome

Phần A và C đọc Shopee trong một **cửa sổ Edge riêng của shop** qua tiện ích Claude in Chrome (công cụ `mcp__claude-in-chrome__*`). Tác vụ KHÔNG dùng trình duyệt tích hợp của app Claude.

## Người dùng làm (Claude hướng dẫn từng bước, không bấm thay)
1. Edge → tạo **profile riêng** cho shop (vd "Edge <Shop>") để không lẫn tài khoản cá nhân.
2. Trong profile đó, cài tiện ích **Claude** từ Chrome Web Store (Edge hỏi "cho phép tiện ích từ cửa hàng khác" → Cho phép). Mở tiện ích, đăng nhập đúng tài khoản Claude đang tạo tác vụ.
3. Mở `https://banhang.shopee.vn`, **tự đăng nhập** shop (mật khẩu/OTP do người dùng gõ).
4. Giữ cửa sổ Edge này mở (có thể thu nhỏ) trong khung giờ chạy các tác vụ; máy không ngủ.

## Claude kiểm tra
- ToolSearch `select:mcp__claude-in-chrome__list_connected_browsers,mcp__claude-in-chrome__select_browser,mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__browser_batch,mcp__claude-in-chrome__tabs_close_mcp` → `tabs_context_mcp(createIfEmpty:true)` có tabId.
- Chạy thử 1 ngày: `shop_daily.py todo --date <ngày đã có số>` → browser_batch 4 bước → `save --dry-run` khớp sheet.
- Lần đầu tiện ích có thể hỏi quyền cho trang `banhang.shopee.vn` → người dùng bấm cho phép (chọn cho phép luôn với trang này để tác vụ chạy khi vắng người).

## Khoá đúng trình duyệt (bắt buộc)
Máy có thể mở nhiều trình duyệt của nhiều shop; đã từng có lần ghi nhầm số shop khác.
1. Chỉ mở cửa sổ Edge của shop, gọi `list_connected_browsers` → lấy `deviceId`, `select_browser`, mở Seller Centre, xác nhận góc trên đúng tên đăng nhập shop.
2. Ghi vào `config.json`: `browser_device_id` và `shop_user`. Dán `deviceId` vào prompt các tác vụ.
3. Tên hiển thị "Browser N" có thể đổi, luôn chọn theo `deviceId`. Cài lại tiện ích hoặc đổi profile → `deviceId` đổi, phải lấy lại.

## Lưu ý
- Nhiều máy/nhiều người: tiện ích phải đăng nhập đúng tài khoản Claude sở hữu tác vụ.
- Nếu Shopee đăng xuất (thường sau đổi mật khẩu/đăng nhập nơi khác) → thông báo "đòi đăng nhập"; người dùng đăng nhập lại trong đúng cửa sổ này.
