#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""viec.py - bảng duyệt ảnh & video trên Lark Sheet HOẶC Google Sheet (dùng chung cho 3 skill: tạo ảnh, tạo video, đăng Shopee Video).
Loại bảng tự nhận theo "link" trong config.json: larksuite/feishu -> Lark (cần lark.txt), docs.google.com -> Google.
Google mặc định đi qua kết nối Google Sheets của Claude (không cần khoá): Claude đọc bảng vào bang.json trước mỗi lệnh, script in ra ô cần ghi để Claude ghi.
Có google.txt thì đi qua cầu nối Apps Script (nâng cao).

CHẠY ONLINE (mặc định với Google Sheet): không cần thư mục trên máy. Cấu hình nằm ở tab CÀI ĐẶT ẢNH & VIDEO, kết quả nằm trong Google Drive,
script chạy trong môi trường của Claude nên tài khoản Claude nào có quyền sửa file cũng làm tiếp được. Mỗi cuộc trò chuyện bắt đầu bằng lệnh mo.

  python3 viec.py mo --link L --ten "Quân"    mở bảng để làm online (đọc cài đặt từ caidat.json)
  python3 viec.py giu ID                      xác nhận đã giữ được việc sau start (chống 2 tài khoản làm trùng)
  python3 viec.py nhan ID --dong-y            nhận tiếp việc đang dở của người khác, CHỈ khi người dùng đồng ý
  python3 viec.py nang-cap --sheet-id S --so-cot N   bảng tạo từ bản cũ: thêm cột Người đang làm và tab cài đặt

CHỈ đọc/ghi bảng duyệt. Không đụng Shopee, không gọi nền tảng AI.
Cùng thư mục (hoặc thư mục cha): config.json, lark.txt hoặc google.txt (bí mật, KHÔNG in ra).

  python3 viec.py chan-doan                   tìm chỗ hỏng kết nối, in nguyên nhân + cách sửa + ai làm
  python3 viec.py check                       kiểm tra kết nối, tab, quyền
  python3 viec.py setup                       tạo tab bảng duyệt (chạy 1 lần; có tab rồi thì không tạo lại)
  python3 viec.py mau                         thêm 4 dòng THU- để chạy thử
  python3 viec.py todo --loai anh|video|dang  JSON việc ĐƯỢC PHÉP làm + việc bị chặn kèm lý do
  python3 viec.py start ID                    giữ việc trước khi làm (kiểm lại ô Duyệt ngay lúc đó)
  python3 viec.py done ID --file F [--link URL] [--link-nhe URL] [--preview anh.jpg] [--dinh-kem ban-nhe.mp4] [--note ".."]
  python3 viec.py kich-ban ID --file kb.txt --credit N   gửi kịch bản video lên bảng chờ duyệt (N = credit dự kiến)
  python3 viec.py credit ID --them N          cộng credit NGAY sau mỗi lần bấm tạo clip
  python3 viec.py fail ID --note "lý do"
  python3 viec.py metrics ID --xem N --thich N --binh-luan N     số liệu sau 24 giờ
  python3 viec.py notify [--dry-run]          bot nhắn nhóm trong config.notify_chats

