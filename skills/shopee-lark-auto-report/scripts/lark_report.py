# -*- coding: utf-8 -*-
"""
lark_report.py - công cụ Lark cho báo cáo vận hành sàn (Shopee) tự động.

Đặt cùng thư mục với:
  config.json   (thông tin shop / sheet / người nhận - xem config.example.json)
  lark.txt      (bí mật: APP_ID, APP_SECRET, WEBHOOK, WEBHOOK_SECRET - KHÔNG chia sẻ)

Lệnh:
  python lark_report.py check                         # kiểm tra kết nối, sheet, nhóm bot đang ở
  python lark_report.py init                          # ghi hàng tiêu đề mẫu nếu tab trống
  python lark_report.py read  --date 02/12/2026       # in số liệu 1 ngày (JSON)
  python lark_report.py write --date 02/12/2026 --json '{"revenue":1000000,...}'
  python lark_report.py send  [--date dd/mm/yyyy] [--period day|week|month] [--dm] [--group] [--webhook] [--telegram] [--no-send]
     --period week: tuần (thứ Hai–Chủ nhật) chứa --date, so với tuần trước; month: đầu tháng -> --date, so với cùng kỳ tháng trước.
     read/send luôn kiểm tra ô A đúng ngày; lệch -> [LỖI], không đọc/gửi số của ngày khác.
     --telegram: gửi ảnh tới mọi người/nhóm đã được duyệt trong bot Telegram (cần cloudflare.txt + config)
     --dm: nhắn riêng mọi người đã tự gõ "bật báo cáo" với bot Lark (gõ "tắt báo cáo" để huỷ)
     --group: gửi vào mọi nhóm Lark nội bộ bot tự nhận (đã duyệt), hoặc --chat <id> cho 1 nhóm
     mặc định --date = hôm qua (giờ VN). --no-send: chỉ tạo ảnh.
Mã thoát: 0 = OK, 2 = thiếu số liệu (KHÔNG gửi), 1 = lỗi khác.
Không bao giờ in App Secret / token / webhook.
"""
import argparse
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import sys
import time

import requests
from PIL import Image, ImageDraw, ImageFont

try:  # in tiếng Việt trên console Windows
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "https://open.larksuite.com/open-apis"
HERE = os.path.dirname(os.path.abspath(__file__))
VN_TZ = dt.timezone(dt.timedelta(hours=7))
EXCEL_EPOCH = dt.date(1899, 12, 30)

# Mẫu cột chuẩn của tab dữ liệu thô: A Ngày, B..L như dưới.
# key, tên hiển thị, cột (0=A), kiểu, chiều tốt (+1 tăng là tốt, -1 tăng là xấu)
METRICS = [
    ("revenue", "Doanh số", 1, "money", 1),
    ("net_revenue", "DS sau trừ hoàn huỷ", 2, "money", 1),
    ("orders", "Đơn hàng", 3, "int", 1),
    ("net_orders", "Đơn sau trừ hoàn huỷ", 4, "int", 1),
    ("cr", "Tỷ lệ chuyển đổi", 5, "pct", 1),
    ("visits", "Lượt truy cập", 6, "int", 1),
    ("clicks", "Lượt nhấp", 7, "int", 1),
    ("ads_revenue", "Doanh số Ads", 8, "money", 1),
    ("ads_cost", "Chi phí Ads", 9, "money", -1),
    ("ads_views", "Lượt xem ads", 10, "int", 1),
    ("ads_clicks", "Lượt click ads", 11, "int", 1),
]
KEYS = [m[0] for m in METRICS]
# Tên hiển thị trên ảnh/tin báo cáo (không đổi tiêu đề cột của sheet)
LABEL = {"revenue": "DS đơn đã phát sinh", "net_revenue": "DS sau trừ hoàn huỷ",
         "orders": "Đơn đã phát sinh", "net_orders": "Đơn sau trừ hoàn huỷ"}

GREEN, RED, GREY = "#16A34A", "#DC2626", "#6B7280"
GREEN_BG, RED_BG, GREY_BG = "#DCFCE7", "#FEE2E2", "#F3F4F6"
NAVY, MUTED, LINE = "#1F2A44", "#5B6577", "#E1E5EC"


# ---------------- cấu hình ----------------
def load_config():
    with open(os.path.join(HERE, "config.json"), encoding="utf-8-sig") as f:
        c = json.load(f)
    c["_first_date"] = dt.datetime.strptime(c["first_date"], "%d/%m/%Y").date()
    c.setdefault("first_row", 2)
    return c


def load_secrets():
    """lark.txt: dạng KEY=VALUE, hoặc 4 dòng theo thứ tự APP_ID, APP_SECRET, WEBHOOK, WEBHOOK_SECRET."""
    with open(os.path.join(HERE, "lark.txt"), encoding="utf-8-sig") as f:
        lines = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    s = {}
    if lines and all("=" in l and not l.startswith("http") for l in lines[:1]):
        for l in lines:
            k, _, v = l.partition("=")
            s[k.strip().upper()] = v.strip()
    else:
        for k, v in zip(["APP_ID", "APP_SECRET", "WEBHOOK", "WEBHOOK_SECRET"], lines):
            s[k] = v
    if not s.get("APP_ID") or not s.get("APP_SECRET"):
        raise RuntimeError("lark.txt thiếu APP_ID / APP_SECRET")
    return s


