"""
State of War - Procedural Terrain & Level Generator
Generates valid .map collision grids, realistic .srf visual surfaces, and playable .edt mission layouts.
Zero external dependencies required (Pillow is optional for custom procedural textures; falls back cleanly to authentic game biome templates if Pillow is not installed).
"""

import os
import math
import random
import io
import struct
import base64
from typing import Dict, Any, Tuple, List, Optional

try:
    from PIL import Image, ImageFilter, ImageDraw, ImageOps, ImageEnhance, ImageChops, ImageMath
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    Image = None
    ImageFilter = None
    ImageDraw = None
    ImageOps = None
    ImageEnhance = None
    ImageChops = None
    ImageMath = None

import sow_toolkit

# Biome color profiles & visual parameters
BIOMES = {
    'temperate': {
        'name': '🌲 Zelené údolí (Temperate)',
        'passable_low': (44, 72, 28),
        'passable_mid': (68, 108, 42),
        'passable_high': (94, 138, 56),
        'trail': (110, 95, 65),
        'blocked_low': (42, 44, 46),
        'blocked_mid': (84, 88, 92),
        'blocked_high': (136, 140, 145),
        'liquid': (20, 52, 84),
        'liquid_shallow': (38, 92, 128),
        'sand': (156, 140, 102),
        'build_zone': (82, 98, 76),
        'plate_metal': (88, 94, 90),
        'plate_border': (45, 52, 50),
        'plate_hazard': (210, 175, 40),
        'light_tint': (255, 250, 230),
        'shadow_tint': (20, 25, 30)
    },
    'desert': {
        'name': '🏜️ Písečné kaňony (Desert)',
        'passable_low': (172, 126, 72),
        'passable_mid': (208, 162, 102),
        'passable_high': (232, 192, 134),
        'trail': (148, 102, 58),
        'blocked_low': (98, 48, 28),
        'blocked_mid': (156, 82, 50),
        'blocked_high': (196, 116, 78),
        'liquid': (62, 38, 26),
        'liquid_shallow': (98, 58, 36),
        'sand': (168, 120, 78),
        'build_zone': (192, 148, 98),
        'plate_metal': (135, 115, 92),
        'plate_border': (85, 68, 50),
        'plate_hazard': (220, 160, 40),
        'light_tint': (255, 240, 210),
        'shadow_tint': (35, 18, 12)
    },
    'snow': {
        'name': '❄️ Arktická pustina (Snow)',
        'passable_low': (185, 202, 218),
        'passable_mid': (215, 228, 240),
        'passable_high': (245, 250, 255),
        'trail': (155, 168, 184),
        'blocked_low': (38, 44, 58),
        'blocked_mid': (82, 92, 112),
        'blocked_high': (140, 152, 172),
        'liquid': (24, 62, 96),
        'liquid_shallow': (48, 110, 155),
        'sand': (165, 180, 195),
        'build_zone': (182, 196, 212),
        'plate_metal': (105, 118, 134),
        'plate_border': (52, 62, 75),
        'plate_hazard': (230, 200, 60),
        'light_tint': (240, 248, 255),
        'shadow_tint': (15, 20, 32)
    },
    'volcanic': {
        'name': '🌋 Sopečné peklo (Volcanic)',
        'passable_low': (34, 32, 36),
        'passable_mid': (54, 52, 58),
        'passable_high': (76, 74, 82),
        'trail': (48, 44, 50),
        'blocked_low': (18, 16, 20),
        'blocked_mid': (50, 46, 54),
        'blocked_high': (95, 90, 102),
        'liquid': (210, 55, 12),
        'liquid_shallow': (255, 120, 25),
        'sand': (125, 42, 18),
        'build_zone': (56, 52, 62),
        'plate_metal': (65, 60, 68),
        'plate_border': (32, 28, 34),
        'plate_hazard': (235, 90, 20),
        'light_tint': (255, 200, 160),
        'shadow_tint': (10, 8, 12)
    }
}

def lerp_color(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )

def make_bmp_bytes(width_px: int, height_px: int, raw_rgb: bytearray) -> bytes:
    row_size = width_px * 3
    pad = (4 - (row_size % 4)) % 4
    image_size = (row_size + pad) * height_px
    file_size = 54 + image_size

    header = struct.pack('<2sIHHI', b'BM', file_size, 0, 0, 54)
    info = struct.pack('<IIIHHIIIIII', 40, width_px, height_px, 1, 24, 0, image_size, 2835, 2835, 0, 0)

    out = bytearray(file_size)
    out[0:14] = header
    out[14:54] = info

    pad_bytes = b'\x00' * pad
    pos = 54
    for y in range(height_px - 1, -1, -1):
        row_start = y * width_px * 3
        row = raw_rgb[row_start:row_start + row_size]
        bgr_row = bytearray(row_size)
        for i in range(0, row_size, 3):
            bgr_row[i] = row[i+2]
            bgr_row[i+1] = row[i+1]
            bgr_row[i+2] = row[i]
        out[pos:pos + row_size] = bgr_row
        pos += row_size
        if pad:
            out[pos:pos + pad] = pad_bytes
            pos += pad
    return bytes(out)

