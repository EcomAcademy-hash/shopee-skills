# -*- coding: utf-8 -*-
"""
gui_bao_cao.py - gửi báo cáo ngày đúng giờ config.send_time, không cần Claude.
Dùng lại các hàm của ..\\lark_report.py (không sửa file đó).

  python gui_bao_cao.py --thu [--date dd/mm/yyyy]   chỉ tạo ảnh + đếm người nhận, KHÔNG gửi
  python gui_bao_cao.py --canh-bao-thu              gửi 1 tin thử cho RIÊNG quản lý
  python gui_bao_cao.py --tu-dong                   Task Scheduler gọi lúc send_time
  python gui_bao_cao.py --bu                        người vận hành tự bấm gửi bù (được phép cả khi quá giờ)

Hai chế độ gửi thật chỉ chạy khi có DA_DUYET.txt (dòng đầu = ngày đầu tiên được gửi, dd/mm/yyyy).
Trạng thái từng người/nhóm nằm ở trang_thai\\<ngày báo cáo>.json:
  ok = đã gửi | loi = chắc chắn chưa gửi | khong_ro, dang_gui = không rõ, không bao giờ tự gửi lại
"""
import argparse
import contextlib
import datetime as dt
import io
import json
import os
import re
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import requests  # noqa: E402
import lark_report as L  # noqa: E402

with open(os.path.join(ROOT, "config.json"), encoding="utf-8-sig") as _f:
    CFG = json.load(_f)
SHOP = CFG["shop_name"]
GIO = dt.datetime.strptime(CFG.get("send_time", "09:00"), "%H:%M")
SOM_NHAT = (GIO - dt.timedelta(minutes=5)).time()    # chạy bù của hôm trước rơi vào sáng sớm -> bỏ qua, chờ giờ gửi
HAN_THIEU = (GIO + dt.timedelta(minutes=30)).time()  # quá giờ này vẫn thiếu số -> thôi
HAN_GUI = (GIO + dt.timedelta(hours=3)).time()       # từ giờ này không tự gửi
if not dt.time(0, 5) <= GIO.time() <= dt.time(20, 0):
    sys.exit("[LỖI] send_time phải trong khoảng 00:05-20:00")
CHO_THIEU, CHO_LOI = 300, 120
KENH_DU = [("webhook", "Nhóm khách Lark"), ("nhom_lark", "Nhóm nội bộ Lark"),
        ("telegram", "Telegram"), ("dm", "Nhắn riêng Lark (bật báo cáo)")]
TEN_KENH = dict(KENH_DU)
# config.channels: chỉ những kênh shop dùng. "webhook" = nhóm ngoài tổ chức (Custom Bot)
_sai = [k for k in CFG.get("channels", []) if k not in TEN_KENH]
KENH = [k for k in KENH_DU if k[0] in CFG.get("channels", [])]
if _sai or not KENH:
    sys.exit(f"[LỖI] config.channels trống hoặc sai: {_sai}. Chọn trong {list(TEN_KENH)}")
BI_MAT = set()


def now():
    return dt.datetime.now(L.VN_TZ)


def sleep(s):
    time.sleep(s)


# ---------------- log, che khóa ----------------
def che(s):
    s = str(s)
    for k in sorted(BI_MAT, key=len, reverse=True):
        s = s.replace(k, "***")
    s = re.sub(r"/hook/[^\s'\")]+", "/hook/***", s)
    s = re.sub(r"/bot\d+:[\w-]+", "/bot***", s)
    return re.sub(r"Bearer\s+\S+", "Bearer ***", s)


