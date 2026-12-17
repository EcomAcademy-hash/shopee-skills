#!/usr/bin/env python3
"""Đơn hoàn Shopee. CHỈ ghi Lark Sheet + nhắn Lark; không đụng Shopee.
  python3 don_hoan.py init                    -> tạo 4 tab + tiêu đề trong file Lark trống, ghi mã tab vào config.json (chạy lại không ghi đè)
  python3 don_hoan.py js                      -> in don_hoan_read.js (dán nguyên văn vào javascript_tool)
  python3 don_hoan.py save --data FILE [--hist FILE]   -> kiểm chuỗi, cập nhật sheet
  python3 don_hoan.py notify [--only-urgent] [--dry-run] -> bot nhắn nơi nhận trong config (notify_chats = nhóm, notify_manager = nhắn riêng quản lý)
Cần cùng thư mục: lark.txt (bí mật, không in), config.json (mục "returns"), don_hoan_read.js"""
import argparse, datetime as D, json, os, re, sys, urllib.request, urllib.error
H = os.path.dirname(os.path.abspath(__file__)); B = 'https://open.larksuite.com/open-apis'
VN = D.timezone(D.timedelta(hours=7))
now = lambda: D.datetime.now(VN).replace(tzinfo=None)
CF = os.path.join(H, 'config.json')
CFG = json.load(open(CF, encoding='utf-8-sig'))
C = {'lost_days': 7, 'sheets': {}, **CFG.get('returns', {}), 'shop_name': CFG['shop_name'], 'shop_user': (CFG.get('shop_user') or '').strip(), 'manager_open_id': CFG.get('manager_open_id', '')}
if not re.fullmatch(r'[\w.\-]+', C['shop_user']): sys.exit('[LỖI] config.json thiếu shop_user – KHÔNG chạy để tránh đọc nhầm shop.')
_t = None
def call(m, p, b=None):
    global _t
    if _t is None and 'tenant_access' not in p:
        L = [l.strip() for l in open(os.path.join(H, 'lark.txt'), encoding='utf-8-sig') if l.strip() and not l.startswith('#')]
        d = dict(l.split('=', 1) for l in L if re.match(r'^[A-Z_]+=', l))
        i, s = (d['APP_ID'], d['APP_SECRET']) if 'APP_ID' in d else L[:2]
        _t = call('POST', '/auth/v3/tenant_access_token/internal', {'app_id': i.strip(), 'app_secret': s.strip()})['tenant_access_token']
    h = {'Content-Type': 'application/json; charset=utf-8'}
    if _t: h['Authorization'] = 'Bearer ' + _t
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, headers=h, method=m)
    try: j = json.load(urllib.request.urlopen(r, timeout=40))
    except urllib.error.HTTPError as e: j = json.loads(e.read() or b'{"code":-1}')
    if j.get('code'): raise RuntimeError(f"{m} {p.split('?')[0]}: {j.get('code')} {j.get('msg')}")
    return j
SS = C.get('spreadsheet_token') or ''; S = C['sheets']
def get(sid, rng): return call('GET', f'/sheets/v2/spreadsheets/{SS}/values/{sid}!{rng}')['data']['valueRange'].get('values') or []
def put(sid, rng, v): call('PUT', f'/sheets/v2/spreadsheets/{SS}/values', {'valueRange': {'range': f'{sid}!{rng}', 'values': v}})
def style(sid, items):
    if items: call('PUT', f'/sheets/v2/spreadsheets/{SS}/styles_batch_update', {'data': [{'ranges': [f'{sid}!{r}' for r in rs], 'style': st} for rs, st in items if rs]})
def txt(c):
    if c is None: return ''
    if isinstance(c, list): return ''.join((x or {}).get('text', '') for x in c)
    if isinstance(c, float) and c == int(c): return str(int(c))
    return str(c)
