"""Small toolkit for building hand-designed State of War missions.

A mission is laid out on a tile grid (LAND / WATER / ROCK), then buildings and
units are placed, and `Mission.finish()` checks reachability, paints the terrain
and writes .edt/.map/.srf/.srfa/.tmi plus <name>.meta.json (briefing) into
custom_levels/.

Coordinates are tiles; (0, 0) is the top-left corner, x grows to the east and
y to the south (as on screen).
"""
import json
import math
import os
import random
import struct
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
EDITOR = os.path.dirname(HERE)
sys.path.insert(0, EDITOR)
import sow_toolkit as T          # noqa: E402
import terrain_generator as TG   # noqa: E402

OUT_DIR = os.path.join(EDITOR, "custom_levels")

LAND, WATER, ROCK = 0, 1, 2
BLOCK = T.MAP_GROUND_BLOCKED
NO_TURRET = T.MAP_TURRET_BLOCKED
CUTOFF = 0.5

BIG = {"HEADQUATER", "MEDIUM_FACTORY", "HEAVY_FACTORY", "BOT_FACTORY"}
TURRET_KIND = {"def": "TURRET_DEFENCE", "aa": "TURRET_ANTIAIR", "ion": "TURRET_ION",
               "led": "TURRET_LED", "cluster": "TURRET_CLUSTER"}


class MissionError(Exception):
    pass


