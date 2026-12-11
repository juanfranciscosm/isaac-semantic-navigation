#!/usr/bin/env python3
"""
Occlusion panel (CPU only, from the start frames already saved by
start_frame_visibility.py): one row per object, columns I0 / O20 / O50 /
O80, view from one start position. Each cell is a zoomed crop around the
object (same crop for the whole row, from the I0 ground-truth bbox) with
the visible GT pixels outlined, a full-frame thumbnail, and the visible
fraction px_expected(cond) / px_expected(I0) from the start_frames CSVs;
the occluder actually applied in the scene USD (occluder_inventory.py) is
annotated below.

    python3 tools/analysis/occlusion_panel.py \
        --objects extinguisher,cylindrical_container,electrical_panel \
        --reference boxes --position P1 \
        --occluders evaluation/automation/diagnostics/occlusion_panel/occluders.csv \
        --out evaluation/automation/diagnostics/occlusion_panel/occlusion_P1.png
"""

import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / 'evaluation' / 'automation' / 'diagnostics' / \
    'start_frame_visibility'
CONDS = ['I0', 'O20', 'O50', 'O80']
CELL_W, CELL_H, TEXT_H = 420, 236, 62
LABEL_W, HEAD_H, TITLE_H, FOOT_H = 190, 34, 64, 92
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def font(size, bold=False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, size)
    except OSError:
        return ImageFont.load_default()


def px_expected(obj, cond, pos, base_dir=None):
    f = (base_dir or FRAMES) / obj / f'{obj}_{cond}_start_frames.csv'
    if not f.exists():
        return None
    with open(f, encoding='utf-8', newline='') as fh:
        for r in csv.DictReader(fh):
            if r['position_id'] == pos:
                return int(r['px_expected'] or 0)
    return None


def gt_mask(obj, cond, pos, base_dir=None):
    """GT pixels: start_frame_visibility tints them red in *_gt.jpg."""
    rgb = (base_dir or FRAMES) / obj / f'{obj}_{cond}_{pos}_rgb.jpg'
    gt = (base_dir or FRAMES) / obj / f'{obj}_{cond}_{pos}_gt.jpg'
    if not rgb.exists():
        return None, None
    a = np.asarray(Image.open(rgb).convert('RGB')).astype(int)
    if not gt.exists():
        return a, None
    b = np.asarray(Image.open(gt).convert('RGB')).astype(int)
    d = b - a
    mask = (d[..., 0] > 35) & (d[..., 0] - np.maximum(d[..., 1], d[..., 2])
                               > 35)
    return a, mask


def crop_box(mask, w, h):
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    side = max(x1 - x0, (y1 - y0) * 16 / 9) * 2.6
    cw = max(side, 120.0)
    ch = cw * 9 / 16
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cw, ch = min(cw, w), min(ch, h)
    left = int(round(min(max(cx - cw / 2, 0), w - cw)))
    top = int(round(min(max(cy - ch / 2, 0), h - ch)))
    return left, top, int(round(cw)), int(round(ch))


def outline(mask):
    m = mask
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0)
                 & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    return edge


def load_occluders(path):
    occ = {}
    if path and Path(path).exists():
        with open(path, encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f):
                if r['prim'] == '(ninguno)':
                    continue
                occ.setdefault(r['scene'], []).append(r)
    return occ


def occ_text(rows):
    if not rows:
        return 'sin oclusor'
    names = sorted({r['prim'].split('/')[-1].replace('Occluder_', '')
                    for r in rows})
    hs = sorted({r['size_z'] for r in rows if r.get('size_z')})
    txt = names[0] + ''.join(' + ' + n.split('_', 1)[-1] for n in names[1:])
    if hs:
        txt += '  (alto ' + '/'.join(f'{float(x):.2f}' for x in hs) + ' m)'
    return txt


def rule_text(rows):
    """Proposal rows (occfix proposal.csv): the prim keeps its original
    name, only its box changes, so show the rule level and the height."""
    if not rows:
        return 'sin oclusor'
    hs = sorted({f'{float(r["size_z"]):.2f}' for r in rows})
    n = f', {len(rows)} cajas' if len(rows) > 1 else ''
    return (f'regla L={float(rows[0]["level"]):.2f}  (alto '
            f'{"/".join(hs)} m{n})')


