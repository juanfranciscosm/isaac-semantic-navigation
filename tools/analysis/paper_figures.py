#!/usr/bin/env python3
"""Paper figures for results_release/figuras/ (CPU only, PIL).

  1. Three CLIPSeg episodes of the final 240-episode set (threshold 0.50),
     each as one image: initial RGB | mask overlay at detection | final
     view, with a short title. Selection rules (deterministic, from
     results_release/episodios.csv, method CLIPSeg):
       - success:   e2e_success = 1 with the highest mask_iou;
       - occlusion: WRONG_TARGET_INSTANCE in O50/O80, object with the most
                    such episodes, first by condition then position;
       - drinks_machine: its most frequent failure_type, first by
                    condition then position.
  2. The final occlusion panel (diagnostics/occlusion_panel/occlusion_P1.png,
     copied byte for byte; occluders already corrected with occfix).
  3. 2D LSeg vs CLIPSeg panel, one row per object (exact-GT 2D test,
     diagnostics/lseg_2d_exact/): RGB + GT, LSeg A, LSeg B, CLIPSeg, on the
     view of each object with the most GT pixels.

Then writes the "## Figuras" section of results_release/README.md (one line
per image, replaced if present) and, with --zip, writes a new zip of the
release (refuses an existing path).

    python3 tools/analysis/paper_figures.py --zip <new zip>
"""
import argparse
import collections
import csv
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INDOOR = Path(__file__).resolve().parents[2]
REL = INDOOR / 'results_release'
OUT = REL / 'figuras'
AUT = INDOOR / 'evaluation' / 'automation'
OVERLAY_ROOT = {'noche 1 (final)': AUT / 'final' / 'overlays',
                'occfix': AUT / 'occfix' / 'overlays',
                'o20_as_provided': AUT / 'o20_as_provided' / 'overlays'}
OCC_PANEL = AUT / 'diagnostics' / 'occlusion_panel' / 'occlusion_P1.png'
LSEG = AUT / 'diagnostics' / 'lseg_2d_exact'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
COND_ORDER = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']
RESULT_ES = {'': 'éxito E2E',
             'WRONG_TARGET_INSTANCE': 'instancia equivocada',
             'NO_DETECTION': 'sin detección',
             'SUCCEEDED_OUTSIDE_GOAL_REGION': 'llegó fuera de la región meta',
             'TIMEOUT': 'timeout'}


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def order_key(r):
    return (COND_ORDER.index(r['condition']), r['position'])


def select(rows):
    cs = [r for r in rows if r['method'] == 'CLIPSeg']
    assert len(cs) == 240, len(cs)
    succ = max((r for r in cs if r['e2e_success'] == '1'),
               key=lambda r: float(r['mask_iou'] or 0))
    wrong = [r for r in cs if r['failure_type'] == 'WRONG_TARGET_INSTANCE'
             and r['condition'] in ('O50', 'O80')]
    obj = collections.Counter(r['object'] for r in wrong).most_common(1)[0][0]
    occ = min((r for r in wrong if r['object'] == obj), key=order_key)
    dm = [r for r in cs if r['object'] == 'drinks_machine'
          and r['failure_type']]
    ft = collections.Counter(r['failure_type'] for r in dm).most_common(1)[0][0]
    dmr = min((r for r in dm if r['failure_type'] == ft), key=order_key)
    return [('exito', succ, 'mejor caso, el éxito E2E con mayor IoU de máscara (no es un episodio típico)'),
            ('oclusion', occ, f'WRONG_TARGET_INSTANCE en O50/O80; objeto con '
             f'más casos ({obj}), primero por condición y posición'),
            ('drinks_machine', dmr, f'fallo más frecuente de drinks_machine '
             f'({ft}), primero por condición y posición')]


def overlay_dir(r):
    scene = f"{r['object']}_{r['condition']}"
    root = OVERLAY_ROOT[r['run']]
    dirs = sorted(d for d in root.glob(f'{scene}_clipseg_*') if d.is_dir())
    if len(dirs) != 1:
        sys.exit(f'{scene}: expected one overlay folder in {root}, got {dirs}')
    return dirs[0]


def label(img, text, size=26):
    d = ImageDraw.Draw(img)
    f = font(size, bold=True)
    x0, y0, x1, y1 = d.textbbox((10, 8), text, font=f)
    d.rectangle((x0 - 6, y0 - 4, x1 + 6, y1 + 4), fill=(0, 0, 0))
    d.text((10, 8), text, font=f, fill=(255, 255, 255))


def episode_figure(name, r, why):
    d = overlay_dir(r)
    stem = f"{r['object']}_{r['condition']}_{r['position']}"
    tiles = [('RGB inicial', d / f'{stem}_detect_rgb.jpg'),
             ('Máscara CLIPSeg (umbral 0.50)', d / f'{stem}_detect_overlay.jpg'),
             ('Vista final', d / f'{stem}_final_rgb.jpg')]
    w, h = 640, 360
    head = 92
    canvas = Image.new('RGB', (3 * w + 4 * 8, h + head + 8), (255, 255, 255))
    for i, (t, p) in enumerate(tiles):
        im = Image.open(p).convert('RGB').resize((w, h), Image.LANCZOS)
        label(im, t)
        canvas.paste(im, (8 + i * (w + 8), head))
    dr = ImageDraw.Draw(canvas)
    result = RESULT_ES[r['failure_type']]
    title = (f"{r['object']} · {r['condition']} · {r['position']} · "
             f"{result}")
    dist = r['final_distance_to_bbox_m'] or '–'
    sub = (f"CLIPSeg, umbral 0.50. IoU de máscara {float(r['mask_iou'] or 0):.2f}"
           f" · objetivo correcto {r['target_correct']} · distancia final al"
           f" bbox {dist} m")
    dr.text((10, 10), title, font=font(34, True), fill=(0, 0, 0))
    dr.text((10, 54), sub, font=font(22), fill=(60, 60, 60))
    out = OUT / f'episodio_{name}_{stem}.jpg'
    canvas.save(out, quality=88)
    return out, title, why


