# Kết nối nền tảng tạo ảnh

Claude điều khiển nền tảng trên trình duyệt của người dùng qua tiện ích **Claude in Chrome** (chạy được trên Chrome và Edge). Không cần API, không cần đưa mật khẩu.

## Người dùng làm một lần
1. Cài tiện ích **Claude** từ Chrome Web Store, đăng nhập cùng tài khoản Claude đang dùng.
2. Trong chính cửa sổ đó, tự đăng nhập **một** nền tảng:
   - **Google Flow** (khuyên dùng): flow.google.com (địa chỉ cũ labs.google/flow tự chuyển sang), bằng tài khoản Google. Có cả tạo ảnh lẫn tạo video nên dùng chung được với skill video.
   - **ChatGPT**: chatgpt.com.
3. Lần đầu tiện ích hỏi quyền cho trang nền tảng và trang nguồn ảnh → cho phép luôn để chạy được khi vắng người.
4. Đọc điều khoản của nền tảng về dùng thương mại và điều khiển tự động; gói miễn phí có thể bị giới hạn.

Claude kiểm tra: `list_connected_browsers` → người dùng chỉ đúng trình duyệt → ghi `browser_device_id`; mở nền tảng xem đã đăng nhập chưa. Chưa thì dừng, nhờ người dùng tự đăng nhập.

## Google Flow: các bước đã chạy thật (17/12/2026)
1. **New project** → biểu tượng bánh răng trong khung chat (Agent settings) → Image defaults: model mới nhất, tỉ lệ **1:1**, **x1**, 2k.
2. Bấm vào ảnh đại diện góc phải để xem credit. Lần chạy thật: 2 lần tạo ảnh không trừ credit (gói Plus). Vẫn kiểm trước và sau.
3. **Nạp ảnh:** nút + trong khung lệnh → Upload media. Trang không có sẵn ô chọn file, bấm thẳng sẽ bật hộp thoại Windows. Trước khi bấm, chạy JS để giữ ô đó lại trên trang:
   `window.__oc=HTMLInputElement.prototype.click;HTMLInputElement.prototype.click=function(){if(this.type==='file'){this.id='claude-file';this.setAttribute('aria-label','claude file input');if(!this.isConnected)document.body.append(this);this.style.cssText='position:fixed;left:0;top:0;width:200px;height:30px;z-index:99999;display:block';return}return window.__oc.call(this)}`
   → bấm Upload media → `find` "claude file input" → `file_upload` → trả lại: `document.querySelector('#claude-file').style.display='none';HTMLInputElement.prototype.click=window.__oc`.
4. Hộp **Rights to use this image** (xác nhận có quyền dùng ảnh): **hỏi người dùng** rồi mới bấm I agree. Tác vụ tự động gặp hộp này → `fail`, nhờ người dùng bấm.
5. Thêm từng ảnh: + → chọn ảnh → Add to prompt. Viết lệnh **trên một dòng** (xuống dòng có thể gửi luôn), nói rõ ảnh nào là sản phẩm, ảnh nào là mẫu bố cục.
6. Mở ảnh kết quả, phóng to soát. Sai chi tiết → **Edit**, gắn lại ảnh gốc, ghi "Fix only …, keep everything else identical".
7. Tải: biểu tượng tải → **2K Original size**. File vào thư mục Downloads, tên dài có dấu "…".
- Chiều cao trang thay đổi bất chợt: bấm theo `ref` từ `find`, tránh bấm theo toạ độ ở các hộp thoại.
- **Dấu ngôi sao 4 cánh:** Google bắt buộc gắn dấu này lên ảnh ở một số khu vực, có Việt Nam. Không xoá, không cắt né; ghi vào ghi chú cho người duyệt biết. Cần ảnh không dấu thì dùng nền tảng khác cho phép.

## ChatGPT và nền tảng khác (chưa chạy thật)
Cuộc trò chuyện mới cho mỗi mã việc → `find`/`read_page` tìm ô chọn file → `file_upload` (tối đa 3,8 MB mỗi lần, file nằm trong thư mục làm việc) → dán lệnh → đọc giá hiển thị trước khi tạo. Trang đòi trả tiền hoặc nâng gói → `fail`.

## Mẫu lệnh
Luôn thêm cuối: *"Giữ nguyên sản phẩm: hình dáng, màu, chất liệu, hoạ tiết, số lượng chi tiết. Không thêm chữ hay logo."*
- **Xoá chữ:** "Xoá toàn bộ chữ trên ảnh, giữ nguyên sản phẩm, nền và ánh sáng."
- **Nền trắng:** "Tách sản phẩm, đặt giữa nền trắng sạch, bóng đổ nhẹ, ánh sáng studio."
- **Đổi bối cảnh:** "Đặt đúng sản phẩm này trên <mặt gỗ sáng>, ánh sáng tự nhiên, nền gọn."
- **Góc cận:** "Cận cảnh <khoá/mặt dây/đường may> của đúng sản phẩm này, nét, nền mờ."
- **Người đeo/mặc:** "Người mẫu AI đeo đúng sản phẩm này, khung từ cằm đến ngực, không rõ mặt." Dùng khi yêu cầu ghi rõ.

## Làm theo ảnh mẫu (yêu cầu có link "form như ảnh này")
Gắn cả hai ảnh. Lệnh gồm: ảnh 1 là SẢN PHẨM (mô tả từng chi tiết: khoá, đường may, lỗ, màu) · ảnh 2 là MẪU BỐ CỤC, chép bố cục, nền, kiểu chữ, logo · thay sản phẩm ở mọi vị trí · ghi nguyên văn từng dòng chữ tiếng Việt · "No other text".
Chỉ chép mẫu của chính shop. Mẫu của shop khác: lấy ý bố cục, không chép logo, chữ, hình người.
