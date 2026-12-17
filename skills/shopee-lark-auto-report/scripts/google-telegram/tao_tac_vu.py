#!/usr/bin/env python3
"""In nội dung tác vụ hẹn giờ (nhánh Google Sheet + Telegram), đã điền thông tin shop.
python3 tao_tac_vu.py --shop "Tên shop" --user <tài khoản shop> --sheet <link hoặc mã file> --browser <deviceId>"""
import argparse, os, re, sys
P = argparse.ArgumentParser()
for x in ('shop', 'user', 'sheet', 'browser'): P.add_argument('--' + x, required=True)
a = P.parse_args(); m = re.search(r'/d/([\w-]{20,})', a.sheet); sid = m[1] if m else a.sheet
if not re.fullmatch(r'[\w.\-]+', a.user): sys.exit('[LỖI] Tài khoản shop không hợp lệ: lấy đúng tên ở góc trên phải Kênh Người bán.')
if not re.fullmatch(r'[\w-]{20,}', sid): sys.exit('[LỖI] Link Google Sheet không đúng.')
if not re.fullmatch(r'[0-9a-fA-F-]{20,}', a.browser): sys.exit('[LỖI] Mã trình duyệt không đúng: lấy từ list_connected_browsers.')
t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tac-vu-mau.txt'), encoding='utf-8').read()
for k, v in {'<TEN_SHOP>': re.sub(r'[\r\n]+', ' ', a.shop).strip(), '<SHOP_USER>': a.user, '<SHEET_ID>': sid, '<BROWSER_ID>': a.browser}.items(): t = t.replace(k, v)
print(t)