def load_kv_file(name):
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8-sig") as f:
        return {k.strip().upper(): v.strip() for k, _, v in (l.partition("=") for l in f if "=" in l)}


def kv_entries(cfg, cf, prefix):
    """Đọc các mục trong Cloudflare KV của bot theo tiền tố -> [(id, dict)]."""
    acc, ns = cfg.get("cf_account_id"), cfg.get("tg_kv_namespace_id")
    if not (acc and ns and cf.get("CF_API_TOKEN")):
        raise RuntimeError("Thiếu cf_account_id / tg_kv_namespace_id (config.json) hoặc CF_API_TOKEN (cloudflare.txt)")
    h = {"Authorization": "Bearer " + cf["CF_API_TOKEN"]}
    base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces/{ns}"
    keys = requests.get(f"{base}/keys", headers=h, params={"prefix": prefix}, timeout=20).json()
    if not keys.get("success"):
        raise RuntimeError(f"Đọc danh sách {prefix} lỗi: {keys.get('errors')}")
    out = []
    for k in keys.get("result", []):
        v = requests.get(f"{base}/values/{k['name']}", headers=h, timeout=20)
        try:
            out.append((k["name"].split(":", 1)[1], v.json()))
        except ValueError:
            continue
    return out


def co_kv(cfg):
    """Đã cài bot hỏi đáp Cloudflare (danh sách người nhận nằm trong KV)?"""
    v = str(cfg.get("tg_kv_namespace_id") or "")
    return bool(v) and not v.startswith("<")


def telegram_recipients(cfg, cf):
    """Telegram: chat_id đã được duyệt và đang bật báo cáo."""
    return [(i, u.get("name", "")) for i, u in kv_entries(cfg, cf, "user:") if u.get("subscribed", True)]


def lark_groups(cfg):
    """Lark: nhóm nội bộ bot tự nhận khi được thêm vào (đã duyệt, đang bật báo cáo).
    Chưa cài bot hỏi đáp (không có KV) -> dùng danh sách cố định config.lark_group_ids."""
    if not co_kv(cfg):
        return [(i, i) for i in cfg.get("lark_group_ids", [])]
    cf = load_kv_file("cloudflare.txt")
    return [(i, g.get("name", "")) for i, g in kv_entries(cfg, cf, "larkgroup:") if g.get("approved") and g.get("subscribed", True)]


def lark_dm_recipients(cfg):
    """Lark nhắn riêng: người đã tự gõ "bật báo cáo" với bot (KV larkuser:<open_id>, subscribed=true)."""
    if not co_kv(cfg):
        return []
    cf = load_kv_file("cloudflare.txt")
    return [(i, u.get("name", "")) for i, u in kv_entries(cfg, cf, "larkuser:") if u.get("subscribed")]


def send_telegram(cfg, image_path, text):
    cf = load_kv_file("cloudflare.txt")
    tok = cf.get("TG_BOT_TOKEN", "")
    if tok.count(":") > 1:  # dán thừa phần số ở đầu -> giữ "<bot_id>:<secret>"
        tok = ":".join(tok.split(":")[-2:])
    if not tok:
        raise RuntimeError("cloudflare.txt chưa có TG_BOT_TOKEN")
    ok, fail = 0, []
    for cid, name in telegram_recipients(cfg, cf):
        with open(image_path, "rb") as f:
            r = requests.post(f"https://api.telegram.org/bot{tok}/sendPhoto", data={"chat_id": cid, "caption": text[:1000]},
                              files={"photo": f}, timeout=30)
        d = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        if d.get("ok"):
            ok += 1
        else:
            fail.append(f"{name or cid}: {d.get('description', r.status_code)}")
    return ok, fail


def row_of(cfg, day):
    return (day - cfg["_first_date"]).days + cfg["first_row"]


# ---------------- Lark API ----------------
def check(resp, what):
    try:
        data = resp.json()
    except ValueError:
        raise RuntimeError(f"{what}: HTTP {resp.status_code}, phản hồi không phải JSON")
    if resp.status_code != 200 or data.get("code", 0) != 0:
        raise RuntimeError(f"{what}: HTTP {resp.status_code}, code={data.get('code')}, msg={data.get('msg')}")
    return data