def convert_bmp_to_jpg_system(bmp_bytes: bytes) -> Optional[bytes]:
    import subprocess, tempfile
    with tempfile.NamedTemporaryFile(suffix='.bmp', delete=False) as fb:
        fb.write(bmp_bytes)
        bmp_path = fb.name
    jpg_path = bmp_path.replace('.bmp', '.jpg')

    # 1. On Windows, try PowerShell with .NET System.Drawing
    if os.name == 'nt':
        try:
            ps_cmd = f"Add-Type -AssemblyName System.Drawing; $b = [System.Drawing.Bitmap]::FromFile('{bmp_path}'); $b.Save('{jpg_path}', [System.Drawing.Imaging.ImageFormat]::Jpeg); $b.Dispose()"
            subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps_cmd],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
            if os.path.exists(jpg_path) and os.path.getsize(jpg_path) > 100:
                with open(jpg_path, 'rb') as f:
                    res = f.read()
                try: os.unlink(jpg_path)
                except Exception: pass
                try: os.unlink(bmp_path)
                except Exception: pass
                return res
        except Exception:
            pass

    # 2. Try ImageMagick / ffmpeg
    # On Windows 'convert' is the system FAT->NTFS tool (System32\convert.exe), never call it there.
    tools = ['magick', 'ffmpeg'] if os.name == 'nt' else ['convert', 'magick', 'ffmpeg']
    for tool in tools:
        try:
            if tool == 'ffmpeg':
                cmd = ['ffmpeg', '-y', '-i', bmp_path, jpg_path]
            else:
                cmd = [tool, bmp_path, jpg_path]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if os.path.exists(jpg_path) and os.path.getsize(jpg_path) > 100:
                with open(jpg_path, 'rb') as f:
                    res = f.read()
                try: os.unlink(jpg_path)
                except Exception: pass
                try: os.unlink(bmp_path)
                except Exception: pass
                return res
        except Exception:
            pass

    try: os.unlink(bmp_path)
    except Exception: pass
    if os.path.exists(jpg_path):
        try: os.unlink(jpg_path)
        except Exception: pass
    return None

