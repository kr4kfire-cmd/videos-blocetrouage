# python3 comp.py sortie.mp4 [t1,t2..]  : images fr/ -> 1080x1920 + textes + son
import sys, json, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)); FPS = 24; W, H = 1080, 1920
J = json.load(open(f'{D}/timeline.json')); SEG = J['seg']; SIMS = [json.load(open(f"{D}/sim_{i}.json")) for i in J['ids']]
FP = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'; FC = {}
def F(s): s = int(s); FC.setdefault(s, ImageFont.truetype(FP, s)); return FC[s]
def txt(d, s, x, y, size, fill, stroke=(0, 0, 0), sw=0.14, maxw=None):
    f = F(size)
    if maxw and d.textlength(s, font=f) > maxw: f = F(size * maxw / d.textlength(s, font=f)); size = f.size
    d.text((x, y), s, font=f, fill=fill, anchor='mm', stroke_width=max(2, int(size * sw)), stroke_fill=stroke)
ease = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
def seg_at(t):
    for s in SEG:
        if s['t0'] <= t < s['t1']: return s
    return SEG[-1]
def counter(vi, st):
    S = SIMS[vi]; i = min(len(S['frames']) - 1, max(0, int(st * 60))); return S['frames'][i]['n']
def frame(f):
    t = f / FPS; seg = seg_at(t); vi = seg['vi']; st = min(seg['s1'], seg['s0'] + (t - seg['t0']) * seg['rate'])
    im = Image.open(f'{D}/fr/{f:05d}.jpg').convert('RGB').resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im, 'RGBA'); lt = t - seg['t0']
    if seg.get('cover'):
        d.rectangle((0, 0, W, H), fill=(0, 0, 0, 40))
        txt(d, "100 DOS-D'ÂNE", W / 2, 330, 150, (255, 255, 255), maxw=980); txt(d, 'QUI VA TENIR ?!', W / 2, 495, 140, (255, 210, 31), maxw=980); return im
    if seg.get('endcard'):
        k = ease(lt / .4); d.rectangle((0, 0, W, H), fill=(0, 0, 0, int(115 * k)))
        txt(d, 'QUELLE VOITURE', W / 2, 560, 120, (255, 255, 255), maxw=960); txt(d, 'JE TESTE ENSUITE ?', W / 2, 700, 110, (255, 210, 31), maxw=960)
        txt(d, 'DIS-LE EN COMMENTAIRE', W / 2, 900, 70, (255, 255, 255), maxw=900)
        d.rounded_rectangle((W / 2 - 280, 1120, W / 2 + 280, 1240), 60, fill=(232, 52, 58)); txt(d, 'ABONNE-TOI', W / 2, 1182, 64, (255, 255, 255), stroke=(160, 29, 34), sw=.05); return im
    first = next(s for s in SEG if s['vi'] == vi and not s.get('cover')); since = t - first['t0']; pop = .85 + .15 * ease(since / .25)
    txt(d, f'VOITURE {vi + 1}/6', W / 2, 300, 46, (255, 210, 31))
    txt(d, J['names'][vi], W / 2, 390, int(92 * pop), (255, 255, 255), maxw=1000)
    S = SIMS[vi]; n = counter(vi, st); failed = S['failT'] is not None and st >= S['failT']; won = S['score'] == 100 and n >= 100
    col = (255, 59, 59) if failed else (62, 230, 106) if won else (255, 255, 255)
    txt(d, str(n), W / 2, 1350, 170, col, sw=.08); txt(d, "/ 100 DOS-D'ÂNE", W / 2, 1462, 46, (255, 255, 255))
    if seg.get('slow'): d.ellipse((72, 500, 112, 540), fill=(255, 59, 59)); d.text((130, 520), 'RALENTI', font=F(60), fill='white', anchor='lm', stroke_width=8, stroke_fill='black')
    if seg.get('result') or (won and seg.get('last')):
        k = ease(lt / .3); msg = 'ELLE A TOUT PASSÉ !' if won else 'ÉLIMINÉE !'
        lay = Image.new('RGBA', (1000, 220), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); f = F(92); w = ld.textlength(msg, font=f) + 90
        ld.rounded_rectangle((500 - w / 2, 35, 500 + w / 2, 185), 26, fill=(34, 178, 76) if won else (212, 32, 42)); ld.text((500, 112), msg, font=f, fill='white', anchor='mm', stroke_width=5, stroke_fill=(0, 0, 0, 90))
        lay = lay.rotate(3, resample=Image.BICUBIC, expand=False)
        if k > .02: lay = lay.resize((max(1, int(1000 * k)), max(1, int(220 * k)))); im.paste(lay, (int(W / 2 - lay.width / 2), int(1080 - lay.height / 2)), lay)
    return im
if __name__ == '__main__':
    out = sys.argv[1]
    if len(sys.argv) > 2:
        for t in sys.argv[2].split(','): frame(round(float(t) * FPS)).save(f'{out}_{t}.jpg', quality=90)
        sys.exit()
    N = int(J['total'] * FPS) + 1; N = min(N, len([x for x in os.listdir(f'{D}/fr') if x.endswith('.jpg')]))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(N): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); p.wait(); print('ok', N)