HEAD = ['Nhóm', 'Việc cần làm', 'Hạn xử lý', 'Mã đơn', 'Hình thức', 'Khách', 'Sản phẩm', 'Tiền hoàn', 'Lý do', 'Trạng thái Shopee', 'Vận chuyển chiều về', 'Mã vận đơn về',
        'Kho kiểm', 'Ngày kiểm', 'Ghi chú kho', 'Kết quả / tiền đền', 'Phát hiện lúc', 'Cập nhật lúc']
R0 = 5; NC = len(HEAD); LAST = chr(64 + NC)
G = ['🔴 Sắp hết hạn', '❗ Quá hạn, cần kiểm lại', '🟣 Cần phản hồi', '🔵 Kho báo lỗi, đòi bồi thường', '🟢 Kho báo đủ, chờ xác nhận', '🟠 Đã về, chờ kiểm', '⚫ Nghi thất lạc', '🟡 Đang về', '⏳ Chờ Shopee xử lý', '✅ Xong']
COL = {'🔴': '#FBDCDC', '❗': '#F7C4C4', '⏳': '#E8EEF5', '🟣': '#EADCF8', '🔵': '#DCE9FB', '🟢': '#D9F2E0', '🟠': '#FDE6CF', '⚫': '#DADDE2', '🟡': '#FFF3CC', '✅': '#FFFFFF'}
pd = lambda s: (lambda m: D.datetime(int(m[3]), int(m[2]), int(m[1])) if m else None)(re.search(r'(\d\d)/(\d\d)/(\d{4})', s or ''))
money = lambda n: f'{int(n):,}'.replace(',', '.') + 'đ'

def parse(raw):
    raw = raw.strip('\n')
    if raw.startswith('LOI'): sys.exit('[LỖI TRANG] ' + raw[:80] + ' – KHÔNG ghi.')
    hd, _, body = raw.partition('\n'); p = hd.split('|')
    if p[0] != 'DH' or p[1] != C['shop_user']: sys.exit('[KHÔNG HỢP LỆ] sai shop hoặc sai chuỗi – KHÔNG ghi.')
    c = 0
    for ch in body: c = (c * 31 + ord(ch)) % 1000003
    if c != int(p[3]): sys.exit(f'[KHÔNG HỢP LỆ] mã kiểm tra {c} ≠ {p[3]} (chép thiếu/sai) – KHÔNG ghi.')
    N = {k: int(v) for k, v in re.findall(r'(\w+):(-?\d+)', p[4])}; out = []
    for l in body.split('\n') if body else []:
        f = l.split('~')
        if len(f) != 15: sys.exit(f'[KHÔNG HỢP LỆ] dòng {len(f)} cột: {l[:60]} – KHÔNG ghi.')
        out.append(dict(zip(['src', 'oid', 'user', 'prod', 'refund', 'comp', 'reason', 'sol', 'status', 'kd', 'go', 'back', 'track', 'act', 'left'], f)))
    if len(out) != int(p[2]) or N.get('loi'): sys.exit('[KHÔNG HỢP LỆ] thiếu dòng – KHÔNG ghi.')
    for k in 'RKPETX':
        if k in N and N[k] != sum(k in o['src'] for o in out): sys.exit(f'[KHÔNG HỢP LỆ] nhóm {k}: Shopee báo {N[k]} đơn, đọc được {sum(k in o["src"] for o in out)} – KHÔNG ghi.')
    return out

GI = {g.split(' ')[0]: g for g in G}
def left(c):
    """Còn bao lâu tính tới HÔM NAY (không dùng chữ 'còn 2 ngày' cũ trong sheet)."""
    d = pd(c)
    if not d: return c
    n = (d.date() - now().date()).days
    return f"{c} ({'đã quá hạn' if n < 0 else 'hết hạn hôm nay' if n == 0 else f'còn {n} ngày'})"