def get_headers(sec):
    r = requests.post(f"{BASE}/auth/v3/tenant_access_token/internal",
                      json={"app_id": sec["APP_ID"], "app_secret": sec["APP_SECRET"]}, timeout=20)
    tok = check(r, "Lấy tenant_access_token")["tenant_access_token"]
    return {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=utf-8"}


def spreadsheet_token(h, cfg):
    if cfg.get("spreadsheet_token"):
        return cfg["spreadsheet_token"]
    r = requests.get(f"{BASE}/wiki/v2/spaces/get_node", headers=h,
                     params={"token": cfg["wiki_token"]}, timeout=20)
    node = check(r, "Đọc node wiki (bot đã được mời vào space wiki chưa?)")["data"]["node"]
    if node.get("obj_type") != "sheet":
        raise RuntimeError(f"Link wiki trỏ tới '{node.get('obj_type')}', không phải sheet")
    return node["obj_token"]


def read_range(h, sp, rng, render="UnformattedValue"):
    r = requests.get(f"{BASE}/sheets/v2/spreadsheets/{sp}/values/{rng}", headers=h,
                     params={"valueRenderOption": render}, timeout=20)
    return check(r, f"Đọc {rng}")["data"]["valueRange"].get("values", [])


def write_range(h, sp, rng, values):
    r = requests.put(f"{BASE}/sheets/v2/spreadsheets/{sp}/values", headers=h,
                     json={"valueRange": {"range": rng, "values": values}}, timeout=20)
    check(r, f"Ghi {rng}")


def upload_image(h, path):
    with open(path, "rb") as f:
        r = requests.post(f"{BASE}/im/v1/images", headers={"Authorization": h["Authorization"]},
                          data={"image_type": "message"}, files={"image": f}, timeout=30)
    return check(r, "Tải ảnh lên")["data"]["image_key"]


def send_msg(h, rid_type, rid, msg_type, content):
    r = requests.post(f"{BASE}/im/v1/messages", headers=h, params={"receive_id_type": rid_type},
                      json={"receive_id": rid, "msg_type": msg_type,
                            "content": json.dumps(content, ensure_ascii=False)}, timeout=20)
    check(r, f"Gửi tin {msg_type} tới {rid_type}")


def send_webhook(sec, msg_type, content):
    if not sec.get("WEBHOOK"):
        raise RuntimeError("lark.txt chưa có WEBHOOK của nhóm khách")
    body = {"msg_type": msg_type, "content": content}
    if sec.get("WEBHOOK_SECRET"):
        ts = str(int(time.time()))
        key = f"{ts}\n{sec['WEBHOOK_SECRET']}".encode()
        body["timestamp"] = ts
        body["sign"] = base64.b64encode(hmac.new(key, digestmod=hashlib.sha256).digest()).decode()
    r = requests.post(sec["WEBHOOK"], json=body, timeout=20)
    try:
        d = r.json()
    except ValueError:
        raise RuntimeError(f"Webhook: HTTP {r.status_code}")
    code = d.get("code", d.get("StatusCode", 0))
    if r.status_code != 200 or code != 0:
        raise RuntimeError(f"Webhook {msg_type}: code={code}, msg={d.get('msg') or d.get('StatusMessage')}")


def list_chats(h):
    chats, page = [], None
    while True:
        p = {"page_size": 100}
        if page:
            p["page_token"] = page
        d = check(requests.get(f"{BASE}/im/v1/chats", headers=h, params=p, timeout=20), "Liệt kê nhóm")["data"]
        chats += d.get("items", [])
        if not d.get("has_more"):
            return chats
        page = d.get("page_token")


# ---------------- số liệu ----------------
def to_num(v):
    """Giá trị UnformattedValue -> float. % lưu dạng phân số (0.0251) -> trả về 2.51."""
    if v is None or v == "":
        return None
    if isinstance(v, list):
        v = "".join(str(s.get("text", "")) if isinstance(s, dict) else str(s) for s in v)
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("₫", "").replace("đ", "").replace(" ", "")
    if not s or s in ("-", "—"):
        return None
    pct = s.endswith("%")
    s = s.rstrip("%")
    if re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", ".")
    try:
        n = float(s)
    except ValueError:
        return None
    return n / 100 if pct else n


def row_to_dict(row):
    d = {}
    for key, _, idx, kind, _ in METRICS:
        n = to_num(row[idx]) if idx < len(row) else None
        if n is not None and kind == "pct":
            n = n * 100  # 0.0251 -> 2.51 (%)
        d[key] = n
    return d


def derived(d):
    roas = d["ads_revenue"] / d["ads_cost"] if d.get("ads_revenue") is not None and d.get("ads_cost") else None
    ctr = d["ads_clicks"] / d["ads_views"] * 100 if d.get("ads_clicks") is not None and d.get("ads_views") else None
    return roas, ctr


def vn_int(n):
    return f"{round(n):,}".replace(",", ".")


def vn_dec(n, k=2):
    return f"{n:,.{k}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt(n, kind):
    if n is None:
        return "—"
    return {"money": lambda: vn_int(n) + " ₫", "int": lambda: vn_int(n),
            "pct": lambda: vn_dec(n) + "%", "ratio": lambda: vn_dec(n)}[kind]()


def delta(cur, prev, kind, good):
    if cur is None or prev is None:
        return "—", GREY, GREY_BG
    if kind in ("pct", "ratio"):
        d = cur - prev
        txt = vn_dec(abs(d)) + (" điểm" if kind == "pct" else "")
    else:
        if prev == 0:
            return ("mới" if cur else "0%"), GREY, GREY_BG
        d = (cur - prev) / prev * 100
        txt = vn_dec(abs(d), 1) + "%"
    if abs(d) < 1e-9:
        return "0", GREY, GREY_BG
    positive = (d > 0) == (good > 0)
    return f"{'▲' if d > 0 else '▼'} {txt}", (GREEN if positive else RED), (GREEN_BG if positive else RED_BG)


def build_rows(prev, cur):
    rows = [(LABEL.get(k, name), kind, good, prev[k], cur[k]) for k, name, _, kind, good in METRICS]
    (pr, pc), (cr_, cc) = derived(prev), derived(cur)
    rows.append(("ROAS (DS Ads / Chi phí)", "ratio", 1, pr, cr_))
    rows.append(("CTR Ads", "pct", 1, pc, cc))
    return rows


# ---------------- ảnh ----------------
def font(size, bold=False):
    names = ["arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"] if bold else \
            ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"]
    dirs = [r"C:\Windows\Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts"]
    try:
        import matplotlib
        dirs.append(os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf"))
    except ImportError:
        pass
    for n in names:
        for d in dirs:
            try:
                return ImageFont.truetype(os.path.join(d, n), size)
            except OSError:
                pass
    return ImageFont.load_default()


def pill(d, x, y, text, color, bg, f, right=False):
    w = d.textlength(text, font=f) + 20
    if right:
        x -= w
    d.rounded_rectangle([x, y, x + w, y + 30], radius=15, fill=bg)
    d.text((x + 10, y + 15), text, font=f, fill=color, anchor="lm")


KPI_KEYS = ["DS đơn đã phát sinh", "DS sau trừ hoàn huỷ", "Đơn sau trừ hoàn huỷ", "ROAS (DS Ads / Chi phí)"]


def ghi_chu_huy_hoan(days, homnay):
    """Ngày đang tính huỷ/hoàn = 0 (Shopee hiện "-") -> ghi chú trong báo cáo.
    Chỉ xét các ngày gần nhất, khớp với số ngày shop_daily.py tự đọc lại."""
    ds = [d for d, v in sorted(days.items()) if d >= homnay - dt.timedelta(days=8) and v["orders"]
          and all(v[k] is not None for k in KEYS)
          and v["net_orders"] == v["orders"] and v["net_revenue"] == v["revenue"]]
    return f"Hủy/hoàn ngày {', '.join(f'{d:%d/%m}' for d in ds)} đang chờ Shopee cập nhật (số tạm tính)" if ds else ""


def render(cfg, rows, meta, path, progress=None, note=""):
    """Một mẫu ảnh chung cho báo cáo ngày / tuần / tháng.
    meta: title, subtitle, prev_col, cur_col, prev_word ("hôm trước"/"tuần trước"/"tháng trước")."""
    by = {r[0]: r for r in rows}
    W, pad, rh = 1000, 40, 46
    secs = [("BÁN HÀNG", rows[:7]), ("QUẢNG CÁO", rows[7:])]
    table_h = 50 + sum(44 + len(r) * rh for _, r in secs)
    prog_h = 150 if progress else 0
    note_h = 50 if note else 0
    H = note_h + 120 + 30 + 170 + 30 + (prog_h + 30 if progress else 0) + table_h + 70
    img = Image.new("RGB", (W, H), "#F6F7F9")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 120], fill=NAVY)
    d.text((pad, 28), meta["title"], font=font(30, True), fill="white")
    d.text((pad, 72), meta["subtitle"], font=font(21), fill="#C9D3E6")

    n = len(KPI_KEYS)
    cw, y0 = (W - 2 * pad - 20 * (n - 1)) // n, 150 + note_h
    if note:
        fs = next(z for z in (17, 15, 13, 11) if d.textlength("Lưu ý: " + note, font=font(z, True)) < W - 2 * pad - 32 or z == 11)
        d.rounded_rectangle([pad, 138, W - pad, 178], radius=10, fill="#FFF4DB", outline="#F0C869")
        d.text((pad + 16, 158), "Lưu ý: " + note, font=font(fs, True), fill="#8A5A00", anchor="lm")
    for i, k in enumerate(KPI_KEYS):
        _, kind, good, p, c = by[k]
        x = pad + i * (cw + 20)
        txt, col, bg = delta(c, p, kind, good)
        d.rounded_rectangle([x, y0, x + cw, y0 + 170], radius=14, fill="white", outline=LINE)
        d.rectangle([x, y0 + 14, x + 6, y0 + 156], fill=col if txt != "—" else LINE)
        d.text((x + 20, y0 + 20), k.replace(" (DS Ads / Chi phí)", " Ads"), font=font(16), fill=MUTED)
        val = fmt(c, kind)
        fs = next(s for s in (34, 30, 26, 22) if d.textlength(val, font=font(s, True)) < cw - 34 or s == 22)
        d.text((x + 20, y0 + 50), val, font=font(fs, True), fill=NAVY)
        pill(d, x + 20, y0 + 98, txt, col, bg, font(15, True))
        d.text((x + 20, y0 + 146), f"{meta['prev_word']} {fmt(p, kind)}", font=font(13), fill=MUTED, anchor="lm")

    y, tx, tw = y0 + 200, pad, W - 2 * pad
    if progress:
        d.rounded_rectangle([tx, y, tx + tw, y + prog_h], radius=14, fill="white", outline=LINE)
        d.text((tx + 20, y + 26), progress["title"], font=font(17, True), fill=NAVY, anchor="lm")
        tgt = progress["target"]
        d.text((tx + tw - 20, y + 26), f"Mục tiêu {fmt(tgt, 'money')}", font=font(15), fill=MUTED, anchor="rm")
        for j, (lab, val, colr) in enumerate([("DS đơn đã phát sinh", progress["revenue"], NAVY),
                                              ("DS sau trừ hoàn huỷ", progress["net_revenue"], GREEN)]):
            yy = y + 62 + j * 44
            pct = val / tgt * 100 if tgt else 0
            d.text((tx + 20, yy + 9), lab, font=font(16), fill=NAVY, anchor="lm")
            bx0, bx1 = tx + 230, tx + tw - 290
            d.rounded_rectangle([bx0, yy, bx1, yy + 18], radius=9, fill="#EEF0F3")
            if pct > 0:
                d.rounded_rectangle([bx0, yy, bx0 + max(18, (bx1 - bx0) * min(pct, 100) / 100), yy + 18], radius=9, fill=colr)
            d.text((tx + tw - 20, yy + 9), f"{fmt(val, 'money')}  ·  {vn_dec(pct, 1)}%", font=font(16, True),
                   fill=NAVY, anchor="rm")
        y += prog_h + 30

    cols = [tx + 20, tx + 430, tx + 640, tx + tw - 20]
    d.rounded_rectangle([tx, y, tx + tw, y + table_h], radius=14, fill="white", outline=LINE)
    hf = font(16, True)
    d.text((cols[0], y + 25), "Chỉ số", font=hf, fill=MUTED, anchor="lm")
    d.text((cols[1], y + 25), meta["prev_col"], font=hf, fill=MUTED, anchor="rm")
    d.text((cols[2], y + 25), meta["cur_col"], font=hf, fill=NAVY, anchor="rm")
    d.text((cols[3], y + 25), "Thay đổi", font=hf, fill=MUTED, anchor="rm")
    y += 50
    for sec, items in secs:
        d.rectangle([tx + 1, y, tx + tw - 1, y + 44], fill="#EEF2F8")
        d.text((cols[0], y + 22), sec, font=font(15, True), fill=NAVY, anchor="lm")
        y += 44
        for j, (name, kind, good, p, c) in enumerate(items):
            if j:
                d.line([tx + 20, y, tx + tw - 20, y], fill="#EEF0F3")
            cy = y + rh // 2
            d.text((cols[0], cy), name, font=font(18), fill=NAVY, anchor="lm")
            d.text((cols[1], cy), fmt(p, kind), font=font(18), fill=MUTED, anchor="rm")
            d.text((cols[2], cy), fmt(c, kind), font=font(19, True), fill=NAVY, anchor="rm")
            txt, col, bg = delta(c, p, kind, good)
            pill(d, cols[3], cy - 15, txt, col, bg, font(15, True), right=True)
            y += rh
    d.text((pad, H - 42), "▲ xanh = tốt hơn, ▼ đỏ = kém hơn (Chi phí Ads tăng tính là đỏ).  "
           f"Nguồn: Lark Sheet '{cfg.get('sheet_name', 'Dữ liệu thô')}'", font=font(14), fill="#8A93A3")
    img.save(path)
    return path