Thêm --thu: CHẠY THỬ, chỉ thấy dòng có mã THU-...; không có --thu thì bỏ qua mọi dòng THU-.
Mã thoát: 0 xong, 1 lỗi, 2 không được phép làm (chưa duyệt, thiếu thông tin, đã có người làm).
"""
import argparse, copy, datetime as D, json, os, re, secrets, sys, textwrap, urllib.error, urllib.request

try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
H = os.path.dirname(os.path.abspath(__file__))
BAN = '1.1.0'
B = 'https://open.larksuite.com/open-apis'
VN = D.timezone(D.timedelta(hours=7))
now = lambda: D.datetime.now(VN).replace(tzinfo=None, microsecond=0)
EPOCH = D.datetime(1899, 12, 30)

COLS = ['ma', 'loai', 'nguon', 'sp', 'yeu_cau', 'gio', 'tran', 'duyet',
        'tt', 'xem', 'kq', 'credit', 'ghi', 'luc', 'nt', 'gop_y', 'ai']
HEAD = ['Mã việc', 'Loại việc', 'Link ảnh gốc\n(hoặc mã việc nguồn)', 'Sản phẩm\n(tên + mã SP Shopee)',
        'Yêu cầu\n(Đăng video: caption + hashtag)', 'Làm từ lúc\n(trống = ngay)', 'Trần credit\n(cho Video)', 'DUYỆT LÀM',
        'Trạng thái', 'Xem trước', 'Kết quả lưu ở', 'Credit\nđã dùng', 'Claude ghi chú', 'Cập nhật lúc',
        'NGHIỆM THU', 'Góp ý sửa', 'Người đang làm']
L = {k: chr(65 + i) for i, k in enumerate(COLS)}
LAST, HR, R0 = chr(64 + len(COLS)), 4, 5          # hàng tiêu đề, hàng dữ liệu đầu tiên
LOAI = {'anh': 'Ảnh', 'video': 'Video', 'dang': 'Đăng video'}
PRE = {'Ảnh': 'A', 'Video': 'V', 'Đăng video': 'D'}
DUYET = ['Duyệt', 'Không làm']
NT = ['Đạt', 'Làm lại']
TT = ['Đang làm', 'Chờ duyệt kịch bản', 'Làm xong', 'Đã đăng', 'Chờ nguồn', 'Thiếu thông tin', 'Lỗi', 'Bỏ qua']
MA = re.compile(r'^(THU-)?([AVD])(\d+)$')
TAB = 'DUYỆT ẢNH & VIDEO'
RONG = [90, 95, 230, 190, 260, 125, 100, 110, 125, 110, 230, 75, 260, 125, 110, 200, 150]
TAB_CD, SID_V, SID_CD = 'CÀI ĐẶT ẢNH & VIDEO', 17122026, 17122027
CAI = [('shop_name', 'Tên shop', '', 'Vd: Shop ABC'), ('shop_user', 'Tài khoản shop', '', 'Đúng chữ ở góc trên phải Kênh Người bán. Sai shop thì Claude không đăng'),
       ('drive', 'Thư mục Drive lưu kết quả', '', 'Link thư mục. Chia sẻ quyền Người chỉnh sửa cho mọi người cùng làm'), ('logo', 'Logo', '', 'Link Drive ảnh PNG. Để trống = không gắn logo'),
       ('nen_tang_anh', 'Nền tảng tạo ảnh', 'Google Flow', ''), ('nen_tang_video', 'Nền tảng tạo video', 'Google Flow', ''),
       ('toi_da_dang_moi_ngay', 'Số video đăng tối đa mỗi ngày', '2', ''), ('dang_tu_dong', 'Tự đăng không hỏi lại', 'Không', 'Có / Không. Chọn Có thì vẫn phải xác nhận với Claude một lần khi tạo lịch tự chạy'),
       ('phien_ban', 'Phiên bản', BAN, 'Claude tự ghi, không sửa')]
DAU = [TAB, 'Người làm: mỗi việc 1 dòng, điền cột nền xanh nhạt, rồi chọn DUYỆT LÀM = Duyệt. Claude chỉ làm dòng đã Duyệt.\nClaude điền cột nền xám. Xem xong chọn NGHIỆM THU: Đạt, hoặc Làm lại kèm Góp ý sửa. Video duyệt 2 lần: kịch bản trước, video sau.',
       'Nối việc: Ảnh A1 Đạt → dòng Video ghi A1 ở cột C → Video V1 Đạt → dòng Đăng video ghi V1 ở cột C. Không sửa hàng tiêu đề.']
CHON = [('loai', list(PRE), ['#CFE3FA', '#E3D7F7', '#FBDDC2']), ('duyet', DUYET, ['#BFE8C9', '#E3E5E8']), ('nt', NT, ['#BFE8C9', '#FFD9A8']),
        ('tt', TT, ['#CFE3FA', '#E3D7F7', '#FFF0B3', '#BFE8C9', '#E3E5E8', '#FFD9A8', '#F9C6C6', '#E3E5E8'])]


def find(name):
    for p in (H, os.path.dirname(H)):
        f = os.path.join(p, name)
        if os.path.exists(f): return f
    sys.exit(f'[LỖI] Thiếu file {name} (cần ở cùng thư mục hoặc thư mục cha)')


CFG_F = os.path.join(H, 'config.json')
def cfg():
    if not os.path.exists(CFG_F): sys.exit('[LỖI] Thiếu config.json – Google Sheet: chạy lệnh mo; Lark: chép từ config.example.json')
    return json.load(open(CFG_F, encoding='utf-8-sig'))


_t = None
def call(m, p, b=None, raw=None):
    """raw = (thân bytes, content-type) cho tải file."""
    global _t
    if _t is None and 'tenant_access' not in p:
        ls = [l.strip() for l in open(find('lark.txt'), encoding='utf-8-sig') if l.strip() and not l.startswith('#')]
        d = {k.strip().upper(): v.strip() for k, v in (l.split('=', 1) for l in ls if re.match(r'^[A-Za-z_]+\s*=', l))}
        i, s = (d['APP_ID'], d['APP_SECRET']) if 'APP_ID' in d else ls[:2]
        _t = call('POST', '/auth/v3/tenant_access_token/internal', {'app_id': i, 'app_secret': s})['tenant_access_token']
    h = {'Content-Type': raw[1] if raw else 'application/json; charset=utf-8'}
    if _t: h['Authorization'] = 'Bearer ' + _t
    data = raw[0] if raw else json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request(B + p, data=data, headers=h, method=m)
    try: j = json.load(urllib.request.urlopen(r, timeout=90))
    except urllib.error.HTTPError as e:
        t = e.read()
        if b'no rule allows' in t: raise RuntimeError('Không gọi được Lark (mạng của Claude chặn tên miền)')
        try: j = json.loads(t)
        except ValueError: j = {'code': e.code, 'msg': 'HTTP lỗi'}
    except urllib.error.URLError as e: raise RuntimeError(f'Không gọi được Lark ({e.reason})')
    if j.get('code'): raise RuntimeError(f"{m} {p.split('?')[0]}: {j.get('code')} {j.get('msg')}")
    return j


# ---------- nhận loại bảng từ link ----------
def link():
    C = cfg(); u = C.get('link') or ''
    m = re.search(r'docs\.google\.com/spreadsheets/(?:u/\d+/)?d/([\w-]{20,})', u)
    if m: return 'google', m[1]
    if 'docs.google.com' in u or 'drive.google.com' in u: sys.exit('[LỖI] Link Google phải là Google Trang tính dạng docs.google.com/spreadsheets/d/... (file Excel trên Drive: mở rồi Lưu dưới dạng Google Trang tính)')
    m = re.search(r'(?:larksuite\.com|feishu\.cn)/(wiki|sheets)/(\w+)', u)
    if m: return 'lark', ('wiki' if m[1] == 'wiki' else 'sheet', m[2])
    if C.get('spreadsheet_token') or C.get('wiki_token'): return 'lark', None      # cấu hình bản cũ
    sys.exit('[LỖI] config.json chưa có link file Lark Sheet hoặc Google Sheet')
def GG(): return link()[0] == 'google'


def KN():
    """Google qua kết nối (connector) của Claude: script không tự gọi mạng."""
    return GG() and not any(os.path.exists(os.path.join(p, 'google.txt')) for p in (H, os.path.dirname(H)))


def ON():
    """Đang làm online: cấu hình ở tab cài đặt, kết quả ở Drive, nhiều tài khoản cùng làm."""
    return bool(cfg().get('online')) and KN()


BANG, _b, _goc, _ghi = os.path.join(H, 'bang.json'), None, [], []
def bang():
    """Nội dung tab do Claude vừa đọc bằng get_values. Mỗi lần ghi xong phải đọc lại, nên file chỉ dùng cho một lệnh ghi."""
    global _b, _goc
    if _b is None:
        cach = f"gọi get_values range \"'{TAB}'!A{HR}:{LAST}\" rồi ghi NGUYÊN kết quả values (giữ cả hàng trống []) vào bang.json, chạy lại lệnh"
        if not os.path.exists(BANG): sys.exit(f'[CẦN ĐỌC BẢNG] {cach}')
        if D.datetime.now().timestamp() - os.path.getmtime(BANG) > 600: sys.exit(f'[CẦN ĐỌC BẢNG] bang.json đã quá 10 phút: {cach}')
        j = json.load(open(BANG, encoding='utf-8-sig')); _b = j.get('values', []) if isinstance(j, dict) else j
        _b = [(list(r) + [''] * len(COLS))[:len(COLS)] for r in _b]; _goc = copy.deepcopy(_b)
    return _b


def kn_put(rng, v):
    m = re.match(r'([A-Z])(\d+)', rng); c, r = ord(m[1]) - 65, int(m[2])
    for i, row in enumerate(v):
        t = r - HR + i
        while len(bang()) <= t: bang().append([''] * len(COLS))
        bang()[t][c:c + len(row)] = ['' if x is None else str(x) for x in row]
        _ghi.append((r + i, c, ['' if x is None else x for x in row]))


def kn_xuat():
    """Gộp các ô cần ghi theo hàng: null = giữ nguyên, '' = xoá."""
    if not _ghi: return
    hang = {}
    for r, c, row in _ghi:
        d = hang.setdefault(r, [None] * len(COLS))
        for i, x in enumerate(row): d[c + i] = "'" + x if isinstance(x, str) and re.match(r'[=+\-@]', x) else x
    for r, d in sorted(hang.items()):
        a, z = min(i for i, x in enumerate(d) if x is not None), max(i for i, x in enumerate(d) if x is not None)
        g = _goc[r - HR] if r - HR < len(_goc) else [''] * len(COLS)
        dk = [f'{L[k]}{r} = "{g[COLS.index(k)]}"' if g[COLS.index(k)] else f'{L[k]}{r} trống' for k in ('ma', 'tt') + (() if _cu else ('ai',))]
        print(f"[GHI] Đọc ngay '{TAB}'!A{r}:{'P' if _cu else LAST}{r}, phải đúng: {' · '.join(dk)}. Đúng hết thì update_values, khác thì làm lại từ bước đọc bảng:")
        print(json.dumps({'range': f"'{TAB}'!{chr(65 + a)}{r}:{chr(65 + z)}{r}", 'values': [d[a:z + 1]]}, ensure_ascii=False))
    os.remove(BANG)      # buộc đọc lại bảng trước lệnh sau


rgb = lambda h: dict(zip(('red', 'green', 'blue'), (round(int(h[i:i + 2], 16) / 255, 2) for i in (1, 3, 5))))
def kn_caidat():
    """Tab cài đặt dùng chung cho mọi tài khoản: yêu cầu update_spreadsheet và nội dung."""
    g = lambda r0, r1, c0, c1: {'sheetId': SID_CD, 'startRowIndex': r0, 'endRowIndex': r1, 'startColumnIndex': c0, 'endColumnIndex': c1}
    n = 3 + len(CAI); q = [{'addSheet': {'properties': {'sheetId': SID_CD, 'title': TAB_CD, 'gridProperties': {'rowCount': 30, 'columnCount': 3, 'frozenRowCount': 3}}}}]
    def to(rg, fs, **f): q.append({'repeatCell': {'range': rg, 'cell': {'userEnteredFormat': f}, 'fields': ','.join('userEnteredFormat.' + x for x in fs.split())}})
    to(g(3, 30, 0, 3), 'wrapStrategy verticalAlignment numberFormat', wrapStrategy='WRAP', verticalAlignment='MIDDLE', numberFormat={'type': 'TEXT'})
    to(g(0, 1, 0, 1), 'textFormat', textFormat={'bold': True, 'fontSize': 14})
    to(g(2, 3, 0, 3), 'backgroundColor textFormat', backgroundColor=rgb('#1F4E79'), textFormat={'bold': True, 'foregroundColor': rgb('#FFFFFF')})
    to(g(3, n, 1, 2), 'backgroundColor', backgroundColor=rgb('#FFF8DC'))
    for i, w in enumerate((230, 360, 420)): q.append({'updateDimensionProperties': {'range': {'sheetId': SID_CD, 'dimension': 'COLUMNS', 'startIndex': i, 'endIndex': i + 1}, 'properties': {'pixelSize': w}, 'fields': 'pixelSize'}})
    r = 3 + [c[0] for c in CAI].index('dang_tu_dong')
    q.append({'setDataValidation': {'range': g(r, r + 1, 1, 2), 'rule': {'condition': {'type': 'ONE_OF_LIST', 'values': [{'userEnteredValue': x} for x in ('Có', 'Không')]}, 'strict': True, 'showCustomUi': True}}})
    v = [[TAB_CD, '', ''], ['Mọi người làm chung dự án dùng chung cài đặt này. Không ghi mật khẩu hay mã bí mật vào đây.', '', ''], ['Mục', 'Giá trị', 'Ghi chú']] + [[t, m, gc] for _, t, m, gc in CAI]
    return q, {'range': f"'{TAB_CD}'!A1:C{n}", 'values': v}


def kn_setup(bang_=True, cd=False):
    """In yêu cầu tạo tab cho update_spreadsheet và nội dung tiêu đề cho update_values."""
    sid, E, N = SID_V, 205, len(COLS); co = COLS.index
    g = lambda r0, r1, c0, c1: {'sheetId': sid, 'startRowIndex': r0, 'endRowIndex': r1, 'startColumnIndex': c0, 'endColumnIndex': c1}
    q = [{'addSheet': {'properties': {'sheetId': sid, 'title': TAB, 'gridProperties': {'rowCount': E, 'columnCount': N, 'frozenRowCount': HR, 'frozenColumnCount': 2}}}}]
    def to(rg, fs, **f): q.append({'repeatCell': {'range': rg, 'cell': {'userEnteredFormat': f}, 'fields': ','.join('userEnteredFormat.' + x for x in fs.split())}})
    to(g(HR, E, 0, N), 'wrapStrategy verticalAlignment numberFormat', wrapStrategy='WRAP', verticalAlignment='MIDDLE', numberFormat={'type': 'TEXT'})   # chữ, để giờ và mã không bị đổi dạng
    to(g(HR - 1, HR, 0, N), 'wrapStrategy horizontalAlignment backgroundColor textFormat', wrapStrategy='WRAP', horizontalAlignment='CENTER', backgroundColor=rgb('#1F4E79'), textFormat={'bold': True, 'foregroundColor': rgb('#FFFFFF')})
    to(g(0, 1, 0, 1), 'textFormat', textFormat={'bold': True, 'fontSize': 14})
    to(g(HR, E, co('tt'), co('luc') + 1), 'backgroundColor', backgroundColor=rgb('#F3F4F6'))
    to(g(HR, E, co('ai'), N), 'backgroundColor', backgroundColor=rgb('#F3F4F6'))
    for c0, c1 in ((co('loai'), co('tran') + 1), (co('gop_y'), co('ai'))): to(g(HR, E, c0, c1), 'backgroundColor', backgroundColor=rgb('#EDF5FC'))
    for k in ('duyet', 'nt'): to(g(HR, E, co(k), co(k) + 1), 'backgroundColor textFormat.bold', backgroundColor=rgb('#FFF8DC'), textFormat={'bold': True})
    for a, z, w in ((2, 5, 225), (5, 10, 120), (10, 11, 230), (12, 13, 280), (13, 15, 120), (15, 16, 200), (16, 17, 150)): q.append({'updateDimensionProperties': {'range': {'sheetId': sid, 'dimension': 'COLUMNS', 'startIndex': a, 'endIndex': z}, 'properties': {'pixelSize': w}, 'fields': 'pixelSize'}})
    for k, vs, _ in CHON: q.append({'setDataValidation': {'range': g(HR, E, co(k), co(k) + 1), 'rule': {'condition': {'type': 'ONE_OF_LIST', 'values': [{'userEnteredValue': x} for x in vs]}, 'strict': True, 'showCustomUi': True}}})
    h = f'{L["duyet"]}{R0}'
    for m, vs in (('#BFE8C9', ('Duyệt', 'Đạt', 'Đã đăng')), ('#FFD9A8', ('Làm lại', 'Thiếu thông tin', 'Lỗi')), ('#FFF0B3', ('Làm xong', 'Chờ duyệt kịch bản'))):
        q.append({'addConditionalFormatRule': {'index': 0, 'rule': {'ranges': [g(HR, E, co('duyet'), co('tt') + 1), g(HR, E, co('nt'), co('nt') + 1)], 'booleanRule': {'condition': {'type': 'CUSTOM_FORMULA', 'values': [{'userEnteredValue': '=' + '+'.join(f'({h}="{x}")' for x in vs) + '>0'}]}, 'format': {'backgroundColor': rgb(m)}}}}})
    v = [{'range': f"'{TAB}'!A1:{LAST}{HR}", 'values': [[x] for x in DAU] + [HEAD]}]
    if not bang_: q, v = [], []
    if cd: q2, v2 = kn_caidat(); q += q2; v.append(v2)
    ten = ' và '.join(f"'{t}'" for t, c in ((TAB, bang_), (TAB_CD, cd)) if c)
    print(f'[TẠO TAB] 1) get_spreadsheet fields ["sheets.properties"]: file CHƯA có tab {ten} mới làm tiếp. 2) update_spreadsheet với requests:')
    print(json.dumps(q, ensure_ascii=False, separators=(',', ':')))
    for x in v: print('3) update_values:'); print(json.dumps(x, ensure_ascii=False))
    print('4) ' + ('Điền cột B tab cài đặt, rồi chạy lại lệnh mo' if cd else 'Đọc lại bảng vào bang.json rồi chạy: python3 viec.py chan-doan'))
    return sid


def gcall(lenh, **kw):
    """Gọi cầu nối Apps Script của người dùng (google/Code.gs)."""
    d = dict((k.strip().upper(), v.strip()) for k, v in (l.split('=', 1) for l in open(find('google.txt'), encoding='utf-8-sig') if '=' in l and not l.lstrip().startswith('#')))
    if not re.match(r'https://script\.google\.com/', d.get('WEBAPP_URL', '')) and not os.environ.get('VIEC_TEST'): sys.exit('[LỖI] google.txt: WEBAPP_URL phải bắt đầu bằng https://script.google.com/')
    r = urllib.request.Request(d['WEBAPP_URL'], data=json.dumps(dict(kw, lenh=lenh, key=d.get('KEY', ''), file=link()[1])).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    try: raw = urllib.request.urlopen(r, timeout=180).read()
    except urllib.error.HTTPError as e:
        if b'no rule allows' in e.read(): raise RuntimeError('Không gọi được Google (mạng của Claude chặn tên miền)')
        raise RuntimeError(f'Google trả HTTP {e.code}')
    except urllib.error.URLError as e: raise RuntimeError(f'Không gọi được Google ({e.reason})')
    try: j = json.loads(raw)
    except ValueError: raise RuntimeError('Google không trả JSON')
    if not j.get('ok'): raise RuntimeError('Google: ' + str(j.get('loi')))
    return j['data']


_sp = None
def SS():
    global _sp
    if not _sp:
        C = cfg()
        k = link()[1]; wiki = k[1] if k and k[0] == 'wiki' else None
        _sp = k[1] if k and k[0] == 'sheet' else (None if wiki else C.get('spreadsheet_token')) or call('GET', f"/wiki/v2/spaces/get_node?token={wiki or C['wiki_token']}")['data']['node']['obj_token']
    return _sp


def sheets(): return call('GET', f'/sheets/v3/spreadsheets/{SS()}/sheets/query')['data']['sheets']
def SID():
    s = cfg().get('sheet_id')
    if not s: sys.exit('[LỖI] config.json chưa có sheet_id – chạy: python3 viec.py setup')
    return s


def txt(c):
    if c is None: return ''
    if isinstance(c, list): return ''.join(str((x or {}).get('text', '')) if isinstance(x, dict) else str(x) for x in c)
    if isinstance(c, dict): return str(c.get('text') or c.get('link') or '')
    if isinstance(c, float) and c == int(c): return str(int(c))
    return str(c)


def put(rng, v):
    if KN(): return kn_put(rng, v)
    if GG(): return gcall('ghi', o=rng, gia_tri=[['' if c is None else c for c in row] for row in v])
    v = [[None if c == '' else c for c in row] for row in v]      # chuỗi rỗng bị dropdown báo đỏ, phải ghi null
    call('PUT', f'/sheets/v2/spreadsheets/{SS()}/values', {'valueRange': {'range': f'{SID()}!{rng}', 'values': v}})
_cu = False      # bảng tạo từ bản cũ, chưa có cột Người đang làm
def load():
    """Đọc cả bảng, mỗi dòng là dict kèm số hàng 'r'."""
    global _cu
    v = bang() if KN() else gcall('doc', hr=HR, cot=len(COLS), cot_link=COLS.index('nguon') + 1) if GG() else call('GET', f'/sheets/v2/spreadsheets/{SS()}/values/{SID()}!A{HR}:{LAST}?valueRenderOption=UnformattedValue')['data']['valueRange'].get('values') or []
    hd = [re.sub(r'\s+', ' ', txt(x)) for x in (v[0] if v else [])]
    chuan = [re.sub(r'\s+', ' ', x) for x in HEAD]; hd += [''] * (len(HEAD) - len(hd)); _cu = hd[:-1] == chuan[:-1] and not hd[-1]
    if _cu and ON(): sys.exit('[CẦN NÂNG CẤP BẢNG] Bảng chưa có cột Người đang làm: lấy sheetId và columnCount của tab bằng get_spreadsheet, rồi chạy nang-cap')
    if hd != chuan and not _cu:
        sys.exit(f'[LỖI] Hàng tiêu đề (hàng {HR}) đã bị đổi hoặc chèn cột – KHÔNG ghi gì. Trả lại tiêu đề như cũ rồi chạy lại.')
    out = []
    for i, r in enumerate(v[1:]):
        r = [txt(x).strip() for x in r] + [''] * len(COLS)
        if _cu: r[len(COLS) - 1] = ''
        if any(r[:len(COLS)]): out.append(dict(zip(COLS, r), r=R0 + i))
    return out


def num(s):
    s = re.sub(r'[^\d.]', '', s or '')
    try: return float(s) if s else None
    except ValueError: return None


def when(s):
    """Ô giờ: số ngày của Lark hoặc chữ dd/mm/yyyy [hh:mm]. Trả (thời điểm, hợp lệ)."""
    if not s: return None, True
    if re.fullmatch(r'\d{5}(\.\d+)?', s): return EPOCH + D.timedelta(days=float(s)), True
    m = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2})[:h](\d{2}))?', s)
    if not m: return None, False
    try: return D.datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4] or 0), int(m[5] or 0)), True
    except ValueError: return None, False


KB, KBD, KE = 'KỊCH BẢN (chờ duyệt)', 'KỊCH BẢN (đã duyệt)', '-----'
def kich_ban(x):
    """Kịch bản nằm đầu ô ghi chú của dòng Video, kết thúc bằng dòng -----."""
    return x['ghi'].split(KE)[0].strip() if x['loai'] == 'Video' and x['ghi'].startswith('KỊCH BẢN') and KE in x['ghi'] else ''
def ghi_chu(x, note, thu=False):
    note = ('[GIẢ LẬP] ' if thu else '') + note; k = kich_ban(x)
    return f'{k}\n{KE}\n{note}' if k else note
def da_duyet_kb(x): return kich_ban(x).startswith(KBD)
def buoc(x):
    """Video làm 2 bước: viết kịch bản (không tốn credit) -> người duyệt chọn Đạt -> tạo video."""
    if x['loai'] != 'Video': return ''
    if x['tt'] == 'Chờ duyệt kịch bản': return 'tao_video' if x['nt'] == 'Đạt' and kich_ban(x) else 'kich_ban'
    return 'tao_video' if da_duyet_kb(x) else 'kich_ban'


def mine(rows, thu): return [x for x in rows if x['ma'].startswith('THU-') == thu]


def judge(x, rows):
    """Quy tắc duy nhất quyết định một dòng có được làm hay không. Trả (kết quả, lý do).
    kết quả: lam | cho (im lặng) | nguon | thieu | bo"""
    if x['loai'] not in PRE: return 'thieu', 'Chưa chọn Loại việc'
    if x['duyet'] == 'Không làm': return 'bo', 'Không làm theo ô Duyệt'
    if x['duyet'] != 'Duyệt': return 'cho', 'Chưa duyệt'
    redo = x['nt'] == 'Làm lại'       # Đã đăng thì không bao giờ làm lại (chặn ở dòng dưới)
    if x['tt'] == 'Đang làm': return 'cho', 'ĐANG DỞ từ ' + (x['luc'] or '?')
    if x['tt'] == 'Đã đăng': return 'cho', 'Đã đăng'
    if x['tt'] == 'Làm xong' and not redo: return 'cho', 'Chờ nghiệm thu' if not x['nt'] else 'Đã đạt'
    if x['tt'] == 'Lỗi' and not redo: return 'cho', 'Lỗi lần trước: chọn "Làm lại" để chạy tiếp'
    if x['tt'] == 'Chờ duyệt kịch bản' and not x['nt']: return 'cho', 'Chờ duyệt kịch bản'
    t, ok = when(x['gio'])
    if not ok: return 'thieu', 'Giờ phải dạng 18/12/2026 10:00'
    if t and t > now(): return 'cho', f'Chưa tới giờ ({t:%d/%m %H:%M})'
    if not x['nguon']: return 'thieu', 'Chưa có link ảnh / mã việc nguồn'
    m = MA.match(x['nguon'])
    if x['loai'] == 'Ảnh' and not re.match(r'https?://', x['nguon']): return 'thieu', 'Cần link ảnh bắt đầu bằng http'
    if x['loai'] == 'Đăng video' and not (m and m[2] == 'V'): return 'thieu', 'Nguồn phải là mã việc Video (vd V1)'
    if x['loai'] == 'Video' and not m and not re.match(r'https?://', x['nguon']): return 'thieu', 'Nguồn phải là link ảnh hoặc mã việc Ảnh (vd A1)'
    if x['loai'] == 'Video' and m and m[2] != 'A': return 'thieu', 'Nguồn phải là mã việc Ảnh (vd A1)'
    if x['loai'] == 'Video':
        tr = num(x['tran'])
        if not tr: return 'thieu', 'Chưa điền Trần credit'
        if (num(x['credit']) or 0) >= tr: return 'thieu', f"Đã dùng hết trần {tr:g} credit: tăng Trần credit nếu muốn làm tiếp"
    if x['loai'] == 'Đăng video' and not (x['sp'] and x['yeu_cau']): return 'thieu', 'Cần đủ Sản phẩm gắn và caption'
    if m:
        s = next((y for y in rows if y['ma'] == x['nguon']), None)
        if not s: return 'thieu', f"Không thấy mã nguồn {x['nguon']}"
        if s['nt'] != 'Đạt' or s['tt'] != 'Làm xong': return 'nguon', f"Chờ {x['nguon']} được nghiệm thu Đạt"
    if x['loai'] == 'Đăng video' and any(y['r'] != x['r'] and y['loai'] == 'Đăng video' and y['nguon'] == x['nguon'] and y['tt'] in ('Đã đăng', 'Đang làm') for y in rows):
        return 'thieu', f"{x['nguon']} đã đăng ở dòng khác, không đăng trùng"
    if buoc(x) == 'kich_ban': return 'lam', 'Viết lại kịch bản theo góp ý' if redo else 'Viết kịch bản để duyệt'
    if x['tt'] == 'Chờ duyệt kịch bản': return 'lam', 'Kịch bản đã duyệt, tạo video'
    return 'lam', 'Làm lại theo góp ý' if redo else 'Đã duyệt'


def stamp(): return now().strftime('%d/%m/%Y %H:%M')
def fold(t, n=38): return str(t) if GG() else '\n'.join(y for x in str(t).split('\n') for y in (textwrap.wrap(x, n) or ['']))   # API Lark không bật được tự xuống dòng
def setrow(ma, **kv):
    """Tìm lại đúng dòng theo mã NGAY trước khi ghi (người dùng có thể vừa chèn/sắp xếp dòng)."""
    hit = [x for x in load() if x['ma'] == ma]
    if len(hit) != 1: sys.exit(f'[LỖI] Mã {ma} có {len(hit)} dòng trong bảng – KHÔNG ghi.')
    r = hit[0]['r']; kv['luc'] = stamp()
    if 'ghi' in kv: kv['ghi'] = fold(kv['ghi'])
    if _cu: kv.pop('ai', None)
    for k, v in kv.items(): put(f'{L[k]}{r}:{L[k]}{r}', [[v]])
    return r


# ---------- nhiều tài khoản cùng làm ----------
GIU, CHO_GIAY = os.path.join(H, 'giu.json'), 30
def giu_doc(): return json.load(open(GIU, encoding='utf-8')) if os.path.exists(GIU) else {}
def giu_ghi(d): json.dump(d, open(GIU, 'w', encoding='utf-8'), ensure_ascii=False)
def the():
    """Tên ghi vào cột Người đang làm: người · giờ · mã phiên (mã phiên phân biệt 2 cuộc trò chuyện của cùng một người)."""
    return f"{cfg().get('ten') or 'Claude'} · {now():%d/%m %H:%M} · {cfg()['phien']}" if ON() else f"{cfg().get('ten') or 'Claude'} · {now():%d/%m %H:%M}"
def giu_dat(ma):
    if not ON(): return
    d = giu_doc(); d[ma] = {'luc': D.datetime.now().timestamp(), 'ok': False}; giu_ghi(d)
    cho = '' if ma.startswith('THU-') else f'chờ {CHO_GIAY} giây, '
    print(f'[XÁC NHẬN] Ghi xong: {cho}đọc lại bảng vào bang.json, chạy: python3 viec.py giu {ma}. Chưa có [OK] thì CHƯA được làm gì.')
def cua_toi(x):
    """Trước mọi lệnh ghi tiếp: việc này phải do đúng phiên này giữ."""
    if not ON(): return
    if cfg()['phien'] not in x['ai']: no(f"{x['ma']} đang do \"{x['ai'] or 'không rõ ai'}\" giữ, phiên này dừng việc này")
    if not giu_doc().get(x['ma'], {}).get('ok'): no(f"{x['ma']}: chưa xác nhận giữ việc, chạy giu {x['ma']} trước")
def cmd_giu(a):
    if not ON(): print('[OK] Không cần (chỉ dùng khi làm online)'); return
    d = giu_doc(); g = d.get(a.ma)
    if not g: no(f'{a.ma}: chưa start ở phiên này')
    if not a.thu and os.path.exists(BANG) and os.path.getmtime(BANG) < g['luc'] + CHO_GIAY:
        os.remove(BANG); sys.exit(f'[CẦN ĐỌC BẢNG] Phải chờ đủ {CHO_GIAY} giây sau start rồi mới đọc lại bảng')
    x, _ = get(a.ma, a.thu)
    if x['tt'] != 'Đang làm' or cfg()['phien'] not in x['ai']:
        d.pop(a.ma); giu_ghi(d); no(f"{a.ma}: \"{x['ai'] or 'người khác'}\" đã giữ việc này, bỏ qua")
    g['ok'] = True; giu_ghi(d); print(f'[OK] {a.ma}: đã giữ được việc, bắt đầu làm')
def cmd_nhan(a):
    """Nhận tiếp việc dở. Credit đã dùng và kịch bản đã duyệt giữ nguyên."""
    x, _ = get(a.ma, a.thu)
    if x['tt'] != 'Đang làm': no(f'{a.ma} không ở trạng thái Đang làm, dùng start')
    if not a.dong_y: no(f"{a.ma} đang do \"{x['ai'] or 'không rõ ai'}\" làm. Hỏi người dùng: người đó đã dừng chưa? Đồng ý thì chạy lại kèm --dong-y")
    setrow(a.ma, ai=the()); giu_dat(a.ma); print(f'[OK] {a.ma}: nhận tiếp việc')


def newcodes(rows, thu):
    """Dòng mới chưa có mã thì cấp mã (chỉ chế độ thật)."""
    if thu: return
    top = {p: max([int(m[3]) for x in rows for m in [MA.match(x['ma'])] if m and not m[1] and m[2] == p] or [0]) for p in 'AVD'}
    for x in rows:
        if not x['ma'] and x['loai'] in PRE:
            p = PRE[x['loai']]; top[p] += 1; x['ma'] = f'{p}{top[p]}'
            put(f"A{x['r']}:A{x['r']}", [[x['ma']]])


def cmd_todo(a):
    rows = load(); newcodes(rows, a.thu); rows = mine(rows, a.thu)
    dup = {x['ma'] for x in rows if x['ma'] and sum(y['ma'] == x['ma'] for y in rows) > 1}
    if dup: sys.exit(f"[LỖI] Trùng mã việc: {', '.join(sorted(dup))} – sửa rồi chạy lại. KHÔNG làm gì.")
    out = {'luc': stamp(), 'che_do': 'CHẠY THỬ' if a.thu else 'THẬT', 'lam': [], 'bi_chan': [], 'dang_do': [], 'can_doc_so': []}
    for x in rows:
        if x['loai'] and x['loai'] != LOAI[a.loai]: continue
        if not x['loai'] and a.loai != 'anh': continue
        k, why = judge(x, rows); it = {'ma': x['ma'], 'hang': x['r'], 'ly_do': why}
        if x['loai'] == 'Đăng video' and x['tt'] == 'Đã đăng' and (when(x['luc'])[0] or EPOCH).date() == now().date(): out['da_dang_hom_nay'] = out.get('da_dang_hom_nay', 0) + 1
        if k == 'lam':
            it.update({q: x[q] for q in ('nguon', 'sp', 'yeu_cau', 'gop_y')})
            if x['loai'] == 'Video':
                it.update(buoc=buoc(x), credit_con=num(x['tran']) - (num(x['credit']) or 0), kich_ban=kich_ban(x), video_mau=re.findall(r'https?://[^\s,;]+', x['yeu_cau']))
            s = next((y for y in rows if y['ma'] == x['nguon']), None)
            if s:
                it['file_nguon'] = s['kq'].split('\n')[0]; u = re.findall(r'https?://\S+', s['kq'])
                if u: it['link_nguon'] = u[0]; it['link_nhe'] = u[1] if len(u) > 1 else ''
            out['lam'].append(it)
        elif why.startswith('ĐANG DỞ'): out['dang_do'].append(dict(it, ai=x['ai'], cua_phien_nay=ON() and cfg()['phien'] in x['ai']))
        elif k in ('thieu', 'nguon', 'bo'):
            out['bi_chan'].append(it); st = {'thieu': 'Thiếu thông tin', 'nguon': 'Chờ nguồn', 'bo': 'Bỏ qua'}[k]
            if x['ma'] and (x['tt'] != st or why not in ' '.join(x['ghi'].split())) and x['tt'] not in ('Làm xong', 'Đã đăng'):
                setrow(x['ma'], tt=st, ghi=ghi_chu(x, why, a.thu))
        if x['loai'] == 'Đăng video' and x['tt'] == 'Đã đăng' and 'Sau 24h' not in x['ghi']:
            t, ok = when(x['luc'])
            if a.thu or (ok and t and now() - t >= D.timedelta(hours=24)): out['can_doc_so'].append({'ma': x['ma'], 'sp': x['sp'], 'caption': x['yeu_cau']})
    print(json.dumps(out, ensure_ascii=False, indent=1))


def get(ma, thu):
    if ma.startswith('THU-') != thu: sys.exit('[KHÔNG ĐƯỢC PHÉP] Dòng THU- chỉ dùng với --thu, dòng thật không dùng --thu.')
    rows = mine(load(), thu); hit = [x for x in rows if x['ma'] == ma]
    if len(hit) != 1: sys.exit(f'[LỖI] Mã {ma} có {len(hit)} dòng.')
    return hit[0], rows


def no(msg): print('[KHÔNG ĐƯỢC PHÉP] ' + msg); sys.exit(2)
def cmd_start(a):
    x, rows = get(a.ma, a.thu); k, why = judge(x, rows)
    if k != 'lam': no(f'{a.ma}: {why}')
    if x['loai'] == 'Video' and kich_ban(x):       # chỉ đóng dấu "đã duyệt" khi người duyệt đã chọn Đạt
        x['ghi'] = x['ghi'].replace(KB, KBD, 1) if buoc(x) == 'tao_video' else x['ghi'].replace(KBD, KB, 1)
    setrow(a.ma, tt='Đang làm', nt='', ai=the(), ghi=ghi_chu(x, why, a.thu))
    print(f'[OK] {a.ma}: bắt đầu ({why})'); giu_dat(a.ma)


def cmd_kich_ban(a):
    """Đưa kịch bản lên bảng để duyệt. Dùng được cả khi đang làm lại video mà góp ý đòi đổi cảnh."""
    x, _ = get(a.ma, a.thu)
    if x['loai'] != 'Video' or x['tt'] != 'Đang làm': no('Chỉ gửi kịch bản cho việc Video đang làm')
    cua_toi(x)
    t = open(a.file, encoding='utf-8-sig').read().strip().replace(KE, '---')
    if not 40 <= len(t) <= 1500: sys.exit(f'[LỖI] Kịch bản {len(t)} ký tự, cần 40 đến 1500 để đọc được trong ô')
    con = (num(x['tran']) or 0) - (num(x['credit']) or 0)
    if a.credit > con: no(f'Kịch bản cần khoảng {a.credit:g} credit, chỉ còn {con:g}: bớt cảnh')
    setrow(a.ma, tt='Chờ duyệt kịch bản', nt='', ai='', ghi=f"{KB}\n{t}\nDự kiến {a.credit:g} credit\n{KE}\n{'[GIẢ LẬP] ' if a.thu else ''}Chọn NGHIỆM THU = Đạt để tạo video, hoặc Làm lại kèm góp ý")
    if not GG():       # nới hàng để đọc hết kịch bản trong ô
        y, _ = get(a.ma, a.thu); r = y['r']
        call('PUT', f'/sheets/v2/spreadsheets/{SS()}/dimension_range', {'dimension': {'sheetId': SID(), 'majorDimension': 'ROWS', 'startIndex': r, 'endIndex': r}, 'dimensionProperties': {'fixedSize': min(400, max(96, 20 * (y['ghi'].count('\n') + 2)))}})
    print(f'[OK] {a.ma}: kịch bản đã lên bảng, chờ duyệt. CHƯA được tạo clip.')


def image(r, path):
    if KN(): return print('[BỎ QUA] Kết nối Google không chèn được ảnh vào ô: gửi ảnh trong chat, ô kết quả có link Drive')
    if GG():
        import base64, io
        from PIL import Image
        im = Image.open(path).convert('RGB'); im.thumbnail((700, 700)); f = io.BytesIO(); im.save(f, 'JPEG', quality=85)      # Google giới hạn 1 triệu điểm ảnh
        return gcall('anh', o=f"{L['xem']}{r}", mime='image/jpeg', ten=os.path.basename(path), b64=base64.b64encode(f.getvalue()).decode())
    b = open(path, 'rb').read()
    call('POST', f'/sheets/v2/spreadsheets/{SS()}/values_image', {'range': f"{SID()}!{L['xem']}{r}:{L['xem']}{r}", 'image': list(b), 'name': os.path.basename(path)})


def attach(r, path, note):
    """Đính kèm file vào ô Kết quả để người duyệt ở máy khác mở được (tối đa 20 MB)."""
    import base64, uuid
    if KN(): return print('[BỎ QUA] Không đính kèm được qua kết nối: tải file lên thư mục Drive rồi dùng done --file ... --link <link Drive>')
    if os.path.getsize(path) > 20e6: raise RuntimeError('file trên 20 MB')
    if GG(): return print('[OK] File nằm trong thư mục Drive:', gcall('file', o=f"{L['kq']}{r}", chu=note, ten=os.path.basename(path), mime='video/mp4' if path.lower().endswith('.mp4') else 'image/jpeg', b64=base64.b64encode(open(path, 'rb').read()).decode()))
    b = open(path, 'rb').read(); n = os.path.basename(path); bd = uuid.uuid4().hex
    f = {'file_name': n, 'parent_type': 'sheet_file', 'parent_node': SS(), 'size': str(len(b))}
    body = b''.join(f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in f.items())
    body += f'--{bd}\r\nContent-Disposition: form-data; name="file"; filename="{n}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + b + f'\r\n--{bd}--\r\n'.encode()
    tk = call('POST', '/drive/v1/medias/upload_all', raw=(body, f'multipart/form-data; boundary={bd}'))['data']['file_token']
    rng = f"{SID()}!{L['kq']}{r}:{L['kq']}{r}"; cell = [{'type': 'text', 'text': {'text': note + '\n'}}, {'type': 'file', 'file': {'file_token': tk, 'name': n}}]
    call('POST', f'/sheets/v3/spreadsheets/{SS()}/sheets/{SID()}/values/batch_update?user_id_type=open_id', {'value_ranges': [{'range': rng, 'values': [[cell]]}]})


def cmd_credit(a):
    x, _ = get(a.ma, a.thu)
    if x['loai'] != 'Video' or x['tt'] != 'Đang làm': no('Chỉ cộng credit cho việc Video đang làm')
    cua_toi(x)
    if not da_duyet_kb(x): no('Kịch bản chưa được duyệt, không được tạo clip')
    tot = (num(x['credit']) or 0) + a.them; tr = num(x['tran']) or 0
    setrow(a.ma, credit=tot)
    print(f'[OK] {a.ma}: đã dùng {tot:g}/{tr:g} credit')
    if tot >= tr: print('[DỪNG] Đã chạm trần credit, không tạo thêm clip.')


def cmd_done(a):
    x, _ = get(a.ma, a.thu)
    if x['tt'] != 'Đang làm': no(f"{a.ma} đang ở trạng thái '{x['tt']}', phải start trước")
    cua_toi(x)
    if x['loai'] == 'Video' and not da_duyet_kb(x): no('Kịch bản chưa được duyệt')
    st = 'Đã đăng' if x['loai'] == 'Đăng video' else 'Làm xong'
    res = '\n'.join(x for x in (a.file, a.link, a.link_nhe and 'Bản nhẹ: ' + a.link_nhe) if x)
    if not res: sys.exit('[LỖI] Cần --file hoặc --link')
    if ON() and not a.thu and x['loai'] != 'Đăng video' and not re.match(r'https://(drive|docs)\.google\.com/', a.link or ''):
        sys.exit('[LỖI] Làm online phải có --link Drive của kết quả, nếu không người khác không mở được. Tải file lên thư mục Drive trước')
    r = setrow(a.ma, tt=st, kq=res, ai='', ghi=ghi_chu(x, a.note or 'Xong', a.thu))
    if a.preview:
        try: image(r, a.preview)
        except Exception as e: print('[CẢNH BÁO] Chưa chèn được ảnh xem trước:', e)
    if a.dinh_kem:
        try: attach(r, a.dinh_kem, res)
        except Exception as e: print('[CẢNH BÁO] Chưa đính kèm được file:', e)
    print(f'[OK] {a.ma}: {st}')


def cmd_fail(a):
    x, _ = get(a.ma, a.thu)
    if x['tt'] != 'Đang làm': no(f'{a.ma} không ở trạng thái Đang làm')
    cua_toi(x)
    setrow(a.ma, tt='Lỗi', ai='', ghi=ghi_chu(x, a.note, a.thu))
    print(f'[OK] {a.ma}: ghi lỗi')


def cmd_metrics(a):
    x, _ = get(a.ma, a.thu)
    if x['tt'] != 'Đã đăng': no('Chỉ ghi số cho video Đã đăng')
    r = [y for y in load() if y['ma'] == a.ma][0]['r']         # không đổi giờ đăng ở cột Cập nhật
    put(f"{L['ghi']}{r}:{L['ghi']}{r}", [[f"{x['ghi']}\nSau 24h: {a.xem} xem, {a.thich} thích, {a.binh_luan} bình luận"]])
    print(f'[OK] {a.ma}: đã ghi số sau 24 giờ')


def cmd_notify(a):
    rows = mine(load(), a.thu); g = lambda s: [x for x in rows if x['tt'] == s]
    cho = [x for x in rows if x['loai'] and not x['duyet']]; nt = [x for x in g('Làm xong') if not x['nt']]
    t = [f"{'[CHẠY THỬ] ' if a.thu else ''}🖼 Ảnh & video {cfg()['shop_name']} · {now():%d/%m %H:%M}"]
    for n, xs in (('Chờ duyệt làm', cho), ('Chờ duyệt kịch bản', [x for x in g('Chờ duyệt kịch bản') if not x['nt']]), ('Chờ nghiệm thu', nt), ('Thiếu thông tin', g('Thiếu thông tin')), ('Lỗi', g('Lỗi')), ('Đã đăng', g('Đã đăng'))):
        if xs: t.append(f"{n}: {len(xs)} ({', '.join(x['ma'] for x in xs if x['ma'])[:120]})")
    if len(t) == 1: t.append('Không có việc nào đang chờ.')
    if cfg().get('url'): t.append('Mở bảng: ' + cfg()['url'])
    t = '\n'.join(t); print(t)
    to = cfg().get('notify_chats') or []
    if a.dry_run or not to: print('[THỬ] Không gửi.' if a.dry_run else '[BỎ QUA] config chưa có notify_chats.'); return
    for c in to:
        call('POST', '/im/v1/messages?receive_id_type=chat_id', {'receive_id': c['id'], 'msg_type': 'text', 'content': json.dumps({'text': t}, ensure_ascii=False)})
        print('[OK] Đã nhắn nhóm', c['name'])


MAU = [['THU-A1', 'Ảnh', 'https://example.com/anh-thu/01.jpg', '[THỬ] Sản phẩm 01', 'Nền trắng, xoá chữ trên ảnh', '', '', 'Duyệt'],
       ['THU-A2', 'Ảnh', 'https://example.com/anh-thu/02.jpg', '[THỬ] Sản phẩm 02', 'Thêm góc cận chất liệu', '', '', ''],
       ['THU-V1', 'Video', 'THU-A1', '[THỬ] Sản phẩm 01', '12 giây, 2 cảnh', '', '40', 'Duyệt'],
       ['THU-D1', 'Đăng video', 'THU-V1', '[THỬ] Sản phẩm 01', 'Caption thử #thu', '', '', 'Duyệt']]
def cmd_mau(a):
    rows = load()
    if any(x['ma'].startswith('THU-') for x in rows): sys.exit('[DỪNG] Đã có dòng THU-, dùng luôn các dòng đó.')
    r = max([x['r'] for x in rows] or [R0 - 1]) + 1
    put(f'A{r}:H{r + len(MAU) - 1}', MAU); print(f'[OK] Đã thêm {len(MAU)} dòng thử từ hàng {r}')


# ---------- làm online ----------
CD = os.path.join(H, 'caidat.json')
so = lambda v: tuple(int(x) for x in re.findall(r'\d+', v)[:2])
def cmd_mo(a):
    """Mở bảng cho cuộc trò chuyện này. Cấu hình lấy từ tab cài đặt trong file, không lấy từ máy."""
    C = cfg() if os.path.exists(CFG_F) else {}
    if C and not C.get('online'): sys.exit('[DỪNG] Thư mục này đang dùng cấu hình trên máy. Muốn làm online: chép scripts sang một thư mục mới rồi chạy mo ở đó')
    if C and C['link'] != a.link and link()[1] not in a.link: sys.exit('[DỪNG] Thư mục này đang mở bảng của file khác: mỗi file một thư mục làm việc riêng')
    C = {'online': True, 'link': a.link, 'ten': re.sub(r'[\s·]+', ' ', a.ten).strip()[:30], 'phien': C.get('phien') or '#' + secrets.token_hex(2)}
    json.dump(C, open(CFG_F, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if link()[0] != 'google': os.remove(CFG_F); sys.exit('[LỖI] Làm online chỉ dùng với Google Sheet. Lark Sheet: theo lark-bang-duyet.md')
    if not KN(): os.remove(CFG_F); sys.exit('[LỖI] Có google.txt trong thư mục: đây là cách cầu nối cũ, không dùng chung với làm online')
    if not os.path.exists(CD): print(f"[CẦN ĐỌC CÀI ĐẶT] get_values range \"'{TAB_CD}'!A1:C30\" rồi ghi NGUYÊN values vào caidat.json, chạy lại lệnh mo. Không có tab này: file mới thì chạy setup; đã có tab '{TAB}' thì chạy nang-cap"); return
    j = json.load(open(CD, encoding='utf-8-sig')); j = j.get('values', []) if isinstance(j, dict) else j; os.remove(CD)
    o = {txt(r[0]).strip(): (i + 1, txt(r[1]).strip() if len(r) > 1 else '') for i, r in enumerate(j) if r}
    mat = [t for _, t, _, _ in CAI if t not in o]
    if mat: sys.exit(f"[LỖI] Tab '{TAB_CD}' thiếu dòng: {', '.join(mat)}. Trả lại đúng chữ ở cột A")
    for k, t, md, _ in CAI: C[k] = o[t][1] or (md if k != 'phien_ban' else '')
    if so(C['phien_ban']) > so(BAN): print(f"[CẦN CẬP NHẬT SKILL] Bảng đang dùng bản {C['phien_ban']}, skill này bản {BAN}: cập nhật skill rồi làm tiếp, KHÔNG làm gì với bảng"); os.remove(CFG_F); sys.exit(2)
    C['dang_tu_dong'] = C['dang_tu_dong'] == 'Có' and a.tu_dang; C['toi_da_dang_moi_ngay'] = int(num(C['toi_da_dang_moi_ngay']) or 0)
    if a.trinh_duyet: C['browser_device_id'] = a.trinh_duyet
    json.dump(C, open(CFG_F, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, t, _, gc in CAI:
        if k in ('shop_name', 'shop_user', 'drive') and not C[k]: print(f"[THIẾU] {t}: ô B{o[t][0]} tab '{TAB_CD}' ({gc})")
    m = re.search(r'/folders/([\w-]{15,})', C['drive'])
    if C['drive'] and not m: print('[THIẾU] Thư mục Drive phải là link dạng drive.google.com/drive/folders/...')
    print(f"[OK] Shop {C['shop_name'] or '?'} · người làm {C['ten']} {C['phien']} · ảnh: {C['nen_tang_anh']} · video: {C['nen_tang_video']} · tự đăng: {'có' if C['dang_tu_dong'] else 'không'}" + (f' · thư mục Drive {m[1]}' if m else ''))


def cmd_nang_cap(a):
    """Bảng từ bản cũ -> thêm cột Người đang làm, tab cài đặt. Không đụng dữ liệu đang có."""
    if not ON(): sys.exit('[DỪNG] Chỉ dùng khi làm online. Lark: chạy setup --lai')
    i, n, sid = COLS.index('ai'), a.so_cot, a.sheet_id; q = []
    if n < len(COLS): q.append({'appendDimension': {'sheetId': sid, 'dimension': 'COLUMNS', 'length': len(COLS) - n}})
    c = lambda k: {'sheetId': sid, 'startRowIndex': HR - 1, 'startColumnIndex': k, 'endColumnIndex': k + 1}
    q += [{'copyPaste': {'source': c(COLS.index('luc')), 'destination': c(i), 'pasteType': 'PASTE_FORMAT'}},
          {'updateDimensionProperties': {'range': {'sheetId': sid, 'dimension': 'COLUMNS', 'startIndex': i, 'endIndex': i + 1}, 'properties': {'pixelSize': RONG[i]}, 'fields': 'pixelSize'}}]
    print(f"[NÂNG CẤP] 1) Đọc '{TAB}'!A{HR}:P{HR}: đủ 16 tiêu đề. Tab đã có hơn 16 cột thì cột Q phải trống, có dữ liệu thì DỪNG, hỏi người dùng. 2) update_spreadsheet với requests:")
    print(json.dumps(q, ensure_ascii=False, separators=(',', ':'))); print('3) update_values:')
    print(json.dumps({'range': f"'{TAB}'!{LAST}{HR}", 'values': [[HEAD[i]]]}, ensure_ascii=False)); print(f"4) Chưa có tab '{TAB_CD}' thì chạy: python3 viec.py setup --chi-cai-dat")


# ---------- tạo tab ----------
def cmd_setup(a):
    C = cfg()
    if KN() and C.get('online'): kn_setup(bang_=not a.chi_cai_dat, cd=True); return
    if KN():
        C['sheet_id'] = str(kn_setup()); C['url'] = f"https://docs.google.com/spreadsheets/d/{link()[1]}/edit#gid={C['sheet_id']}"
        json.dump(C, open(CFG_F, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); return
    if GG():
        if gcall('info')['tab'] and not a.lai:
            load(); print('[OK] Tab đã có và đúng tiêu đề, dùng luôn, không tạo lại')
        else:
            no_ = lambda ks: [COLS.index(k) + 1 for k in ks.split()]
            gcall('tao', hr=HR, dau=DAU, tieu_de=HEAD, rong=RONG, cot_claude=no_('tt xem kq credit ghi luc ai'), cot_duyet=no_('duyet nt'), giua=no_('ma loai gio tran duyet tt xem credit luc nt'),
                  cot_chu=no_('ma gio luc'), chon=[{'cot': COLS.index(k) + 1, 'gia_tri': v, 'mau': m} for k, v, m in CHON])
            print('[OK] Đã tạo tab', TAB)
        C['sheet_id'] = gcall('info')['tab']; C['url'] = f"https://docs.google.com/spreadsheets/d/{link()[1]}/edit#gid={C['sheet_id']}"
        json.dump(C, open(CFG_F, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); return
    ex = next((s for s in sheets() if s['title'] == TAB), None)
    if ex and C.get('sheet_id') == ex['sheet_id'] and not a.lai: print('[OK] Tab đã có, không tạo lại:', ex['sheet_id']); return
    if ex and not a.lai: sys.exit(f"[DỪNG] File đã có tab '{TAB}' ({ex['sheet_id']}). Nếu đúng là bảng này thì điền sheet_id vào config.json.")
    if ex: sid = ex['sheet_id']
    else:
        r = call('POST', f'/sheets/v2/spreadsheets/{SS()}/sheets_batch_update', {'requests': [{'addSheet': {'properties': {'title': TAB, 'index': len(sheets())}}}]})
        sid = r['data']['replies'][0]['addSheet']['properties']['sheetId']
    C['sheet_id'] = sid; json.dump(C, open(CFG_F, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fmt(sid); print('[OK] Đã tạo tab', TAB, sid)


def fmt(sid):
    s = SS(); n = 196; R = lambda x: f'{sid}!{x}'
    def st(rs, **k): call('PUT', f'/sheets/v2/spreadsheets/{s}/styles_batch_update', {'data': [{'ranges': [R(r) for r in rs], 'style': k}]})
    def dim(d, i, j, px): call('PUT', f'/sheets/v2/spreadsheets/{s}/dimension_range', {'dimension': {'sheetId': sid, 'majorDimension': d, 'startIndex': i, 'endIndex': j}, 'dimensionProperties': {'fixedSize': px}})
    def merge(r): call('POST', f'/sheets/v2/spreadsheets/{s}/merge_cells', {'range': R(r), 'mergeType': 'MERGE_ALL'})
    put('A1:A3', [[x] for x in DAU])
    put(f'A{HR}:{LAST}{HR}', [HEAD])
    for r in (1, 2, 3):
        try: merge(f'A{r}:{LAST}{r}')
        except RuntimeError: pass
    st(['A1:' + LAST + '1'], font={'bold': True, 'fontSize': '14pt/1.5'}, hAlign=0, vAlign=1)
    st([f'A2:{LAST}3'], font={'fontSize': '10pt/1.5'}, foreColor='#4B5563', hAlign=0, vAlign=1)
    st([f'A{HR}:H{HR}', f'O{HR}:P{HR}'], font={'bold': True, 'fontSize': '10pt/1.5'}, backColor='#1F4E79', foreColor='#FFFFFF', hAlign=1, vAlign=1)
    st([f'I{HR}:N{HR}', f'Q{HR}:Q{HR}'], font={'bold': True, 'fontSize': '10pt/1.5'}, backColor='#5F6B7A', foreColor='#FFFFFF', hAlign=1, vAlign=1)
    E = R0 + n - 1
    st([f'A{R0}:{LAST}{E}'], font={'fontSize': '10pt/1.5'}, vAlign=1, borderType='FULL_BORDER', borderColor='#D5DAE1')
    st([f'B{R0}:G{E}', f'P{R0}:P{E}'], backColor='#F1F7FD'); st([f'H{R0}:H{E}', f'O{R0}:O{E}'], backColor='#FFF8DC', font={'bold': True, 'fontSize': '10pt/1.5'}, hAlign=1)
    st([f'I{R0}:N{E}', f'A{R0}:A{E}', f'Q{R0}:Q{E}'], backColor='#F5F6F8')
    st([f'A{R0}:B{E}', f'F{R0}:G{E}', f'I{R0}:J{E}', f'L{R0}:L{E}', f'N{R0}:N{E}'], hAlign=1)
    st([f'F{R0}:F{E}', f'N{R0}:N{E}'], formatter='@')
    for i, w in enumerate(RONG): dim('COLUMNS', i + 1, i + 1, w)
    dim('ROWS', 1, 1, 34); dim('ROWS', 2, 2, 46); dim('ROWS', 3, 3, 26); dim('ROWS', R0, E, 96); dim('ROWS', HR, HR, 46)
    def dd(rng, vals, cols): call('POST', f'/sheets/v2/spreadsheets/{s}/dataValidation', {'range': R(rng), 'dataValidationType': 'list', 'dataValidation': {'conditionValues': vals, 'options': {'multipleValues': False, 'highlightValidData': True, 'colors': cols}}})
    for k, vs, ms in CHON: dd(f'{L[k]}{R0}:{L[k]}{E}', vs, ms)
    call('POST', f'/sheets/v2/spreadsheets/{s}/sheets_batch_update', {'requests': [{'updateSheet': {'properties': {'sheetId': sid, 'frozenRowCount': HR, 'frozenColCount': 2}}}]})


# ---------- tự chẩn đoán kết nối ----------
# (mẫu lỗi, nguyên nhân, cách sửa, ai làm)
SUA = [
    (r'CẦN NÂNG CẤP BẢNG', 'Bảng tạo từ bản skill cũ', 'Chạy nang-cap theo dòng trên', 'Claude'),
    (r'CẦN ĐỌC BẢNG', 'Chưa đọc bảng mới nhất', 'Làm theo dòng trên. get_values báo không có quyền hoặc không tìm thấy: kết nối Google Sheets đang dùng tài khoản khác, chia sẻ file cho tài khoản đó hoặc kết nối lại. Không có công cụ get_values: nhờ người dùng bấm Kết nối Google Sheets', 'Claude'),
    (r'Không gọi được Google', 'Claude chưa được phép gọi Google, hoặc mất mạng', 'claude.ai > Settings > Capabilities > phần mạng: thêm script.google.com và script.googleusercontent.com. Vẫn lỗi thì mở cuộc trò chuyện mới', 'Người dùng'),
    (r'Không gọi được Lark', 'Claude chưa được phép gọi Lark, hoặc mất mạng', 'claude.ai > Settings > Capabilities > phần mạng: thêm open.larksuite.com. Vẫn lỗi thì mở cuộc trò chuyện mới', 'Người dùng'),
    (r'SAI_KHOA', 'KEY trong google.txt không khớp cầu nối', 'Mở Apps Script > chạy caiDat > chép lại KEY trong Execution log vào google.txt (không dán vào chat)', 'Người dùng'),
    (r'FILE_CHUA_CHO_PHEP', 'Cầu nối chưa được phép mở file này', 'Apps Script > Project Settings > Script Properties > FILES: thêm link file. Không cần Deploy lại', 'Claude làm được qua Chrome'),
    (r'không trả JSON|HTTP 40[134]', 'Web app deploy sai quyền hoặc sai URL', 'Deploy > Manage deployments > Edit: Execute as Me, Who has access Anyone, New version. Chép lại URL kết thúc bằng /exec vào google.txt. Tài khoản công ty không có lựa chọn Anyone: dùng tài khoản khác được chia sẻ quyền sửa file', 'Người dùng'),
    (r'Google: .*(permission|quyền|authoriz)', 'Tài khoản cài cầu nối không có quyền sửa file, hoặc chưa bấm Allow', 'Chia sẻ file quyền Người chỉnh sửa cho tài khoản đó; chạy lại caiDat và bấm Allow', 'Người dùng'),
    (r'CHUA_CO_TAB|chưa có sheet_id', 'File chưa có tab bảng duyệt', 'python3 viec.py setup', 'Claude'),
    (r'Thiếu file (lark|google)\.txt|WEBAPP_URL phải', 'Chưa điền file khoá', 'Chép lark.example.txt thành lark.txt (hoặc google.example.txt thành google.txt) trong thư mục của brand rồi điền', 'Người dùng'),
    (r'tenant_access_token|app secret|1000[34]|10014', 'App ID / App Secret sai', 'Chép lại từ trang quản lý app Lark vào lark.txt', 'Người dùng'),
    (r'99991672|99991679|[Ss]cope', 'App Lark thiếu quyền', 'Thêm quyền nêu trong lỗi ở Permissions & Scopes rồi Publish bản mới', 'Người dùng'),
    (r'131006|1310213|91403|[Pp]ermission|[Ff]orbidden', 'App Lark chưa được thêm vào file hoặc Wiki', 'Mở file > ··· > Add document app > chọn app, quyền sửa', 'Người dùng'),
    (r'131005|1310214|not ?found', 'Link sai hoặc file đã xoá', 'Lấy lại link file, sửa "link" trong config.json', 'Claude, sau khi người dùng gửi link'),
    (r'tiêu đề', 'Có người sửa hàng tiêu đề hoặc chèn cột', 'Trả lại hàng 4 như cũ bằng lịch sử phiên bản của file', 'Người dùng'),
    (r'Link Google phải là', 'Link không phải Google Trang tính', 'Gửi link dạng docs.google.com/spreadsheets/d/...; file Excel trên Drive thì Tệp > Lưu dưới dạng Google Trang tính', 'Người dùng'),
    (r'config\.json', 'Cấu hình thiếu hoặc sai link', 'Tạo từ config.example.json, điền link file của brand', 'Claude'),
]
def goi_y(loi):
    for p, nn, cs, ai in SUA:
        if re.search(p, loi): return f'  Nguyên nhân: {nn}\n  Cách sửa: {cs}\n  Ai làm: {ai}'
    return '  Chưa có trong danh sách lỗi đã biết: gửi nguyên văn dòng lỗi cho Claude, không thử sửa script.'


def cmd_chan_doan(a):
    """Kiểm lần lượt từng mắt xích, dừng ở chỗ hỏng đầu tiên và chỉ cách sửa."""
    def khoa():
        if KN(): return 'không cần (dùng kết nối Google Sheets của Claude)'
        n = 'google.txt' if GG() else 'lark.txt'; t = open(find(n), encoding='utf-8-sig').read()
        if re.search(r'x{8,}', t): sys.exit(f'[LỖI] Thiếu file {n} đã điền: vẫn còn chữ mẫu xxxx')
    def mo(): return f'{len(bang())} hàng trong bang.json' if KN() else gcall('info')['ten'] if GG() else f'{len(sheets())} tab'
    def tab():
        if KN():
            if not bang(): sys.exit('[LỖI] CHUA_CO_TAB')
            return
        if not cfg().get('sheet_id') or (GG() and not gcall('info')['tab']): sys.exit('[LỖI] CHUA_CO_TAB')
    for ten, f in (('Cấu hình và link file', lambda: 'Google Sheet' if GG() else 'Lark Sheet'), ('File khoá', khoa), ('Mạng, khoá và quyền mở file', mo), ('Tab bảng duyệt', tab), ('Hàng tiêu đề và dữ liệu', lambda: f'{len(load())} dòng')):
        try: r = f(); print(f'[OK] {ten}' + (f': {r}' if r else ''))
        except (RuntimeError, SystemExit, OSError, ValueError) as e:
            print(f'[HỎNG] {ten}: {e}\n' + goi_y(str(e))); sys.exit(1)
    thieu = [k for k in (('shop_name', 'shop_user', 'drive') if ON() else ('shop_user', 'browser_device_id', 'thu_muc')) if not cfg().get(k) or '<' in str(cfg()[k])]
    print(('[THIẾU] Tab cài đặt: ' if ON() else '[THIẾU] config.json: ') + ', '.join(thieu) if thieu else '[OK] Sẵn sàng làm việc')


def cmd_check(a):
    C = cfg()
    if KN(): return cmd_chan_doan(a)
    if GG():
        i = gcall('info'); print(f"[OK] Kết nối Google và mở file được: {i['ten']}")
        if not i['tab']: print('[THIẾU] Chưa có tab bảng duyệt – chạy setup'); sys.exit(1)
        t = {'title': TAB}
    else:
        t = next((s for s in sheets() if s['sheet_id'] == C.get('sheet_id')), None)
        print('[OK] Kết nối Lark và mở file được')
    if not t: print('[THIẾU] Chưa có tab bảng duyệt – chạy setup'); sys.exit(1)
    print(f"[OK] Tab '{t['title']}': {len(load())} dòng")
    for k in ('shop_name', 'shop_user', 'browser_device_id', 'thu_muc'): print('[OK]' if C.get(k) and '<' not in str(C[k]) else '[THIẾU]', k)


if __name__ == '__main__':
    P = argparse.ArgumentParser(); s = P.add_subparsers(dest='c', required=True)
    def add(n, *ar, ma=False):
        q = s.add_parser(n); q.add_argument('--thu', action='store_true')
        if ma: q.add_argument('ma')
        return q
    add('check'); s.add_parser('chan-doan'); q = add('setup'); q.add_argument('--lai', action='store_true', help='định dạng lại tab đang có'); q.add_argument('--chi-cai-dat', action='store_true')
    add('mau'); add('todo').add_argument('--loai', choices=list(LOAI), required=True)
    add('start', ma=True); add('giu', ma=True); add('nhan', ma=True).add_argument('--dong-y', action='store_true')
    q = add('mo'); q.add_argument('--link', required=True); q.add_argument('--ten', required=True); q.add_argument('--trinh-duyet'); q.add_argument('--tu-dang', action='store_true')
    q = add('nang-cap'); q.add_argument('--sheet-id', type=int, required=True); q.add_argument('--so-cot', type=int, required=True)
    q = add('done', ma=True); [q.add_argument(x) for x in ('--file', '--link', '--link-nhe', '--preview', '--dinh-kem', '--note')]
    q = add('kich-ban', ma=True); q.add_argument('--file', required=True); q.add_argument('--credit', type=float, required=True)
    add('credit', ma=True).add_argument('--them', type=float, required=True)
    add('fail', ma=True).add_argument('--note', required=True)
    q = add('metrics', ma=True); [q.add_argument(x, type=int, required=True) for x in ('--xem', '--thich', '--binh-luan')]
    add('notify').add_argument('--dry-run', action='store_true')
    a = P.parse_args()
    try:
        globals()['cmd_' + a.c.replace('-', '_')](a)
        if a.c != 'mo' and KN(): kn_xuat()
    except RuntimeError as e: sys.exit(f'[LỖI] {e}\n{goi_y(str(e))}')
