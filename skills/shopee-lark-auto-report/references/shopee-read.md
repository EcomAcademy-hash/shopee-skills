# Đọc số liệu Shopee Seller Centre

**Tác vụ hằng ngày không làm tay theo file này:** `shop_daily.py todo` sinh sẵn 4 bước (navigate + javascript cho trang Tổng quan và trang Quảng cáo), chạy bằng MỘT `browser_batch` trong cửa sổ Edge của shop (Claude in Chrome, xem `browser-edge-setup.md`), rồi `shop_daily.py save` tự tính và kiểm tra. File này ghi lại cách đọc đã kiểm chứng – dùng khi kiểm thử, khi Shopee đổi giao diện cần sửa `shop_daily.py`, hoặc khi đọc tay khẩn cấp.

Shop phải đăng nhập sẵn trong trình duyệt đang dùng. Bị đòi đăng nhập/OTP → báo người dùng tự đăng nhập, **không bao giờ tự nhập mật khẩu**.

Tiết kiệm token: đọc số bằng `javascript_tool` trả về chuỗi ngắn, gộp thao tác vào `browser_batch`, hạn chế screenshot (scale 0.3–0.5 nếu bắt buộc). **Không** dùng `read_network_requests` (đầu ra rất dài, body thường không đọc được).

## 1. Số liệu shop (đã kiểm chứng khớp 100% với file xuất)

1. `preview_start` / `navigate` tới `https://banhang.shopee.vn/datacenter/overview`, chờ 4 giây.
2. `find "Khung Thời Gian"` → click ref → `find "Hôm qua"` → click ref (chọn ref có tên đúng bằng "Hôm qua", không phải "so với … hôm qua").
   - Ngày khác: hover "Theo ngày" rồi bấm ngày trên lịch. Tuần: "Theo tuần". Tháng: "Theo tháng".
3. **BẮT BUỘC** "Loại Đơn Hàng" = "Đơn hàng đã đặt" (mặc định có thể là "Đơn đã xác nhận" → số sai). Nếu chuỗi đọc ở bước 4 chưa có "Đơn hàng đã đặt": `find "Đơn đã xác nhận"` → click ref đầu → javascript:
   `[...document.querySelectorAll('li,div,span')].find(e=>e.children.length===0&&e.textContent.trim()==='Đơn hàng đã đặt').click()`
4. Chờ 3 giây rồi javascript:
   ```js
   const t=document.body.innerText; const i=t.indexOf('Khung Thời Gian');
   t.slice(i,t.indexOf('Biểu đồ',i)).replace(/\n+/g,' | ')
   ```
   Kiểm tra chuỗi có đúng ngày (vd `02-12-2026 (GMT+07)`) và `Đơn hàng đã đặt`.
5. Lấy: Doanh số, Đơn hàng, Đơn đã hủy, Tỷ lệ chuyển đổi đơn hàng, Lượt truy cập, Lượt nhấp vào sản phẩm, Doanh số đơn hủy, Đơn đã hoàn trả / hoàn tiền, Doanh số các đơn Trả hàng/Hoàn tiền.

## 2. Quảng cáo (Dịch vụ Hiển thị)

1. Tính F = Unix timestamp 00:00 ngày đầu (giờ VN), T = 23:59:59 ngày cuối:
   `python3 -c "from datetime import datetime,timezone,timedelta as d; F=int(datetime(2026,12,2,tzinfo=timezone(d(hours=7))).timestamp()); print(F, F+86399)"`
   (một ngày: T = F + 86399; tuần: T = F + 7*86400 − 1)
2. `navigate` tới
   `https://banhang.shopee.vn/portal/marketing/pas/index?from=<F>&to=<T>&type=new_cpc_homepage&group=custom&view_mode=classic`
3. **Chờ đến khi số tổng hiện ra** (trang tải chậm; chờ cứng 6 giây là KHÔNG đủ – khi chưa tải xong, đoạn sau "Thêm chỉ số" là danh sách chiến dịch con, đọc sẽ ra số sai). Dùng javascript tự chờ:
   ```js
   await (async()=>{let s='';for(let k=0;k<25;k++){const t=document.body.innerText;const i=t.indexOf('Thêm chỉ số');s=i<0?'':t.slice(i,i+400).replace(/\n+/g,' | ');if(s.startsWith('Thêm chỉ số | Số lượt xem'))return s;await new Promise(r=>setTimeout(r,1000));}return 'CHƯA TẢI XONG: '+s.slice(0,120)})()
   ```
   Kiểm tra đoạn trước đó có đúng ngày (`dd/mm - dd/mm (GMT+7)`).
4. Lấy: Số lượt xem, Số lượt click, Doanh Số, Chi phí Dịch vụ Hiển thị.

### Giới hạn đã biết
- "Số lượt xem" trang hiển thị **rút gọn** (vd `22.9k` trong khi file xuất là số đầy đủ). Không có tooltip/thuộc tính chứa số đầy đủ. Ghi `22900` và ghi chú "làm tròn" trong báo cáo cho người dùng; nếu người dùng cần số chính xác → dùng nút "Tải dữ liệu" tải file xuất Quảng cáo (cần người dùng cho phép tải file, lưu vào thư mục tải xuống họ chọn).
- "Chi phí Dịch vụ Hiển thị" trên trang có thể lệch vài đồng so với file xuất. Chấp nhận.

## 3. Tính số

- DS sau trừ hoàn huỷ = Doanh số − Doanh số đơn hủy − Doanh số các đơn Trả hàng/Hoàn tiền
- Đơn sau trừ hoàn huỷ = Đơn hàng − Đơn đã hủy − Đơn đã hoàn trả / hoàn tiền
- Số dạng `₫1.234.567` → 1234567; `2,51%` → 2.51 (truyền cho `lark_report.py write` theo đơn vị %).

JSON cho lệnh ghi:
```json
{"revenue":1000000,"net_revenue":900000,"orders":10,"net_orders":9,"cr":2.5,"visits":380,"clicks":400,"ads_revenue":800000,"ads_cost":120000,"ads_views":22900,"ads_clicks":250}
```
- Cả hai chuỗi SHOP/ADS có dấu `TK:<shop_user>|` ở đầu do script tự thêm khi trang đúng shop. Không gõ tay dấu này.
