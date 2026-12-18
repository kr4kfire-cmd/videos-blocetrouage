#!/usr/bin/env python3
"""Contrôle technique automatique d'une vidéo courte verticale.
Usage : python3 qc_auto.py video.mp4 [dossier_sortie]
Sortie : <nom>.qc.json + <nom>.planche.jpg (12 images) ; code retour 0 = OK, 1 = à corriger."""
import json, os, re, subprocess, sys

def ff(args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats'] + args, capture_output=True, text=True).stderr

def probe(path):
    o = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=codec_type,width,height,r_frame_rate',
                        '-of', 'json', path], capture_output=True, text=True).stdout
    return json.loads(o)

def main():
    path = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(path))
    os.makedirs(out, exist_ok=True); base = os.path.splitext(os.path.basename(path))[0]
    p = probe(path); dur = float(p['format']['duration']); size_mb = int(p['format']['size']) / 1e6
    v = next(s for s in p['streams'] if s['codec_type'] == 'video'); has_a = any(s['codec_type'] == 'audio' for s in p['streams'])
    r = {'fichier': os.path.basename(path), 'duree_s': round(dur, 1), 'taille_mo': round(size_mb, 1), 'resolution': f"{v['width']}x{v['height']}"}
    if has_a:
        e = ff(['-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
        I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e); P = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)
        r['lufs'] = float(I[-1]) if I else None; r['crete_db'] = float(P[-1]) if P else None
        s = ff(['-i', path, '-af', 'silencedetect=n=-40dB:d=0.4', '-f', 'null', '-'])
        st = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', s)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', s)]
        r['silence_debut_s'] = round(en[0], 2) if st and st[0] <= 0.05 and en else 0.0
        r['silences_longs'] = [round(a, 1) for a, b in zip(st, en + [dur]) if b - a > 1.5 and a > 0.5 and a < dur - 4]
    else:
        r['lufs'] = None
    b = ff(['-i', path, '-vf', 'blackdetect=d=0.5:pix_th=0.08', '-an', '-f', 'null', '-'])
    r['ecrans_noirs'] = [round(float(x), 1) for x in re.findall(r'black_start:([\d.]+)', b)]
    f = ff(['-i', path, '-vf', 'freezedetect=n=0.003:d=2.5', '-an', '-f', 'null', '-'])
    r['images_figees'] = [round(float(x), 1) for x in re.findall(r'freeze_start: ([\d.]+)', f) if float(x) < dur - 4]
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', 'fps=10,scale=72:128,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 128, 72).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))  # différence moyenne entre images (0-255)
    big = d > 6.0  # gros changement visuel (coupe, texte qui apparaît, objet qui bouge fort)
    ev = [i for i in range(len(big)) if big[i] and (i == 0 or not big[i - 1])]
    r['changements_image'] = len(ev); r['secondes_par_changement'] = round(dur / max(1, len(ev)), 1)
    gaps = np.diff([0] + [i / 10 for i in ev] + [dur]); r['plus_long_sans_changement_s'] = round(float(gaps.max()), 1)
    r['mouvement_1re_seconde'] = round(float(d[:10].mean()), 2)
    ff(['-y', '-i', path, '-vf', f'fps=12/{dur},scale=240:426,tile=6x2', '-frames:v', '1', os.path.join(out, base + '.planche.jpg')])
    # verdict
    pb = []
    if not (v['width'] == 1080 and v['height'] == 1920): pb.append('résolution différente de 1080x1920')
    if r['lufs'] is None or abs(r['lufs'] + 14) > 1: pb.append(f"son à {r['lufs']} LUFS (viser -14)")
    if r.get('crete_db') is not None and r['crete_db'] > 0.0: pb.append('crête audio trop haute')
    if r.get('silence_debut_s', 0) > 0.6: pb.append(f"{r['silence_debut_s']} s de silence au début")
    if r.get('silences_longs'): pb.append(f"silences longs à {r['silences_longs']} s")
    if r['ecrans_noirs']: pb.append(f"écran noir à {r['ecrans_noirs']} s")
    if r['images_figees']: pb.append(f"image figée à {r['images_figees']} s")
    if r['secondes_par_changement'] > 3: pb.append(f"rythme lent : 1 changement toutes les {r['secondes_par_changement']} s (viser ≤ 2-3 s)")
    if r['plus_long_sans_changement_s'] > 6: pb.append(f"{r['plus_long_sans_changement_s']} s sans changement visuel")
    if r['mouvement_1re_seconde'] < 1.0: pb.append('1re seconde trop statique')
    if size_mb > 100: pb.append('fichier > 100 Mo (limite Windsor/YouTube)')
    r['problemes'] = pb; r['verdict'] = 'OK' if not pb else 'À CORRIGER'
    r['tiktok_remunerable'] = dur >= 60
    json.dump(r, open(os.path.join(out, base + '.qc.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(0 if not pb else 1)

if __name__ == '__main__':
    main()