def caption(cfg, rows, heading, progress=None, note=""):
    by = {r[0]: r for r in rows}
    parts = []
    for k in KPI_KEYS:
        _, kind, good, p, c = by[k]
        parts.append(f"{k.replace(' (DS Ads / Chi phí)', '')}: {fmt(c, kind)} ({delta(c, p, kind, good)[0]})")
    text = f"📊 {cfg['shop_name']} - {heading}\n" + (f"⚠️ {note}\n" if note else "") + "\n".join("• " + x for x in parts)
    if progress:
        t = progress["target"]
        text += (f"\n{progress['title']} (mục tiêu {fmt(t, 'money')}):"
                 f"\n• DS đơn đã phát sinh: {fmt(progress['revenue'], 'money')} ({vn_dec(progress['revenue'] / t * 100, 1)}%)"
                 f"\n• DS sau trừ hoàn huỷ: {fmt(progress['net_revenue'], 'money')} ({vn_dec(progress['net_revenue'] / t * 100, 1)}%)")
    return text


# ---------------- đọc theo ngày (luôn kiểm tra cột A) ----------------
def load_days(h, sp, cfg, start, end):
    """Đọc các ngày start..end; mỗi hàng phải có ô A đúng ngày (hoặc trống & không có số).
    Trả về dict ngày -> dict chỉ số. Lệch ngày -> RuntimeError (không bao giờ dùng số của ngày khác)."""
    r1, r2 = row_of(cfg, start), row_of(cfg, end)
    if r1 < cfg["first_row"]:
        raise RuntimeError(f"Ngày {start:%d/%m/%Y} trước ngày đầu của sheet ({cfg['first_date']})")
    v = read_range(h, sp, f"{cfg['sheet_id']}!A{r1}:L{r2}")
    out = {}
    for i in range(r2 - r1 + 1):
        day = start + dt.timedelta(days=i)
        row = v[i] if i < len(v) and v[i] else []
        a_val = row[0] if row else None
        d = row_to_dict(row)
        if a_val in (None, ""):
            if any(x is not None for x in d.values()):
                raise RuntimeError(f"Hàng {r1 + i}: ô A trống nhưng đã có số - không rõ là ngày nào, dừng.")
        elif a_val != (day - EXCEL_EPOCH).days:
            raise RuntimeError(f"Hàng {r1 + i}: ô A = {a_val}, không khớp ngày {day:%d/%m/%Y} - sheet bị lệch hàng "
                               f"hoặc config.first_date sai. Dừng để tránh dùng số của ngày khác.")
        out[day] = d
    return out