class Mission:
    def __init__(self, name, width, height, biome, seed):
        self.name = name
        self.W, self.H = width, height
        self.biome = biome
        self.seed = seed
        self.rng = random.Random(seed)
        self.noise = TG.ProceduralNoise(width, height, seed).generate_octave_grid(octaves=3, persistence=0.45)
        self.kind = [[LAND] * width for _ in range(height)]
        self.no_turret = [[False] * width for _ in range(height)]
        self.keep_clear = []          # (x, y, r): no noise rocks here
        self.buildings = []
        self.units = []
        self.player_hq = None
        self.enemy_hqs = []
        self.air_only = set()         # building positions allowed to be unreachable by land
        self.view = None
        self.rules = {
            "credits": (0, 0), "research": (0, 0),
            "air_player": {}, "air_enemy": {},
            "turrets_player": ("def", "aa"), "turrets_enemy": ("def", "aa", "ion"),
            "disk_player": (12, True), "disk_enemy": (8, False),
            "time": None,             # (minutes, "victory" | "fail" | "reinforcement")
        }
        self.briefing = None

    # ------------------------------------------------------------------ grid
    def inside(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H

    def cells(self):
        for y in range(self.H):
            for x in range(self.W):
                yield x, y

    def set(self, x, y, k):
        if self.inside(x, y):
            self.kind[y][x] = k

    def blob(self, cx, cy, rx, ry=None, k=ROCK, rough=1.5):
        """Noisy ellipse."""
        ry = rx if ry is None else ry
        for x, y in self.cells():
            d = math.hypot((x - cx) / max(rx, 0.1), (y - cy) / max(ry, 0.1))
            if d <= 1 + (self.noise[y][x] - 0.5) * rough / max(min(rx, ry), 1):
                self.kind[y][x] = k

    def ring(self, cx, cy, r_in, r_out, gaps=(), k=ROCK):
        """Ring with openings given as angle windows in degrees (0 = east, 90 = south)."""
        for x, y in self.cells():
            d = math.hypot(x - cx, y - cy)
            if r_in <= d <= r_out + self.noise[y][x] * 1.5:
                a = math.degrees(math.atan2(y - cy, x - cx)) % 360
                if not any(lo <= a <= hi or lo <= a + 360 <= hi for lo, hi in gaps):
                    self.kind[y][x] = k

    def band(self, points, width, k=WATER, wobble=0.6):
        """A river / cliff / lava stream along a polyline."""
        for x, y in self.cells():
            d = _dist_polyline(x, y, points)
            if d <= width + wobble * (self.noise[y][x] - 0.5) * 2:
                self.kind[y][x] = k

    def rect(self, x0, y0, x1, y1, k):
        for y in range(max(0, y0), min(self.H, y1 + 1)):
            for x in range(max(0, x0), min(self.W, x1 + 1)):
                self.kind[y][x] = k

    def clear(self, cx, cy, r, no_turret=False):
        """Passable disc (a ford, bridge or gap). Optionally forbids turrets on it."""
        for x, y in self.cells():
            if math.hypot(x - cx, y - cy) <= r:
                self.kind[y][x] = LAND
                if no_turret:
                    self.no_turret[y][x] = True

    def path(self, points, width=2.0, no_turret=False):
        """Passable corridor along a polyline."""
        for x, y in self.cells():
            if _dist_polyline(x, y, points) <= width:
                self.kind[y][x] = LAND
                if no_turret:
                    self.no_turret[y][x] = True

    def outcrops(self, threshold=0.62, k=ROCK, away=6):
        """Noise rocks on open land, away from bases and anything marked keep_clear."""
        for x, y in self.cells():
            if self.kind[y][x] != LAND or self.noise[y][x] <= threshold:
                continue
            if any(math.hypot(x - cx, y - cy) < r for cx, cy, r in self.keep_clear):
                continue
            if any(math.hypot(x - b["x"], y - b["y"]) < away for b in self.buildings):
                continue
            self.kind[y][x] = k

    def border(self):
        for x, y in self.cells():
            if x == 0 or y == 0 or x == self.W - 1 or y == self.H - 1:
                self.kind[y][x] = ROCK

    # ------------------------------------------------------------- entities
    def bld(self, type_name, owner, x, y, **kw):
        b = T.make_building(type_name, owner, x, y, **kw)
        bw, bh = T.get_building_footprint(b["type_id"])
        if bw > 1:
            # A building placed after turrets/units pushes out the ones in its way
            area = {(xx, yy) for yy in range(y - 1, y + bh + 1) for xx in range(x - 1, x + bw + 1)}
            self.buildings = [o for o in self.buildings
                              if T.get_building_footprint(o["type_id"])[0] > 1 or (o["x"], o["y"]) not in area]
            self.units = [u for u in self.units if (u["x"] // 32, u["y"] // 32) not in area]
        self.buildings.append(b)
        if type_name == "HEADQUATER":
            if owner == "player":
                self.player_hq = (x, y)
            elif owner == "enemy":
                self.enemy_hqs.append((x, y))
        return b

    def unit(self, type_name, owner, x, y):
        self.units.append({"type": type_name, "type_id": T.get_unit_type_value(type_name),
                           "owner": owner, "x": x * 32 + 16, "y": y * 32 + 16})

    def disk(self, owner, x, y):
        self.units.append({"type": "DISK", "type_id": 40, "owner": owner, "x": x * 32, "y": y * 32})

    def hq(self, owner, x, y, disk=True):
        self.bld("HEADQUATER", owner, x, y)
        if disk:
            self.disk(owner, x + 2, y + 2)
        self.keep_clear.append((x + 2, y + 2, 9))

    def _occupied(self):
        occ = set()
        for b in self.buildings:
            bw, bh = T.get_building_footprint(b["type_id"])
            pad = 0 if bw == 1 else 1
            for yy in range(b["y"] - pad, b["y"] + bh + pad):
                for xx in range(b["x"] - pad, b["x"] + bw + pad):
                    occ.add((xx, yy))
        for u in self.units:
            occ.add((u["x"] // 32, u["y"] // 32))
        return occ

    def free_spots(self, cx, cy, r_min, r_max, spacing=1):
        occ = self._occupied()
        spots = []
        for x, y in self.cells():
            d = math.hypot(x - cx, y - cy)
            if not (r_min <= d <= r_max) or not (1 <= x < self.W - 1 and 1 <= y < self.H - 1):
                continue
            if self.kind[y][x] != LAND or self.no_turret[y][x]:
                continue
            if any((x + dx, y + dy) in occ for dx in range(-spacing, spacing + 1)
                   for dy in range(-spacing, spacing + 1)):
                continue
            spots.append((x, y))
        return spots

    def turrets(self, owner, cx, cy, spec, r_min=2, r_max=6, toward=None, spread=70):
        """Place turrets around (cx, cy). spec = {"ion": 3, "aa": 2, ...}.
        `toward` = (x, y): prefer the side facing that point (a gate)."""
        for short, count in spec.items():
            for _ in range(count):
                spots = self.free_spots(cx, cy, r_min, r_max)
                if toward is not None:
                    ang = math.atan2(toward[1] - cy, toward[0] - cx)
                    spots = [s for s in spots if abs(_angdiff(math.atan2(s[1] - cy, s[0] - cx), ang))
                             <= math.radians(spread)] or spots
                if not spots:
                    raise MissionError(f"{self.name}: no room for {short} turret near {cx},{cy}")
                x, y = self.rng.choice(spots)
                self.bld(TURRET_KIND[short], owner, x, y)

    def turret_block(self, owner, short, cx, cy, w, h, r_min=3, r_max=11, pad=2):
        """A tight w x h cluster of turrets (e.g. 2x2 anti-air) on open land around
        (cx, cy), with a free tile all round so it never plugs a passage. Returns
        False when there is no room."""
        occ = self._occupied()
        spots = []
        for y0 in range(2, self.H - h - 2):
            for x0 in range(2, self.W - w - 2):
                mx, my = x0 + w / 2, y0 + h / 2
                if not (r_min <= math.hypot(mx - cx, my - cy) <= r_max):
                    continue
                ring = [(x, y) for y in range(y0 - pad, y0 + h + pad) for x in range(x0 - pad, x0 + w + pad)]
                if all(self.kind[y][x] == LAND and not self.no_turret[y][x] and (x, y) not in occ for x, y in ring):
                    spots.append((x0, y0))
        if not spots:
            return False
        x0, y0 = self.rng.choice(spots)
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                self.bld(TURRET_KIND[short], owner, x, y)
        return True

    def squad(self, owner, cx, cy, types, r_max=4):
        occ = self._occupied()
        for t in types:
            spots = [(x, y) for x, y in self.cells()
                     if math.hypot(x - cx, y - cy) <= r_max and self.kind[y][x] == LAND and (x, y) not in occ
                     and 1 <= x < self.W - 1 and 1 <= y < self.H - 1]
            if not spots:
                raise MissionError(f"{self.name}: no room for unit {t} near {cx},{cy}")
            spots.sort(key=lambda s: math.hypot(s[0] - cx, s[1] - cy) + self.rng.random() * 0.8)
            x, y = spots[0]
            occ.add((x, y))
            self.unit(t, owner, x, y)

    # ---------------------------------------------------------------- finish
    def _clear_footprints(self):
        for b in self.buildings:
            bw, bh = T.get_building_footprint(b["type_id"])
            pad = 0 if bw == 1 else 1
            for y in range(b["y"] - pad, b["y"] + bh + pad):
                for x in range(b["x"] - pad, b["x"] + bw + pad):
                    if 0 < x < self.W - 1 and 0 < y < self.H - 1:
                        self.kind[y][x] = LAND
                        self.no_turret[y][x] = False
        for u in self.units:
            self.kind[u["y"] // 32][u["x"] // 32] = LAND

    def _reach(self, sx, sy):
        seen = {(sx, sy)}
        q = deque([(sx, sy)])
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if self.inside(*n) and n not in seen and self.kind[n[1]][n[0]] == LAND:
                    seen.add(n)
                    q.append(n)
        return seen

    def path_len(self, a, b):
        dist = {a: 0}
        q = deque([a])
        while q:
            p = q.popleft()
            if p == b:
                return dist[p]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (p[0] + dx, p[1] + dy)
                if self.inside(*n) and n not in dist and self.kind[n[1]][n[0]] == LAND:
                    dist[n] = dist[p] + 1
                    q.append(n)
        return None

    def _check_overlaps(self):
        taken = {}
        for i, b in enumerate(self.buildings):
            bw, bh = T.get_building_footprint(b["type_id"])
            for y in range(b["y"], b["y"] + bh):
                for x in range(b["x"], b["x"] + bw):
                    if not (0 < x < self.W - 1 and 0 < y < self.H - 1):
                        raise MissionError(f"{self.name}: {b['type']} at {b['x']},{b['y']} leaves the map")
                    if (x, y) in taken:
                        o = self.buildings[taken[(x, y)]]
                        raise MissionError(f"{self.name}: {b['type']}@{b['x']},{b['y']} overlaps "
                                           f"{o['type']}@{o['x']},{o['y']}")
                    taken[(x, y)] = i

    def _protected(self):
        prot = set()
        for b in self.buildings:
            bw, bh = T.get_building_footprint(b["type_id"])
            pad = 0 if bw == 1 else 1
            for y in range(b["y"] - pad, b["y"] + bh + pad):
                for x in range(b["x"] - pad, b["x"] + bw + pad):
                    prot.add((x, y))
        for u in self.units:
            prot.add((u["x"] // 32, u["y"] // 32))
        return prot

    def _tidy(self, rounds=60):
        """No passage and no obstacle thinner than 2 tiles: every land tile lies in a
        2x2 block of land, every blocked tile in a 2x2 block of blocked tiles (the map
        edge counts as blocked), and no two land blocks touch only at a corner."""
        prot = self._protected()
        W, H = self.W, self.H

        def land(x, y):
            return 0 <= x < W and 0 <= y < H and self.kind[y][x] == LAND

        def windows(x, y):
            return [(x - dx, y - dy) for dx in (0, 1) for dy in (0, 1)]

        def cells_of(wx, wy):
            return [(wx, wy), (wx + 1, wy), (wx, wy + 1), (wx + 1, wy + 1)]

        def block_kind(x, y):
            n = [self.kind[yy][xx] for xx, yy in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                 if 0 <= xx < W and 0 <= yy < H and self.kind[yy][xx] != LAND]
            return WATER if n.count(WATER) > n.count(ROCK) else ROCK

        for _ in range(rounds):
            changed = 0
            # 1. land tiles that are not part of a 2x2 land block
            for x, y in self.cells():
                if land(x, y) and (x, y) not in prot and not any(
                        all(land(cx, cy) for cx, cy in cells_of(wx, wy)) for wx, wy in windows(x, y)):
                    self.kind[y][x] = block_kind(x, y)
                    changed += 1
            # 2. land touching only diagonally
            for wy in range(-1, H):
                for wx in range(-1, W):
                    a, b, c, d = (land(cx, cy) for cx, cy in cells_of(wx, wy))
                    if (a and d and not b and not c) or (b and c and not a and not d):
                        pts = [(wx, wy), (wx + 1, wy + 1)] if a else [(wx + 1, wy), (wx, wy + 1)]
                        for px, py in pts:
                            if (px, py) not in prot:
                                self.kind[py][px] = block_kind(px, py)
                                changed += 1
                                break
            # 3. obstacles thinner than 2x2: widen them (never opens a way through)
            for x, y in self.cells():
                if land(x, y):
                    continue
                opts = []
                for wx, wy in windows(x, y):
                    cl = [(cx, cy) for cx, cy in cells_of(wx, wy) if land(cx, cy)]
                    if not cl:
                        opts = None
                        break
                    if not any(c in prot for c in cl):
                        opts.append(cl)
                if opts is None:
                    continue
                if opts:
                    k = self.kind[y][x]
                    for cx, cy in min(opts, key=len):
                        self.kind[cy][cx] = k
                else:
                    # next to a building the obstacle cannot grow: drop it and keep it land
                    self.kind[y][x] = LAND
                    prot.add((x, y))
                changed += 1
            if not changed:
                return
        raise MissionError(f"{self.name}: terrain did not settle into 2x2 shapes")

    def finish(self, mission_number=1):
        if not self.player_hq:
            raise MissionError(f"{self.name}: no player HQ")
        self._check_overlaps()
        self._clear_footprints()
        self._tidy()
        start = (self.player_hq[0] + 2, self.player_hq[1] + 4)
        if self.kind[start[1]][start[0]] != LAND:
            start = (self.player_hq[0] - 1, self.player_hq[1] + 2)
        reach = self._reach(*start)
        for b in self.buildings:
            if b["type_id"] < 100 or (b["x"], b["y"]) in self.air_only:
                continue
            if not any((x, y) in reach for x in range(b["x"] - 1, b["x"] + 5) for y in range(b["y"] - 1, b["y"] + 5)):
                raise MissionError(f"{self.name}: {b['type']} ({b['owner']}) at {b['x']},{b['y']} is unreachable")
        # Unreachable land pockets become rock, unless they hold an air-only target
        air_reach = set()
        for ax, ay in self.air_only:
            air_reach |= self._reach(ax - 1 if self.kind[ay][ax - 1] == LAND else ax, ay + 4)
        for x, y in self.cells():
            if self.kind[y][x] == LAND and (x, y) not in reach and (x, y) not in air_reach:
                self.kind[y][x] = ROCK
        self._clear_footprints()
        self._tidy()

        W, H = self.W, self.H
        ground = [[0 if self.kind[y][x] == LAND else BLOCK for x in range(W)] for y in range(H)]
        turret = [[NO_TURRET if (self.kind[y][x] != LAND or self.no_turret[y][x]) else 0 for x in range(W)]
                  for y in range(H)]
        elev = []
        for y in range(H):
            row = []
            for x in range(W):
                n = self.noise[y][x]
                k = self.kind[y][x]
                row.append(0.08 + 0.2 * n if k == WATER else (0.62 + 0.35 * n if k == ROCK else 0.18 + 0.25 * n))
            elev.append(row)
        ehq = self.enemy_hqs[0] if self.enemy_hqs else (W - 8, 4)
        srf, srfa, _ = TG.render_terrain_surface(W, H, self.biome, ground, turret, elev, CUTOFF, self.seed,
                                                 self.player_hq, ehq)
        # Fords and bridges are only drawn differently: turrets may be built on all land
        tiles = [(ground[y][x], 0, NO_TURRET if ground[y][x] else 0) for y in range(H) for x in range(W)]
        vx, vy = self.view or (max(0, (self.player_hq[0] - 12) * 32), max(0, (self.player_hq[1] - 10) * 32))
        map_bytes = T.serialize_map(W, H, vx, vy, tiles)

        r = self.rules
        all_t = ("defence", "antiair", "ion", "led", "cluster")
        long_name = {"def": "defence", "aa": "antiair", "ion": "ion", "led": "led", "cluster": "cluster"}

        def turrets_allowed(short):
            have = {long_name[s] for s in short}
            return {t: t in have for t in all_t}

        def air(d):
            return {k: d.get(k, 0) for k in ("bomber", "meteor", "carrier", "tripler", "fighter")}

        tl = {"enabled": False, "seconds": 0, "type": "victory"}
        if r["time"]:
            tl = {"enabled": True, "seconds": r["time"][0], "type": r["time"][1]}
        edt = {
            "mission_number": mission_number,
            "resources": {"player": {"credits": r["credits"][0], "research": r["research"][0]},
                          "enemy": {"credits": r["credits"][1], "research": r["research"][1]}},
            "airforce": {"player": air(r["air_player"]), "enemy": air(r["air_enemy"])},
            "turrets_allowed": {"player": turrets_allowed(r["turrets_player"]),
                                "enemy": turrets_allowed(r["turrets_enemy"])},
            "disk": {"player": {"attack": r["disk_player"][0], "rebuild": r["disk_player"][1]},
                     "enemy": {"attack": r["disk_enemy"][0], "rebuild": r["disk_enemy"][1]}},
            "time_limit": tl,
            "buildings": self.buildings,
            "units": self.units,
        }
        edt_bytes = T.serialize_edt(edt)
        tmi = struct.pack("<HH", W, H) + b"\x00" * (W * H * 2)
        for ext, data in {".edt": edt_bytes, ".map": map_bytes, ".srf": srf, ".srfa": srfa, ".tmi": tmi}.items():
            with open(os.path.join(OUT_DIR, self.name + ext), "wb") as f:
                f.write(data)
        meta_path = os.path.join(OUT_DIR, self.name + ".meta.json")
        try:
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            meta = {}
        if self.briefing:
            meta["briefing"] = self.briefing
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)

        issues = T.validate_level(T.parse_edt(edt_bytes), T.parse_map(map_bytes))
        blocked = sum(1 for x, y in self.cells() if self.kind[y][x] != LAND) / (W * H)
        dists = [self.path_len(start, (ex + 2, ey + 4)) for ex, ey in self.enemy_hqs]
        return {"name": self.name, "size": f"{W}x{H}", "blocked": round(blocked, 2),
                "buildings": len(self.buildings), "units": len(self.units),
                "enemy_turrets": sum(1 for b in self.buildings if b["owner"] == "enemy" and b["type_id"] < 100),
                "hq_paths": dists, "issues": [(i["code"], i["message_en"]) for i in issues]}


def _dist_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _dist_polyline(x, y, pts):
    return min(_dist_seg(x, y, *pts[i], *pts[i + 1]) for i in range(len(pts) - 1))


def _angdiff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi
