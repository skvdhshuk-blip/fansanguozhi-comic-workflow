"""Load a private copy of the lettering engine for this series."""
import importlib.util
import math
from pathlib import Path

from PIL import Image, ImageDraw

source = Path(__file__).resolve().parents[1] / 'skills' / 'yemo-comic-generator' / 'scripts' / 'lettering.py'
if not source.exists():
    source = Path.home() / '.agents/skills/yemo-comic-generator/scripts/lettering.py'
spec = importlib.util.spec_from_file_location('yemo_lettering', source)
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
draw_original = L.draw_bubble


def draw_bubble(draw, bubble, font, lines, line_h, box, style, ink='black', paper='white', width=3):
    tail = bubble.get('tail')
    if not tail or style not in ('round', 'shout'):
        return draw_original(draw, bubble, font, lines, line_h, box, style, ink, paper, width)

    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    tx, ty = tail['to']
    distance = math.hypot(tx - cx, ty - cy)
    ux, uy = (tx - cx) / distance, (ty - cy) / distance
    if bubble.get('face'):
        entry = L.segment_hits_rect((cx, cy), (tx, ty), bubble['face'])
        if entry is not None:
            distance = distance * entry - 4

    # Find the actual silhouette, including the valleys between shout spikes.
    mask = Image.new('L', (w + 1, h + 1))
    draw_original(ImageDraw.Draw(mask), {}, font, [], line_h, (0, 0, w, h), style, 255, 255, width)
    def inside(radius, offset):
        px = round(w / 2 + radius * ux - offset * uy)
        py = round(h / 2 + radius * uy + offset * ux)
        return 0 <= px <= w and 0 <= py <= h and mask.getpixel((px, py))

    edge = 0
    while inside(edge + 1, 0):
        edge += 1
    limit = tail.get('max_length', 160)
    if distance - edge > 1.6 * limit:
        bubble.setdefault('_notes', []).append(f"气泡距说话人 {round(distance - edge)}px，建议移近。")
    tip = min(distance, edge + limit)
    half = tail.get('width', max(12, min(22, w * 0.1))) / 2
    # Both sides of the tail must meet the outline, even on a rounded corner.
    base = edge
    while base > 0 and not (inside(base, half) and inside(base, -half)):
        base -= 1
    if tip > edge:
        bx, by = cx + base * ux, cy + base * uy
        points = [(bx - half * uy, by + half * ux), (cx + tip * ux, cy + tip * uy),
                  (bx + half * uy, by - half * ux)]
        draw.polygon(points, fill=paper)
        draw.line(points, fill=ink, width=width)
    draw_original(draw, dict(bubble, tail=None), font, lines, line_h, box, style, ink, paper, width)


L.draw_bubble = draw_bubble

if __name__ == '__main__':
    L.main()
