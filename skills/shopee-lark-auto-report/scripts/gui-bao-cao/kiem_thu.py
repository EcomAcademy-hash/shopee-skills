# -*- coding: utf-8 -*-
"""Kiểm thử giả lập cho gui_bao_cao.py. Mọi lệnh mạng bị thay bằng bản giả, đồng hồ và khóa đều giả."""
import datetime as dt
import importlib.util
import json
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import requests
from urllib3.exceptions import MaxRetryError, NewConnectionError

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
TMP = tempfile.mkdtemp(prefix="bao_cao_thu_")
GIA = ["FAKESECRET999", "FAKEHOOK777", "FAKESIGN888", "FAKECFTOKEN", "FAKETGTOKEN"]


class R:
    def __init__(s, d, code=200):
        s.d, s.status_code, s.headers = d, code, {"content-type": "application/json"}

    def json(s):
        if s.d is None:
            raise ValueError
        return s.d


class Net:
    """Mạng giả: ghi lại mọi tin gửi; 'hong' = hàm(noi, phan, lan) -> Exception | R | None."""
    def __init__(s):
        s.gui, s.bao, s.hong, s.sheet, s.lan = [], [], lambda *a: None, lambda: "du", {}
        s.mat_mang = lambda: False
        s.kv_hong = lambda p: False

    def _thu(s, noi, phan):
        s.lan[(noi, phan)] = n = s.lan.get((noi, phan), 0) + 1
        x = s.hong(noi, phan, n)
        if isinstance(x, Exception):
            raise x
        if x is None:
            s.gui.append((noi, phan))
        return x

    def post(s, url, **k):
        if s.mat_mang():
            raise khong_ket_noi(url)
        if "tenant_access_token" in url:
            return R({"code": 0, "tenant_access_token": "x"})
        if url.endswith("/im/v1/images"):
            return R({"code": 0, "data": {"image_key": "img"}})
        if url.endswith("/im/v1/messages"):
            b = k["json"]
            if b["receive_id"] == "ou_QUAN_LY":
                s.bao.append(json.loads(b["content"])["text"])
                return R({"code": 0})
            return s._thu(b["receive_id"], b["msg_type"]) or R({"code": 0})
        if "/hook/" in url:
            return s._thu("KHACH", k["json"]["msg_type"]) or R({"code": 0})
        if "/sendPhoto" in url:
            return s._thu("tg" + k["data"]["chat_id"], "photo") or R({"ok": True})
        raise AssertionError("POST lạ")

    def get(s, url, **k):
        if s.mat_mang():
            raise khong_ket_noi(url)
        if "get_node" in url:
            return R({"code": 0, "data": {"node": {"obj_type": "sheet", "obj_token": "sp"}}})
        if "/sheets/v2/" in url:
            a, b = url.rsplit("!", 1)[1].split(":")
            r1, r2 = int(a[1:]), int(b[1:])
            rows = [[(dt.date(2026, 10, 1) + dt.timedelta(days=r - 2) - dt.date(1899, 12, 30)).days,
                     3000000 + r, 2500000, 20, 18, 0.025, 900, 800, 1500000, 200000, 9000, 300] for r in range(r1, r2 + 1)]
            kieu = s.sheet()
            if kieu == "thieu":
                rows[-1][8] = None
            elif kieu == "lech":
                rows[-1][0] += 1
            elif kieu == "a_trong":
                rows[-1][0] = None
            return R({"code": 0, "data": {"valueRange": {"values": rows}}})
        kv = {"user:": {"user:1": {"name": "An"}, "user:2": {"name": "Binh"}},
              "larkgroup:": {"larkgroup:oc_A": {"name": "Noi bo", "approved": True}}, "larkuser:": {}}
        if url.endswith("/keys"):
            p = k["params"]["prefix"]
            if s.kv_hong(p):
                return R({"success": False, "errors": "x"})
            return R({"success": True, "result": [{"name": n} for n in kv[p]]})
        if "/values/" in url:
            n = url.rsplit("/", 1)[1]
            return R(next(v[n] for v in kv.values() if n in v))
        raise AssertionError("GET lạ")


def khong_ket_noi(url):
    return requests.ConnectionError(MaxRetryError(None, url, NewConnectionError(None, "khong ket noi " + url)))