def cell(obj, cond, pos, box, occ, missing_note, base_dir=None):
    img = Image.new('RGB', (CELL_W, CELL_H + TEXT_H), (245, 245, 245))
    dr = ImageDraw.Draw(img)
    a, mask = gt_mask(obj, cond, pos, base_dir)
    if a is None:
        dr.rectangle([0, 0, CELL_W - 1, CELL_H - 1], fill=(205, 205, 205))
        y = 60
        for line in missing_note.split('\n'):
            dr.text((16, y), line, fill=(60, 60, 60), font=font(15))
            y += 22
        return img, None
    h, w = a.shape[:2]
    left, top, cw, ch = box
    view = a[top:top + ch, left:left + cw].astype(np.uint8)
    big = Image.fromarray(view).resize((CELL_W, CELL_H), Image.LANCZOS)
    if mask is not None:
        e = outline(mask[top:top + ch, left:left + cw])
        e = np.asarray(Image.fromarray((e * 255).astype(np.uint8)).resize(
            (CELL_W, CELL_H), Image.NEAREST)) > 0
        arr = np.asarray(big).copy()
        arr[e] = (0, 230, 255)
        big = Image.fromarray(arr)
    img.paste(big, (0, 0))
    thumb = Image.fromarray(a.astype(np.uint8)).resize((128, 72))
    td = ImageDraw.Draw(thumb)
    sx, sy = 128 / w, 72 / h
    td.rectangle([left * sx, top * sy, (left + cw) * sx, (top + ch) * sy],
                 outline=(255, 40, 40), width=2)
    img.paste(thumb, (CELL_W - 132, 4))
    dr.rectangle([CELL_W - 133, 3, CELL_W - 3, 77], outline=(255, 255, 255))
    return img, mask


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--objects', required=True)
    ap.add_argument('--reference', required=True)
    ap.add_argument('--position', default='P1')
    ap.add_argument('--occluders', default=None)
    ap.add_argument('--note', action='append', default=[],
                    help='OBJ_COND=text for a cell without a saved frame')
    ap.add_argument('--proposal-dir', default=None,
                    help='start frames of the occluder proposal (e.g. '
                         'start_frame_visibility/run_occfix): adds one '
                         '"propuesta" row under each of --objects')
    ap.add_argument('--cell-dir', action='append', default=[],
                    help='OBJ_COND=DIR: take that cell of the original rows '
                         'from another start_frame_visibility folder')
    ap.add_argument('--proposal-occluders', default=None,
                    help='proposal.csv of occfix.py (scene, prim, size_z)')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f'{out} ya existe; no se sobrescribe')
    prop_dir = Path(args.proposal_dir) if args.proposal_dir else None
    prop_occ = load_occluders(args.proposal_occluders)
    rows = []
    for o in args.objects.split(','):
        rows.append((o, 'orig'))
        if prop_dir:
            rows.append((o, 'prop'))
    rows.append((args.reference, 'ref'))
    notes = dict(n.split('=', 1) for n in args.note)
    cell_dirs = {k: Path(v) for k, v in
                 (c.split('=', 1) for c in args.cell_dir)}
    occ = load_occluders(args.occluders)
    for k in list(occ):            # extinguisher_O20_origin... -> _O20
        for o in args.objects.split(','):
            for c in CONDS:
                if k.startswith(f'{o}_{c}_') and f'{o}_{c}' not in occ:
                    occ[f'{o}_{c}'] = occ[k]
    pos = args.position

    W = LABEL_W + CELL_W * len(CONDS)
    H = TITLE_H + HEAD_H + (CELL_H + TEXT_H + 10) * len(rows) + FOOT_H
    panel = Image.new('RGB', (W, H), 'white')
    dr = ImageDraw.Draw(panel)
    dr.text((14, 10), f'Oclusión por condición: vista inicial desde {pos} '
            '(primeros frames guardados, sin GPU)', fill='black',
            font=font(22, True))
    dr.text((14, 38), 'Fracción visible = píxeles GT del objeto en la '
            'condición / píxeles GT en I0 (misma posición). Contorno cian: '
            'píxeles GT visibles. Recuadro: recorte sobre el frame completo.',
            fill=(70, 70, 70), font=font(14))
    for j, c in enumerate(CONDS):
        dr.text((LABEL_W + j * CELL_W + CELL_W // 2 - 18, TITLE_H + 6), c,
                fill='black', font=font(20, True))
    report = []
    for i, (obj, kind) in enumerate(rows):
        y = TITLE_H + HEAD_H + i * (CELL_H + TEXT_H + 10)
        ref = kind == 'ref'
        prop = kind == 'prop'
        if prop:
            dr.rectangle([0, y - 4, W - 1, y + CELL_H + TEXT_H + 2],
                         fill=(232, 244, 232))
        dr.text((12, y + 80), obj.replace('_', '\n'), fill='black',
                font=font(17, True))
        if prop:
            dr.text((12, y + 126), 'CORREGIDO occfix\n(regla única,\n'
                    'copias runtime)', fill=(0, 110, 0), font=font(14, True))
        if ref:
            dr.text((12, y + 126), '(referencia: oclusión\nque sí escala)',
                    fill=(0, 120, 0), font=font(14))
        _a, m0 = gt_mask(obj, 'I0', pos)
        box = crop_box(m0, m0.shape[1], m0.shape[0])
        base = px_expected(obj, 'I0', pos)
        for j, c in enumerate(CONDS):
            x = LABEL_W + j * CELL_W
            key = f'{obj}_{c}'
            src_dir = None
            changed = prop and key in prop_occ and (
                prop_dir / obj / f'{key}_start_frames.csv').exists()
            if changed:
                src_dir = prop_dir
            elif key in cell_dirs:
                src_dir = cell_dirs[key]
            im, mask = cell(obj, c, pos, box,
                            prop_occ.get(key) if changed else occ.get(key),
                            notes.get(key, 'sin frame guardado'), src_dir)
            panel.paste(im, (x, y))
            px = px_expected(obj, c, pos, src_dir)
            d = ImageDraw.Draw(panel)
            ty = y + CELL_H + 4
            if px is not None and base:
                frac = px / base
                col = (0, 0, 0)
                d.text((x + 8, ty), f'visible {frac:.2f}', fill=col,
                       font=font(18, True))
                d.text((x + 150, ty + 3), f'({px} / {base} px GT)',
                       fill=(90, 90, 90), font=font(13))
                if c == 'I0':
                    otxt = 'sin oclusor'
                elif changed:
                    otxt = 'corregido: ' + rule_text(prop_occ.get(key))
                elif prop:
                    otxt = 'sin cambio: ' + occ_text(occ.get(key))
                else:
                    otxt = 'oclusor: ' + occ_text(occ.get(key))
                d.text((x + 8, ty + 26), otxt,
                       fill=(0, 110, 0) if changed else (90, 90, 90),
                       font=font(13, changed))
                n_mask = int(mask.sum()) if mask is not None else -1
                report.append((key, px, n_mask * 4))
            elif key in notes:
                d.text((x + 8, ty + 4), 'sin dato (escena no renderizada)',
                       fill=(150, 0, 0), font=font(14, True))
                extra = [k for k in occ if k.startswith(key + '_')]
                if extra:
                    d.text((x + 8, ty + 26), 'oclusor: ' + occ_text(
                        occ[extra[0]]), fill=(90, 90, 90), font=font(13))
    fy = H - FOOT_H + 6
    for k, line in enumerate([
            'Fuente: evaluation/automation/diagnostics/start_frame_visibility '
            '(instance segmentation de Isaac, 1280x720; imágenes guardadas a '
            '640x360).',
            'Oclusor = prim realmente aplicado en el USD usado en las '
            'corridas (tools/analysis/occluder_inventory.py, occluders.csv); '
            'alto = extensión vertical de la caja. El contorno marca todas '
            'las instancias GT de la clase; la fracción usa solo la '
            'instancia esperada del episodio.',
            'En las escenas bien escaladas (p. ej. boxes) la fracción visible '
            'baja con la condición: O20 ~0.75-0.95, O50 ~0.3-0.67, O80 '
            '~0.04-0.48 en los objetos revisados.']):
        dr.text((14, fy + k * 22), line, fill=(70, 70, 70), font=font(13))
    out.parent.mkdir(parents=True, exist_ok=True)
    panel.save(out)
    print(f'panel: {out} ({W}x{H})')
    print('control máscara (px CSV vs contorno x4):')
    for key, px, m in report:
        print(f'  {key:28s} csv {px:6d}  jpg~{m:6d}')


if __name__ == '__main__':
    main()
