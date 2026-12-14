"""In-game radar (minimap) images.

State of War does not draw the radar from the level files. Every campaign mission has a
pre-made picture in the sprite archive: Data/sprites.data (and the language copies in
Data/DiffData/<LANG>/sprites.data), entry ``extras\\radar.ps6``. Found by reading the game
code (State of War.exe 0x454640 and 0x455000) and decoding the archive:

* sprites.info is the archive index: an 8-byte header, then entries of
  ``name (each byte + 10), 0x00, u32 offset, u32 size``.
* A .ps6 file is a list of frames, each ``u32 size`` + data, ended by size 0.
* radar.ps6 frames: 0/1 radar border (76x76 for 64x64 maps, 108x92 for 96x80 maps),
  2/3 border caption, 4/5 "no signal" (66x66 / 98x82), frame 5+N = mission N.
  The mission picture has 1 pixel per map tile (64x64 or 96x80).
* A frame: u16 w, u16 h, u32 0, u16 w, u16 h, u32 0, then h u32 row offsets counted in
  16-bit words from the frame start. A row is u16 run count, then for each run
  u16 skip+1, u16 pixel count and the pixels as RGB565.

The game picks the small or large radar border from a fixed list of mission numbers
(1, 2, 6, 9, 11, 12, 14, 16, 20 are 64x64), so a map has to keep its slot's size.

``sync_radar`` writes a radar picture made from Mnn.srf for every slot whose terrain was
replaced (Mnn.srf differs from its backup Mnn.srf.orig) and keeps the original picture for the other slots. The
original radar.ps6 bytes of each archive are saved once next to it as
``sprites.data.radar.orig``. Frames keep their size, so the archive offsets do not change.
"""
import io
import os
import struct

RADAR_ENTRY = "extras\\radar.ps6"
FIRST_MISSION_FRAME = 5  # frame index = 5 + mission number


def _read_index(info_path):
    raw = open(info_path, "rb").read()
    entries, i = {}, 8
    while i < len(raw):
        j = raw.index(b"\0", i)
        name = bytes((c - 10) & 0xFF for c in raw[i:j]).decode("latin-1")
        off, size = struct.unpack_from("<II", raw, j + 1)
        entries[name.lower()] = (off, size)
        i = j + 9
    return entries


def split_frames(ps6):
    frames, i = [], 0
    while i + 4 <= len(ps6):
        size = struct.unpack_from("<I", ps6, i)[0]
        if size == 0:
            break
        frames.append(ps6[i + 4:i + 4 + size])
        i += 4 + size
    return frames, ps6[i:]


def join_frames(frames, tail):
    out = bytearray()
    for f in frames:
        out += struct.pack("<I", len(f)) + f
    return bytes(out + tail)


def frame_size(frame):
    return struct.unpack_from("<HH", frame, 0)