def classify(o, kho, old=None):
    """old = dòng cũ trong sheet. Trả (nhóm, việc, hạn, due, kết quả)"""
    t = now(); a = o['act']; due = None; dl = ''; kq = ''
    m = re.match(r'(\d+) (ngày|giờ|phút)', o['left'])
    if m:
        n = int(m[1]); due = t + {'ngày': D.timedelta(days=n), 'giờ': D.timedelta(hours=n), 'phút': D.timedelta(minutes=n)}[m[2]]; dl = f'khoảng {due:%d/%m/%Y}'
    if a and o['kd'].startswith('<') and pd(o['kd']):
        d = pd(o['kd']); e = d + D.timedelta(days=1); due = min(due, e) if due else e; dl = f'trước {d:%d/%m/%Y}'
    back = pd(o['back']); last = back or pd(o['go']); age = (t - last).days if last else 0
    came = o['back'].startswith('Đã giao'); lost = 'Thất lạc' in o['back']; k = kho.strip(); s = o['status']
    if 'N' in a or 'B' in a:
        if k.lower().startswith('đủ'): g, v = '🟢', 'Kho báo đủ: bấm "Nhận hàng trong tình trạng tốt" trên Shopee'
        elif k: g, v = '🔵', f'Kho báo {k.lower()}: bấm "Yêu cầu bồi thường", dùng tab Mẫu khiếu nại'
        else:
            g, v = '🟠', f'Shopee báo đã về {back:%d/%m}: kiểm hàng, quay video mở kiện' if back else 'Kiểm hàng hoàn, quay video mở kiện'
            if age > 30: v += f' (đã {age} ngày)'
    elif 'K' in a or 'C' in a or 'E' in a or set('PET') & set(o['src']):
        g, v = '🟣', 'Phản hồi trên Shopee: khiếu nại nếu không đồng ý' + ('. Hàng chưa về' if not came else '')
        if k and not k.lower().startswith('đủ'): v += f'. Kho báo {k.lower()}'
    elif o['comp'] not in ('-', '', '0'): g, v, kq = '✅', f"Shopee đã bồi thường {money(o['comp'])}", f"Được đền {money(o['comp'])}"
    elif 'từ chối' in s: g, v, kq = '✅', 'Khiếu nại bị Shopee từ chối', 'Khiếu nại bị từ chối'
    elif re.search('bị hu[ỷỳy]|bị hủy', s): g, v, kq = '✅', 'Yêu cầu hoàn đã bị hủy, không phải hoàn', 'Yêu cầu bị hủy'
    elif 'xem xét' in s or 'X' in o['src']:
        g, v = ('⚫', 'Khách báo chưa nhận hàng: tra vận đơn chiều đi, theo dõi Shopee xét') if 'Chưa nhận' in o['reason'] else ('⏳', 'Shopee đang xem xét: theo dõi, chuẩn bị bằng chứng')
    elif 'hiếu nại' in s: g, v = '⏳', 'Đã gửi khiếu nại, chờ Shopee trả lời'
    elif lost: g, v = '⚫', 'Shopee báo thất lạc, chưa thấy tiền đền: theo dõi bồi thường'
    elif came:
        od = pd(old[2]) if old else None
        if old is None: g, v = '✅', 'Không còn nút xử lý trên Shopee (đơn cũ)'
        elif old[0].startswith('✅'): g, v = '✅', old[1]
        elif old[15].strip(): g, v = '✅', 'Đã xong theo cột Kết quả'
        elif od and t.date() > od.date(): g, v = '❗', f'Hết nút xử lý sau hạn {od:%d/%m}: kiểm lại đã xử lý chưa, rồi ghi vào cột Kết quả'
        elif old[0].startswith('❗') or (not od and old[0][:1] in '🟠🟢🔵' and age > 7): g, v = '❗', f'Hết nút xử lý, hàng về đã {age} ngày: kiểm lại đã xử lý chưa, rồi ghi vào cột Kết quả'
        elif old[2] or old[0][:1] in '🟠🟢🔵🟣🔴': g, v = '✅', 'Đã xử lý trên Shopee, không còn nút thao tác'
        else: g, v = '✅', 'Hàng đã về, Shopee không yêu cầu thao tác'
    else:
        g, v = '🟡', 'Chờ hàng về'
        if o['back'].startswith('Đang chuẩn bị'):
            d = pd(o['kd']); v = 'Khách chưa gửi hàng' + (f', đã quá hạn {d:%d/%m}' if d and d + D.timedelta(days=1) < t else '')
        elif not o['back'] and 'Đã hoàn tiền' in s: v = 'Khách hủy sau khi giao hãng, hàng đang quay về'
        if age > C['lost_days'] and not o['back'].startswith('Đang chuẩn bị'): g, v = '⚫', f'{age} ngày không cập nhật: tra vận đơn, hỏi hãng vận chuyển'
    if due and a and due - t <= D.timedelta(hours=48): g = '🔴'
    if g == '❗': dl = old[2]   # giữ hạn cũ để lần sau vẫn nhận ra là quá hạn
    return GI[g], v, dl, due, kq