def lseg_panel():
    sel = {}
    for row in csv.DictReader(open(LSEG / 'lseg_2d.csv')):
        k = row['object']
        if k not in sel or int(row['gt_px']) > int(sel[k]['gt_px']):
            sel[k] = row
    clip = {(c['scene'], c['frame']): c
            for c in csv.DictReader(open(LSEG / 'clipseg_2d.csv'))}
    cols = [('RGB + GT', (0, 0)), ('LSeg A (consulta)', (1, 0)),
            ('LSeg B (nombre corto)', (2, 0)), ('CLIPSeg', (1, 1))]
    tw, th = 480, 270
    sw, sh = 400, 225
    left, head = 250, 50
    objs = sorted(sel)
    canvas = Image.new('RGB', (left + len(cols) * (sw + 6), head + len(objs) * (sh + 6)),
                       (255, 255, 255))
    dr = ImageDraw.Draw(canvas)
    for j, (t, _) in enumerate(cols):
        dr.text((left + j * (sw + 6) + 8, 12), t, font=font(24, True), fill=(0, 0, 0))
    for i, o in enumerate(objs):
        row = sel[o]
        frame = int(row['frame'])
        p = LSEG / 'panels' / f"{row['scene']}_{frame:06d}.jpg"
        panel = Image.open(p).convert('RGB')
        c = clip[(row['scene'], row['frame'])]
        y = head + i * (sh + 6)
        dr.text((8, y + 20), o, font=font(22, True), fill=(0, 0, 0))
        info = (f"recall %\nLSeg A {float(row['lseg_A_recall_pct']):.0f}\n"
                f"LSeg B {float(row['lseg_B_recall_pct']):.0f}\n"
                f"CLIPSeg {float(c['clipseg_recall_pct']):.0f}\n"
                f"(umbral {c['threshold']})")
        dr.multiline_text((8, y + 56), info, font=font(19), fill=(60, 60, 60))
        for j, (_, (cx, cy)) in enumerate(cols):
            tile = panel.crop((cx * tw, cy * th, (cx + 1) * tw, (cy + 1) * th))
            canvas.paste(tile.resize((sw, sh), Image.LANCZOS),
                         (left + j * (sw + 6), y))
    out = OUT / 'lseg_vs_clipseg_2d.jpg'
    canvas.save(out, quality=88)
    return out


def write_readme(lines):
    readme = REL / 'README.md'
    text = readme.read_text()
    section = '## Figuras\n\n' + '\n'.join(lines) + '\n'
    if '## Figuras' in text:
        head, rest = text.split('## Figuras', 1)
        nxt = rest.find('\n## ')
        text = head + section + (rest[nxt:] if nxt >= 0 else '')
    else:
        marker = '\n## Métodos'
        assert marker in text
        text = text.replace(marker, '\n' + section + marker, 1)
    readme.write_text(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--zip', default=None)
    a = ap.parse_args()
    if a.zip and Path(a.zip).exists():
        sys.exit(f'refusing to overwrite {a.zip}')
    OUT.mkdir(exist_ok=True)
    rows = list(csv.DictReader(open(REL / 'episodios.csv')))
    lines = []
    for name, r, why in select(rows):
        out, title, why = episode_figure(name, r, why)
        lines.append(f'- `figuras/{out.name}`: episodio CLIPSeg ({title}); '
                     f'RGB inicial, máscara en la detección y vista final. '
                     f'Regla: {why}.')
        print('episodio', name, title, '|', why)
    shutil.copy2(OCC_PANEL, OUT / 'oclusiones_P1.png')
    lines.append('- `figuras/oclusiones_P1.png`: primer frame desde P1 en '
                 'I0, O20, O50 y O80 de extinguisher, cylindrical_container y '
                 'electrical_panel, con el oclusor entregado y con el '
                 'corregido (occfix), y boxes como referencia; bajo cada '
                 'imagen, la fracción visible del objeto (píxeles GT frente a '
                 'I0).')
    lp = lseg_panel()
    lines.append(f'- `figuras/{lp.name}`: test 2D con GT exacto en I0, una '
                 'fila por objeto (la vista con más píxeles GT): RGB + GT, '
                 'LSeg con la consulta A y con el nombre corto (B), y CLIPSeg '
                 'con el prompt y el umbral del yaml del autor; recall en '
                 'píxeles a la izquierda. Las vistas salen del mapeo dense a '
                 'la altura de la cámara: en electrical_panel solo se ve el '
                 'conducto (el GT del test es la malla completa, panel y '
                 'conducto), y extinguisher y cylindrical_container ocupan '
                 'pocos píxeles.')
    write_readme(lines)
    for p in sorted(OUT.iterdir()):
        print(p.name, f'{p.stat().st_size / 1e6:.2f} MB')
    if a.zip:
        with zipfile.ZipFile(a.zip, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(REL.rglob('*')):
                if p.is_file():
                    z.write(p, Path('results_release') / p.relative_to(REL))
        print('zip', a.zip, f'{Path(a.zip).stat().st_size / 1e6:.2f} MB')


if __name__ == '__main__':
    main()
