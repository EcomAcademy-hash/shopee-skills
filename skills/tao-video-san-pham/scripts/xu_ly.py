#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xu_ly.py - xử lý file ảnh/video tại chỗ (Pillow + ffmpeg). Không gọi mạng, không tốn credit.

  python3 xu_ly.py anh VAO RA.jpg [--logo logo.png] [--canh 1080]   ảnh vuông nền trắng, gắn logo góc trên trái
  python3 xu_ly.py ghep RA.mp4 c1.mp4 c2.mp4 ... [--hook "chữ"] [--nhac nhac.mp3]   nối clip dọc 1080x1920
  python3 xu_ly.py nen VAO.mp4 RA.mp4 [--mb 3.6]   bản nhẹ để tải lên qua trình duyệt (giới hạn 3,8 MB mỗi lần)
  python3 xu_ly.py khung VAO.mp4 RA.jpg            ảnh xem trước cho cột Xem trước
  python3 xu_ly.py tach_canh MAU.mp4 THUMUC [--moi 0.5]   tờ khung hình + mốc cắt để xem video mẫu
  python3 xu_ly.py gia_lap RA.jpg|RA.mp4 --chu "THU-A1"   file giả để chạy thử
  python3 xu_ly.py kiem VAO.mp4                    đối chiếu điều kiện Shopee Video