def aggregate(days):
    """Cộng dồn nhiều ngày. CR = đơn / lượt nhấp (đúng cách Shopee tính). Thiếu 1 ngày -> chỉ số đó None."""
    res = {}
    for k, _, _, kind, _ in METRICS:
        if k == "cr":
            continue
        vals = [d[k] for d in days]
        res[k] = None if not vals or any(x is None for x in vals) else sum(vals)
    res["cr"] = res["orders"] / res["clicks"] * 100 if res.get("orders") is not None and res.get("clicks") else None
    return res


def month_progress(h, sp, cfg, upto):
    start = upto.replace(day=1)
    days = load_days(h, sp, cfg, start, upto)
    tgt = cfg.get("monthly_target")
    if not tgt:
        return None
    rev = sum(d["revenue"] or 0 for d in days.values())
    net = sum(d["net_revenue"] or 0 for d in days.values())
    return {"title": f"Lũy kế tháng {upto:%m/%Y} ({start:%d}–{upto:%d/%m})", "target": tgt,
            "revenue": rev, "net_revenue": net}


def period_bounds(kind, day):
    """Kỳ chứa `day` và kỳ trước đó (cùng số ngày)."""
    if kind == "day":
        return (day, day), (day - dt.timedelta(days=1),) * 2
    if kind == "week":
        s = day - dt.timedelta(days=day.weekday())
        e = s + dt.timedelta(days=6)
        return (s, e), (s - dt.timedelta(days=7), e - dt.timedelta(days=7))
    s = day.replace(day=1)
    e = day  # tháng: tính đến ngày chỉ định (cả tháng nếu là ngày cuối tháng)
    ps = (s - dt.timedelta(days=1)).replace(day=1)
    full = (e + dt.timedelta(days=1)).day == 1
    pe = s - dt.timedelta(days=1) if full else min(ps + (e - s), s - dt.timedelta(days=1))
    return (s, e), (ps, pe)


