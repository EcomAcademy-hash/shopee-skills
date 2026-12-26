# -*- coding: utf-8 -*-
"""
shop_daily.py - quy trình hằng ngày "đọc Shopee (qua Edge) -> ghi Lark" gói gọn cho mô hình nhỏ.
Đặt cùng thư mục với lark_report.py, config.json, lark.txt.

Lệnh:
  python3 shop_daily.py todo
      -> in JSON: các ngày cần điền (hôm qua + ngày trống trong tháng) và cho MỖI ngày đúng 4 bước
         trình duyệt cần chạy (url + đoạn javascript dán nguyên văn). Không cần tự viết JS.
  python3 shop_daily.py save --date dd/mm/yyyy --shop "<chuỗi JS shop trả về>" --ads "<chuỗi JS ads trả về>"
      -> kiểm tra chuỗi (đúng ngày, đúng 'Đơn hàng đã đặt', đủ chỉ số), tính số sau hoàn huỷ,
         ghi Lark (lark_report write, có đọc lại so khớp). In [OK] hoặc [LỖI] + lý do.
  python3 shop_daily.py summary
      -> chạy thử bản báo cáo ngày (không gửi) và in tin nhắn tóm tắt cho quản lý.
Mã thoát: 0 OK, 2 thiếu/không hợp lệ (KHÔNG ghi), 1 lỗi khác.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lark_report as L  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

VN = dt.timezone(dt.timedelta(hours=7))

# --- chặn nhầm shop (đã từng ghi nhầm số shop khác vì máy mở nhiều trình duyệt) ---
# Tên tài khoản phải có ở đầu trang Seller Centre; đúng shop thì chuỗi trả về bắt đầu bằng "TK:<tên>|".
with open(os.path.join(HERE, "config.json"), encoding="utf-8-sig") as _f:
    _c = json.load(_f)
SHOP_USER = (_c.get("shop_user") or "").strip()
if not re.fullmatch(r"[\w.\-]+", SHOP_USER):
    sys.exit("[LỖI] config.json thiếu shop_user (tên đăng nhập shop hiện ở góc trên Seller Centre) - KHÔNG chạy để tránh đọc nhầm shop.")
TK_JS = r"""const TK=()=>{const a=document.body.innerText.slice(0,600).split(/\s+/);return a.includes('__U__')?'TK:__U__|':''},SAI=()=>'SAI_SHOP: trang khong phai __U__ - '+document.body.innerText.slice(0,110).replace(/\s+/g,' ');"""

# --- đoạn JS cho trang Tổng quan: tự chọn ngày, tự đặt "Đơn hàng đã đặt", tự chờ số, trả 1 chuỗi ---
SHOP_JS = r"""await(async()=>{__TK__const D='__D__',Y=__Y__,w=ms=>new Promise(r=>setTimeout(r,ms)),L=(re,r=document)=>[...r.querySelectorAll('*')].filter(e=>!e.children.length&&re.test(e.textContent.trim()));
const blk=()=>{const t=document.body.innerText,i=t.indexOf('Khung Thời Gian');return i<0?'':t.slice(i,t.indexOf('Biểu đồ',i)).replace(/\n+/g,'|')};
for(let k=0;k<30&&!L(/^Khung Thời Gian$/).length;k++)await w(500);if(!L(/^Khung Thời Gian$/).length)return 'LOI: khong thay trang tong quan '+location.href.slice(0,60);
if(!blk().includes(D)){let b=L(/^Khung Thời Gian$/)[0];for(let k=0;k<4;k++){b=b.parentElement;if(/\d{4}|Hôm|Theo|Trong/.test(b.textContent.replace('Khung Thời Gian','')))break}
[...b.querySelectorAll('*')].find(e=>!e.children.length&&/Hôm|Theo|Trong|\d{4}/.test(e.textContent)).click();await w(900);
const S=t=>[...document.querySelectorAll('.eds-date-shortcut-item__text')].find(e=>e.textContent.trim()===t);
if(Y){S('Hôm qua').click()}else{const it=S('Theo ngày').closest('.eds-date-shortcut-item');['mouseenter','mouseover','mousemove'].forEach(v=>it.dispatchEvent(new MouseEvent(v,{bubbles:true})));await w(900);
const p=document.querySelector('.eds-date-picker-panel'),[d,m,y]=D.split('-').map(Number);
for(let k=0;k<24;k++){const h=[...p.querySelectorAll('.eds-picker-header__label')].map(e=>e.textContent.trim()),cm=+h[0].replace(/\D/g,''),cy=+h[1];if(cm===m&&cy===y)break;(cy*12+cm>y*12+m?p.querySelectorAll('.eds-picker-header__prev')[1]:p.querySelectorAll('.eds-picker-header__next')[0]).click();await w(400)}
const c=[...p.querySelectorAll('.eds-date-picker-panel__body *')].find(e=>!e.children.length&&e.textContent.trim()===String(d)&&!/out-of-month|disabled/.test(e.className));if(!c)return 'LOI: khong chon duoc ngay '+D;c.click()}}
for(let k=0;k<30&&!(blk().includes(D)&&/₫\d/.test(blk()));k++)await w(500);
if(!blk().includes('Đơn hàng đã đặt')){L(/^Đơn đã xác nhận$/)[0]?.click();await w(700);const o=L(/^Đơn hàng đã đặt$/).filter(e=>e.offsetParent);o[o.length-1]?.click();for(let k=0;k<30&&!(blk().includes('Đơn hàng đã đặt')&&/₫\d/.test(blk()));k++)await w(500)}
await w(1500);return TK()?TK()+blk():SAI()})()"""

# --- đoạn JS cho trang Quảng cáo: tự chờ số tổng, trả "dd/mm|xem|click|doanh số|chi phí" ---
ADS_JS = r"""await(async()=>{__TK__for(let k=0;k<30;k++){const t=document.body.innerText,i=t.indexOf('Thêm chỉ số');if(i>=0&&/^Thêm chỉ số\s+Số lượt xem/.test(t.slice(i,i+40))){const a=t.slice(i,i+260).split(/\n+/),g=n=>a[a.indexOf(n)+1],j=t.search(/\d\d\/\d\d - \d\d\/\d\d/);if(!TK())return SAI();return TK()+t.slice(j,j+13)+'|'+g('Số lượt xem')+'|'+g('Số lượt click')+'|'+g('Doanh Số')+'|'+g('Chi phí Dịch vụ Hiển thị')}await new Promise(r=>setTimeout(r,1000))}return 'CHUA_TAI '+location.href.slice(8,60)})()"""

SHOP_URL = "https://banhang.shopee.vn/datacenter/overview"
ADS_URL = ("https://banhang.shopee.vn/portal/marketing/pas/index?from={F}&to={T}"
           "&type=new_cpc_homepage&group=custom&view_mode=classic")


SHOP_JS, ADS_JS = (j.replace("__TK__", TK_JS).replace("__U__", SHOP_USER) for j in (SHOP_JS, ADS_JS))


def dung_shop(s):
    """Bắt buộc chuỗi đọc về có dấu tên shop; trả phần còn lại. Không có -> không ghi."""
    dau = f"TK:{SHOP_USER}|"
    if not s.strip().startswith(dau):
        raise ValueError(f"SAI SHOP hoặc không xác nhận được là {SHOP_USER}: {s[:120]}")
    return s.strip()[len(dau):]


def yesterday():
    return dt.datetime.now(VN).date() - dt.timedelta(days=1)


def ctx():
    cfg, sec = L.load_config(), L.load_secrets()
    h = L.get_headers(sec)
    return cfg, h, L.spreadsheet_token(h, cfg)


def steps_for(day):
    y = day == yesterday()
    F = int(dt.datetime(day.year, day.month, day.day, tzinfo=VN).timestamp())
    return [
        {"name": "navigate", "url": SHOP_URL},
        {"name": "javascript_tool", "text": SHOP_JS.replace("__D__", f"{day:%d-%m-%Y}").replace("__Y__", "1" if y else "0")},
        {"name": "navigate", "url": ADS_URL.format(F=F, T=F + 86399)},
        {"name": "javascript_tool", "text": ADS_JS},
    ]


# Shopee hiện "-" ở ô huỷ/hoàn (chưa có số) -> ghi tạm 0, các hôm sau đọc lại để cập nhật.
HUY_HOAN = ("cancel_orders", "cancel_rev", "refund_orders", "refund_rev")
SO_NGAY_KIEM_LAI = 7


def cho_cap_nhat(days, y):
    """Ngày đã đủ số nhưng số sau hoàn huỷ = số gốc (đang tính huỷ/hoàn = 0) -> cần đọc lại Shopee."""
    return [d for d, v in sorted(days.items()) if d < y and all(v[k] is not None for k in L.KEYS) and v["orders"]
            and v["net_orders"] == v["orders"] and v["net_revenue"] == v["revenue"]]


def cmd_todo(a):
    cfg, h, sp = ctx()
    y = yesterday()
    start = y.replace(day=1)
    days = L.load_days(h, sp, cfg, start, y)  # kiểm tra cột A đúng ngày
    need = [d for d, v in sorted(days.items(), key=lambda x: x[0] != y) if any(v[k] is None for k in L.KEYS)]
    out = {"yesterday": f"{y:%d/%m/%Y}", "days": []}
    for d in need:
        v = days[d]
        manual_ads = all(v[k] is not None for k in ("ads_revenue", "ads_cost", "ads_views", "ads_clicks"))
        out["days"].append({"date": f"{d:%d/%m/%Y}", "row": L.row_of(cfg, d),
                            "ads_already_in_sheet": manual_ads, "steps": steps_for(d)})
    dau = max(y - dt.timedelta(days=SO_NGAY_KIEM_LAI), cfg["_first_date"])
    for d in cho_cap_nhat(L.load_days(h, sp, cfg, dau, y), y):  # chỉ đọc trang shop, giữ số Ads trong sheet
        out["days"].append({"date": f"{d:%d/%m/%Y}", "row": L.row_of(cfg, d), "kiem_lai": True,
                            "ads_already_in_sheet": True, "steps": steps_for(d)[:2]})
    if a.date:  # chỉ in bước cho 1 ngày (để chạy lại)
        d = L.parse_day(a.date)
        out = {"yesterday": f"{y:%d/%m/%Y}", "days": [{"date": f"{d:%d/%m/%Y}", "row": L.row_of(cfg, d), "steps": steps_for(d)}]}
    print(json.dumps(out, ensure_ascii=False, indent=1))


def num(s):
    s = s.strip().replace("₫", "").replace(" ", "")
    if s.lower().endswith("k"):
        return round(float(s[:-1].replace(",", ".")) * 1000), True
    if s.lower().endswith("m"):
        return round(float(s[:-1].replace(",", ".")) * 1_000_000), True
    if "%" in s:
        return float(s.replace("%", "").replace(",", ".")), False
    return int(s.replace(".", "").replace(",", "")), False


SHOP_FIELDS = {"Doanh số": "revenue", "Đơn hàng": "orders", "Đơn đã hủy": "cancel_orders",
               "Tỷ lệ chuyển đổi đơn hàng": "cr", "Lượt truy cập": "visits", "Lượt nhấp vào sản phẩm": "clicks",
               "Doanh số đơn hủy": "cancel_rev", "Đơn đã hoàn trả / hoàn tiền": "refund_orders",
               "Doanh số các đơn Trả hàng/Hoàn tiền": "refund_rev"}


def parse_shop(s, day):
    s = dung_shop(s)
    if f"{day:%d-%m-%Y}" not in s:
        raise ValueError(f"chuỗi shop không phải ngày {day:%d-%m-%Y}: {s[:80]}")
    if "Đơn hàng đã đặt" not in s:
        raise ValueError("chuỗi shop không ở chế độ 'Đơn hàng đã đặt'")
    parts = [p.strip() for p in s.split("|")]
    got, cho = {}, []
    for i, p in enumerate(parts[:-1]):
        if p in SHOP_FIELDS and SHOP_FIELDS[p] not in got:
            if SHOP_FIELDS[p] in HUY_HOAN and parts[i + 1] == "-":
                got[SHOP_FIELDS[p]] = 0
                cho.append(p)
                continue
            val = next((x for x in parts[i + 1:i + 3] if re.fullmatch(r"₫?[\d.,]+%?", x)), None)
            if val is None:
                raise ValueError(f"không đọc được số của '{p}'")
            got[SHOP_FIELDS[p]] = num(val)[0]
    miss = [k for k, v in SHOP_FIELDS.items() if v not in got]
    if miss:
        raise ValueError("chuỗi shop thiếu: " + ", ".join(miss))
    got["cho"] = cho
    return got


def parse_ads(s, day):
    s = dung_shop(s)
    p = [x.strip() for x in s.split("|")]
    if len(p) != 5 or not p[0].startswith(f"{day:%d/%m}"):
        raise ValueError(f"chuỗi ads không đúng ngày {day:%d/%m} hoặc sai dạng: {s[:80]}")
    (v, rv), (c, rc) = num(p[1]), num(p[2])
    return {"ads_views": v, "ads_clicks": c, "ads_revenue": num(p[3])[0], "ads_cost": num(p[4])[0],
            "rounded": [n for n, r in (("lượt xem", rv), ("click", rc)) if r]}


def cmd_save(a):
    day = L.parse_day(a.date)
    try:
        sh = parse_shop(a.shop, day)
        if a.ads:
            ad = parse_ads(a.ads, day)
        else:  # Ads đã được gõ tay vào sheet
            cfg, h, sp = ctx()
            v = L.load_days(h, sp, cfg, day, day)[day]
            if any(v[k] is None for k in ("ads_revenue", "ads_cost", "ads_views", "ads_clicks")):
                raise ValueError("không có chuỗi ads và sheet cũng chưa có 4 ô Ads (I–L)")
            ad = {k: v[k] for k in ("ads_revenue", "ads_cost", "ads_views", "ads_clicks")}
            ad["rounded"] = ["(Ads gõ tay)"]
    except ValueError as e:
        print("[KHÔNG HỢP LỆ]", e, "- KHÔNG ghi.")
        sys.exit(2)
    data = {"revenue": sh["revenue"], "net_revenue": sh["revenue"] - sh["cancel_rev"] - sh["refund_rev"],
            "orders": sh["orders"], "net_orders": sh["orders"] - sh["cancel_orders"] - sh["refund_orders"],
            "cr": sh["cr"], "visits": sh["visits"], "clicks": sh["clicks"],
            "ads_revenue": ad["ads_revenue"], "ads_cost": ad["ads_cost"],
            "ads_views": ad["ads_views"], "ads_clicks": ad["ads_clicks"]}
    warn = []
    if data["net_revenue"] < 0 or data["net_orders"] < 0:
        print("[KHÔNG HỢP LỆ] số sau hoàn huỷ âm - KHÔNG ghi.", data)
        sys.exit(2)
    if data["orders"] and not data["clicks"]:
        warn.append("có đơn nhưng lượt nhấp = 0")
    elif data["orders"] and abs(data["orders"] / data["clicks"] * 100 - data["cr"]) > 0.05:
        warn.append(f"CR trang {data['cr']}% ≠ đơn/lượt nhấp {data['orders'] / data['clicks'] * 100:.2f}%")
    if sh["cho"] and not a.dry_run:  # đang "-": không đè lên hàng đã đủ số
        cfg, h, sp = ctx()
        cu = L.load_days(h, sp, cfg, day, day)[day]
        if all(cu[k] is not None for k in L.KEYS):
            print(f"[OK] [CHỜ CẬP NHẬT] {day:%d/%m}: Shopee vẫn hiện '-' ở huỷ/hoàn, giữ nguyên hàng trong sheet.")
            return
    if sh["cho"]:
        warn.append(f"[CHỜ CẬP NHẬT] {day:%d/%m}: Shopee hiện '-' ở {', '.join(sh['cho'])} -> ghi tạm 0, hôm sau đọc lại")
        if len(sh["cho"]) < 4:
            warn.append("chỉ một phần ô huỷ/hoàn là '-': ngày này có thể không tự đọc lại, báo quản lý")
    if a.dry_run:  # kiểm thử: so với số đang có trong sheet, không ghi
        cfg, h, sp = ctx()
        cur = L.load_days(h, sp, cfg, day, day)[day]
        diff = {k: (cur[k], data[k]) for k in L.KEYS if cur[k] is None or abs(cur[k] - data[k]) > (0.01 if k == "cr" else 0.5)}
        print("[THỬ]", f"{day:%d/%m/%Y}", "khớp sheet 11/11" if not diff else f"lệch {len(diff)} ô (sheet, mới): {diff}")
        return
    r = subprocess.run([sys.executable, os.path.join(HERE, "lark_report.py"), "write", "--date", f"{day:%d/%m/%Y}",
                        "--json", json.dumps(data)], capture_output=True, text=True, encoding="utf-8")
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode != 0 or "[OK]" not in r.stdout:
        sys.exit(1)
    print("[GHI]", json.dumps(data, ensure_ascii=False))
    if ad["rounded"]:
        print("[LÀM TRÒN]", ", ".join(ad["rounded"]))
    for x in warn:
        print("[CẢNH BÁO]", x)


def cmd_summary(a):
    y = yesterday()
    r = subprocess.run([sys.executable, os.path.join(HERE, "lark_report.py"), "send", "--date", f"{y:%d/%m/%Y}",
                        "--no-send", "--out", a.out or HERE], capture_output=True, text=True, encoding="utf-8")
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode == 2:
        print(f"[CẢNH BÁO] Hàng {y:%d/%m} chưa đủ 11 ô - báo cáo {_c.get('send_time', '09:00')} sẽ KHÔNG gửi.")
    sys.exit(r.returncode)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("todo"); p.add_argument("--date")
    p = sub.add_parser("save"); p.add_argument("--date", required=True); p.add_argument("--shop", required=True)
    p.add_argument("--ads", default="")
    p.add_argument("--dry-run", dest="dry_run", action="store_true")
    p = sub.add_parser("summary"); p.add_argument("--out")
    a = ap.parse_args()
    try:
        {"todo": cmd_todo, "save": cmd_save, "summary": cmd_summary}[a.cmd](a)
    except (RuntimeError, OSError, KeyError, ValueError) as e:
        print("[LỖI]", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