def decode_frame(frame):
    """Frame -> RGBA PIL image (for previews)."""
    from PIL import Image
    w, h = frame_size(frame)
    offs = struct.unpack_from("<%dI" % h, frame, 16)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        o = offs[y] * 2
        runs = struct.unpack_from("<H", frame, o)[0]
        o += 2
        x = 0
        for _ in range(runs):
            skip, count = struct.unpack_from("<HH", frame, o)
            o += 4
            x += skip - 1
            for _ in range(count):
                v = struct.unpack_from("<H", frame, o)[0]
                o += 2
                if 0 <= x < w:
                    px[x, y] = (((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31, 255)
                x += 1
    return im


def encode_frame(img, w, h):
    """RGB image -> opaque frame of w x h (same layout as the game's radar pictures)."""
    img = img.convert("RGB")
    if img.size != (w, h):
        from PIL import Image
        img = img.resize((w, h), Image.Resampling.BOX)
    row_words = 3 + w
    header_words = (16 + 4 * h) // 2
    out = bytearray(struct.pack("<HHIHHI", w, h, 0, w, h, 0))
    out += struct.pack("<%dI" % h, *[header_words + y * row_words for y in range(h)])
    px = img.load()
    for y in range(h):
        out += struct.pack("<HHH", 1, 1, w)
        for x in range(w):
            r, g, b = px[x, y]
            out += struct.pack("<H", ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3))
    return bytes(out)


def radar_image_from_srf(srf_bytes, w, h):
    """Terrain .srf/.srfa -> radar picture of w x h tiles."""
    from PIL import Image, ImageEnhance, ImageFilter
    import sow_toolkit
    terrain = Image.open(io.BytesIO(sow_toolkit.srf_to_jpg(srf_bytes))).convert("RGB")
    small = terrain.resize((w, h), Image.Resampling.BOX)
    # The original pictures are a little crisper and more saturated than a plain average
    small = small.filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    return ImageEnhance.Color(small).enhance(1.15)


def archives(data_dir):
    """Every sprite archive of the game (base + language copies) that holds radar.ps6."""
    found = []
    candidates = [data_dir]
    diff = os.path.join(data_dir, "DiffData")
    if os.path.isdir(diff):
        candidates += [os.path.join(diff, d) for d in sorted(os.listdir(diff))]
    for d in candidates:
        info, data = os.path.join(d, "sprites.info"), os.path.join(d, "sprites.data")
        if os.path.isfile(info) and os.path.isfile(data):
            entry = _read_index(info).get(RADAR_ENTRY)
            if entry:
                found.append((data, entry))
    return found


def _find(levels_dir, name):
    want = name.lower()
    for f in os.listdir(levels_dir):
        if f.lower() == want:
            return os.path.join(levels_dir, f)
    return None


def _slot_picture(levels_dir, slot, w, h):
    """Radar picture for a slot whose terrain was replaced, else None."""
    srf = _find(levels_dir, "M%02d.srf" % slot)
    orig = _find(levels_dir, "M%02d.srf.orig" % slot)
    if not srf or not orig:
        return None
    srf_bytes = open(srf, "rb").read()
    if srf_bytes == open(orig, "rb").read():
        return None  # slot restored to the original mission
    return radar_image_from_srf(srf_bytes, w, h)


def sync_radar(levels_dir, data_dir=None):
    """Make the radar of every replaced slot match its terrain; restore the others.
    Returns a list of (slot, note) for the report."""
    data_dir = data_dir or os.path.dirname(os.path.abspath(levels_dir))
    report, pictures = [], {}
    for data_path, (off, size) in archives(data_dir):
        backup = data_path + ".radar.orig"
        with open(data_path, "rb") as f:
            f.seek(off)
            current = f.read(size)
        if not os.path.exists(backup):
            with open(backup, "wb") as f:
                f.write(current)
        original = open(backup, "rb").read()
        if len(original) != size:
            raise ValueError("%s: radar backup does not match the archive" % backup)
        frames, tail = split_frames(original)
        for idx in range(FIRST_MISSION_FRAME + 1, len(frames)):
            slot = idx - FIRST_MISSION_FRAME
            w, h = frame_size(frames[idx])
            if slot not in pictures:
                pictures[slot] = _slot_picture(levels_dir, slot, w, h)
                map_file = _find(levels_dir, "M%02d.map" % slot)
                if pictures[slot] is not None and map_file:
                    mw, mh = struct.unpack("<II", open(map_file, "rb").read()[13:21])
                    note = "radar z terénu" if (mw, mh) == (w, h) else \
                        "radar z terénu, ale mapa má %dx%d a slot %dx%d (měřítko nesedí)" % (mw, mh, w, h)
                    report.append((slot, note))
            if pictures[slot] is not None:
                frames[idx] = encode_frame(pictures[slot], w, h)
        new = join_frames(frames, tail)
        if len(new) != size:
            raise ValueError("radar.ps6 changed size (%d -> %d)" % (size, len(new)))
        if new != current:
            with open(data_path, "r+b") as f:
                f.seek(off)
                f.write(new)
    return report


def restore_radar(data_dir):
    """Put the original radar pictures back into every archive."""
    restored = 0
    for data_path, (off, size) in archives(data_dir):
        backup = data_path + ".radar.orig"
        if os.path.exists(backup):
            original = open(backup, "rb").read()
            if len(original) == size:
                with open(data_path, "r+b") as f:
                    f.seek(off)
                    f.write(original)
                restored += 1
    return restored