# ---------------- lệnh ----------------
def parse_day(s):
    return dt.datetime.strptime(s, "%d/%m/%Y").date() if s else dt.datetime.now(VN_TZ).date() - dt.timedelta(days=1)


def cmd_check(cfg, sec, h, a):
    print("[OK] Kết nối open.larksuite.com, có tenant_access_token")
    sp = spreadsheet_token(h, cfg)
    print("[OK] Truy cập được spreadsheet")
    head = read_range(h, sp, f"{cfg['sheet_id']}!A1:L1", "FormattedValue")
    print("[OK] Hàng tiêu đề:", " | ".join(str(v) for v in (head[0] if head else [])))
    chats = list_chats(h)
    print(f"[OK] Bot đang ở {len(chats)} nhóm:")
    for c in chats:
        print(f"     - {c.get('name')}  ({c.get('chat_id')})")
    print(f"[{'OK' if sec.get('WEBHOOK') else '--'}] Webhook nhóm khách: {'đã có' if sec.get('WEBHOOK') else 'chưa có'}"
          f"{', có mã ký' if sec.get('WEBHOOK_SECRET') else ''}")


HEADERS = ["Ngày"] + [m[1] for m in METRICS]


def cmd_init(cfg, sec, h, a):
    """Ghi hàng tiêu đề A1:L1 nếu tab đang trống. Có dữ liệu thì chỉ so sánh, không ghi."""
    sp = spreadsheet_token(h, cfg)
    head = read_range(h, sp, f"{cfg['sheet_id']}!A1:L1", "FormattedValue")
    cur = [str(v).strip() if v is not None else "" for v in (head[0] if head else [])]
    if any(cur):
        diff = [f"{chr(65 + i)}: '{c}' ≠ '{e}'" for i, (c, e) in enumerate(zip(cur + [""] * 12, HEADERS)) if c != e]
        print("[OK] Tiêu đề đã có" + (", khác mẫu: " + "; ".join(diff) if diff else ", đúng mẫu"))
        return
    write_range(h, sp, f"{cfg['sheet_id']}!A1:L1", [HEADERS])
    print("[OK] Đã ghi hàng tiêu đề mẫu A1:L1")