def save(a):
    cur = parse(open(a.data, encoding='utf-8').read()); st = now().strftime('%d/%m/%Y %H:%M')
    old = {}
    for r in get(S['don'], f'A{R0}:{LAST}2000'):
        r = [txt(x) for x in r] + [''] * NC
        if r[3]: old[r[3]] = r[:NC]
    rows = []; new = 0; done = 0; keep = 0; seen = set()
    for o in cur:
        p = old.get(o['oid']); kho = p[12:16] if p else [''] * 4
        g, v, dl, due, kq = classify(o, kho[0], p); seen.add(o['oid']); new += p is None and g != G[-1]
        if p and g == G[-1] and not p[0].startswith('✅'): done += 1
        if kq and not kho[3].strip(): kho[3] = kq
        rows.append([g, v, dl, o['oid'], {'HT': 'Hoàn tiền ngay', 'TH': 'Trả hàng & hoàn tiền'}[o['sol']], o['user'], o['prod'], int(o['refund'] or 0), o['reason'],
                     o['status'], o['back'] or (o['go'] + ' (chiều đi)'), o['track']] + kho + [p[16] if p else st, st, due or D.datetime.max])
    for oid, p in old.items():
        if oid in seen: continue
        if not p[0].startswith('✅'): keep += 1   # chưa tra được trên Shopee -> GIỮ NGUYÊN nhóm cũ, không tự coi là xong
        p = p[:7] + [int(re.sub(r'\D', '', p[7]) or 0)] + p[8:NC]; rows.append(p + [D.datetime.max])
    rows.sort(key=lambda r: (G.index(r[0]), r[-1], r[10][-4:] + r[10][-7:-5] + r[10][-10:-8] if re.search(r'\d{4}$', r[10]) else '', r[3]))
    rows = [r[:-1] for r in rows]; n = len(rows); pad = max(0, len(old) - n)
    for i in range(0, n, 200): put(S['don'], f'A{R0+i}:{LAST}{R0+i+len(rows[i:i+200])-1}', rows[i:i+200])
    if pad: put(S['don'], f'A{R0+n}:{LAST}{R0+n+pad-1}', [[''] * NC] * pad)
    by = {}
    for i, r in enumerate(rows): by.setdefault(r[0].split(' ')[0], []).append(f'A{R0+i}:C{R0+i}')
    style(S['don'], [(rs, {'backColor': COL[k]}) for k, rs in by.items()])
    back = [r for r in get(S['don'], f'A{R0}:{LAST}{R0+n-1}')]
    if [txt(r[3]) for r in back] != [r[3] for r in rows]: sys.exit('[LỖI] đọc lại sheet không khớp')
    buyers(rows, a.hist); summary(rows, st, new, done)
    print(f'[OK] {len(cur)} đơn đọc từ Shopee · mới {new} · vừa xong {done} · chưa tra được {keep} · tổng sheet {n} (đã đọc lại khớp)')
    for g in G:
        k = [r for r in rows if r[0] == g]
        if k: print(f'  {g}: {len(k)}')