class Ca:
    """1 tình huống: thư mục riêng, đồng hồ riêng."""
    def __init__(s, gio="09:00", duyet="01/12/2026", **cfg):
        s.root = tempfile.mkdtemp(dir=TMP)
        d = os.path.join(s.root, "gui-bao-cao")
        os.makedirs(d)
        shutil.copy(os.path.join(SRC, "lark_report.py"), s.root)
        shutil.copy(os.path.join(HERE, "gui_bao_cao.py"), d)
        s.ghi("config.json", json.dumps({"shop_name": "Shop Thu", "manager_open_id": "ou_QUAN_LY", "send_time": "09:00",
                                         "channels": ["webhook", "nhom_lark", "telegram", "dm"], "wiki_token": "w", "sheet_id": "S", "first_date": "01/10/2026",
                                         "first_row": 2, "monthly_target": 157000000, "cf_account_id": "acc", "tg_kv_namespace_id": "ns", **cfg}))
        s.ghi("lark.txt", "cli_fake\nFAKESECRET999\nhttps://open.larksuite.com/open-apis/bot/v2/hook/FAKEHOOK777\nFAKESIGN888\n")
        s.ghi("cloudflare.txt", "CF_API_TOKEN=FAKECFTOKEN\nTG_BOT_TOKEN=123456:FAKETGTOKEN\n")
        if duyet:
            s.ghi("gui-bao-cao/DA_DUYET.txt", duyet)
        s.net, s.d = Net(), d
        hh, mm = map(int, gio.split(":"))
        s.gio = dt.datetime(2026, 12, 16, hh, mm, tzinfo=dt.timezone(dt.timedelta(hours=7)))
        s.ngu = None

    def ghi(s, p, t):
        with open(os.path.join(s.root, p), "w", encoding="utf-8") as f:
            f.write(t)

    def chay(s, che_do="--tu-dong"):
        for m in ("lark_report", "rb"):
            sys.modules.pop(m, None)
        path0, argv0 = list(sys.path), sys.argv
        spec = importlib.util.spec_from_file_location("rb", os.path.join(s.d, "gui_bao_cao.py"))
        M = importlib.util.module_from_spec(spec)
        requests.post, requests.get = s.net.post, s.net.get
        out, sys.stdout = sys.stdout, open(os.devnull, "w", encoding="utf-8")
        try:
            spec.loader.exec_module(M)
            assert os.path.dirname(M.L.__file__) == s.root

            def sl(x):
                s.gio += dt.timedelta(seconds=x)
                if s.ngu:
                    s.gio = s.ngu
            M.now, M.sleep = (lambda: s.gio), sl
            sys.argv = ["x", che_do]
            s.M = M
            return M.main()
        finally:
            sys.stdout.close()
            sys.stdout, sys.argv, sys.path[:] = out, argv0, path0

    def log(s):
        t = ""
        for r, _, fs in os.walk(s.d):
            for f in fs:
                if f.endswith((".log", ".json")):
                    t += open(os.path.join(r, f), encoding="utf-8").read()
        return t


DU = sorted([("KHACH", "text"), ("KHACH", "image"), ("oc_A", "text"), ("oc_A", "image"), ("tg1", "photo"), ("tg2", "photo")])
KQ = []


def ca(ten):
    def deco(fn):
        try:
            fn()
            KQ.append(True)
            print(f"[ĐẠT] {ten}")
        except Exception as e:
            KQ.append(False)
            print(f"[KHÔNG ĐẠT] {ten}: {type(e).__name__} {e}")
    return deco


def dung(c, gui=DU, bao=1):
    assert sorted(c.net.gui) == sorted(gui), f"đã gửi {c.net.gui}"
    assert len(c.net.bao) == bao, f"số tin báo quản lý {len(c.net.bao)}: {c.net.bao}"


@ca("Đủ số: mỗi nơi nhận đúng 1 lần; chạy lần 2 và bấm gửi bù đều không gửi trùng")
def _():
    c = Ca(); assert c.chay() == 0; dung(c); assert c.net.bao[0].startswith("✅")
    c.chay(); c.chay("--bu"); dung(c)