def cmd_read(cfg, sec, h, a):
    day = parse_day(a.date)
    sp = spreadsheet_token(h, cfg)
    d = load_days(h, sp, cfg, day, day)[day]  # có kiểm tra ô A đúng ngày
    print(json.dumps({"date": f"{day:%d/%m/%Y}", "row": row_of(cfg, day), **d}, ensure_ascii=False))


def cmd_write(cfg, sec, h, a):
    """Ghi 1 ngày vào B..L (và A = ngày nếu đang trống). cr nhận theo % (2.51 = 2,51%)."""
    day = parse_day(a.date)
    r = row_of(cfg, day)
    data = json.loads(a.json)
    missing = [k for k in KEYS if data.get(k) is None]
    if missing:
        raise RuntimeError("Thiếu chỉ số: " + ", ".join(missing))
    vals = []
    for k, _, _, kind, _ in METRICS:
        n = float(data[k])
        vals.append(round(n / 100, 6) if kind == "pct" else int(round(n)))
    sp = spreadsheet_token(h, cfg)
    a_cell = read_range(h, sp, f"{cfg['sheet_id']}!A{r}:A{r}")
    serial = (day - EXCEL_EPOCH).days
    if not a_cell or not a_cell[0] or a_cell[0][0] in (None, ""):
        write_range(h, sp, f"{cfg['sheet_id']}!A{r}:A{r}",
                    [[{"type": "formula", "text": f"=DATE({day.year},{day.month},{day.day})"}]])
    elif a_cell[0][0] != serial:
        raise RuntimeError(f"Ô A{r} đang là {a_cell[0][0]}, không khớp ngày {day:%d/%m/%Y} (serial {serial}) - dừng để tránh ghi nhầm hàng")
    write_range(h, sp, f"{cfg['sheet_id']}!B{r}:L{r}", [vals])
    back = row_to_dict(read_range(h, sp, f"{cfg['sheet_id']}!A{r}:L{r}")[0])
    bad = [k for k in KEYS if back[k] is None or abs(back[k] - float(data[k])) > 0.005]
    a_back = read_range(h, sp, f"{cfg['sheet_id']}!A{r}:A{r}")[0][0]
    if bad or a_back != serial:
        raise RuntimeError(f"Đọc lại hàng {r} không khớp: {bad or 'cột A'}")
    print(f"[OK] Đã ghi và đọc lại khớp hàng {r} ({day:%d/%m/%Y})")