def buyers(rows, hist):
    B_ = {}; note = {}
    for r in get(S['khach'], 'A5:G500'):
        r = [txt(x) for x in r] + [''] * 7
        if r[0]: B_[r[0]] = {x.strip() for x in r[3].split(',') if x.strip()}; note[r[0]] = r[6]
    if hist:
        L = open(hist, encoding='utf-8').read().strip().split('\n')
        for l in L[1:]:
            u, x = l.split('~'); B_.setdefault(u, set()).update(z[:-1] for z in x.split(','))
    for r in rows: B_.setdefault(r[5], set()).add(r[3])
    L = sorted(((u, sorted(x)) for u, x in B_.items() if len(x) > 1 and u), key=lambda z: (-len(z[1]), z[1][-1]), reverse=False)
    d = lambda o: f'{o[4:6]}/{o[2:4]}/20{o[:2]}'
    v = [[u, len(x), '🔴 Chú ý' if len(x) > 2 else '🟡 Theo dõi', ', '.join(x), d(x[0]), d(x[-1]) + (' (cùng 1 ngày)' if x[0][:6] == x[-1][:6] else ''), note.get(u, '')] for u, x in L]
    if v:
        put(S['khach'], f'A5:G{4+len(v)}', v)
        style(S['khach'], [([f'C{5+i}:C{5+i}' for i, r in enumerate(v) if r[1] > 2], {'backColor': '#FBDCDC'}), ([f'C{5+i}:C{5+i}' for i, r in enumerate(v) if r[1] == 2], {'backColor': '#FFF3CC'})])

def summary(rows, st, new, done):
    v = [[g, len(k), sum(r[7] for r in k)] for g in G[:-1] for k in [[r for r in rows if r[0] == g]]]
    put(S['tom'], 'A2:A2', [[f'Cập nhật lúc {st} · {sum(x[1] for x in v)} đơn đang theo dõi · mới {new} · vừa xong {done}']])
    put(S['tom'], f'A5:C{4+len(v)}', v)
    u = [r for r in rows if r[0] in G[:3]][:10]
    put(S['tom'], 'A17:E26', [[r[3], left(r[2]), r[8], r[7], r[1]] for r in u] + [[''] * 5] * (10 - len(u)))

def load():
    L = [[txt(x) for x in r] + [''] * NC for r in get(S['don'], f'A{R0}:{LAST}2000')]; return [r for r in L if r[3]]
def notify(a):
    rows = load(); act = [r for r in rows if not r[0].startswith('✅')]; g = lambda p: [r for r in act if r[0].startswith(p)]
    u = g('🔴')
    q = g('❗')
    if a.only_urgent and not u and not q: print('[OK] Không có đơn sắp hết hạn – không nhắn.'); return
    L = [f"📦 Đơn hoàn {C['shop_name']} · {now():%d/%m %H:%M}", f'{len(act)} đơn đang theo dõi' + (f' · {len(u)} đơn SẮP HẾT HẠN' if u else ' · không có đơn sắp hết hạn')]
    for r in u[:8]: L += ['', f'🔴 {r[3]} · {money(r[7] or 0)} · {left(r[2])}', f'   Lý do: {r[8]}', f'   → {r[1]}']
    for r in q[:5]: L += ['', f'❗ {r[3]} · {money(r[7] or 0)}', f'   → {r[1]}']
    c = [f'{x.split(" ")[0]} {x.split(" ",1)[1]}: {len(g(x.split(" ")[0]))}' for x in G[2:-1] if g(x.split(' ')[0])]
    if c: L += [''] + c
    L += ['', f"Xem bảng: {C.get('url', '')}", ('Hỏi thêm (nhớ @bot): ' if C.get('notify_chats') else 'Hỏi thêm: ') + '"đơn hoàn", "đơn hoàn sắp hết hạn", "đơn <mã đơn>", "khách hoàn nhiều"']
    if not C.get('qa_bot'): L.pop()   # chưa cài bot hỏi đáp thì không mời hỏi
    t = '\n'.join(L); print(t)
    to = [('chat_id', x['id'], f"nhóm {x['name']}") for x in C.get('notify_chats', [])]
    if C.get('notify_manager', True):
        if not C['manager_open_id']: sys.exit('[LỖI] config thiếu manager_open_id – KHÔNG gửi.')
        to.append(('open_id', C['manager_open_id'], 'riêng quản lý'))
    if not to: sys.exit('[LỖI] config chưa có nơi nhận – KHÔNG gửi.')
    if a.dry_run: print('[THỬ] Sẽ gửi tới: ' + ', '.join(x[2] for x in to)); return
    bad = 0
    for k, i, n in to:
        try: call('POST', f'/im/v1/messages?receive_id_type={k}', {'receive_id': i, 'msg_type': 'text', 'content': json.dumps({'text': t}, ensure_ascii=False)}); print(f'[OK] Đã nhắn {n}')
        except Exception as e: bad += 1; print(f'[LỖI] Chưa nhắn được {n}: {e}')
    if bad: sys.exit(1)