@ca("Thiếu số, 9:10 có số: chờ rồi gửi")
def _():
    c = Ca(); c.net.sheet = lambda: "thieu" if c.gio.time() < dt.time(9, 10) else "du"
    assert c.chay() == 0; dung(c); assert c.gio.time() == dt.time(9, 10)


@ca("Thiếu số tới 9:30: không gửi khách, báo quản lý ô thiếu; điền xong gửi bù được")
def _():
    c = Ca(); c.net.sheet = lambda: "thieu"
    assert c.chay() == 2; dung(c, []); assert c.gio.time() == dt.time(9, 30)
    assert "15/12 (" in c.net.bao[0] and "Chi phí Ads" not in c.net.bao[0] and "Doanh số Ads" in c.net.bao[0]
    c.net.sheet = lambda: "du"; c.chay("--bu"); dung(c, DU, 2)


for kieu, chu in (("lech", "không khớp ngày"), ("a_trong", "ô A trống")):
    @ca(f"Sheet lỗi '{chu}': không thử lại, không gửi, báo ngay")
    def _():
        c = Ca(); c.net.sheet = lambda: kieu
        assert c.chay() == 1; dung(c, []); assert c.gio.time() == dt.time(9, 0) and chu in c.net.bao[0]


@ca("Telegram lỗi 1 người ở lượt 1: lượt 2 chỉ gửi lại người đó")
def _():
    c = Ca(); c.net.hong = lambda n, p, l: R({"ok": False, "description": "Too Many"}, 429) if n == "tg2" and l == 1 else None
    assert c.chay() == 0; dung(c); assert c.net.lan[("tg2", "photo")] == 2 and c.net.lan[("tg1", "photo")] == 1
    assert "[LỖI TELEGRAM]" in c.log()


@ca("Nhóm Lark lỗi cả 2 lượt: thử lại đúng 1 lần, kênh khác nhận 1 lần, báo quản lý")
def _():
    c = Ca(); c.net.hong = lambda n, p, l: R({"code": 230002, "msg": "x"}, 400) if n == "oc_A" else None
    assert c.chay() == 1; dung(c, [x for x in DU if x[0] != "oc_A"]); assert c.net.lan[("oc_A", "text")] == 2
    assert "[LỖI NHÓM LARK]" in c.log(); c.chay(); assert c.net.lan[("oc_A", "text")] == 2


@ca("Nhóm khách đã nhận chữ, ảnh lỗi: chỉ gửi lại ảnh")
def _():
    c = Ca(); c.net.hong = lambda n, p, l: R({"code": 9499, "msg": "x"}) if (n, p, l) == ("KHACH", "image", 1) else None
    assert c.chay() == 0; dung(c); assert c.net.lan[("KHACH", "text")] == 1


for ten, loi in (("hết thời gian chờ", lambda: requests.ReadTimeout("x")), ("máy chủ lỗi 502", lambda: R(None, 502)),
                 ("đứt kết nối giữa chừng", lambda: requests.ConnectionError("reset"))):
    @ca(f"Nhóm khách {ten}: không tự gửi lại, báo quản lý 'KHÔNG RÕ'")
    def _():
        c = Ca(); c.net.hong = lambda n, p, l: loi() if (n, p) == ("KHACH", "image") else None
        assert c.chay() == 1; dung(c, [x for x in DU if x != ("KHACH", "image")]); assert "KHÔNG RÕ" in c.net.bao[0]
        c.chay(); c.chay("--bu"); assert c.net.lan[("KHACH", "image")] == 1


@ca("Máy tắt đúng lúc đang gửi: bật lại không gửi trùng")
def _():
    class Tat(BaseException):
        pass
    c = Ca(); goc = c.net._thu

    def thu(n, p):
        goc(n, p)
        if (n, p) == ("KHACH", "text"):
            raise Tat
    c.net._thu = thu
    try:
        c.chay()
    except Tat:
        pass
    c.net._thu = goc; assert c.chay() == 1; dung(c); assert "KHÔNG RÕ" in c.net.bao[0]


@ca("Mất mạng lúc 9:00, có lại sau 2 phút: gửi đủ 1 lần, log không lộ khóa")
def _():
    c = Ca(); c.net.mat_mang = lambda: c.gio.time() < dt.time(9, 1)
    assert c.chay() == 0; dung(c)


