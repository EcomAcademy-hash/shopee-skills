#!/usr/bin/env python3
"""Kiểm tra và đóng gói từng skill trong skills/ thành tai-ve/<tên>.zip.

Chạy sau mỗi lần sửa skill:  python3 cong-cu/dong_goi.py
Dừng, không đóng gói, nếu thấy file khoá hoặc chuỗi giống mã bí mật.
"""
import pathlib, re, sys, zipfile

GOC = pathlib.Path(__file__).resolve().parent.parent
CAM = {"lark.txt", "google.txt", "cloudflare.txt", "config.json", ".dev.vars"}
MAU = {
    "App ID Lark": r"cli_[0-9a-f]{16}",
    "ID người/nhóm Lark": r"\bo[uc]_[0-9a-f]{20,}",
    "webhook Lark": r"bot/v2/hook/[0-9a-f]{8}-[0-9a-f-]{20,}",
    "mã bot Telegram": r"\b\d{8,10}:AA(?!x{5})[\w-]{30,}",
    "mã GitHub": r"\bgh[pousr]_\w{30,}",
    "link Lark của shop": r"larksuite\.com/(?:wiki|sheets|base)/\w{15,}",
    "Apps Script đã triển khai": r"script\.google\.com/macros/s/AKfyc[\w-]{20,}",
}


def kiem(d):
    loi = []
    dau = re.search(r"^name:\s*[\"']?([\w-]+)", (d / "SKILL.md").read_text("utf-8"), re.M)
    if not dau or dau[1] != d.name:
        loi.append(f"{d.name}/SKILL.md: name không khớp tên thư mục")
    for f in d.rglob("*"):
        if not f.is_file():
            continue
        if f.name in CAM:
            loi.append(f"{f.relative_to(GOC)}: file khoá/cấu hình riêng")
        chu = f.read_text("utf-8", errors="ignore")
        loi += [f"{f.relative_to(GOC)}: giống {ten}" for ten, m in MAU.items() if re.search(m, chu)]
    return loi


def main():
    ds = sorted(p for p in (GOC / "skills").iterdir() if (p / "SKILL.md").exists())
    loi = [x for d in ds for x in kiem(d)]
    if loi:
        sys.exit("[DỪNG] Chưa đóng gói:\n  " + "\n  ".join(loi))
    ra = GOC / "tai-ve"
    ra.mkdir(exist_ok=True)
    for cu in ra.glob("*.zip"):
        cu.unlink()
    for d in ds:
        with zipfile.ZipFile(ra / f"{d.name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(d.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts:
                    # Giờ cố định để skill không đổi thì file zip cũng không đổi
                    tt = zipfile.ZipInfo(str(f.relative_to(d.parent)), (2026, 1, 1, 0, 0, 0))
                    tt.compress_type, tt.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                    z.writestr(tt, f.read_bytes())
        print(f"[OK] {d.name}.zip")


if __name__ == "__main__":
    main()