# ---------------- tạo bảng cho shop mới ----------------
TABS = {'tom': 'Tóm tắt', 'don': 'Đơn hoàn', 'khach': 'Khách hoàn nhiều', 'mau': 'Mẫu khiếu nại'}
KHO = [('Đủ', '#D9F2E0'), ('Thiếu', '#FFF3CC'), ('Sai', '#FDE6CF'), ('Hỏng', '#FBDCDC'), ('Kiện rỗng', '#DADDE2')]
MAU = [
    ['Kiện hoàn rỗng', 'Kho mở kiện hoàn, bên trong không có hàng', 'Đơn <mã đơn>, vận đơn hoàn <mã vận đơn>. Shop nhận kiện ngày <ngày>, mở kiện có quay video, bên trong không có sản phẩm. Giá trị hàng <số tiền>đ. Shop đề nghị Shopee bồi thường giá trị đơn hàng.', 'Video mở kiện liền mạch thấy rõ mã vận đơn, ảnh kiện, ảnh cân nặng nếu có'],
    ['Hàng hoàn thiếu', 'Nhận về ít hơn số đã gửi', 'Đơn <mã đơn>, vận đơn hoàn <mã vận đơn>. Shop gửi <số lượng> <sản phẩm>, kiện hoàn chỉ có <số lượng nhận>, thiếu <số lượng thiếu>. Giá trị phần thiếu <số tiền>đ. Shop đề nghị bồi thường phần thiếu.', 'Video mở kiện, ảnh đóng gói lúc gửi, phiếu giao hàng'],
    ['Hàng hoàn bị tráo / sai', 'Sản phẩm trả về không phải hàng của shop', 'Đơn <mã đơn>. Sản phẩm shop gửi là <tên, phân loại>, sản phẩm nhận về là <mô tả>, khác ở <điểm khác>. Shop không đồng ý hoàn tiền cho đơn này và đề nghị Shopee xem xét lại.', 'Video mở kiện, ảnh so sánh hàng gửi và hàng nhận, ảnh đóng gói lúc gửi'],
    ['Hàng hoàn hư hỏng / đã sử dụng', 'Trầy xước, đứt gãy, mất tem, có dấu hiệu đã dùng', 'Đơn <mã đơn>. Sản phẩm hoàn về ngày <ngày> bị <mô tả hư hỏng>, không còn nguyên trạng để bán lại. Lúc gửi đi sản phẩm nguyên vẹn. Shop đề nghị bồi thường <số tiền>đ.', 'Ảnh cận vị trí hỏng, video mở kiện, ảnh hàng lúc đóng gói'],
    ['Chưa nhận được hàng hoàn', 'Shopee báo đã trả nhưng kho chưa có, hoặc quá lâu không cập nhật', 'Đơn <mã đơn>, vận đơn hoàn <mã vận đơn>. Hệ thống ghi <trạng thái> ngày <ngày> nhưng shop chưa nhận được kiện. Shop đề nghị kiểm tra với đơn vị vận chuyển và bồi thường nếu thất lạc.', 'Ảnh màn hình hành trình vận đơn, sổ hoặc camera nhận hàng ngày đó'],
    ['Khách báo "Người bán gửi sai hàng"', 'Shop kiểm lại thấy đã gửi đúng', 'Đơn <mã đơn>. Shop đã gửi đúng <sản phẩm, phân loại> theo đơn, có ảnh/video đóng gói ngày <ngày>. Ảnh khách gửi cho thấy <nhận xét>. Shop không đồng ý với lý do này và đề nghị Shopee xem xét.', 'Ảnh/video đóng gói thấy mã đơn và sản phẩm, ảnh phân loại trên trang bán'],
    ['Khách báo "Hàng giả, nhái"', 'Shop có giấy tờ chứng minh nguồn gốc', 'Đơn <mã đơn>. Sản phẩm là hàng do <thương hiệu> cung cấp, có <giấy tờ>. Mô tả trên trang bán đúng với sản phẩm đã gửi. Shop không đồng ý với lý do hàng giả, nhái và đề nghị Shopee xem xét.', 'Giấy tờ thương hiệu, hóa đơn nhập, ảnh tem nhãn. Không có giấy tờ thì không dùng mẫu này'],
    ['Khách báo "Hàng lỗi" hoặc "Khác với mô tả"', 'Shop kiểm thấy hàng đúng mô tả, không lỗi', 'Đơn <mã đơn>. Sản phẩm đã được kiểm trước khi gửi, đúng mô tả về <chất liệu, kích thước, màu>. Hàng nhận lại ngày <ngày> hoạt động bình thường. Shop đề nghị Shopee xem xét lại yêu cầu hoàn tiền.', 'Ảnh/video kiểm hàng trước khi gửi và sau khi nhận lại, ảnh mô tả trên trang bán']]