@ca("Không kết nối được webhook và Telegram: log và tin báo không lộ khóa")
def _():
    c = Ca(); c.net.hong = lambda n, p, l: khong_ket_noi("/open-apis/bot/v2/hook/FAKEHOOK777 /bot123456:FAKETGTOKEN/sendPhoto") if n != "oc_A" else None
    assert c.chay() == 1; t = c.log() + "".join(c.net.bao); assert "***" in t and not [g for g in GIA if g in t]


@ca("Không đọc được danh sách Telegram ở lượt 1: lượt 2 gửi, không trùng kênh khác")
def _():
    c = Ca(); c.net.kv_hong = lambda p: p == "user:" and c.gio.time() < dt.time(9, 1)
    assert c.chay() == 0; dung(c)


@ca("Máy bật 10:15: chạy bù, gửi bình thường")
def _():
    c = Ca("10:15"); assert c.chay() == 0; dung(c)


@ca("Máy bật sau 12:00: không gửi, chỉ báo quản lý; bấm gửi bù thì gửi")
def _():
    c = Ca("12:00"); assert c.chay() == 1; dung(c, []); assert c.chay("--bu") == 0; dung(c, DU, 2)


@ca("Máy ngủ trong lúc chờ, thức dậy 15:00: không gửi, báo quản lý")
def _():
    c = Ca(); c.net.sheet = lambda: "thieu" if c.gio.hour < 12 else "du"; c.ngu = c.gio.replace(hour=15)
    assert c.chay() == 1; dung(c, [])


@ca("Chạy bù của hôm trước lúc 8:10: bỏ qua, 9:00 vẫn gửi bình thường")
def _():
    c = Ca("08:10"); assert c.chay() == 0; dung(c, [], 0); c.gio = c.gio.replace(hour=9, minute=0); assert c.chay() == 0; dung(c)


@ca("Chưa duyệt hoặc chưa tới ngày bắt đầu: không gửi gì")
def _():
    for d in (None, "17/12/2026"):
        c = Ca(duyet=d); assert c.chay() == 3 and c.chay("--bu") == 3; dung(c, [], 0)


@ca("Đang có phiên khác chạy: phiên thứ hai dừng ngay")
def _():
    c = Ca(); c.chay("--thu"); dung(c, [], 0)
    with c.M.khoa() as ok:
        assert ok and c.chay() == 4
    dung(c, [], 0)


@ca("File trạng thái hỏng: không gửi, báo quản lý")
def _():
    c = Ca(); os.makedirs(os.path.join(c.d, "trang_thai")); c.ghi("gui-bao-cao/trang_thai/2026-12-15.json", "{hong")
    assert c.chay() == 1; dung(c, [])


@ca("Brand inhouse, chỉ nhóm nội bộ, chưa cài bot hỏi đáp: gửi đúng nhóm cố định, không đụng kênh khác")
def _():
    c = Ca(channels=["nhom_lark"], lark_group_ids=["oc_A"], cf_account_id="", tg_kv_namespace_id="")
    assert c.chay() == 0; dung(c, [("oc_A", "text"), ("oc_A", "image")])


@ca("Chưa có nhóm nào được duyệt: báo quản lý, không báo thành công giả")
def _():
    c = Ca(channels=["nhom_lark"], lark_group_ids=[], tg_kv_namespace_id="")
    assert c.chay() == 1; dung(c, []); assert "chưa có nhóm" in c.net.bao[0]


@ca("Đổi giờ gửi sang 10:30: mọi mốc giờ dời theo")
def _():
    c = Ca("10:20", send_time="10:30"); assert c.chay() == 0; dung(c, [], 0)
    c.gio = c.gio.replace(minute=30); assert c.chay() == 0; dung(c)
    c = Ca("13:30", send_time="10:30"); assert c.chay() == 1; dung(c, []); assert "13:30" in c.net.bao[0]


shutil.rmtree(TMP, ignore_errors=True)
print(f"KẾT QUẢ GIẢ LẬP: {sum(KQ)}/{len(KQ)} đạt")
sys.exit(0 if all(KQ) else 1)