"""
import argparse, json, os, subprocess, sys, tempfile
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

# đọc trên trang "Tải video lên" của Kênh Người bán ngày 17/12/2026
SHOPEE = {'min_s': 3, 'max_s': 180, 'max_mb': 1024}
FONTS = ['C:/Windows/Fonts/arialbd.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']


def run(c):
    r = subprocess.run(c, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode: sys.exit('[LỖI] ' + c[0] + ': ' + r.stderr[-400:])
    return r.stdout


def info(f):
    j = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'json', f]))
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    return {'giay': float(j['format']['duration']), 'w': v['width'], 'h': v['height'], 'mb': os.path.getsize(f) / 1e6,
            'tieng': any(s['codec_type'] == 'audio' for s in j['streams'])}


def anh(a):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(a.vao)).convert('RGBA'); n = a.canh
    if min(im.size) < 500: print(f'[CẢNH BÁO] Ảnh gốc nhỏ {im.size[0]}x{im.size[1]}, phóng lên sẽ mờ')
    bg = Image.new('RGBA', (n, n), 'white'); im = ImageOps.contain(im, (n, n), Image.LANCZOS)
    bg.alpha_composite(im, ((n - im.width) // 2, (n - im.height) // 2))
    if a.logo:
        lg = ImageOps.contain(Image.open(a.logo).convert('RGBA'), (n * 18 // 100, n * 18 // 100), Image.LANCZOS)
        bg.alpha_composite(lg, (n * 3 // 100, n * 3 // 100))
    bg.convert('RGB').save(a.ra, quality=90); print(f'[OK] {a.ra} {n}x{n}')


def ghep(a):
    with tempfile.TemporaryDirectory() as t:
        ps = []
        for i, c in enumerate(a.clip):
            p = os.path.join(t, f'{i:02d}.mp4'); ps.append(p); k = info(c)
            src = ['-i', c] if k['tieng'] else ['-i', c, '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
            run(['ffmpeg', '-v', 'error', '-y', *src, '-map', '0:v:0', '-map', '0:a:0' if k['tieng'] else '1:a:0', '-shortest',
                 '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,format=yuv420p',
                 '-c:v', 'libx264', '-crf', '18', '-preset', 'fast', '-c:a', 'aac', '-ar', '48000', '-ac', '2', p])
        ds = os.path.join(t, 'ds.txt'); open(ds, 'w', encoding='utf-8').write(''.join(f"file '{p.replace(os.sep, '/')}'\n" for p in ps))
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', ds]; vf = []
        if a.nhac: cmd += ['-stream_loop', '-1', '-i', a.nhac]
        if a.hook:
            tf = os.path.join(t, 'hook.txt'); open(tf, 'w', encoding='utf-8').write(a.hook)
            e = lambda s: s.replace('\\', '/').replace(':', '\\:')
            font = next((f for f in FONTS if os.path.exists(f)), None)
            size = min(84, int(1500 / max(len(x) for x in a.hook.split('\n'))))
            vf = ['-vf', f"drawtext={f'fontfile={chr(39)}{e(font)}{chr(39)}:' if font else ''}textfile='{e(tf)}':fontsize={size}:fontcolor=white:borderw=5:bordercolor=black:x=(w-text_w)/2:y=h*0.16:enable='lt(t,2.5)'"]
        cmd += vf + ['-map', '0:v', '-map', '1:a' if a.nhac else '0:a', '-shortest', '-c:v', 'libx264', '-crf', '19', '-preset', 'fast', '-c:a', 'aac', '-movflags', '+faststart', a.ra]
        run(cmd)
    print('[OK]', a.ra, {k: round(v, 2) if isinstance(v, float) else v for k, v in info(a.ra).items()})


def nen(a):
    k = info(a.vao); kb = a.mb * 8000 / k['giay'] * 0.94 - 96
    if kb < 500: sys.exit(f"[LỖI] Video {k['giay']:.0f} giây quá dài để nén còn {a.mb} MB mà vẫn rõ: người dùng tự kéo thả file gốc.")
    h = 1920 if kb >= 3000 else 1280
    with tempfile.TemporaryDirectory() as t:
        base = ['ffmpeg', '-v', 'error', '-y', '-i', a.vao, '-vf', f'scale=-2:{h}', '-c:v', 'libx264', '-preset', 'medium', '-b:v', f'{min(kb, 8000):.0f}k', '-passlogfile', os.path.join(t, 'p')]
        run(base + ['-pass', '1', '-an', '-f', 'null', os.devnull]); run(base + ['-pass', '2', '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', a.ra])
    mb = os.path.getsize(a.ra) / 1e6
    if mb > a.mb: sys.exit(f'[LỖI] Vẫn {mb:.2f} MB')
    print(f'[OK] {a.ra} {mb:.2f} MB, cao {h}px')


def khung(a):
    k = info(a.vao); run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{min(1, k['giay'] / 2):.2f}", '-i', a.vao, '-frames:v', '1', '-vf', 'scale=360:-2', a.ra]); print('[OK]', a.ra)


def gia_lap(a):
    """File giả để chạy thử quy trình: .jpg hoặc .mp4 (12 giây), có chữ GIẢ LẬP."""
    from PIL import Image, ImageDraw, ImageFont
    vid = a.ra.lower().endswith('.mp4'); w, h = (1080, 1920) if vid else (1080, 1080); im = Image.new('RGB', (w, h), '#EEF1F5'); d = ImageDraw.Draw(im)
    f = next((f for f in FONTS if os.path.exists(f)), None); F = lambda s: ImageFont.truetype(f, s) if f else ImageFont.load_default()
    d.ellipse([290, h // 2 - 380, 790, h // 2 + 120], outline='#8A94A3', width=14)
    d.text((w // 2, h // 2 + 250), 'GIẢ LẬP', font=F(96), fill='#B42318', anchor='mm' if f else None); d.text((w // 2, h // 2 + 350), a.chu, font=F(52), fill='#333333', anchor='mm' if f else None)
    if not vid: im.save(a.ra, quality=90)
    else:
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'a.png'); im.save(p)
            run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', '30', '-t', '12', '-i', p, '-f', 'lavfi', '-t', '12', '-i', 'anullsrc=r=48000:cl=stereo', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', a.ra])
    print('[OK] file GIẢ LẬP', a.ra)


def tach_canh(a):
    """Xem video mẫu: tờ ảnh ghép các khung (có số giây) + mốc cắt cảnh, để đọc bố cục và nhịp."""
    import re
    k = info(a.vao); os.makedirs(a.ra, exist_ok=True); b = max(a.moi, k['giay'] / 60)
    r = subprocess.run(['ffmpeg', '-i', a.vao, '-vf', "select='gt(scene,0.3)',showinfo", '-an', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    cat = [round(float(x), 2) for x in re.findall(r'pts_time:([\d.]+)', r.stderr)]
    from PIL import Image, ImageDraw, ImageFont
    with tempfile.TemporaryDirectory() as t:
        run(['ffmpeg', '-v', 'error', '-y', '-i', a.vao, '-vf', f'fps=1/{b:.3f},scale=240:-2', os.path.join(t, '%03d.jpg')])
        fs = sorted(os.listdir(t)); f = next((f for f in FONTS if os.path.exists(f)), None); ft = ImageFont.truetype(f, 22) if f else ImageFont.load_default()
        for n in range(0, len(fs), 20):
            ims = [Image.open(os.path.join(t, x)).convert('RGB') for x in fs[n:n + 20]]; w, h = ims[0].size; to = Image.new('RGB', (w * 5, h * -(-len(ims) // 5)))
            for i, im in enumerate(ims):
                ImageDraw.Draw(im).text((6, 4), f'{(n + i) * b:.1f}s', font=ft, fill='yellow', stroke_width=3, stroke_fill='black'); to.paste(im, (i % 5 * w, i // 5 * h))
            to.save(os.path.join(a.ra, f'to-{n // 20 + 1}.jpg'), quality=85)
    print(f"[OK] {k['giay']:.1f} giây, {k['w']}x{k['h']}, có tiếng: {k['tieng']}, {len(fs)} khung trong {a.ra}\nMốc cắt cảnh (giây): {cat or 'không rõ, xem tờ ảnh'}")


def kiem(a):
    k = info(a.vao); loi = []
    if not a.vao.lower().endswith('.mp4'): loi.append('phải là MP4')
    if not SHOPEE['min_s'] <= k['giay'] <= SHOPEE['max_s']: loi.append(f"dài {k['giay']:.1f} giây, cần 3 giây đến 3 phút")
    if k['mb'] > SHOPEE['max_mb']: loi.append('trên 1 GB')
    if abs(k['w'] / k['h'] - 9 / 16) > 0.02: loi.append(f"khung {k['w']}x{k['h']}, nên là 9:16")
    print(f"{k['giay']:.1f} giây, {k['w']}x{k['h']}, {k['mb']:.2f} MB")
    if loi: print('[CHƯA ĐẠT] ' + '; '.join(loi)); sys.exit(2)
    print('[OK] Đạt điều kiện Shopee Video')


if __name__ == '__main__':
    P = argparse.ArgumentParser(); s = P.add_subparsers(dest='c', required=True)
    q = s.add_parser('anh'); q.add_argument('vao'); q.add_argument('ra'); q.add_argument('--logo'); q.add_argument('--canh', type=int, default=1080)
    q = s.add_parser('ghep'); q.add_argument('ra'); q.add_argument('clip', nargs='+'); q.add_argument('--hook'); q.add_argument('--nhac')
    q = s.add_parser('nen'); q.add_argument('vao'); q.add_argument('ra'); q.add_argument('--mb', type=float, default=3.6)
    q = s.add_parser('khung'); q.add_argument('vao'); q.add_argument('ra')
    q = s.add_parser('tach_canh'); q.add_argument('vao'); q.add_argument('ra'); q.add_argument('--moi', type=float, default=0.5)
    q = s.add_parser('gia_lap'); q.add_argument('ra'); q.add_argument('--chu', default='chưa phải ảnh thật')
    q = s.add_parser('kiem'); q.add_argument('vao')
    a = P.parse_args(); globals()[a.c](a)