def init():
    global SS
    if not SS:
        if not C.get('wiki_token'): sys.exit('[LỖI] returns cần spreadsheet_token hoặc wiki_token của một file Lark Sheet TRỐNG đã cho bot quyền sửa.')
        n = call('GET', f"/wiki/v2/spaces/get_node?token={C['wiki_token']}")['data']['node']
        if n.get('obj_type') != 'sheet': sys.exit('[LỖI] Link wiki của returns không phải Lark Sheet.')
        SS = n['obj_token']
    main = CFG.get('spreadsheet_token')
    if SS == main or (C.get('wiki_token') and C['wiki_token'] == CFG.get('wiki_token')): sys.exit('[LỖI] Đơn hoàn phải ở file RIÊNG: có tên khách hàng, không để chung file báo cáo.')
    tabs = lambda: {s['title']: s['sheet_id'] for s in call('GET', f'/sheets/v3/spreadsheets/{SS}/sheets/query')['data']['sheets']}
    t = tabs(); miss = [x for x in TABS.values() if x not in t]
    batch = lambda rq: call('POST', f'/sheets/v2/spreadsheets/{SS}/sheets_batch_update', {'requests': rq})
    if miss: batch([{'addSheet': {'properties': {'title': x, 'index': len(t) + i}}} for i, x in enumerate(miss)]); t = tabs()
    for k, x in TABS.items(): S[k] = t[x]
    lam = []
    def trong(k): return not any(txt(c) for r in get(S[k], 'A1:R4') for c in r)
    def dau(k, title, note, head, last, rows=()):
        if not trong(k): return False
        put(S[k], 'A1:A1', [[title]]); put(S[k], 'A2:A2', [[note]]); put(S[k], f'A4:{last}4', [head])
        if rows: put(S[k], f'A5:{last}{4 + len(rows)}', rows)
        style(S[k], [(['A1:A1'], {'font': {'bold': True, 'fontSize': '14pt/1.5'}}), ([f'A4:{last}4'], {'font': {'bold': True}, 'backColor': '#E8EEF5'})])
        lam.append(TABS[k]); return True
    if dau('tom', f"ĐƠN HOÀN {C['shop_name'].upper()}", 'Chưa có dữ liệu', ['Nhóm', 'Số đơn', 'Tiền hoàn cho khách (đ)'], 'C'):
        put(S['tom'], 'A15:A15', [['Đơn cần xử lý trước (sắp hết hạn, cần phản hồi)']]); put(S['tom'], 'A16:E16', [['Mã đơn', 'Hạn xử lý', 'Lý do', 'Tiền hoàn (đ)', 'Việc cần làm']])
        style(S['tom'], [(['A15:A15', 'A16:E16'], {'font': {'bold': True}})])
    if dau('don', 'DANH SÁCH ĐƠN HOÀN', 'Cột A–L, Q–R do Claude ghi, không gõ tay. Cột M–P (đầu cột xanh) để kho/vận hành điền, Claude không ghi đè. "Đã về" là theo Shopee báo.', HEAD, LAST):
        call('POST', f'/sheets/v2/spreadsheets/{SS}/dimension_range', {'dimension': {'sheetId': S['don'], 'majorDimension': 'ROWS', 'length': 1800}})
        style(S['don'], [(['M4:P4'], {'backColor': '#D9F2E0'})])
        call('POST', f'/sheets/v2/spreadsheets/{SS}/dataValidation', {'range': f"{S['don']}!M{R0}:M2000", 'dataValidationType': 'list',
             'dataValidation': {'conditionValues': [x for x, _ in KHO], 'options': {'multipleValues': False, 'highlightValidData': True, 'colors': [c for _, c in KHO]}}})
    if dau('khach', 'KHÁCH HOÀN / GIAO THẤT BẠI NHIỀU LẦN', 'Chỉ để lưu ý, chưa kết luận khách phá. Nhiều đơn cùng 1 ngày có thể là một lần mua bị tách đơn.', ['Khách', 'Số đơn', 'Mức', 'Các mã đơn', 'Đơn đầu', 'Đơn gần nhất', 'Ghi chú'], 'G'):
        call('POST', f'/sheets/v2/spreadsheets/{SS}/dimension_range', {'dimension': {'sheetId': S['khach'], 'majorDimension': 'ROWS', 'length': 400}})
    dau('mau', 'MẪU KHIẾU NẠI GỢI Ý', 'Thay phần trong <…>. Chỉ dùng khi đúng sự việc và có bằng chứng. Claude không tự gửi khiếu nại.', ['Tình huống', 'Khi nào dùng', 'Nội dung mẫu', 'Bằng chứng cần kèm'], 'D', MAU)
    batch([{'updateSheet': {'properties': {'sheetId': S[k], 'frozenRowCount': 4}}} for k in ('don', 'khach', 'mau')])
    CFG.setdefault('returns', {}).update({'spreadsheet_token': SS, 'sheets': S})
    json.dump(CFG, open(CF, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('[OK] Bảng đơn hoàn sẵn sàng. Vừa tạo: ' + (', '.join(lam) or 'không có gì mới (các tab đã có nội dung, giữ nguyên)'))
    print('[OK] Đã ghi mã file và mã 4 tab vào config.json – nhớ chép config.json về máy')
    print(f'Biến cho bot hỏi đáp (wrangler.toml [vars]):\nRETURNS_SPREADSHEET = "{SS}"\nRETURNS_DON = "{S["don"]}"\nRETURNS_KHACH = "{S["khach"]}"\nRETURNS_URL = "{C.get("url", "")}"')
if __name__ == '__main__':
    P = argparse.ArgumentParser(); s = P.add_subparsers(dest='c', required=True); s.add_parser('js'); s.add_parser('init')
    q = s.add_parser('save'); q.add_argument('--data', required=True); q.add_argument('--hist')
    q = s.add_parser('notify'); q.add_argument('--only-urgent', action='store_true'); q.add_argument('--dry-run', action='store_true')
    a = P.parse_args()
    if a.c == 'init': init(); sys.exit()
    if len(S) < 4 or not SS: sys.exit('[LỖI] Chưa có bảng đơn hoàn – chạy "don_hoan.py init" trước.')
    if a.c == 'js':
        ids = [r[3] for r in load() if not r[0].startswith('✅')]   # đơn chưa xong: mất khỏi danh sách chờ thì JS tra lại từng mã
        print(open(os.path.join(H, 'don_hoan_read.js'), encoding='utf-8').read().strip().replace('__U__', re.escape(C['shop_user'])).replace('/*OLD*/', ','.join(f"'{x}'" for x in ids)))
    else: {'save': save, 'notify': notify}[a.c](a)