def generate_procedural_fallback_srf(
    width: int,
    height: int,
    biome: str,
    ground_grid: List[List[int]],
    turret_grid: List[List[int]],
    elev: List[List[float]],
    p_spawn: Tuple[int, int],
    e_spawn: Tuple[int, int]
) -> Tuple[bytes, str]:
    tile_size = 32
    w_px = width * tile_size
    h_px = height * tile_size
    biome_cfg = BIOMES.get(biome, BIOMES['temperate'])

    # Build raw RGB pixel grid in memory
    raw_rgb = bytearray(w_px * h_px * 3)

    for ty in range(height):
        for tx in range(width):
            is_blocked = (ground_grid[ty][tx] != 0)
            is_build = (turret_grid[ty][tx] == 0)
            e = elev[ty][tx] if elev else 0.5

            if is_blocked:
                col = lerp_color(biome_cfg['blocked_low'], biome_cfg['blocked_high'], e)
            elif is_build:
                col = biome_cfg['build_zone']
            else:
                col = lerp_color(biome_cfg['passable_low'], biome_cfg['passable_high'], e)

            # Draw 32x32 tile
            col_bytes = bytes([col[0], col[1], col[2]])
            for dy in range(tile_size):
                offset = ((ty * tile_size + dy) * w_px + tx * tile_size) * 3
                raw_rgb[offset:offset + tile_size * 3] = col_bytes * tile_size

    # Convert to BMP
    bmp_bytes = make_bmp_bytes(w_px, h_px, raw_rgb)
    jpg_bytes = convert_bmp_to_jpg_system(bmp_bytes)

    if jpg_bytes:
        srf_bytes = sow_toolkit.jpg_to_srf(jpg_bytes)
        thumb_b64 = "data:image/jpeg;base64," + base64.b64encode(jpg_bytes).decode('ascii')
        # Generate half-size for radar minimap
        mini_rgb = bytearray((w_px // 2) * (h_px // 2) * 3)
        mw, mh = w_px // 2, h_px // 2
        for my in range(mh):
            for mx in range(mw):
                src_off = ((my * 2) * w_px + (mx * 2)) * 3
                dst_off = (my * mw + mx) * 3
                mini_rgb[dst_off:dst_off+3] = raw_rgb[src_off:src_off+3]
        mini_bmp = make_bmp_bytes(mw, mh, mini_rgb)
        mini_jpg = convert_bmp_to_jpg_system(mini_bmp) or jpg_bytes
        srfa_bytes = sow_toolkit.jpg_to_srf(mini_jpg)
    else:
        # Fallback SVG thumbnail
        bg_col = '#3c5828' if biome == 'temperate' else ('#c89650' if biome == 'desert' else ('#dce4eb' if biome == 'snow' else '#2a2729'))
        obs_col = '#505558' if biome == 'temperate' else ('#8c4428' if biome == 'desert' else ('#3c434f' if biome == 'snow' else '#1a1819'))
        tur_col = '#8ea36a' if biome == 'temperate' else ('#d4aa6e' if biome == 'desert' else ('#b8cadb' if biome == 'snow' else '#4e4952'))
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="512" height="{int(512 * height / width)}">',
            f'<rect width="{width}" height="{height}" fill="{bg_col}"/>'
        ]
        for y in range(height):
            for x in range(width):
                if ground_grid[y][x] != 0:
                    svg_parts.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{obs_col}"/>')
                elif turret_grid[y][x] == 0:
                    svg_parts.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{tur_col}"/>')
        svg_parts.append('</svg>')
        thumb_b64 = "data:image/svg+xml;base64," + base64.b64encode(''.join(svg_parts).encode('utf-8')).decode('ascii')
        srf_bytes = sow_toolkit.SRF_HEADER + b'\xff\xd8\xff\xdb' + (b'\x00' * 512)
        srfa_bytes = srf_bytes

    return srf_bytes, srfa_bytes, thumb_b64

class ProceduralNoise:
    def __init__(self, w: int, h: int, seed: int):
        self.w = w
        self.h = h
        self.rng = random.Random(seed)

    def generate_octave_grid(self, octaves: int = 4, persistence: float = 0.5) -> List[List[float]]:
        total = [[0.0 for _ in range(self.w)] for _ in range(self.h)]
        max_amplitude = 0.0
        amplitude = 1.0
        freq = 1

        for _ in range(octaves):
            grid_w = max(2, self.w // (8 // freq) if freq <= 8 else self.w)
            grid_h = max(2, self.h // (8 // freq) if freq <= 8 else self.h)
            
            lattice = [[self.rng.random() for _ in range(grid_w)] for _ in range(grid_h)]
            
            for y in range(self.h):
                fy = y * (grid_h - 1) / max(1, self.h - 1)
                y0 = int(fy)
                y1 = min(y0 + 1, grid_h - 1)
                ty = fy - y0
                ty = ty * ty * (3 - 2 * ty)

                for x in range(self.w):
                    fx = x * (grid_w - 1) / max(1, self.w - 1)
                    x0 = int(fx)
                    x1 = min(x0 + 1, grid_w - 1)
                    tx = fx - x0
                    tx = tx * tx * (3 - 2 * tx)

                    c00 = lattice[y0][x0]
                    c10 = lattice[y0][x1]
                    c01 = lattice[y1][x0]
                    c11 = lattice[y1][x1]

                    top = c00 + (c10 - c00) * tx
                    bot = c01 + (c11 - c01) * tx
                    val = top + (bot - top) * ty

                    total[y][x] += val * amplitude

            max_amplitude += amplitude
            amplitude *= persistence
            freq *= 2

        for y in range(self.h):
            for x in range(self.w):
                total[y][x] /= max_amplitude
                
        return total

def _fmath(fn, **imgs):
    """ImageMath on float copies of 'L' images; the result is clamped back to 'L'."""
    out = ImageMath.lambda_eval(fn, **{k: v.convert('F') for k, v in imgs.items()})
    return out.convert('L')  # Pillow clamps F -> L to 0..255


def _noise_image(w, h, cell, rng):
    """Smooth value noise as an 'L' image of size w x h; `cell` = feature size in px."""
    sw, sh = max(2, w // cell + 2), max(2, h // cell + 2)
    small = Image.frombytes('L', (sw, sh), bytes(rng.randrange(256) for _ in range(sw * sh)))
    return small.resize((w, h), resample=Image.Resampling.BICUBIC)


def _soft_mask(tile_mask, img_w, img_h, rng, roughness=0.6):
    """Upscale a per-tile 0/255 mask to pixels with an organic, slightly ragged
    outline that still follows the tile grid (edge within a few px of the tile edge)."""
    big = tile_mask.resize((img_w, img_h), resample=Image.Resampling.BILINEAR)
    big = big.filter(ImageFilter.GaussianBlur(radius=6))
    wobble = Image.blend(_noise_image(img_w, img_h, 28, rng), _noise_image(img_w, img_h, 10, rng), 0.25)
    mixed = _fmath(
        lambda a: a['m'] + (a['n'] - 128) * roughness, m=big, n=wobble).convert('L')
    hard = mixed.point(lambda v: 255 if v > 128 else 0)
    return hard.filter(ImageFilter.GaussianBlur(radius=1.2))


def _shift(mask, dx, dy):
    return mask.transform(mask.size, Image.Transform.AFFINE, (1, 0, -dx, 0, 1, -dy), fillcolor=0)


def _paint_surface_pil(width, height, biome_cfg, ground_grid, elev, cutoff, seed):
    """Detailed terrain painting: textured ground, layered rock with a lit
    north-west rim, cast shadows to the south-east, sandy shores and water depth."""
    rng = random.Random(seed * 7 + 3)
    ts = 32
    W, H = width * ts, height * ts

    rock_t = Image.new('L', (width, height))
    water_t = Image.new('L', (width, height))
    rock_t.putdata([255 if ground_grid[y][x] != 0 and elev[y][x] >= cutoff else 0
                    for y in range(height) for x in range(width)])
    water_t.putdata([255 if ground_grid[y][x] != 0 and elev[y][x] < cutoff else 0
                     for y in range(height) for x in range(width)])
    rock = _soft_mask(rock_t, W, H, rng, 0.7)
    water = _soft_mask(water_t, W, H, rng, 0.5)

    elev_im = Image.new('L', (width, height))
    elev_im.putdata([max(0, min(255, int(elev[y][x] * 255))) for y in range(height) for x in range(width)])
    elev_big = elev_im.resize((W, H), resample=Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(8))

    big_n = _noise_image(W, H, 96, rng)
    mid_n = _noise_image(W, H, 24, rng)
    fine_n = _noise_image(W, H, 6, rng)
    rock_n = _noise_image(W, H, 14, rng)
    rock_big = _noise_image(W, H, 40, rng)
    grain = Image.frombytes('L', (W // 2, H // 2), bytes(rng.randrange(112, 145) for _ in range((W // 2) * (H // 2)))).resize((W, H))

    def gradient(lo, mid, hi, t_img):
        """Colour an 'L' image through lo -> mid -> hi."""
        lut = []
        for ch in range(3):
            for v in range(256):
                t = v / 255.0
                c = lo[ch] + (mid[ch] - lo[ch]) * t * 2 if t < 0.5 else mid[ch] + (hi[ch] - mid[ch]) * (t - 0.5) * 2
                lut.append(max(0, min(255, int(c))))
        return Image.merge('RGB', [t_img] * 3).point(lut)

    # Ground: large patches of tone, medium mottling, fine grass/soil grain
    g_t = _fmath(lambda a: a['b'] * 0.55 + a['m'] * 0.3 + a['e'] * 0.15, b=big_n, m=mid_n, e=elev_big).convert('L')
    g_t = ImageOps.autocontrast(g_t, cutoff=1).point(lambda v: 64 + v // 2)
    ground = gradient(biome_cfg['passable_low'], biome_cfg['passable_mid'], biome_cfg['passable_high'], g_t)
    tufts = fine_n.point(lambda v: 255 if v > 168 else 0).filter(ImageFilter.GaussianBlur(1))
    ground = Image.composite(ImageEnhance.Brightness(ground).enhance(0.85), ground, tufts.point(lambda v: v * 0.4))
    trails = mid_n.point(lambda v: 255 if 122 < v < 128 else 0).filter(ImageFilter.GaussianBlur(2.5))
    ground = Image.composite(Image.new('RGB', (W, H), biome_cfg['trail']), ground, trails.point(lambda v: v * 0.35))

    # Rock: layered strata + cracks, darker toward the foot
    r_t = _fmath(lambda a: a['b'] * 0.6 + a['f'] * 0.25 + a['m'] * 0.15, b=rock_big, f=rock_n, m=mid_n).convert('L')
    r_t = ImageOps.autocontrast(r_t, cutoff=1)
    rock_col = gradient(biome_cfg['blocked_low'], biome_cfg['blocked_mid'], biome_cfg['blocked_high'], r_t)
    cracks = rock_n.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 9 else 0).filter(ImageFilter.GaussianBlur(0.8))
    rock_col = Image.composite(ImageEnhance.Brightness(rock_col).enhance(0.55), rock_col, cracks.point(lambda v: v * 0.6))

    # Water: deeper (darker) away from the shore, light ripples
    depth = water.filter(ImageFilter.GaussianBlur(18))
    w_t = _fmath(lambda a: 255 - a['d'] * 0.85 + (a['f'] - 128) * 0.25, d=depth, f=fine_n).convert('L')
    water_col = gradient(biome_cfg['liquid'], biome_cfg['liquid_shallow'], biome_cfg['liquid_shallow'], w_t)

    # Scattered bushes and stones on open ground (with a small shadow each)
    open_ground = ImageChops.invert(ImageChops.lighter(rock, water).filter(ImageFilter.MaxFilter(15)))
    bush_m = Image.new('L', (W, H), 0)
    stone_m = Image.new('L', (W, H), 0)
    bd, sd = ImageDraw.Draw(bush_m), ImageDraw.Draw(stone_m)
    for _ in range(width * height // 3):
        cx, cy = rng.randrange(W), rng.randrange(H)
        if rng.random() < 0.7:
            for _ in range(rng.randint(2, 5)):   # a bush is a few overlapping blobs
                r = rng.randint(3, 7)
                x, y = cx + rng.randint(-7, 7), cy + rng.randint(-7, 7)
                bd.ellipse([x - r, y - r, x + r, y + r], fill=255)
        else:
            r = rng.randint(2, 4)
            sd.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=255)
    bush_m = ImageChops.multiply(bush_m.filter(ImageFilter.GaussianBlur(1)), open_ground)
    stone_m = ImageChops.multiply(stone_m.filter(ImageFilter.GaussianBlur(0.7)), open_ground)
    props_shadow = ImageChops.subtract(_shift(ImageChops.lighter(bush_m, stone_m), 4, 5),
                                       ImageChops.lighter(bush_m, stone_m)).filter(ImageFilter.GaussianBlur(2))
    ground = Image.composite(ImageEnhance.Brightness(ground).enhance(0.6), ground, props_shadow.point(lambda v: int(v * 0.45)))
    bush_col = ImageEnhance.Brightness(ImageEnhance.Color(ground).enhance(1.25)).enhance(0.8)
    bush_col = ImageChops.overlay(bush_col, Image.merge('RGB', [_noise_image(W, H, 3, rng)] * 3))
    ground = Image.composite(bush_col, ground, bush_m)
    stone_col = Image.composite(Image.new('RGB', (W, H), biome_cfg['blocked_high']),
                                Image.new('RGB', (W, H), biome_cfg['blocked_mid']), fine_n)
    ground = Image.composite(stone_col, ground, stone_m)

    img = Image.composite(rock_col, ground, rock)
    shore = ImageChops.subtract(water.filter(ImageFilter.MaxFilter(11)), water).filter(ImageFilter.GaussianBlur(3))
    img = Image.composite(Image.new('RGB', (W, H), biome_cfg['sand']), img, shore.point(lambda v: int(v * 0.75)))
    img = Image.composite(water_col, img, water)

    # Relief: rock plateaus stand high, water sits low; light from the north-west
    plateau = rock.filter(ImageFilter.GaussianBlur(14))
    relief = _fmath(
        lambda a: 80 + a['p'] * 0.75 - a['w'] * 0.12 + (a['m'] - 128) * 0.08 + (a['f'] - 128) * a['r'] / 255 * 0.12,
        p=plateau, r=rock, w=water.filter(ImageFilter.GaussianBlur(4)), m=mid_n, f=rock_n).convert('L')
    # Pillow applies the kernel flipped: these weights light slopes facing the north-west
    k = ImageFilter.Kernel((5, 5), [
        0, 0, 1, 2, 2,
        0, 0, 1, 2, 2,
        -1, -1, 0, 1, 1,
        -2, -2, -1, 0, 0,
        -2, -2, -1, 0, 0], scale=4, offset=128)
    shade = relief.filter(k).filter(ImageFilter.GaussianBlur(1))
    shade = ImageEnhance.Contrast(shade).enhance(2.2)
    # Full shading on the rock, a softer version on the ground around it
    soft = Image.blend(shade, Image.new('L', shade.size, 128), 0.55)
    shade = Image.composite(shade, soft, rock.filter(ImageFilter.MaxFilter(5)))
    img = ImageChops.overlay(img, Image.merge('RGB', [shade] * 3))

    # Cast shadow of the cliffs onto the ground to the south-east, and a dark foot
    cast = ImageChops.subtract(_shift(rock, 22, 26), rock).filter(ImageFilter.GaussianBlur(6))
    foot = ImageChops.subtract(rock.filter(ImageFilter.MaxFilter(9)), rock).filter(ImageFilter.GaussianBlur(4))
    dark = ImageChops.lighter(cast.point(lambda v: int(v * 0.75)), foot.point(lambda v: int(v * 0.4)))
    img = ImageChops.overlay(img, Image.merge('RGB', [grain] * 3))
    img = Image.composite(ImageEnhance.Brightness(img).enhance(0.4), img, dark)
    img = ImageEnhance.Color(img).enhance(0.9)
    return ImageEnhance.Contrast(img).enhance(1.05)


def render_terrain_surface(width, height, biome, ground_grid, turret_grid, elev, cutoff, seed,
                           p_spawn=(0, 0), e_spawn=(0, 0)):
    """Paint the terrain texture for a passability grid.

    ground_grid: non-zero = impassable. elev: heights 0..1; an impassable tile
    below `cutoff` is drawn as water, at or above it as rock. Returns
    (srf_bytes, srfa_bytes, thumbnail_data_url). Usable for hand-made grids too.
    """
    tile_size = 32
    img_w = width * tile_size
    img_h = height * tile_size
    biome_cfg = BIOMES.get(biome, BIOMES['temperate'])

    if HAS_PIL:
        surf_final = _paint_surface_pil(width, height, biome_cfg, ground_grid, elev, cutoff, seed)

        # Save primary SRF (full resolution)
        buf = io.BytesIO()
        # 4:4:4 like the original .srf files
        surf_final.save(buf, format='JPEG', quality=90, subsampling=0)
        jpg_bytes = buf.getvalue()
        srf_bytes = sow_toolkit.jpg_to_srf(jpg_bytes)

        # Save radar minimap SRFA (half resolution: 1024x1024 or 1536x1280)
        mini_w, mini_h = img_w // 2, img_h // 2
        mini_im = surf_final.resize((mini_w, mini_h), resample=Image.Resampling.BILINEAR)
        mini_buf = io.BytesIO()
        mini_im.save(mini_buf, format='JPEG', quality=88, subsampling=0)
        srfa_bytes = sow_toolkit.jpg_to_srf(mini_buf.getvalue())

        # Thumbnail for UI preview
        thumb = surf_final.resize((512, int(512 * height / width)), resample=Image.Resampling.BILINEAR)
        thumb_buf = io.BytesIO()
        thumb.save(thumb_buf, format='JPEG', quality=75)
        thumb_b64 = "data:image/jpeg;base64," + base64.b64encode(thumb_buf.getvalue()).decode('ascii')
    else:
        # Fallback when Pillow is not installed: pure Python BMP -> System JPEG converter
        srf_bytes, srfa_bytes, thumb_b64 = generate_procedural_fallback_srf(
            width, height, biome, ground_grid, turret_grid, elev, p_spawn, e_spawn
        )

    return srf_bytes, srfa_bytes, thumb_b64


def generate_terrain(
    width: int = 64,
    height: int = 64,
    biome: str = 'temperate',
    style: str = 'valleys',
    symmetry: str = 'rotational',
    obstacle_density: float = 0.12,
    turret_density: float = 0.25,
    generate_bases: bool = True,
    seed: Optional[int] = None,
    levels_dir: Optional[str] = None
) -> Dict[str, Any]:
    from collections import deque

    if seed is None:
        seed = random.randint(10000, 999999)
    rng = random.Random(seed)
    
    if biome not in BIOMES:
        biome = 'temperate'

    # 1. Base elevation grid (smooth geological noise, fewer speckles)
    noise_gen = ProceduralNoise(width, height, seed)
    elev = noise_gen.generate_octave_grid(octaves=3, persistence=0.42)

    # 2. Style modulation
    cx, cy = width / 2.0, height / 2.0
    for y in range(height):
        for x in range(width):
            dist_to_center = math.sqrt(((x - cx) / width)**2 + ((y - cy) / height)**2) * 2.0
            if style == 'valleys':
                elev[y][x] = elev[y][x] * 0.85 + 0.15 * abs(elev[y][x] - 0.5)
            elif style == 'islands':
                elev[y][x] = elev[y][x] * 0.65 + (1.0 - dist_to_center) * 0.35
            elif style == 'arena':
                elev[y][x] = elev[y][x] * 0.55 + dist_to_center * 0.45
            elif style == 'highlands':
                elev[y][x] = math.floor(elev[y][x] * 4.0) / 3.0

    # 3. Symmetry
    if symmetry == 'rotational':
        for y in range(height):
            for x in range(width):
                rx = width - 1 - x
                ry = height - 1 - y
                avg = (elev[y][x] + elev[ry][rx]) / 2.0
                elev[y][x] = avg
                elev[ry][rx] = avg
    elif symmetry == 'horizontal':
        for y in range(height // 2):
            ry = height - 1 - y
            for x in range(width):
                avg = (elev[y][x] + elev[ry][x]) / 2.0
                elev[y][x] = avg
                elev[ry][x] = avg
    elif symmetry == 'vertical':
        for y in range(height):
            for x in range(width // 2):
                rx = width - 1 - x
                avg = (elev[y][x] + elev[y][rx]) / 2.0
                elev[y][x] = avg
                elev[y][rx] = avg

    # 4. Threshold into passable (0) vs impassable (16777213)
    all_vals = sorted([elev[y][x] for y in range(height) for x in range(width)])
    threshold_idx = int((1.0 - obstacle_density) * len(all_vals))
    threshold_idx = max(0, min(len(all_vals) - 1, threshold_idx))
    cutoff = all_vals[threshold_idx] if obstacle_density > 0.005 else 2.0

    ground_grid = [[0 for _ in range(width)] for _ in range(height)]
    turret_grid = [[65536 for _ in range(width)] for _ in range(height)]

    for y in range(height):
        for x in range(width):
            if elev[y][x] >= cutoff:
                ground_grid[y][x] = 16777213
                turret_grid[y][x] = 65536
            else:
                ground_grid[y][x] = 0

    # 4b. Cellular smoothing pass to eliminate noisy speckles & tiny pockets
    for _ in range(2):
        new_grid = [row[:] for row in ground_grid]
        for y in range(1, height - 1):
            for x in range(1, width - 1):
                obs_n = sum(
                    1 for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                    if (dx != 0 or dy != 0) and ground_grid[y + dy][x + dx] != 0
                )
                if ground_grid[y][x] != 0 and obs_n <= 2:
                    new_grid[y][x] = 0
                elif ground_grid[y][x] == 0 and obs_n >= 6:
                    new_grid[y][x] = 16777213
        ground_grid = new_grid

    # 5. Base spawn zones (wide clearings for 4x4 bases)
    margin = 8
    p_spawn = (margin + 2, height - margin - 3) if symmetry == 'rotational' else (margin + 2, margin + 2)
    e_spawn = (width - margin - 3, margin + 2) if symmetry == 'rotational' else (width - margin - 3, height - margin - 3)

    for sx, sy in [p_spawn, e_spawn]:
        for dy in range(-5, 6):
            for dx in range(-5, 6):
                tx = sx + dx
                ty = sy + dy
                if 0 <= tx < width and 0 <= ty < height:
                    ground_grid[ty][tx] = 0
                    turret_grid[ty][tx] = 0
                    elev[ty][tx] = min(cutoff * 0.7, elev[ty][tx])

    # 6. Guarantee 100% ground connectivity (zero isolated pockets)
    def bfs_component(start_x, start_y):
        visited = set()
        q = deque([(start_x, start_y)])
        visited.add((start_x, start_y))
        while q:
            cx_i, cy_i = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = cx_i + dx, cy_i + dy
                if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in visited:
                    if ground_grid[ny][nx] == 0:
                        visited.add((nx, ny))
                        q.append((nx, ny))
        return visited

    def carve_corridor(x0, y0, x1, y1, radius=3):
        cur_x, cur_y = x0, y0
        while (cur_x, cur_y) != (x1, y1):
            if abs(x1 - cur_x) > abs(y1 - cur_y):
                cur_x += 1 if cur_x < x1 else -1
            elif y1 != cur_y:
                cur_y += 1 if cur_y < y1 else -1
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    nx, ny = cur_x + dx, cur_y + dy
                    if 0 <= nx < width and 0 <= ny < height:
                        ground_grid[ny][nx] = 0
                        elev[ny][nx] = min(cutoff * 0.8, elev[ny][nx])
                        if symmetry == 'rotational':
                            rx, ry = width - 1 - nx, height - 1 - ny
                            ground_grid[ry][rx] = 0
                            elev[ry][rx] = min(cutoff * 0.8, elev[ry][rx])

    # Ensure player & enemy bases are connected with wide highway
    reachable = bfs_component(p_spawn[0], p_spawn[1])
    if e_spawn not in reachable:
        carve_corridor(p_spawn[0], p_spawn[1], e_spawn[0], e_spawn[1], radius=3)
        reachable = bfs_component(p_spawn[0], p_spawn[1])

    # Eliminate ALL disconnected ground-inaccessible pockets:
    # Large pockets (>45 tiles) are connected to main network; small pockets are closed off cleanly.
    checked = set(reachable)
    for y in range(height):
        for x in range(width):
            if ground_grid[y][x] == 0 and (x, y) not in checked:
                comp = bfs_component(x, y)
                checked.update(comp)
                if len(comp) > 45:
                    # Connect to nearest reachable tile
                    sample = next(iter(comp))
                    nearest = min(reachable, key=lambda r: (r[0] - sample[0])**2 + (r[1] - sample[1])**2)
                    carve_corridor(sample[0], sample[1], nearest[0], nearest[1], radius=2)
                    reachable = bfs_component(p_spawn[0], p_spawn[1])
                    checked.update(reachable)
                else:
                    # Fill small unreachable pocket as natural obstacle
                    for px, py in comp:
                        ground_grid[py][px] = 16777213
                        turret_grid[py][px] = 65536

    # Widen any 1-tile narrow bottlenecks so tank squads never get stuck
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            if ground_grid[y][x] == 0:
                if ground_grid[y - 1][x] != 0 and ground_grid[y + 1][x] != 0:
                    ground_grid[y - 1][x] = 0
                    elev[y - 1][x] = min(cutoff * 0.8, elev[y - 1][x])
                if ground_grid[y][x - 1] != 0 and ground_grid[y][x + 1] != 0:
                    ground_grid[y][x - 1] = 0
                    elev[y][x - 1] = min(cutoff * 0.8, elev[y][x - 1])

    # 7. Everything that is not an obstacle is a buildable zone (turret_grid = 0)
    for y in range(height):
        for x in range(width):
            turret_grid[y][x] = 0 if ground_grid[y][x] == 0 else 65536

    # 8. Render pure natural visual surface texture (.srf & .srfa)
    tile_size = 32
    srf_bytes, srfa_bytes, thumb_b64 = render_terrain_surface(
        width, height, biome, ground_grid, turret_grid, elev, cutoff, seed, p_spawn, e_spawn)

    # 9. Build MAP binary
    tiles_data = []
    for y in range(height):
        for x in range(width):
            g = ground_grid[y][x]
            a = 0
            t = turret_grid[y][x]
            tiles_data.append((g, a, t))

    view_x = int(p_spawn[0] * tile_size + tile_size // 2)
    view_y = int(p_spawn[1] * tile_size + tile_size // 2)
    map_bytes = sow_toolkit.serialize_map(width, height, view_x, view_y, tiles_data)

    # 10. Generate EDT Entities (Bases & Units) with authentic footprints
    buildings = []
    units = []

    def can_place_bld(tx: int, ty: int, bw: int, bh: int) -> bool:
        if tx < 0 or tx + bw > width or ty < 0 or ty + bh > height:
            return False
        for cy in range(ty, ty + bh):
            for cx in range(tx, tx + bw):
                if ground_grid[cy][cx] != 0:
                    return False
        for ex_b in buildings:
            ex_x = ex_b["x"]
            ex_y = ex_b["y"]
            ex_w, ex_h = sow_toolkit.get_building_footprint(ex_b.get("type_id", ex_b.get("type", 100)))
            if not (tx + bw <= ex_x or tx >= ex_x + ex_w or ty + bh <= ex_y or ty >= ex_y + ex_h):
                return False
        return True

    if generate_bases:
        ptx, pty = p_spawn[0], p_spawn[1]
        # Player HQ (4x4) & PVT Disk
        buildings.append(sow_toolkit.make_building("HEADQUATER", "player", ptx, pty))
        # PVT Disk (Advancer) for Player (Unit coordinates are in pixels)
        units.append({
            "type": "DISK", "type_id": 40, "owner": "player",
            "x": (ptx + 2) * tile_size, "y": (pty + 2) * tile_size
        })

        # Player support buildings (placed without overlapping 4x4 HQ)
        p_candidates = [
            ("LIGHT_FACTORY", 101, ptx + 5, pty, ["L_ARMOR", "L_ANTIAIR"], 750),
            ("RADAR", 104, ptx - 4, pty, [], 500),
            ("MINE", 105, ptx, pty + 5, [], 600),
        ]
        for b_name, b_id, cx, cy, prods, hp in p_candidates:
            bw, bh = sow_toolkit.get_building_footprint(b_id)
            placed = False
            for r in range(0, 5):
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        tx, ty = cx + dx, cy + dy
                        if can_place_bld(tx, ty, bw, bh):
                            buildings.append(sow_toolkit.make_building(
                                b_name, "player", tx, ty, production=prods or None))
                            placed = True
                            break
                    if placed: break
                if placed: break

        # Player starting escort units (in pixels)
        units.append({"type": "L_ARMOR", "type_id": 7, "owner": "player", "x": (ptx + 4) * tile_size + 16, "y": (pty + 4) * tile_size + 16})
        units.append({"type": "L_ARMOR", "type_id": 7, "owner": "player", "x": (ptx + 4) * tile_size + 16, "y": (pty - 1) * tile_size + 16})
        units.append({"type": "GATTLING", "type_id": 44, "owner": "player", "x": (ptx - 1) * tile_size + 16, "y": (pty + 4) * tile_size + 16})

        etx, ety = e_spawn[0], e_spawn[1]
        # Enemy HQ (4x4) & PVT Disk
        buildings.append(sow_toolkit.make_building("HEADQUATER", "enemy", etx, ety))
        units.append({
            "type": "DISK", "type_id": 40, "owner": "enemy",
            "x": (etx + 2) * tile_size, "y": (ety + 2) * tile_size
        })

        e_candidates = [
            ("MEDIUM_FACTORY", 102, etx - 5, ety, ["M_ARMOR"], 750),
            ("RADAR", 104, etx + 5, ety, [], 500),
            ("MINE", 105, etx, ety - 4, [], 600),
        ]
        for b_name, b_id, cx, cy, prods, hp in e_candidates:
            bw, bh = sow_toolkit.get_building_footprint(b_id)
            placed = False
            for r in range(0, 5):
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        tx, ty = cx + dx, cy + dy
                        if can_place_bld(tx, ty, bw, bh):
                            buildings.append(sow_toolkit.make_building(
                                b_name, "enemy", tx, ty, production=prods or None))
                            placed = True
                            break
                    if placed: break
                if placed: break

        units.append({"type": "M_ARMOR", "type_id": 8, "owner": "enemy", "x": (etx - 2) * tile_size + 16, "y": (ety - 2) * tile_size + 16})
        units.append({"type": "M_ARMOR", "type_id": 8, "owner": "enemy", "x": (etx - 2) * tile_size + 16, "y": (ety + 4) * tile_size + 16})

        # Neutral capture objectives distributed across map
        mid_x = (ptx + etx) // 2
        mid_y = (pty + ety) // 2
        neutral_candidates = [
            (mid_x, mid_y),
            (mid_x - 10, mid_y + 10),
            (mid_x + 10, mid_y - 10),
            (mid_x - 14, mid_y - 14),
            (mid_x + 14, mid_y + 14)
        ]

        neutral_b_types = ["MINE", "BOT_FACTORY", "MINE", "RESEARCH_STATION", "MINE"]
        for idx, (cand_x, cand_y) in enumerate(neutral_candidates):
            if 0 <= cand_x < width and 0 <= cand_y < height:
                b_type_name = neutral_b_types[idx % len(neutral_b_types)]
                b_id = sow_toolkit.get_unit_type_value(b_type_name)
                bw, bh = sow_toolkit.get_building_footprint(b_id)
                placed = False
                for r in range(0, 8):
                    for dy in range(-r, r + 1):
                        for dx in range(-r, r + 1):
                            tx = cand_x + dx
                            ty = cand_y + dy
                            if can_place_bld(tx, ty, bw, bh):
                                prod = ["COUGAR"] if b_id == 108 else None
                                buildings.append(sow_toolkit.make_building(
                                    b_type_name, "neutral", tx, ty, production=prod))
                                placed = True
                                break
                        if placed: break
                    if placed: break

    edt_data = {
        "mission_number": 1,
        "resources": {
            "player": {"credits": 1000, "research": 10},
            "enemy": {"credits": 800, "research": 10}
        },
        "airforce": {
            "player": {"bomber": 5, "meteor": 2, "carrier": 2, "tripler": 2, "fighter": 5},
            "enemy": {"bomber": 3, "meteor": 1, "carrier": 1, "tripler": 1, "fighter": 3}
        },
        "turrets_allowed": {
            "player": {"defence": True, "antiair": True, "ion": True, "led": True, "cluster": True},
            "enemy": {"defence": True, "antiair": True, "ion": True, "led": True, "cluster": True}
        },
        "disk": {
            "player": {"attack": 12, "rebuild": True},
            "enemy": {"attack": 8, "rebuild": False}
        },
        "time_limit": {
            "enabled": False,
            "seconds": 0,
            "type": "victory"
        },
        "buildings": buildings,
        "units": units
    }

    return {
        "width": width,
        "height": height,
        "seed": seed,
        "biome": biome,
        "style": style,
        "symmetry": symmetry,
        "has_pil": HAS_PIL,
        "obstacle_density": round(obstacle_density * 100, 1),
        "ground_grid": ground_grid,
        "turret_grid": turret_grid,
        "elev": elev,
        "p_spawn": list(p_spawn),
        "e_spawn": list(e_spawn),
        "map_bytes": map_bytes,
        "srf_bytes": srf_bytes,
        "srfa_bytes": srfa_bytes,
        "edt_data": edt_data,
        "thumbnail": thumb_b64,
        "entity_counts": {
            "buildings": len(buildings),
            "units": len(units)
        }
    }