def log(s):
    line = f"{now():%H:%M:%S} {che(s)}"
    print(line, flush=True)
    try:
        os.makedirs(os.path.join(HERE, "log"), exist_ok=True)
        with open(os.path.join(HERE, "log", f"{now():%Y-%m-%d}.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def nap():
    cfg, sec, cf = L.load_config(), L.load_secrets(), L.load_kv_file("cloudflare.txt")
    tok = cf.get("TG_BOT_TOKEN", "")
    if tok.count(":") > 1:  # giống lark_report.send_telegram
        tok = ":".join(tok.split(":")[-2:])
    BI_MAT.update(v for v in [*sec.values(), *cf.values(), tok] if len(v) >= 6)
    return cfg, sec, cf, tok


def id_quan_ly():
    return CFG["manager_open_id"]


def bao_quan_ly(text):
    """Nhắn riêng đúng 1 người (quản lý), không dùng danh sách --dm."""
    log("Báo quản lý: " + text.replace("\n", " | "))
    for i in range(3):
        try:
            L.send_msg(L.get_headers(L.load_secrets()), "open_id", id_quan_ly(), "text", {"text": che(text)})
            log("Đã nhắn riêng quản lý")
            return True
        except Exception as e:
            log(f"Nhắn quản lý lỗi lần {i + 1}: {type(e).__name__} {e}")
            if phan_loai(e) == "khong_ro":
                return False
            if i < 2:
                sleep(60)
    return False


# ---------------- trạng thái ----------------
class TrangThai:
    def __init__(self, day):
        self.path = os.path.join(HERE, "trang_thai", f"{day:%Y-%m-%d}.json")
        self.d = {"bao_cao": f"{day:%d/%m/%Y}", "xong": False, "luot": 0, "gui": {}}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.d = json.load(f)
            for muc in self.d["gui"].values():  # lần trước bị ngắt giữa lúc gửi
                for p, v in muc["phan"].items():
                    if v == "dang_gui":
                        muc["phan"][p] = "khong_ro"

    def luu(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.d, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        for i in range(10):
            try:
                os.replace(tmp, self.path)
                return
            except PermissionError:  # phần mềm diệt virus giữ file trong chốc lát
                if i == 9:
                    raise
                time.sleep(0.3)

    def muc(self, kenh, rid, ten):
        m = self.d["gui"].setdefault(f"{kenh}|{rid}", {"kenh": kenh, "phan": {}})
        m["ten"] = ten
        return m

    def dem(self, *loai):
        return [m for m in self.d["gui"].values() if any(v in loai for v in m["phan"].values())]


@contextlib.contextmanager
def khoa():
    """Chặn 2 phiên cùng lúc (kể cả lịch tự động và bấm tay)."""
    f = open(os.path.join(HERE, "dang_chay.lock"), "a+")
    try:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        yield False
        return
    try:
        yield True
    finally:
        f.close()


# ---------------- phân loại lỗi ----------------
def phan_loai(e):
    """'loi' = chắc chắn chưa gửi (được thử lại); 'khong_ro' = có thể đã gửi (không thử lại)."""
    if isinstance(e, requests.RequestException):
        if isinstance(e, requests.ConnectTimeout):
            return "loi"
        ly_do = type(getattr(e.args[0] if e.args else None, "reason", None)).__name__
        if ly_do in ("NewConnectionError", "NameResolutionError", "ConnectTimeoutError"):
            return "loi"
        return "loi" if "CERTIFICATE_VERIFY_FAILED" in str(e) else "khong_ro"
    if isinstance(e, RuntimeError):
        s = str(e)
        http = re.search(r"HTTP (\d{3})", s)
        if http and http.group(1)[0] == "4":
            return "loi"
        if http and http.group(1)[0] == "5":
            return "khong_ro"
        code = re.search(r"code=(-?\d+)", s)
        return "loi" if code and int(code.group(1)) != 0 else "khong_ro"
    return "khong_ro"


def gui_anh_telegram(tok, cid, anh, text):
    with open(anh, "rb") as f:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendPhoto",
                          data={"chat_id": cid, "caption": text[:1000]}, files={"photo": f}, timeout=30)
    try:
        d = r.json()
    except ValueError:
        d = {}
    if not d.get("ok"):
        raise RuntimeError(f"Telegram: HTTP {r.status_code}, {d.get('description', 'không có mô tả')}")


# ---------------- các bước ----------------
def tao_bao_cao(day, out):
    """Gọi 'lark_report.py send --no-send' -> (mã thoát, toàn bộ chữ in ra, ảnh, nội dung tin)."""
    os.makedirs(out, exist_ok=True)
    anh = os.path.join(out, f"bao_cao_{day:%d%m%Y}.png")
    if os.path.exists(anh):
        os.remove(anh)
    buf, argv, ma = io.StringIO(), sys.argv, 0
    sys.argv = ["lark_report.py", "send", "--no-send", "--date", f"{day:%d/%m/%Y}", "--out", out]
    try:
        with contextlib.redirect_stdout(buf):
            L.main()
    except SystemExit as e:
        ma = e.code if isinstance(e.code, int) else 1
    except Exception as e:
        ma = 1
        buf.write(f"[LỖI] {type(e).__name__} {e}\n")
    finally:
        sys.argv = argv
    chu = buf.getvalue().strip()
    tin = chu.split("\n", 1)[1].strip() if ma == 0 and chu.startswith("[OK] Đã tạo ảnh") and "\n" in chu else ""
    if ma == 0 and not (os.path.isfile(anh) and f"{day:%d/%m/%Y}" in tin):
        ma, chu = 1, "[LỖI] lark_report.py báo OK nhưng thiếu ảnh hoặc nội dung tin"
    return ma, chu, anh, tin


def gui_phan(tt, muc, phan, fn):
    if muc["phan"].get(phan) in ("ok", "khong_ro"):
        return muc["phan"][phan]
    muc["phan"][phan] = "dang_gui"
    tt.luu()  # ghi trước khi gửi: nếu máy tắt giữa chừng sẽ không gửi trùng
    try:
        fn()
        kq = "ok"
    except Exception as e:
        kq = phan_loai(e)
        muc["loi"] = che(f"{type(e).__name__} {e}")[:200]
        dau = {"nhom_lark": "[LỖI NHÓM LARK]", "telegram": "[LỖI TELEGRAM]"}.get(muc["kenh"], "[LỖI]")
        log(f"{dau} {muc['ten']} / {phan}: {kq} - {muc['loi']}")
    muc["phan"][phan] = kq
    tt.luu()
    if kq == "ok":
        log(f"[OK] {TEN_KENH[muc['kenh']]} / {muc['ten']} / {phan}")
    return kq


def gui_lark(tt, muc, chu, anh):
    # Chữ chắc chắn lỗi thì chưa gửi ảnh, để giữ đúng thứ tự khi thử lại
    if gui_phan(tt, muc, "chu", chu) != "loi":
        gui_phan(tt, muc, "anh", anh)


def mot_luot(tt, anh, tin):
    """Gửi 1 lượt tới mọi nơi chưa xong. Trả về lỗi cấp kênh (chưa gửi được cho ai trong kênh đó)."""
    tt.d["luot"] += 1
    tt.luu()
    log(f"--- Lượt gửi {tt.d['luot']} ---")
    cfg, sec, cf, tok = nap()
    loi = {}

    def nguoi_nhan(kenh):
        if kenh == "webhook":
            if not sec.get("WEBHOOK"):
                raise RuntimeError("lark.txt chưa có WEBHOOK")
            return [("khach", "nhóm khách")]
        if kenh == "nhom_lark":
            ds = L.lark_groups(cfg)
            if not ds:
                raise RuntimeError("chưa có nhóm nội bộ nào được duyệt nhận báo cáo")
            return ds
        if kenh == "dm":
            return L.lark_dm_recipients(cfg)
        if not tok:
            raise RuntimeError("cloudflare.txt chưa có TG_BOT_TOKEN")
        return L.telegram_recipients(cfg, cf)

    h = key = loi_lark = None
    try:
        h = L.get_headers(sec)
        key = L.upload_image(h, anh)
    except Exception as e:
        loi_lark = che(f"{type(e).__name__} {e}")[:200]
        log(f"[LỖI] Chuẩn bị ảnh trên Lark: {loi_lark}")
    for kenh, _ in KENH:
        try:
            ds = nguoi_nhan(kenh)
            if kenh != "telegram" and loi_lark and ds:
                raise RuntimeError("chưa tải được ảnh lên Lark: " + loi_lark)
        except Exception as e:  # chưa gửi gì trong kênh này
            loi[kenh] = che(f"{type(e).__name__} {e}")[:200]
            log(f"[LỖI] {TEN_KENH[kenh]}: {loi[kenh]}")
            continue
        for rid, ten in ds:
            m = tt.muc(kenh, rid, ten or "…" + str(rid)[-4:])
            if kenh == "telegram":
                gui_phan(tt, m, "anh", lambda: gui_anh_telegram(tok, rid, anh, tin))
            elif kenh == "webhook":
                gui_lark(tt, m, lambda: L.send_webhook(sec, "text", {"text": tin}),
                         lambda: L.send_webhook(sec, "image", {"image_key": key}))
            else:
                loai = "chat_id" if kenh == "nhom_lark" else "open_id"
                gui_lark(tt, m, lambda: L.send_msg(h, loai, rid, "text", {"text": tin}),
                         lambda: L.send_msg(h, loai, rid, "image", {"image_key": key}))
    return loi


def tong_ket(tt, loi):
    dong = []
    for kenh, ten in KENH:
        ms = [m for m in tt.d["gui"].values() if m["kenh"] == kenh]
        if kenh == "dm" and not ms and kenh not in loi:
            continue
        ok = sum(all(v == "ok" for v in m["phan"].values()) for m in ms)
        if kenh in loi:
            dong.append(f"❌ {ten}: chưa gửi được ({loi[kenh]})")
        else:
            dong.append(f"{'✅' if ms and ok == len(ms) else '⚠️'} {ten}: {ok}/{len(ms)}")
        for m in ms:
            for p, v in m["phan"].items():
                if v != "ok":
                    dong.append(f"   - {m['ten']} / {'chữ' if p == 'chu' else 'ảnh'}: "
                                + ("KHÔNG RÕ đã gửi chưa, không tự gửi lại" if v == "khong_ro" else "chưa gửi được")
                                + f" ({m.get('loi', 'bị ngắt giữa chừng')})")
    return "\n".join(dong)


def duoc_duyet():
    p = os.path.join(HERE, "DA_DUYET.txt")
    if not os.path.isfile(p):
        return False
    with open(p, encoding="utf-8-sig") as f:
        return now().date() >= dt.datetime.strptime(f.readline().strip(), "%d/%m/%Y").date()


def chay(tu_dong):
    bat_dau = now()
    day = bat_dau.date() - dt.timedelta(days=1)
    ten = f"{SHOP} {day:%d/%m}"
    huong_dan = f"Gửi bù: bấm đúp gui_bu.bat trong thư mục {HERE}."
    log(f"=== Bắt đầu ({'tự động' if tu_dong else 'gửi bù'}), báo cáo ngày {day:%d/%m/%Y} ===")
    if not duoc_duyet():
        log("Chưa được duyệt gửi thật (DA_DUYET.txt). Dừng, không gửi gì.")
        return 3
    if tu_dong and bat_dau.time() < SOM_NHAT:
        log("Chạy bù quá sớm, bỏ qua, chờ tới giờ gửi.")
        return 0
    try:
        tt = TrangThai(day)
    except Exception as e:
        bao_quan_ly(f"❌ {ten}: file trạng thái hỏng ({type(e).__name__}). CHƯA gửi gì để tránh gửi trùng.")
        return 1
    if tt.d["xong"] or (tu_dong and tt.d["luot"] >= 2):
        log("Báo cáo ngày này đã xử lý xong trước đó, không gửi lại.")
        return 0

    def qua_gio():
        return tu_dong and (now().time() >= HAN_GUI or now().date() != bat_dau.date())

    def bao_qua_gio():
        bao_quan_ly(f"⏰ {ten}: đã quá {HAN_GUI:%H:%M} nên không tự gửi báo cáo. {huong_dan}")
        return 1

    # 1) Lấy số + dựng ảnh
    con_thu = tu_dong  # còn 1 lần thử lại (dùng chung cho cả phiên)
    while True:
        if qua_gio():
            return bao_qua_gio()
        ma, chu, anh, tin = tao_bao_cao(day, os.path.join(HERE, "anh"))
        log(f"Tạo báo cáo: mã {ma} - " + chu.split("\n")[0])
        if ma == 0:
            break
        if ma == 2:
            con_lai = (dt.datetime.combine(bat_dau.date(), HAN_THIEU, L.VN_TZ) - now()).total_seconds()
            if tu_dong and con_lai > 0:
                sleep(min(CHO_THIEU, con_lai))
                continue
            bao_quan_ly(f"⚠️ {ten}: CHƯA gửi báo cáo vì thiếu số.\n{chu}\nĐiền đủ số rồi gửi bù. {huong_dan}")
            return 2
        if "không khớp ngày" in chu or "ô A trống" in chu:
            bao_quan_ly(f"❌ {ten}: CHƯA gửi báo cáo, sheet bị lệch hàng hoặc thiếu ngày.\n{chu}\nCần sửa sheet trước khi gửi bù.")
            return 1
        if not con_thu:
            bao_quan_ly(f"❌ {ten}: CHƯA gửi báo cáo, lỗi khi lấy số.\n{chu}\n{huong_dan}")
            return 1
        con_thu = False
        sleep(CHO_LOI)

    # 2) Gửi; lỗi chắc chắn chưa gửi thì chờ 2 phút, thử lại đúng 1 lần
    if qua_gio():
        return bao_qua_gio()
    loi = mot_luot(tt, anh, tin)
    if con_thu and tt.d["luot"] < 2 and (loi or tt.dem("loi")):
        log("Có phần chưa gửi được, chờ 2 phút rồi thử lại 1 lần.")
        sleep(CHO_LOI)
        if not qua_gio():
            loi = mot_luot(tt, anh, tin)
    chua, kro = bool(loi or tt.dem("loi")), bool(tt.dem("khong_ro"))
    tt.d["xong"] = not chua
    tt.luu()
    kq = tong_ket(tt, loi)
    if not chua and not kro:
        bao_quan_ly(f"✅ {ten}: đã gửi báo cáo lúc {now():%H:%M}.\n{kq}\n\n{tin}")
        return 0
    them = f"\nPhần chưa gửi được: {huong_dan}" if chua else ""
    if kro:
        them += f"\nPhần KHÔNG RÕ: mở nhóm đó xem, nếu chưa có thì gửi tay ảnh {anh}"
    bao_quan_ly(f"⚠️ {ten}: báo cáo gửi chưa trọn vẹn.\n{kq}{them}")
    return 1


def thu(day):
    ma, chu, anh, _ = tao_bao_cao(day, os.path.join(HERE, "thu"))
    log(f"[THỬ] mã {ma}\n{chu}")
    if ma == 0:
        cfg, sec, cf, _ = nap()
        dem = {"webhook": lambda: int(bool(sec.get("WEBHOOK"))), "nhom_lark": lambda: len(L.lark_groups(cfg)),
               "telegram": lambda: len(L.telegram_recipients(cfg, cf)), "dm": lambda: len(L.lark_dm_recipients(cfg))}
        log("[THỬ] Sẽ gửi tới: " + ", ".join(f"{ten} {dem[k]()}" for k, ten in KENH) + ". KHÔNG gửi gì.")
    return ma


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("--thu", "--canh-bao-thu", "--tu-dong", "--bu"):
        g.add_argument(f, action="store_true")
    ap.add_argument("--date")
    a = ap.parse_args()
    if a.date and not a.thu:
        ap.error("--date chỉ dùng với --thu")
    try:
        with khoa() as duoc:
            if not duoc:
                log("Đang có phiên khác chạy, dừng.")
                return 4
            nap()  # nạp khóa vào danh sách che trước mọi thao tác khác
            if a.thu:
                return thu(L.parse_day(a.date))
            if a.canh_bao_thu:
                return 0 if bao_quan_ly(f"🔔 Tin thử từ script gửi báo cáo {SHOP} trên máy Windows. "
                                     "Chỉ người quản lý nhận tin này, chưa gửi gì cho nhóm.") else 1
            return chay(a.tu_dong)
    except Exception as e:
        log(f"[LỖI] Dừng giữa chừng: {type(e).__name__} {e}")
        if a.tu_dong or a.bu:
            bao_quan_ly(f"❌ {SHOP}: script gửi báo cáo dừng giữa chừng ({type(e).__name__}). Xem log trong {HERE}.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
