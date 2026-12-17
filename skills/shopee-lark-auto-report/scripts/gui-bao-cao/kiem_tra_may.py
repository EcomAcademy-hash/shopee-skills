# -*- coding: utf-8 -*-
"""Kiểm tra máy trước khi bật lịch gửi báo cáo bằng Task Scheduler.
CHỈ ĐỌC: không gửi tin, không ghi Lark Sheet, không đặt lịch, không cài gì.
Không in khóa/token/webhook: lỗi chỉ in loại lỗi, nội dung được che."""
import datetime as dt
import importlib
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "ket_qua_kiem_tra.txt")
LINES, SECRETS = [], set()
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def say(tag, text):
    for s in sorted(SECRETS, key=len, reverse=True):
        text = text.replace(s, "***")
    LINES.append(f"[{tag}] {text}")
    print(LINES[-1], flush=True)


def step(name, fn):
    try:
        say("OK", f"{name}: {fn()}")
        return True
    except Exception as e:
        # Lỗi mạng của requests có thể chứa URL kèm token -> chỉ in loại lỗi
        msg = str(e)[:200] if type(e) in (RuntimeError, AssertionError) else ""
        say("LỖI", f"{name}: {type(e).__name__} {msg}".rstrip())
        return False


def main():
    say("OK", f"Thời gian: {dt.datetime.now().astimezone():%d/%m/%Y %H:%M:%S %z}")
    say("OK", f"Python {sys.version.split()[0]} tại {sys.executable}")
    miss = []
    for mod, pkg in (("requests", "requests"), ("PIL", "pillow")):
        try:
            say("OK", f"Thư viện {pkg} {getattr(importlib.import_module(mod), '__version__', '?')}")
        except ImportError:
            miss.append(pkg)
            say("THIẾU", f"Thư viện {pkg}")
    need = ("lark_report.py", "config.json", "lark.txt")
    absent = [f for f in need if not os.path.isfile(os.path.join(ROOT, f))]
    say("THIẾU" if absent else "OK", "File: " + (", ".join(absent) if absent else "đủ file bắt buộc"))
    if os.name == "nt":
        fonts = [f for f in ("arial.ttf", "arialbd.ttf") if not os.path.isfile(os.path.join(r"C:\Windows\Fonts", f))]
        say("THIẾU" if fonts else "OK", "Phông Arial: " + (", ".join(fonts) if fonts else "có đủ thường + đậm"))

        def sched():
            r = subprocess.run(["schtasks", "/query", "/fo", "CSV", "/nh"], capture_output=True, timeout=60)
            assert r.returncode == 0, f"schtasks trả mã {r.returncode}"
            return "đọc được"
        step("Task Scheduler", sched)
    if miss or absent:
        say("DỪNG", "Cần bổ sung phần THIẾU rồi chạy lại để kiểm tra kết nối.")
        return

    import requests
    sys.path.insert(0, ROOT)
    import lark_report as L
    cfg, sec, cf = L.load_config(), L.load_secrets(), L.load_kv_file("cloudflare.txt")
    SECRETS.update(v for v in list(sec.values()) + list(cf.values()) if len(v) >= 6)
    tok = cf.get("TG_BOT_TOKEN", "")
    tok = ":".join(tok.split(":")[-2:]) if tok.count(":") > 1 else tok
    if tok:
        SECRETS.add(tok)
    ch = cfg.get("channels", [])
    say("OK" if ch else "THIẾU", "Kênh gửi: " + (", ".join(ch) or "config.channels đang trống"))
    if "webhook" in ch:
        say("OK" if sec.get("WEBHOOK") else "THIẾU", "Webhook nhóm ngoài: " + ("đã có" if sec.get("WEBHOOK") else "chưa có") + " (không gọi thử)")
    st = {}

    def lark():
        st["h"] = L.get_headers(sec)
        return "đăng nhập bot được"

    def sheet():
        sp = L.spreadsheet_token(st["h"], cfg)
        day = L.parse_day(None)
        d = L.load_days(st["h"], sp, cfg, day, day)[day]
        lack = [k for k in L.KEYS if d[k] is None]
        return f"ngày {day:%d/%m/%Y} " + ("đủ số" if not lack else "thiếu " + ", ".join(lack))

    def me():
        a = str(cfg.get("manager_open_id", ""))
        assert a.startswith("ou_"), "config.manager_open_id phải bắt đầu bằng ou_"
        st["me"] = a
        return "đã có"

    def kv():
        dm = L.lark_dm_recipients(cfg)
        st["dm"] = dm
        return f"nhắn riêng Lark {len(dm)} người, nhóm nội bộ {len(L.lark_groups(cfg))}, Telegram {len(L.telegram_recipients(cfg, cf)) if 'telegram' in ch else 'không dùng'}"

    def tg():
        assert tok, "chưa có TG_BOT_TOKEN"
        r = requests.get(f"https://api.telegram.org/bot{tok}/getMe", timeout=20)
        assert r.status_code == 200 and r.json().get("ok"), f"HTTP {r.status_code}"
        return "kết nối được"

    if step("Lark", lark):
        step("Lark Sheet (chỉ đọc)", sheet)
    step("ID nhắn riêng quản lý", me)
    if step("Danh sách người nhận (chỉ đọc)", kv) and st.get("me"):
        say("OK", "Quản lý có trong danh sách nhắn riêng báo cáo: " + ("có" if st["me"] in [i for i, _ in st["dm"]] else "KHÔNG"))
    if "telegram" in ch:
        step("Telegram bot", tg)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        say("LỖI", f"Dừng giữa chừng: {type(e).__name__}")
    with open(OUT, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(LINES) + "\n")
    print("\nDa luu ket qua:", OUT)