def cmd_send(cfg, sec, h, a):
    kind = a.period
    day = parse_day(a.date)
    (s, e), (ps, pe) = period_bounds(kind, day)
    sp = spreadsheet_token(h, cfg)
    if row_of(cfg, ps) < cfg["first_row"]:
        raise RuntimeError("Kỳ trước nằm ngoài sheet - chưa có số để so sánh")
    cur_days = load_days(h, sp, cfg, s, e)
    prev_days = load_days(h, sp, cfg, ps, pe)
    miss = [f"{d:%d/%m} (" + ("cả hàng" if all(v[k] is None for k in KEYS) else
                              ", ".join(name for k, name, *_ in METRICS if v[k] is None)) + ")"
            for d, v in cur_days.items() if any(v[k] is None for k in KEYS)]
    if miss:
        print(f"[THIẾU] Chưa đủ số liệu: {'; '.join(miss)}. KHÔNG gửi.")
        sys.exit(2)
    cur, prev = aggregate(list(cur_days.values())), aggregate(list(prev_days.values()))
    if kind == "day":
        cur, prev = cur_days[s], prev_days[ps]
    rows = build_rows(prev, cur)
    progress = month_progress(h, sp, cfg, e)
    shop = cfg["shop_name"].upper()
    plat = cfg.get("platform", "Shopee")
    rng = lambda x, y: f"{x:%d/%m}" if x == y else (f"{x:%d}–{y:%d/%m}" if x.month == y.month else f"{x:%d/%m}–{y:%d/%m}")
    if kind == "day":
        meta = {"title": f"{shop} - Báo cáo {plat} ngày", "subtitle": f"{s:%d/%m/%Y}   ·   so sánh với {ps:%d/%m/%Y}",
                "prev_col": f"{ps:%d/%m}", "cur_col": f"{s:%d/%m}", "prev_word": "hôm trước"}
        heading, fname = f"Báo cáo ngày {s:%d/%m/%Y}", f"bao_cao_{s:%d%m%Y}.png"
    elif kind == "week":
        meta = {"title": f"{shop} - Báo cáo {plat} tuần", "subtitle": f"{rng(s, e)}/{e:%Y}   ·   so sánh với {rng(ps, pe)}/{pe:%Y}",
                "prev_col": rng(ps, pe), "cur_col": rng(s, e), "prev_word": "tuần trước"}
        heading, fname = f"Báo cáo tuần {rng(s, e)}/{e:%Y}", f"bao_cao_tuan_{s:%d%m%Y}.png"
    else:
        full = (e + dt.timedelta(days=1)).day == 1
        meta = {"title": f"{shop} - Báo cáo {plat} tháng {s:%m/%Y}",
                "subtitle": f"{rng(s, e)}/{e:%Y}   ·   so sánh với {rng(ps, pe)}/{pe:%Y}" + ("" if full else " (cùng số ngày)"),
                "prev_col": f"T{ps.month}" if full else rng(ps, pe), "cur_col": f"T{s.month}" if full else rng(s, e),
                "prev_word": "tháng trước"}
        heading, fname = f"Báo cáo tháng {s:%m/%Y}" + ("" if full else f" (đến {e:%d/%m})"), f"bao_cao_thang_{s:%m%Y}.png"
    lien_quan = {**load_days(h, sp, cfg, max(e.replace(day=1), cfg["_first_date"]), e), **prev_days, **cur_days}
    note = ghi_chu_huy_hoan(lien_quan, dt.datetime.now(VN_TZ).date())
    out = render(cfg, rows, meta, os.path.join(a.out or HERE, fname), progress, note)
    text = caption(cfg, rows, heading, progress, note)
    print(f"[OK] Đã tạo ảnh {out}")
    print(text)
    if a.no_send:
        return
    key = upload_image(h, out)
    if a.dm:  # nhắn riêng mọi người đã tự "bật báo cáo" với bot Lark (KV larkuser:)
        users = lark_dm_recipients(cfg)
        sent, fail = [], []
        for oid, name in users:
            try:
                send_msg(h, "open_id", oid, "text", {"text": text})
                send_msg(h, "open_id", oid, "image", {"image_key": key})
                sent.append(name or ("…" + oid[-6:]))
            except RuntimeError as e:
                fail.append(f"{name or oid[-6:]}: {e}")
        if users and not sent:
            raise RuntimeError("Nhắn riêng lỗi hết: " + "; ".join(fail))
        print(f"[OK] Đã nhắn riêng {len(sent)} người ({', '.join(sent) or 'chưa ai bật báo cáo'})" + (f"; lỗi: {'; '.join(fail)}" if fail else ""))
    if a.group:  # nhóm Lark nội bộ: --chat <id> hoặc mọi nhóm bot tự nhận (lỗi không chặn kênh khác)
        try:
            groups = [(a.chat, a.chat)] if a.chat else lark_groups(cfg)
            sent, fail = [], []
            for cid, name in groups:
                try:
                    send_msg(h, "chat_id", cid, "text", {"text": text})
                    send_msg(h, "chat_id", cid, "image", {"image_key": key})
                    sent.append(name or cid)
                except RuntimeError as e:
                    fail.append(f"{name or cid}: {e}")
            print(f"[OK] Nhóm nội bộ Lark: đã gửi {len(sent)} nhóm ({', '.join(sent) or 'không có nhóm nào'})" + (f"; lỗi: {'; '.join(fail)}" if fail else ""))
        except (RuntimeError, requests.RequestException) as e:
            print("[LỖI NHÓM LARK]", e)
    if a.webhook:
        send_webhook(sec, "text", {"text": text})
        send_webhook(sec, "image", {"image_key": key})
        print("[OK] Đã gửi vào nhóm khách qua webhook")
    if a.telegram:  # lỗi Telegram không chặn các kênh khác
        try:
            ok, fail = send_telegram(cfg, out, text)
            print(f"[OK] Telegram: đã gửi {ok} người/nhóm" + (f"; lỗi: {'; '.join(fail)}" if fail else ""))
        except (RuntimeError, requests.RequestException) as e:
            print("[LỖI TELEGRAM]", e)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("init")
    p = sub.add_parser("read"); p.add_argument("--date")
    p = sub.add_parser("write"); p.add_argument("--date", required=True); p.add_argument("--json", required=True)
    p = sub.add_parser("send")
    p.add_argument("--date"); p.add_argument("--chat"); p.add_argument("--out")
    p.add_argument("--period", choices=["day", "week", "month"], default="day")
    for f in ("dm", "group", "webhook", "telegram", "no_send"):
        p.add_argument("--" + f.replace("_", "-"), dest=f, action="store_true")
    a = ap.parse_args()
    try:
        cfg, sec = load_config(), load_secrets()
        h = get_headers(sec)
        {"check": cmd_check, "init": cmd_init, "read": cmd_read, "write": cmd_write, "send": cmd_send}[a.cmd](cfg, sec, h, a)
    except (RuntimeError, requests.RequestException, OSError, ValueError, KeyError) as e:
        print("[LỖI]", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
