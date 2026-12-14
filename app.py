#!/usr/bin/env python3
"""
State of War - Interactive Level Editor Web Backend
Zero-dependency HTTP Server based on Python's standard library.
Fully cross-platform: works on Windows, Linux, and macOS.
"""

import sys
import os
import json
import urllib.parse
import shutil
import subprocess
import webbrowser
import time
import threading
import base64
import struct
import re
from typing import Any
from http.server import HTTPServer, SimpleHTTPRequestHandler
import sow_toolkit
import terrain_generator
import radar

PORT = 8088
# Default: only this computer. Set SOW_EDITOR_HOST=0.0.0.0 to expose the editor on the local network.
HOST = os.environ.get("SOW_EDITOR_HOST", "127.0.0.1")
MAX_BODY_BYTES = 32 * 1024 * 1024  # uploaded terrain images are sent as base64

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
CUSTOM_DIR = os.path.join(BASE_DIR, "custom_levels")

os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(CUSTOM_DIR, exist_ok=True)

def find_file_case_insensitive(directory: str, filename: str):
    """Finds a file in directory regardless of case (important for Linux)."""
    if not os.path.exists(directory):
        return None
    direct = os.path.join(directory, filename)
    if os.path.exists(direct):
        return direct
    target_lower = filename.lower()
    for entry in os.listdir(directory):
        if entry.lower() == target_lower:
            return os.path.join(directory, entry)
    return None

_SAFE_NAME_RE = re.compile(r"^[\w\- .]{1,80}$")
_NAME_PREFIXES = ("custom:", "wm:", "warmonger:")

def is_safe_level_name(name) -> bool:
    """Level / slot names must be plain file names (no path separators, no '..')."""
    if not isinstance(name, str):
        return False
    for prefix in _NAME_PREFIXES:
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    name = name.strip()
    return bool(_SAFE_NAME_RE.match(name)) and ".." not in name

def safe_join(root: str, rel: str):
    """Join rel onto root and return None if the result escapes root."""
    root_real = os.path.realpath(root)
    target = os.path.realpath(os.path.join(root_real, rel))
    if target != root_real and not target.startswith(root_real + os.sep):
        return None
    return target

# Dynamic Game Path Resolution (works in Editor/ subfolder, game root, or workspace)
def resolve_game_paths():
    # Scenario A: app.py is in <GameRoot>/Editor/
    cand_base = os.path.abspath(os.path.join(BASE_DIR, ".."))
    if os.path.exists(os.path.join(cand_base, "Data", "Levels")):
        base_dir = cand_base
        parent_dir = os.path.abspath(os.path.join(base_dir, ".."))
        warmonger_dir = os.path.join(parent_dir, "State of War Warmonger")
    # Scenario B: app.py is directly in <GameRoot>
    elif os.path.exists(os.path.join(BASE_DIR, "Data", "Levels")):
        base_dir = BASE_DIR
        parent_dir = os.path.abspath(os.path.join(base_dir, ".."))
        warmonger_dir = os.path.join(parent_dir, "State of War Warmonger")
    # Scenario C: Fallback to VMware Shared Folder path on Linux
    else:
        base_dir = "/mnt/hgfs/WMWareShared/State of War"
        warmonger_dir = "/mnt/hgfs/WMWareShared/State of War Warmonger"

    configs = [
        {
            "id": "base",
            "name": "State of War (Původní hra)",
            "path": base_dir,
            "levels_path": os.path.join(base_dir, "Data", "Levels"),
            "savegame_path": os.path.join(base_dir, "Savegame"),
            "is_warmonger": False,
            "steam_id": "744900"
        }
    ]

    warmonger_levels = os.path.join(warmonger_dir, "Data", "Levels")
    if os.path.exists(warmonger_levels):
        configs.append({
            "id": "warmonger",
            "name": "State of War Warmonger (Datadisk)",
            "path": warmonger_dir,
            "levels_path": warmonger_levels,
            "savegame_path": os.path.join(warmonger_dir, "Savegame"),
            "is_warmonger": True,
            "steam_id": "744910"
        })

    return configs

GAMES_CONFIG = resolve_game_paths()

def write_map_tile_flags(map_path: str, tile_flags_hex: str, default_w: int, default_h: int):
    """Store Zone Painter flags into a .map file.
    An existing .map is patched in place so untouched tiles keep their original
    ground/air/turret values; a new .map is created from scratch."""
    tiles = list(bytes.fromhex(tile_flags_hex))
    if os.path.exists(map_path):
        with open(map_path, "rb") as f:
            original = f.read()
        patched = sow_toolkit.apply_tile_flags(original, tiles)
        if patched != original:
            with open(map_path, "wb") as f:
                f.write(patched)
    elif len(tiles) == default_w * default_h:
        with open(map_path, "wb") as f:
            f.write(sow_toolkit.serialize_map(default_w, default_h, 1000, 1000, tiles))

# Every file of a level that the editor may overwrite (and back up as *.orig)
LEVEL_FILE_EXTS = [".edt", ".map", ".srf", ".til", ".tmi", ".srfa"]


def make_blank_tmi(map_path):
    """Empty tile overlay (.tmi) for the map's size: u16 width, u16 height, then
    one zero u16 per tile. Returns None if the .map can't be read."""
    if not map_path or not os.path.exists(map_path):
        return None
    try:
        with open(map_path, "rb") as f:
            header = f.read(21)
        w, h = struct.unpack("<II", header[13:21])
        return struct.pack("<HH", w, h) + b"\x00" * (w * h * 2)
    except Exception:
        return None


def read_meta(levels_dir: str, name: str) -> dict:
    meta_file = os.path.join(levels_dir, f"{name}.meta.json")
    try:
        with open(meta_file, "r", encoding="utf-8") as f:
            meta = json.load(f)
        return meta if isinstance(meta, dict) else {}
    except Exception:
        return {}


def update_meta(levels_dir: str, name: str, **updates):
    """Merge keys into <name>.meta.json; a value of None removes the key and an
    empty result removes the file (air drops and briefing live side by side)."""
    meta = read_meta(levels_dir, name)
    for k, v in updates.items():
        if v is None:
            meta.pop(k, None)
        else:
            meta[k] = v
    meta_file = os.path.join(levels_dir, f"{name}.meta.json")
    try:
        if meta:
            with open(meta_file, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)
        elif os.path.exists(meta_file):
            os.remove(meta_file)
    except Exception as err:
        print(f"Warning: could not write {meta_file}: {err}")


def slot_number(name):
    """M01..M22 -> 1..22, anything else -> None."""
    m = re.fullmatch(r"[Mm](\d+)", str(name or "").strip())
    if m and 1 <= int(m.group(1)) <= sow_toolkit.BRIEFING_MISSIONS:
        return int(m.group(1))
    return None


def language_files(cfg) -> list:
    lang_dir = os.path.join(cfg["path"], "Data", "Language")
    out = []
    for fname in sow_toolkit.LANGUAGE_FILES:
        f = find_file_case_insensitive(lang_dir, fname)
        if f and os.path.exists(f):
            out.append(f)
    return out


def active_language_file(cfg):
    """The language file the game uses, chosen by Data/lang.dat (index into LANGUAGE_FILES)."""
    lang_dir = os.path.join(cfg["path"], "Data", "Language")
    try:
        with open(os.path.join(cfg["path"], "Data", "lang.dat"), "r") as f:
            idx = int(f.read().strip() or 0)
        fname = sow_toolkit.LANGUAGE_FILES[idx]
    except Exception:
        fname = "langEN.txt"
    f = find_file_case_insensitive(lang_dir, fname)
    return f if f and os.path.exists(f) else None


def read_slot_briefing(cfg, slot_n):
    f = active_language_file(cfg)
    if not f or not slot_n:
        return None
    with open(f, "rb") as fh:
        return sow_toolkit.read_briefing(fh.read(), slot_n)


def set_slot_briefing(cfg, slot_n, fields=None, src_n=None):
    """Write a briefing for campaign slot `slot_n` into every language file.
    fields=None copies the original texts of mission `src_n` (default: the slot's
    own) from the *.orig backup. Each file is backed up once as *.orig."""
    for f in language_files(cfg):
        orig = f + ".orig"
        if fields is None and (src_n or slot_n) == slot_n and not os.path.exists(orig):
            continue  # never changed, nothing to restore
        if not os.path.exists(orig):
            shutil.copyfile(f, orig)
        with open(f, "rb") as fh:
            cur = fh.read()
        if fields is None:
            with open(orig, "rb") as fh:
                new = sow_toolkit.copy_briefing(cur, fh.read(), src_n or slot_n, slot_n)
        else:
            new = sow_toolkit.patch_briefing(cur, slot_n, fields)
        if new != cur:
            with open(f, "wb") as fh:
                fh.write(new)


def write_launch_bats(cfg):
    """(Re)write the game's launcher .bat files. They copy the unlocked player.cfg
    over the real one before starting, unless the campaign progress is locked."""
    game_dir = cfg["path"]
    is_wm = cfg.get("is_warmonger", False)
    exe_name = "State of War Warmonger.exe" if is_wm else "State of War.exe"
    flag = sow_toolkit.PROGRESS_LOCK_FLAG
    unlock = (
        f"if not exist \"Savegame\\{flag}\" (\r\n"
        "  if exist \"Savegame\\player_unlocked.cfg\" copy /y \"Savegame\\player_unlocked.cfg\" \"Savegame\\player.cfg\" >nul 2>&1\r\n"
        "  if exist \"Savegame\\player2_unlocked.cfg\" copy /y \"Savegame\\player2_unlocked.cfg\" \"Savegame\\player2.cfg\" >nul 2>&1\r\n"
        ")\r\n"
    )
    bat_content = "@echo off\r\ncd /d \"%~dp0\"\r\n" + unlock + f"start \"\" \"{exe_name}\"\r\n"
    for name in ["spustit_hru.bat", "spusti hru.bat", "Run_Game.bat"]:
        with open(os.path.join(game_dir, name), "w", encoding="cp1250", newline="") as f:
            f.write(bat_content)
    with open(os.path.join(game_dir, "Odemknout_Vsechny_Mise.bat"), "w", encoding="cp1250", newline="") as f:
        f.write(
            "@echo off\r\n"
            "cd /d \"%~dp0\"\r\n"
            "echo ====================================================\r\n"
            "echo   State of War - Odemknuti vsech misi / Unlock All\r\n"
            "echo ====================================================\r\n"
            f"if exist \"Savegame\\{flag}\" del \"Savegame\\{flag}\"\r\n"
            "if exist \"Savegame\\player_unlocked.cfg\" copy /y \"Savegame\\player_unlocked.cfg\" \"Savegame\\player.cfg\" >nul 2>&1\r\n"
            "if exist \"Savegame\\player2_unlocked.cfg\" copy /y \"Savegame\\player2_unlocked.cfg\" \"Savegame\\player2.cfg\" >nul 2>&1\r\n"
            "echo [OK] Vsechny mise byly uspesne odemceny!\r\n"
            "echo [OK] All campaign missions have been unlocked!\r\n"
            "echo.\r\n"
            "pause\r\n"
        )


def get_game_cfg(game_id: str):
    for g in GAMES_CONFIG:
        if g["id"] == game_id:
            return g
    return GAMES_CONFIG[0]

class LevelEditorHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # Serve static assets
        if path == "/" or path == "/index.html":
            return self.serve_file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")
        elif path.startswith("/static/"):
            target = safe_join(STATIC_DIR, urllib.parse.unquote(path[len("/static/"):]))
            if not target:
                return self.send_error(403, "Forbidden")
            return self.serve_file(target)
        elif path.startswith("/cache/"):
            target = safe_join(CACHE_DIR, urllib.parse.unquote(path[len("/cache/"):]))
            if not target:
                return self.send_error(403, "Forbidden")
            return self.serve_file(target, "image/jpeg")

        # API Endpoints
        elif path == "/api/games":
            return self.send_json(GAMES_CONFIG)

        elif path == "/api/unit_types":
            UNIT_NAMES_MAP = {
                1: ("Lehká protivzdušná Lvl 1", "Light Anti-Air Lvl 1"),
                2: ("Střední protivzdušná Lvl 2", "Medium Anti-Air Lvl 2"),
                3: ("Těžká protivzdušná Lvl 3", "Heavy Anti-Air Lvl 3"),
                4: ("Lehká artilerie Lvl 1", "Light Artillery Lvl 1"),
                5: ("Střední artilerie Lvl 2", "Medium Artillery Lvl 2"),
                6: ("Těžká artilerie Lvl 3", "Heavy Artillery Lvl 3"),
                7: ("Lehký tank Lvl 1", "Light Tank Lvl 1"),
                8: ("Střední tank Lvl 2", "Medium Tank Lvl 2"),
                9: ("Těžký tank Lvl 3", "Heavy Tank Lvl 3"),
                10: ("Lehký plamenomet Lvl 1", "Light Flame Tank Lvl 1"),
                11: ("Střední plamenomet Lvl 2", "Medium Flame Tank Lvl 2"),
                12: ("Těžký plamenomet Lvl 3", "Heavy Flame Tank Lvl 3"),
                13: ("Speciální tank Lvl 1", "Special Tank Lvl 1"),
                14: ("Speciální tank Lvl 2", "Special Tank Lvl 2"),
                15: ("Speciální tank Lvl 3", "Special Tank Lvl 3"),
                16: ("Zlato 1 (Malá bedna)", "Gold 1 (Small Crate)"),
                17: ("Zlato 2 (Střední bedna)", "Gold 2 (Medium Crate)"),
                18: ("Zlato 3 (Velká bedna)", "Gold 3 (Large Crate)"),
                19: ("Výzkum 1 (Malá bedna)", "Research 1 (Small Crate)"),
                20: ("Výzkum 2 (Střední bedna)", "Research 2 (Medium Crate)"),
                21: ("Výzkum 3 (Velká bedna)", "Research 3 (Large Crate)"),
                22: ("Energie 1 (Malá bedna)", "Power 1 (Small Crate)"),
                23: ("Energie 2 (Střední bedna)", "Power 2 (Medium Crate)"),
                24: ("Energie 3 (Velká bedna)", "Power 3 (Large Crate)"),
                25: ("Obranné dělo", "Guard Cannon"),
                26: ("Protivzdušná obrana", "A.A. Defence"),
                27: ("Plazmové dělo", "Plasma Cannon"),
                28: ("Rotační kanón (LedStorm)", "LedStorm Cannon"),
                29: ("Kazetová věž (Defragmentátor)", "Defragmentator"),
                30: ("Bombardér", "Bomber"),
                31: ("Nosič", "Carrier"),
                32: ("Stíhač", "Fighter"),
                33: ("Trojan", "Tripler"),
                34: ("Meteor", "Meteor Storm"),
                40: ("🛸 PVT (Obsazovací disk / Advancer)", "🛸 PVT (Advancer / Disk)"),
                41: ("Robot Kodiak", "Kodiak Bot"),
                42: ("Robot Mstitel (Avenger)", "Avenger Bot"),
                43: ("Robot Jaguár (Cougar)", "Cougar Bot"),
                44: ("Robot Rotačák (Gatling)", "Gatling Bot"),
                45: ("Robot Achilles", "Achilles Bot"),
                46: ("☢️ NAB (Jaderná bomba / Rogon Bomb)", "☢️ NAB (Nuclear Bomb / Rogon)"),
                100: ("Velitelství (HQ)", "Headquarters (HQ)"),
                101: ("Malá továrna (Light Factory)", "Light Factory"),
                102: ("Střední továrna (Medium Factory)", "Medium Factory"),
                103: ("Velká továrna (Heavy Factory)", "Heavy Factory"),
                104: ("Radar", "Air Navigator / Radar"),
                105: ("Zlatý důl", "Gold Mine"),
                106: ("Laboratoř", "Research Lab"),
                107: ("Elektrárna (Větrák)", "WindTrap Power Plant"),
                108: ("Továrna na roboty (Bot Factory)", "Walker / Bot Factory")
            }
            types = []
            for e in sow_toolkit.UnitType:
                if e.value > 0:
                    cs_name, en_name = UNIT_NAMES_MAP.get(e.value, (e.name, e.name))
                    types.append({
                        "id": e.value,
                        "name": e.name,
                        "name_cs": cs_name,
                        "name_en": en_name
                    })
            return self.send_json(types)

        elif path == "/api/levels":
            game_id = query.get("game", ["base"])[0]
            cfg = get_game_cfg(game_id)
            levels_dir = cfg["levels_path"]
            
            levels = []
            if os.path.exists(levels_dir):
                for f in sorted(os.listdir(levels_dir)):
                    if f.lower().endswith(".edt") and not f.endswith(".orig"):
                        name = os.path.splitext(f)[0]
                        has_srf = find_file_case_insensitive(levels_dir, f"{name}.srf") is not None
                        has_orig = find_file_case_insensitive(levels_dir, f"{name}.edt.orig") is not None
                        levels.append({
                            "name": name,
                            "has_map": has_srf,
                            "has_backup": has_orig,
                            "is_custom": False
                        })

            custom_levels = []
            if os.path.exists(CUSTOM_DIR):
                for f in sorted(os.listdir(CUSTOM_DIR)):
                    if f.lower().endswith(".edt"):
                        cname = os.path.splitext(f)[0]
                        has_srf = find_file_case_insensitive(CUSTOM_DIR, f"{cname}.srf") is not None
                        custom_levels.append({
                            "name": cname,
                            "is_custom": True,
                            "has_map": has_srf,
                            "has_backup": False
                        })

            return self.send_json({
                "game": game_id,
                "levels": levels,
                "custom_levels": custom_levels
            })

        elif path == "/api/level":
            game_id = query.get("game", ["base"])[0]
            lvl_name = query.get("name", ["M01"])[0]
            if not is_safe_level_name(lvl_name):
                return self.send_json({"status": "error", "message": "Neplatný název levelu."}, status=400)
            cfg = get_game_cfg(game_id)
            
            is_custom = False
            clean_name = lvl_name
            if lvl_name.startswith("custom:"):
                clean_name = lvl_name[len("custom:"):]
                is_custom = True
            
            if is_custom or find_file_case_insensitive(CUSTOM_DIR, f"{clean_name}.edt"):
                levels_dir = CUSTOM_DIR
                is_custom = True
            else:
                levels_dir = cfg["levels_path"]
            
            edt_file = find_file_case_insensitive(levels_dir, f"{clean_name}.edt")
            map_file = find_file_case_insensitive(levels_dir, f"{clean_name}.map")
            srf_file = find_file_case_insensitive(levels_dir, f"{clean_name}.srf")

            if not edt_file or not os.path.exists(edt_file):
                return self.send_error(404, f"Level {lvl_name} not found")

            # Parse EDT
            with open(edt_file, 'rb') as f:
                edt_data = sow_toolkit.parse_edt(f.read())

            # Parse MAP if present
            map_data = {
                "width": 64,
                "height": 64,
                "dimensions": {"width": 64, "height": 64},
                "view": {"x": 1000, "y": 1000},
                "tile_flags_hex": ""
            }
            if map_file and os.path.exists(map_file):
                with open(map_file, 'rb') as f:
                    map_data = sow_toolkit.parse_map(f.read())

            # Check or generate JPEG map image
            prefix = "custom" if is_custom else game_id
            cached_img_name = f"{prefix}_{clean_name.upper()}.jpg"
            cached_img_path = os.path.join(CACHE_DIR, cached_img_name)
            
            image_url = None
            if not os.path.exists(cached_img_path):
                if srf_file and os.path.exists(srf_file):
                    try:
                        with open(srf_file, 'rb') as f:
                            jpg_bytes = sow_toolkit.srf_to_jpg(f.read())
                        with open(cached_img_path, 'wb') as f:
                            f.write(jpg_bytes)
                        image_url = f"/cache/{cached_img_name}"
                    except Exception as e:
                        print(f"Error converting SRF to JPG: {e}")
            else:
                image_url = f"/cache/{cached_img_name}"

            has_orig = False if is_custom else (find_file_case_insensitive(levels_dir, f"{clean_name}.edt.orig") is not None)

            # Load extra metadata (e.g. air_drops) if exists
            meta_file = os.path.join(levels_dir, f"{clean_name}.meta.json")
            if os.path.exists(meta_file):
                try:
                    with open(meta_file, 'r', encoding='utf-8') as f:
                        meta = json.load(f)
                        if "air_drops" in meta:
                            edt_data["air_drops"] = meta["air_drops"]
                except Exception:
                    pass
            # Briefing: custom maps keep it in .meta.json, campaign slots in the language files
            try:
                if is_custom:
                    briefing = read_meta(levels_dir, clean_name).get("briefing")
                else:
                    briefing = read_slot_briefing(cfg, slot_number(clean_name))
                if briefing:
                    edt_data["briefing"] = briefing
            except Exception as err:
                print(f"Warning: could not read briefing: {err}")

            # Map integrity validation
            issues = sow_toolkit.validate_level(edt_data, map_data)

            response = {
                "game": game_id,
                "name": clean_name,
                "is_custom": is_custom,
                "image_url": image_url,
                "map": map_data,
                "data": edt_data,
                "has_backup": has_orig,
                "issues": issues,
                "all_unit_types": [
                    {"id": e.value, "name": e.name} for e in sow_toolkit.UnitType if e.value > 0
                ]
            }
            return self.send_json(response)

        elif path == "/api/map_sets":
            sets_file = os.path.join(CUSTOM_DIR, "map_sets.json")
            map_sets = []
            if os.path.exists(sets_file):
                try:
                    with open(sets_file, "r", encoding="utf-8") as f:
                        map_sets = json.load(f)
                except Exception as e:
                    print(f"Error loading map_sets.json: {e}")

            default_presets = [
                {
                    "id": "default",
                    "name_cs": "Původní kampaň (State of War)",
                    "name_en": "Original Campaign (State of War)",
                    "description_cs": "Původních 22 misí základní hry State of War v autentickém pořadí.",
                    "description_en": "Standard 22 missions of the original State of War base game.",
                    "slots": {f"M{i:02d}": f"M{i:02d}" for i in range(1, 23)}
                },
                {
                    "id": "warmonger",
                    "name_cs": "Warmonger (Datadisk - oficiální pozice)",
                    "name_en": "Warmonger Campaign (Original slots)",
                    "description_cs": "Mise z datadisku Warmonger na svých původních pozicích (M01-M04, M06, M07, M11, M12, M15, M20, M22).",
                    "description_en": "Warmonger expansion missions on their official map slots.",
                    "slots": {
                        "M01": "wm:m01",
                        "M02": "wm:m02",
                        "M03": "wm:m03",
                        "M04": "wm:m04",
                        "M05": "M05",
                        "M06": "wm:m06",
                        "M07": "wm:m07",
                        "M08": "M08",
                        "M09": "M09",
                        "M10": "M10",
                        "M11": "wm:m11",
                        "M12": "wm:m12",
                        "M13": "M13",
                        "M14": "M14",
                        "M15": "wm:m15",
                        "M16": "M16",
                        "M17": "M17",
                        "M18": "M18",
                        "M19": "M19",
                        "M20": "wm:m20",
                        "M21": "M21",
                        "M22": "wm:m22"
                    }
                },
                {
                    "id": "warmonger_sequence",
                    "name_cs": "Warmonger (Všech 11 misí v řadě M01-M11)",
                    "name_en": "Warmonger Sequence (All 11 missions in row)",
                    "description_cs": "Všech 11 misí datadisku Warmonger seřazených hned od 1. mise kampaně (M01-M11).",
                    "description_en": "All 11 Warmonger missions placed sequentially from M01 to M11.",
                    "slots": {
                        "M01": "wm:m01",
                        "M02": "wm:m02",
                        "M03": "wm:m03",
                        "M04": "wm:m04",
                        "M05": "wm:m06",
                        "M06": "wm:m07",
                        "M07": "wm:m11",
                        "M08": "wm:m12",
                        "M09": "wm:m15",
                        "M10": "wm:m20",
                        "M11": "wm:m22",
                        "M12": "M12",
                        "M13": "M13",
                        "M14": "M14",
                        "M15": "M15",
                        "M16": "M16",
                        "M17": "M17",
                        "M18": "M18",
                        "M19": "M19",
                        "M20": "M20",
                        "M21": "M21",
                        "M22": "M22"
                    }
                }
            ]

            if not map_sets:
                map_sets = default_presets
                try:
                    with open(sets_file, "w", encoding="utf-8") as f:
                        json.dump(map_sets, f, indent=2, ensure_ascii=False)
                except Exception:
                    pass
            else:
                existing_ids = {s.get("id") for s in map_sets}
                for preset in default_presets:
                    if preset["id"] not in existing_ids:
                        map_sets.append(preset)

            return self.send_json(map_sets)

        else:
            return self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # Only accept requests from the editor page itself (blocks other websites from calling the API)
        origin = self.headers.get("Origin")
        if origin:
            origin_host = urllib.parse.urlparse(origin).netloc
            if origin_host != self.headers.get("Host"):
                return self.send_error(403, "Cross-origin requests are not allowed")

        try:
            length = int(self.headers.get('Content-Length', 0))
        except ValueError:
            return self.send_error(400, "Invalid Content-Length")
        if length < 0 or length > MAX_BODY_BYTES:
            return self.send_error(413, "Payload too large")
        post_data = self.rfile.read(length)
        try:
            payload = json.loads(post_data.decode('utf-8'))
        except Exception:
            return self.send_error(400, "Invalid JSON payload")
        if not isinstance(payload, dict):
            return self.send_error(400, "Invalid JSON payload")

        # Reject level names that could escape the level folders (e.g. "../../x").
        # /api/save_custom sanitizes its own "name", the rest must be plain file names.
        names_to_check = [payload.get("source_level")]
        if path != "/api/save_custom":
            names_to_check.append(payload.get("name"))
        slots = payload.get("slots")
        if isinstance(slots, dict):
            names_to_check.extend(slots.keys())
            names_to_check.extend(v for v in slots.values() if v)
        for n in names_to_check:
            if n is not None and not is_safe_level_name(n):
                return self.send_json({"status": "error", "message": f"Neplatný název levelu: {n!r}"}, status=400)

        if path == "/api/install":
            game_id = payload.get("game", "base")
            name = payload.get("name", "M01")
            is_custom = payload.get("is_custom", False) or name.startswith("custom:")
            clean_name = name.replace("custom:", "").strip()
            data = payload.get("data") if "data" in payload else payload
            
            cfg = get_game_cfg(game_id)
            if is_custom:
                levels_dir = CUSTOM_DIR
                target_edt = os.path.join(CUSTOM_DIR, f"{clean_name}.edt")
                orig_backup = None
            else:
                levels_dir = cfg["levels_path"]
                # Find actual target name matching case on disk
                target_edt = find_file_case_insensitive(levels_dir, f"{clean_name}.edt")
                if not target_edt:
                    target_edt = os.path.join(levels_dir, f"{clean_name}.edt")
                base_target = os.path.splitext(target_edt)[0]
                orig_backup = f"{base_target}.edt.orig"

                # Backup if not backed up yet
                if os.path.exists(target_edt) and not os.path.exists(orig_backup):
                    shutil.copyfile(target_edt, orig_backup)
                    print(f"Created backup: {orig_backup}")

            try:
                edt_bytes = sow_toolkit.serialize_edt(data)
                with open(target_edt, 'wb') as f:
                    f.write(edt_bytes)

                # Save updated MAP tile_flags if modified in Zone Painter
                tile_flags_hex = payload.get("tile_flags_hex")
                if tile_flags_hex:
                    try:
                        target_map = find_file_case_insensitive(levels_dir, f"{clean_name}.map") or os.path.join(levels_dir, f"{clean_name}.map")
                        if not is_custom and os.path.exists(target_map):
                            orig_map = f"{os.path.splitext(target_map)[0]}.map.orig"
                            if not os.path.exists(orig_map):
                                shutil.copyfile(target_map, orig_map)
                        write_map_tile_flags(target_map, tile_flags_hex,
                                             int(payload.get("map_width", 64)), int(payload.get("map_height", 64)))
                    except Exception as err:
                        print(f"Warning: could not update .map tile_flags: {err}")

                # Air drops (and a custom map's briefing) live in .meta.json
                briefing = data.get("briefing") if isinstance(data.get("briefing"), dict) else None
                if is_custom:
                    update_meta(levels_dir, clean_name, air_drops=data.get("air_drops"), briefing=briefing)
                else:
                    update_meta(levels_dir, clean_name, air_drops=data.get("air_drops"))
                    slot_n = slot_number(clean_name)
                    if briefing and slot_n and briefing != read_slot_briefing(cfg, slot_n):
                        set_slot_briefing(cfg, slot_n, briefing)

                return self.send_json({
                    "status": "ok",
                    "message": f"Level {clean_name} úspěšně uložen!",
                    "bytes": len(edt_bytes),
                    "has_backup": os.path.exists(orig_backup) if orig_backup else False
                })
            except Exception as e:
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/validate":
            try:
                game_id = payload.get("game", "base")
                name = payload.get("name", "M01")
                data = payload.get("data", {})
                
                cfg = get_game_cfg(game_id)
                clean_name = name.replace("custom:", "").strip()
                if name.startswith("custom:") or find_file_case_insensitive(CUSTOM_DIR, f"{clean_name}.edt"):
                    levels_dir = CUSTOM_DIR
                else:
                    levels_dir = cfg["levels_path"]

                map_file = find_file_case_insensitive(levels_dir, f"{clean_name}.map")
                map_data = None
                if map_file and os.path.exists(map_file):
                    try:
                        with open(map_file, 'rb') as f:
                            map_data = sow_toolkit.parse_map(f.read())
                    except Exception:
                        pass
                if payload.get("tile_flags_hex"):
                    if not map_data:
                        map_data = {
                            "width": int(payload.get("map_width", 64)),
                            "height": int(payload.get("map_height", 64)),
                        }
                    map_data["tile_flags_hex"] = payload["tile_flags_hex"]

                issues = sow_toolkit.validate_level(data, map_data)
                has_errors = any(i.get("severity") == "error" for i in issues)
                has_warnings = any(i.get("severity") == "warning" for i in issues)
                return self.send_json({
                    "status": "ok",
                    "issues": issues,
                    "has_errors": has_errors,
                    "has_warnings": has_warnings,
                    "count": len(issues)
                })
            except Exception as e:
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/save_custom":
            try:
                name = payload.get("name", "").strip()
                if not name:
                    return self.send_json({"status": "error", "message": "Název mapy nesmí být prázdný."}, status=400)
                
                # Sanitize filename
                clean_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', name)
                data = payload.get("data")
                src_level = payload.get("source_level")
                game_id = payload.get("game", "base")
                cfg = get_game_cfg(game_id)

                target_edt = os.path.join(CUSTOM_DIR, f"{clean_name}.edt")
                edt_bytes = sow_toolkit.serialize_edt(data)
                with open(target_edt, 'wb') as f:
                    f.write(edt_bytes)

                # Clone MAP, SRF, and SRFA from source if available
                if src_level:
                    src_clean = src_level.replace("custom:", "").strip()
                    search_dirs = [CUSTOM_DIR, cfg["levels_path"]]
                    for d in search_dirs:
                        m_f = find_file_case_insensitive(d, f"{src_clean}.map")
                        if m_f and os.path.exists(m_f):
                            shutil.copyfile(m_f, os.path.join(CUSTOM_DIR, f"{clean_name}.map"))
                            break
                    for d in search_dirs:
                        s_f = find_file_case_insensitive(d, f"{src_clean}.srf")
                        if s_f and os.path.exists(s_f):
                            shutil.copyfile(s_f, os.path.join(CUSTOM_DIR, f"{clean_name}.srf"))
                            # Also copy thumbnail cache
                            cached_src = os.path.join(CACHE_DIR, f"{game_id}_{src_clean.upper()}.jpg")
                            if os.path.exists(cached_src):
                                shutil.copyfile(cached_src, os.path.join(CACHE_DIR, f"custom_{clean_name.upper()}.jpg"))
                            break
                    # .til/.tmi hold the tile overlays drawn over the .srf. Without them the
                    # map would later pick up the overlays of whatever campaign slot it lands in.
                    for ext in (".srfa", ".til", ".tmi"):
                        for d in search_dirs:
                            sa_f = find_file_case_insensitive(d, f"{src_clean}{ext}")
                            if sa_f and os.path.exists(sa_f):
                                shutil.copyfile(sa_f, os.path.join(CUSTOM_DIR, f"{clean_name}{ext}"))
                                break

                # Override MAP tile_flags if modified in Zone Painter
                if payload.get("tile_flags_hex"):
                    try:
                        custom_map = os.path.join(CUSTOM_DIR, f"{clean_name}.map")
                        write_map_tile_flags(custom_map, payload["tile_flags_hex"],
                                             int(payload.get("map_width", 64)), int(payload.get("map_height", 64)))
                    except Exception as err:
                        print(f"Warning: could not update custom .map tile_flags: {err}")

                briefing = data.get("briefing") if isinstance(data.get("briefing"), dict) else None
                update_meta(CUSTOM_DIR, clean_name, air_drops=data.get("air_drops"), briefing=briefing)

                return self.send_json({
                    "status": "ok",
                    "name": clean_name,
                    "message": f"Vlastní mapa '{clean_name}' byla úspěšně uložena do seznamu vlastních map!"
                })
            except Exception as e:
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/unlock_all":
            try:
                game_id = payload.get("game", "base")
                cfg = get_game_cfg(game_id)
                save_dir = cfg.get("savegame_path")
                is_wm = cfg.get("is_warmonger", False)
                sow_toolkit.clear_progress_lock(save_dir)
                res = sow_toolkit.unlock_all_campaign_missions(save_dir, is_warmonger=is_wm)

                # Also unlock the other game if present on disk
                for other_g in GAMES_CONFIG:
                    if other_g["id"] != game_id and os.path.exists(other_g.get("savegame_path", "")):
                        try:
                            sow_toolkit.clear_progress_lock(other_g["savegame_path"])
                            sow_toolkit.unlock_all_campaign_missions(other_g["savegame_path"], is_warmonger=other_g.get("is_warmonger", False))
                        except Exception:
                            pass

                return self.send_json({
                    "status": "ok",
                    "message": "Všechny mise kampaně byly úspěšně odemčeny! Všechna území na mapě světa jsou nyní ihned volně přístupná bez nutnosti hrát postupně.",
                    "path": res
                })
            except Exception as e:
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/map_sets/save":
            try:
                map_sets = payload.get("sets", [])
                sets_file = os.path.join(CUSTOM_DIR, "map_sets.json")
                with open(sets_file, "w", encoding="utf-8") as f:
                    json.dump(map_sets, f, indent=2, ensure_ascii=False)
                return self.send_json({
                    "status": "ok",
                    "message": "Sada map byla úspěšně uložena!"
                })
            except Exception as e:
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/map_sets/activate":
            try:
                game_id = payload.get("game", "base")
                slots = payload.get("slots", {}) # e.g. {"M01": "wm:m01", "M02": "custom:Arena", ...}
                cfg = get_game_cfg(game_id)
                levels_dir = cfg["levels_path"]
                
                installed_count = 0
                for slot_name, src_name in slots.items():
                    if not src_name:
                        continue

                    slot_n = slot_number(slot_name)
                    # If slot retains default/original map
                    if src_name == slot_name:
                        if slot_n:
                            set_slot_briefing(cfg, slot_n)
                        # Restore original if this slot was previously replaced
                        for ext in LEVEL_FILE_EXTS:
                            target_file = find_file_case_insensitive(levels_dir, f"{slot_name}{ext}")
                            if target_file:
                                orig_bak = f"{target_file}.orig"
                                if os.path.exists(orig_bak):
                                    shutil.copyfile(orig_bak, target_file)
                                    installed_count += 1
                        continue

                    is_src_custom = src_name.startswith("custom:")
                    is_src_wm = src_name.startswith("wm:") or src_name.startswith("warmonger:")
                    clean_src = src_name.replace("custom:", "").replace("wm:", "").replace("warmonger:", "").strip()
                    
                    # Briefing texts follow the map into the slot
                    if slot_n:
                        if is_src_custom:
                            set_slot_briefing(cfg, slot_n, read_meta(CUSTOM_DIR, clean_src).get("briefing"))
                        elif is_src_wm:
                            set_slot_briefing(cfg, slot_n)
                        else:
                            set_slot_briefing(cfg, slot_n, src_n=slot_number(clean_src) or slot_n)

                    if is_src_custom:
                        src_dir = CUSTOM_DIR
                    elif is_src_wm:
                        wm_cfg = get_game_cfg("warmonger")
                        src_dir = wm_cfg["levels_path"]
                    else:
                        base_cfg = get_game_cfg("base")
                        src_dir = base_cfg["levels_path"]

                    for ext in LEVEL_FILE_EXTS:
                        src_file = find_file_case_insensitive(src_dir, f"{clean_src}{ext}")
                        blank_tmi = None
                        if ext == ".tmi" and not src_file:
                            # Older custom maps have no .tmi: write an empty overlay of the
                            # right size instead of keeping the slot's original one, which
                            # would draw the old mission's tiles over the new terrain.
                            blank_tmi = make_blank_tmi(find_file_case_insensitive(src_dir, f"{clean_src}.map"))
                        if blank_tmi is not None:
                            target_file = find_file_case_insensitive(levels_dir, f"{slot_name}.tmi") or os.path.join(levels_dir, f"{slot_name}.tmi")
                            orig_bak = f"{os.path.splitext(target_file)[0]}.tmi.orig"
                            if os.path.exists(target_file) and not os.path.exists(orig_bak):
                                shutil.copyfile(target_file, orig_bak)
                            with open(target_file, "wb") as f:
                                f.write(blank_tmi)
                            installed_count += 1
                        elif src_file and os.path.exists(src_file):
                            target_file = find_file_case_insensitive(levels_dir, f"{slot_name}{ext}")
                            if not target_file:
                                target_file = os.path.join(levels_dir, f"{slot_name}{ext}")
                            
                            # Backup original once
                            target_base = os.path.splitext(target_file)[0]
                            orig_bak = f"{target_base}{ext}.orig"
                            if os.path.exists(target_file) and not os.path.exists(orig_bak):
                                shutil.copyfile(target_file, orig_bak)

                            shutil.copyfile(src_file, target_file)
                            slot_num = re.fullmatch(r"[Mm](\d+)", slot_name)
                            if ext == ".edt" and slot_num:
                                # Every campaign .edt carries its own slot number at 0x04
                                with open(target_file, "rb") as f:
                                    edt_bytes = f.read()
                                with open(target_file, "wb") as f:
                                    f.write(sow_toolkit.set_edt_mission_number(edt_bytes, int(slot_num.group(1))))
                            installed_count += 1

                # The in-game radar is a picture per mission in the sprite archive, not
                # part of the level files: redraw it from the new terrain.
                radar_msg = ""
                if not cfg.get("is_warmonger", False):
                    try:
                        radar_report = radar.sync_radar(levels_dir)
                        radar_msg = f" Radar překreslen u {len(radar_report)} misí."
                        bad = [f"M{n:02d}" for n, note in radar_report if "nesedí" in note]
                        if bad:
                            radar_msg += f" Velikost mapy neodpovídá slotu u {', '.join(bad)}, měřítko radaru tam nesedí."
                    except Exception as err:
                        print(f"Could not update radar: {err}")
                        radar_msg = f" Radar se nepodařilo překreslit: {err}"

                # Invalidate cache for target game
                if os.path.exists(CACHE_DIR):
                    for c in os.listdir(CACHE_DIR):
                        if c.startswith(f"{game_id}_"):
                            try: os.remove(os.path.join(CACHE_DIR, c))
                            except Exception: pass

                # Progress: a set may ask for a fresh, locked campaign (missions open one
                # by one); otherwise every mission is unlocked so the set is playable at once.
                save_dir = cfg.get("savegame_path")
                is_wm = cfg.get("is_warmonger", False)
                locked = bool(payload.get("lock_progress"))
                if save_dir:
                    if locked:
                        # Re-activating a locked set (e.g. after fixing a map) keeps the progress
                        if not sow_toolkit.progress_locked(save_dir):
                            sow_toolkit.lock_campaign_progress(save_dir, is_warmonger=is_wm)
                    else:
                        sow_toolkit.clear_progress_lock(save_dir)
                        sow_toolkit.unlock_all_campaign_missions(save_dir, is_warmonger=is_wm)
                try:
                    write_launch_bats(cfg)
                except Exception as err:
                    print(f"Could not write BAT files: {err}")
                progress_msg = ("postup kampaně začíná od 1. mise, další se odemykají postupně (původní postup je v Savegame\\player.cfg.pred_kampani)"
                                if locked else "všechny mise odemčeny")
                return self.send_json({
                    "status": "ok",
                    "locked": locked,
                    "message": f"Sada map úspěšně aktivována do kampaně! Upraveno {installed_count} souborů, {progress_msg}.{radar_msg}"
                })
            except Exception as e:
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/map_sets/restore":
            try:
                game_id = payload.get("game", "base")
                cfg = get_game_cfg(game_id)
                levels_dir = cfg["levels_path"]
                restored_count = 0
                
                if os.path.exists(levels_dir):
                    for f in os.listdir(levels_dir):
                        if f.endswith(".orig"):
                            orig_path = os.path.join(levels_dir, f)
                            target_path = os.path.join(levels_dir, f[:-5]) # remove .orig
                            shutil.copyfile(orig_path, target_path)
                            restored_count += 1

                # Briefing texts
                for f in language_files(cfg):
                    if os.path.exists(f + ".orig"):
                        shutil.copyfile(f + ".orig", f)
                        restored_count += 1

                # Radar pictures in the sprite archives
                if not cfg.get("is_warmonger", False):
                    try:
                        restored_count += radar.restore_radar(os.path.dirname(os.path.abspath(levels_dir)))
                    except Exception as err:
                        print(f"Could not restore radar: {err}")

                # Invalidate cache
                for c in os.listdir(CACHE_DIR):
                    if c.startswith(f"{game_id}_"):
                        try: os.remove(os.path.join(CACHE_DIR, c))
                        except Exception: pass

                return self.send_json({
                    "status": "ok",
                    "message": f"Původní oficiální kampaň byla kompletně obnovena ({restored_count} souborů ze záloh)!"
                })
            except Exception as e:
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/restore":
            game_id = payload.get("game", "base")
            name = payload.get("name", "M01")
            cfg = get_game_cfg(game_id)
            levels_dir = cfg["levels_path"]
            
            target_edt = find_file_case_insensitive(levels_dir, f"{name}.edt")
            if not target_edt:
                target_edt = os.path.join(levels_dir, f"{name}.edt")
            base_target = os.path.splitext(target_edt)[0]
            
            restored = []
            # Terrain generation also rewrites .srfa and .tmi, so restore those too
            for ext in LEVEL_FILE_EXTS:
                target_file = find_file_case_insensitive(levels_dir, f"{name}{ext}")
                if not target_file:
                    target_file = f"{base_target}{ext}"
                target_base = os.path.splitext(target_file)[0]
                backup_file = f"{target_base}{ext}.orig"
                if os.path.exists(backup_file):
                    shutil.copyfile(backup_file, target_file)
                    restored.append(ext)

            if slot_number(name) and any(os.path.exists(f + ".orig") for f in language_files(cfg)):
                set_slot_briefing(cfg, slot_number(name))
                restored.append("briefing")

            if restored and slot_number(name) and not cfg.get("is_warmonger", False):
                try:
                    radar.sync_radar(levels_dir)
                    restored.append("radar")
                except Exception as err:
                    print(f"Could not restore radar: {err}")

            # Invalidate cached preview image
            cached_img_name = f"{game_id}_{name.upper()}.jpg"
            cached_img_path = os.path.join(CACHE_DIR, cached_img_name)
            if os.path.exists(cached_img_path):
                try:
                    os.remove(cached_img_path)
                except Exception:
                    pass

            if restored:
                return self.send_json({
                    "status": "ok",
                    "message": f"Původní originál {name} ({', '.join(restored)}) byl obnoven ze zálohy!"
                })
            else:
                return self.send_json({
                    "status": "error",
                    "message": f"Záloha pro {name} nebyla nalezena."
                }, status=404)

        elif path == "/api/terrain/generate":
            try:
                game_id = payload.get("game", "base")
                cfg = get_game_cfg(game_id)
                levels_dir = cfg["levels_path"]

                width = int(payload.get("width", 64))
                height = int(payload.get("height", 64))
                biome = str(payload.get("biome", "temperate"))
                style = str(payload.get("style", "valleys"))
                symmetry = str(payload.get("symmetry", "rotational"))
                obstacle_density = float(payload.get("obstacle_density", 0.12))
                turret_density = float(payload.get("turret_density", 0.25))
                generate_bases = bool(payload.get("generate_bases", True))
                seed = payload.get("seed")
                if seed is not None:
                    seed = int(seed)

                res = terrain_generator.generate_terrain(
                    width=width,
                    height=height,
                    biome=biome,
                    style=style,
                    symmetry=symmetry,
                    obstacle_density=obstacle_density,
                    turret_density=turret_density,
                    generate_bases=generate_bases,
                    seed=seed,
                    levels_dir=levels_dir
                )

                return self.send_json({
                    "status": "ok",
                    "seed": res["seed"],
                    "width": res["width"],
                    "height": res["height"],
                    "biome": res["biome"],
                    "style": res["style"],
                    "symmetry": res["symmetry"],
                    "obstacle_density": res["obstacle_density"],
                    "thumbnail": res["thumbnail"],
                    "entity_counts": res["entity_counts"],
                    "ground_grid": res["ground_grid"],
                    "turret_grid": res["turret_grid"],
                    "elev": res.get("elev", []),
                    "p_spawn": res.get("p_spawn", [10, 54]),
                    "e_spawn": res.get("e_spawn", [54, 10]),
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/terrain/update_surface":
            try:
                game_id = payload.get("game", "base")
                name = payload.get("name", "M01")
                image_data_url = payload.get("image_data_url")
                if not image_data_url or "," not in image_data_url:
                    return self.send_json({"status": "error", "message": "Missing image_data_url"}, status=400)

                cfg = get_game_cfg(game_id)
                is_custom = payload.get("save_as_custom", False) or name.startswith("custom:")
                clean_name = name.replace("custom:", "").strip()
                levels_dir = CUSTOM_DIR if is_custom else cfg["levels_path"]

                raw_b64 = image_data_url.split(",", 1)[1]
                jpg_bytes = base64.b64decode(raw_b64)
                srf_bytes = sow_toolkit.jpg_to_srf(jpg_bytes)

                srf_file = find_file_case_insensitive(levels_dir, f"{clean_name}.srf") or os.path.join(levels_dir, f"{clean_name}.srf")
                if not is_custom:
                    orig_srf = f"{os.path.splitext(srf_file)[0]}.srf.orig"
                    if os.path.exists(srf_file) and not os.path.exists(orig_srf):
                        shutil.copyfile(srf_file, orig_srf)

                with open(srf_file, "wb") as f:
                    f.write(srf_bytes)

                # Also update radar minimap .srfa
                try:
                    from PIL import Image
                    import io
                    im = Image.open(io.BytesIO(jpg_bytes))
                    mini_im = im.resize((im.width // 2, im.height // 2), resample=Image.Resampling.BILINEAR)
                    mini_buf = io.BytesIO()
                    mini_im.save(mini_buf, format='JPEG', quality=85)
                    srfa_bytes = sow_toolkit.jpg_to_srf(mini_buf.getvalue())
                    srfa_file = find_file_case_insensitive(levels_dir, f"{clean_name}.srfa") or os.path.join(levels_dir, f"{clean_name}.srfa")
                    if not is_custom:
                        orig_srfa = f"{os.path.splitext(srfa_file)[0]}.srfa.orig"
                        if os.path.exists(srfa_file) and not os.path.exists(orig_srfa):
                            shutil.copyfile(srfa_file, orig_srfa)
                    with open(srfa_file, "wb") as f:
                        f.write(srfa_bytes)
                except Exception as err:
                    print(f"Warning: could not update .srfa: {err}")

                prefix = "custom" if is_custom else game_id
                cached_img_name = f"{prefix}_{clean_name.upper()}.jpg"
                cached_img_path = os.path.join(CACHE_DIR, cached_img_name)
                with open(cached_img_path, "wb") as f:
                    f.write(jpg_bytes)

                return self.send_json({"status": "ok", "message": "Grafika povrchu terénu byla úspěšně aktualizována!"})
            except Exception as e:
                import traceback
                traceback.print_exc()
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/terrain/apply":
            try:
                game_id = payload.get("game", "base")
                name = payload.get("name", "M01")
                width = int(payload.get("width", 64))
                height = int(payload.get("height", 64))
                biome = str(payload.get("biome", "temperate"))
                style = str(payload.get("style", "valleys"))
                symmetry = str(payload.get("symmetry", "rotational"))
                obstacle_density = float(payload.get("obstacle_density", 0.12))
                turret_density = float(payload.get("turret_density", 0.25))
                generate_bases = bool(payload.get("generate_bases", True))
                seed = payload.get("seed")
                if seed is not None:
                    seed = int(seed)

                image_data_url = payload.get("image_data_url")

                cfg = get_game_cfg(game_id)
                is_custom = payload.get("save_as_custom", False) or name.startswith("custom:")
                clean_name = name.replace("custom:", "").strip()
                if is_custom:
                    levels_dir = CUSTOM_DIR
                else:
                    levels_dir = cfg["levels_path"]

                # Generate the terrain assets
                res = terrain_generator.generate_terrain(
                    width=width,
                    height=height,
                    biome=biome,
                    style=style,
                    symmetry=symmetry,
                    obstacle_density=obstacle_density,
                    turret_density=turret_density,
                    generate_bases=generate_bases,
                    seed=seed,
                    levels_dir=cfg["levels_path"]
                )

                # Locate files on disk (case-insensitively)
                files_to_update = {
                    ".edt": (find_file_case_insensitive(levels_dir, f"{clean_name}.edt") or os.path.join(levels_dir, f"{clean_name}.edt")),
                    ".map": (find_file_case_insensitive(levels_dir, f"{clean_name}.map") or os.path.join(levels_dir, f"{clean_name}.map")),
                    ".srf": (find_file_case_insensitive(levels_dir, f"{clean_name}.srf") or os.path.join(levels_dir, f"{clean_name}.srf")),
                    ".srfa": (find_file_case_insensitive(levels_dir, f"{clean_name}.srfa") or os.path.join(levels_dir, f"{clean_name}.srfa"))
                }

                # Back up existing files if not backed up yet (only for campaign slots)
                if not is_custom:
                    for ext, filepath in files_to_update.items():
                        base_path = os.path.splitext(filepath)[0]
                        orig_path = f"{base_path}{ext}.orig"
                        if os.path.exists(filepath) and not os.path.exists(orig_path):
                            shutil.copyfile(filepath, orig_path)
                            print(f"Backed up: {orig_path}")

                # Serialize EDT
                edt_bytes = sow_toolkit.serialize_edt(res["edt_data"])
                with open(files_to_update[".edt"], "wb") as f:
                    f.write(edt_bytes)

                # Save MAP
                with open(files_to_update[".map"], "wb") as f:
                    f.write(res["map_bytes"])

                # Handle SRF & JPG (prefer client high-res rendered canvas if provided)
                srf_bytes = res["srf_bytes"]
                srfa_bytes = res.get("srfa_bytes")
                jpg_bytes = None
                if image_data_url and "," in image_data_url:
                    try:
                        raw_b64 = image_data_url.split(",", 1)[1]
                        client_jpg = base64.b64decode(raw_b64)
                        if len(client_jpg) > 500 and client_jpg[:2] == b'\xff\xd8':
                            jpg_bytes = client_jpg
                            srf_bytes = sow_toolkit.jpg_to_srf(jpg_bytes)
                            try:
                                from PIL import Image
                                import io
                                im = Image.open(io.BytesIO(jpg_bytes))
                                mini_im = im.resize((im.width // 2, im.height // 2), resample=Image.Resampling.BILINEAR)
                                mini_buf = io.BytesIO()
                                mini_im.save(mini_buf, format='JPEG', quality=85)
                                srfa_bytes = sow_toolkit.jpg_to_srf(mini_buf.getvalue())
                            except Exception:
                                pass
                    except Exception as err:
                        print(f"Warning: could not decode client image_data_url: {err}")

                # Save SRF
                with open(files_to_update[".srf"], "wb") as f:
                    f.write(srf_bytes)

                # Save radar minimap SRFA
                if srfa_bytes:
                    try:
                        with open(files_to_update[".srfa"], "wb") as f:
                            f.write(srfa_bytes)
                    except Exception as err:
                        print(f"Warning: could not write .srfa: {err}")

                # Clear .tmi tile overlay (with backup) so original mission overlays don't appear over new terrain
                try:
                    tmi_path = find_file_case_insensitive(levels_dir, f"{clean_name}.tmi") or os.path.join(levels_dir, f"{clean_name}.tmi")
                    if not is_custom and os.path.exists(tmi_path):
                        orig_tmi = f"{os.path.splitext(tmi_path)[0]}.tmi.orig"
                        if not os.path.exists(orig_tmi):
                            shutil.copyfile(tmi_path, orig_tmi)
                    import struct as _st
                    with open(tmi_path, "wb") as f:
                        f.write(_st.pack("<HH", width, height) + (b"\x00" * (width * height * 2)))
                except Exception as err:
                    print(f"Warning: could not clear .tmi: {err}")

                # Update preview cache JPG directly
                prefix = "custom" if is_custom else game_id
                cached_img_name = f"{prefix}_{clean_name.upper()}.jpg"
                cached_img_path = os.path.join(CACHE_DIR, cached_img_name)
                try:
                    if not jpg_bytes:
                        jpg_bytes = sow_toolkit.srf_to_jpg(srf_bytes)
                    with open(cached_img_path, "wb") as f:
                        f.write(jpg_bytes)
                except Exception as e:
                    print(f"Warning: could not write cache image: {e}")

                return self.send_json({
                    "status": "ok",
                    "message": f"Nový procedurální terén byl úspěšně vygenerován a uložen jako {clean_name}!",
                    "name": clean_name,
                    "is_custom": is_custom,
                    "game": game_id,
                    "seed": res["seed"],
                    "dimensions": {"width": width, "height": height},
                    "buildings": len(res["edt_data"]["buildings"]),
                    "units": len(res["edt_data"]["units"])
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/terrain/upload_image":
            try:
                game_id = payload.get("game", "base")
                name = payload.get("name", "M01")
                width = int(payload.get("width", 64))
                height = int(payload.get("height", 64))
                default_buildable = bool(payload.get("default_buildable", True))
                generate_bases = bool(payload.get("generate_bases", True))
                image_data_url = payload.get("image_data_url")

                if not image_data_url or "," not in image_data_url:
                    return self.send_json({"status": "error", "message": "Chybí nahraný obrázek."}, status=400)

                cfg = get_game_cfg(game_id)
                is_custom = payload.get("save_as_custom", False) or name.startswith("custom:")
                clean_name = name.replace("custom:", "").strip()
                levels_dir = CUSTOM_DIR if is_custom else cfg["levels_path"]

                raw_b64 = image_data_url.split(",", 1)[1]
                img_raw = base64.b64decode(raw_b64)

                img_w, img_h = width * 32, height * 32
                try:
                    from PIL import Image
                    import io
                    im = Image.open(io.BytesIO(img_raw)).convert("RGB")
                    if im.size != (img_w, img_h):
                        im = im.resize((img_w, img_h), resample=Image.Resampling.LANCZOS)
                    buf = io.BytesIO()
                    im.save(buf, format="JPEG", quality=88)
                    jpg_bytes = buf.getvalue()

                    mini_im = im.resize((img_w // 2, img_h // 2), resample=Image.Resampling.BILINEAR)
                    mini_buf = io.BytesIO()
                    mini_im.save(mini_buf, format="JPEG", quality=85)
                    mini_jpg = mini_buf.getvalue()
                except ImportError:
                    if img_raw[:2] != b"\xff\xd8":
                        return self.send_json({"status": "error", "message": "Pillow není nainstalováno – nahrajte prosím JPEG v přesném rozlišení."}, status=500)
                    jpg_bytes = img_raw
                    mini_jpg = img_raw

                srf_bytes = sow_toolkit.jpg_to_srf(jpg_bytes)
                srfa_bytes = sow_toolkit.jpg_to_srf(mini_jpg)

                files_to_update = {
                    ".edt": (find_file_case_insensitive(levels_dir, f"{clean_name}.edt") or os.path.join(levels_dir, f"{clean_name}.edt")),
                    ".map": (find_file_case_insensitive(levels_dir, f"{clean_name}.map") or os.path.join(levels_dir, f"{clean_name}.map")),
                    ".srf": (find_file_case_insensitive(levels_dir, f"{clean_name}.srf") or os.path.join(levels_dir, f"{clean_name}.srf")),
                    ".srfa": (find_file_case_insensitive(levels_dir, f"{clean_name}.srfa") or os.path.join(levels_dir, f"{clean_name}.srfa"))
                }

                if not is_custom:
                    for ext, filepath in files_to_update.items():
                        base_path = os.path.splitext(filepath)[0]
                        orig_path = f"{base_path}{ext}.orig"
                        if os.path.exists(filepath) and not os.path.exists(orig_path):
                            shutil.copyfile(filepath, orig_path)

                # Build MAP tile flags (0 = buildable/passable, 3 = blocked/non-buildable)
                base_flag = 0 if default_buildable else 3
                tiles = [base_flag] * (width * height)

                p_spawn = (10, height - 11)
                e_spawn = (width - 11, 10)
                if generate_bases and not default_buildable:
                    # Ensure base clearings are buildable even if map starts all-blocked
                    for sx, sy in [p_spawn, e_spawn]:
                        for dy in range(-5, 6):
                            for dx in range(-5, 6):
                                tx, ty = sx + dx, sy + dy
                                if 0 <= tx < width and 0 <= ty < height:
                                    tiles[ty * width + tx] = 0

                map_bytes = sow_toolkit.serialize_map(width, height, p_spawn[0] * 32 + 16, p_spawn[1] * 32 + 16, tiles)
                with open(files_to_update[".map"], "wb") as f:
                    f.write(map_bytes)

                # Build EDT (either with starter bases or clean empty)
                if generate_bases:
                    res = terrain_generator.generate_terrain(
                        width=width, height=height, obstacle_density=0.0,
                        generate_bases=True, seed=12345
                    )
                    edt_data = res["edt_data"]
                else:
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
                        "time_limit": {"enabled": False, "seconds": 0, "type": "victory"},
                        "buildings": [],
                        "units": []
                    }

                edt_bytes = sow_toolkit.serialize_edt(edt_data)
                with open(files_to_update[".edt"], "wb") as f:
                    f.write(edt_bytes)

                with open(files_to_update[".srf"], "wb") as f:
                    f.write(srf_bytes)
                with open(files_to_update[".srfa"], "wb") as f:
                    f.write(srfa_bytes)

                # Clear .tmi tile overlay
                try:
                    tmi_path = find_file_case_insensitive(levels_dir, f"{clean_name}.tmi") or os.path.join(levels_dir, f"{clean_name}.tmi")
                    if not is_custom and os.path.exists(tmi_path):
                        orig_tmi = f"{os.path.splitext(tmi_path)[0]}.tmi.orig"
                        if not os.path.exists(orig_tmi):
                            shutil.copyfile(tmi_path, orig_tmi)
                    import struct as _st
                    with open(tmi_path, "wb") as f:
                        f.write(_st.pack("<HH", width, height) + (b"\x00" * (width * height * 2)))
                except Exception as err:
                    print(f"Warning: could not clear .tmi: {err}")

                prefix = "custom" if is_custom else game_id
                cached_img_path = os.path.join(CACHE_DIR, f"{prefix}_{clean_name.upper()}.jpg")
                with open(cached_img_path, "wb") as f:
                    f.write(jpg_bytes)

                return self.send_json({
                    "status": "ok",
                    "message": f"Vlastní obrázek byl nahrán a mapa {clean_name} vytvořena!",
                    "name": clean_name,
                    "is_custom": is_custom,
                    "game": game_id,
                    "dimensions": {"width": width, "height": height}
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                return self.send_json({"status": "error", "message": str(e)}, status=500)

        elif path == "/api/launch":
            game_id = payload.get("game", "base")
            cfg = get_game_cfg(game_id)
            game_dir = cfg["path"]
            steam_id = cfg["steam_id"]
            save_dir = cfg.get("savegame_path")
            is_wm = cfg.get("is_warmonger", False)

            # Auto-unlock all campaign missions before launching (not when the
            # active map set keeps its progress locked)
            if save_dir and not sow_toolkit.progress_locked(save_dir):
                try:
                    sow_toolkit.unlock_all_campaign_missions(save_dir, is_warmonger=is_wm)
                except Exception as e:
                    print(f"Could not auto-unlock missions: {e}")

            # 1. Launcher BATs in the game dir for Windows users
            exe_name = "State of War Warmonger.exe" if is_wm else "State of War.exe"
            try:
                write_launch_bats(cfg)
            except Exception as e:
                print(f"Could not write BAT files: {e}")

            steam_url = f"steam://rungameid/{steam_id}"
            launched = False
            launch_info = ""

            # 2. Windows Native Execution
            if sys.platform == "win32":
                exe_path = os.path.join(game_dir, exe_name)
                bat_exec = os.path.join(game_dir, "spustit_hru.bat")
                if os.path.exists(exe_path):
                    try:
                        # CRITICAL: State of War searches for "data\generic.file" relative to the current working directory.
                        # If launched without setting cwd to game_dir (as os.startfile does), it crashes with:
                        # "cant open data\generic.file".
                        # Launching via cmd /c with cwd=game_dir ensures the game runs detached in its own process
                        # and with the correct working directory.
                        if os.path.exists(bat_exec):
                            subprocess.Popen(["cmd.exe", "/c", "spustit_hru.bat"], cwd=game_dir)
                        else:
                            subprocess.Popen(["cmd.exe", "/c", "start", "", exe_name], cwd=game_dir)
                        launched = True
                        launch_info = "Hra byla úspěšně spuštěna."
                    except Exception as e:
                        try:
                            webbrowser.open(steam_url)
                            launched = True
                            launch_info = "Otevřeno přes Steam (Windows)."
                        except Exception as e2:
                            launch_info = f"Chyba při spuštění: {e}"
                else:
                    webbrowser.open(steam_url)
                    launched = True
                    launch_info = "Otevřeno přes Steam."
            else:
                # Linux execution
                if shutil.which("wine"):
                    try:
                        subprocess.Popen(["wine", os.path.join(game_dir, exe_name)], cwd=game_dir)
                        launched = True
                        launch_info = "Spuštěno přes Wine (všechny mise odemčeny)."
                    except Exception as e:
                        launch_info = f"Chyba při spuštění Wine: {e}"
                elif shutil.which("xdg-open"):
                    try:
                        subprocess.Popen(["xdg-open", steam_url])
                        launched = True
                        launch_info = "Odeslán signál přes xdg-open do Steamu."
                    except Exception as e:
                        launch_info = f"Chyba při spuštění přes xdg-open: {e}"
                else:
                    launch_info = "Nenalezen Wine ani xdg-open. Spusťte hru ručně nebo přes Steam."

            return self.send_json({
                "status": "ok",
                "launched": launched,
                "launch_info": launch_info,
                "steam_url": steam_url,
                "bat_path": os.path.join(game_dir, "spustit_hru.bat"),
                "message": "Požadavek na spuštění odeslán."
            })

        else:
            return self.send_error(404, "Not Found")

    def serve_file(self, filepath: str, content_type: str = None):
        if not os.path.exists(filepath):
            return self.send_error(404, "File not found")
        
        if not content_type:
            if filepath.endswith(".html"): content_type = "text/html; charset=utf-8"
            elif filepath.endswith(".js"): content_type = "application/javascript; charset=utf-8"
            elif filepath.endswith(".css"): content_type = "text/css; charset=utf-8"
            elif filepath.endswith(".json"): content_type = "application/json; charset=utf-8"
            elif filepath.endswith(".jpg") or filepath.endswith(".jpeg"): content_type = "image/jpeg"
            elif filepath.endswith(".png"): content_type = "image/png"
            elif filepath.endswith(".svg"): content_type = "image/svg+xml"
            else: content_type = "application/octet-stream"

        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, str(e))

    def send_json(self, data: Any, status: int = 200):
        body = json.dumps(data, indent=2, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

def run():
    global PORT
    # Czech names in console output must not crash the server when stdout is not UTF-8
    # (e.g. output redirected to a file or a cp1252 console).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    server = None
    for try_port in [8088, 8089, 8090, 8091, 8092, 8080]:
        try:
            server = HTTPServer((HOST, try_port), LevelEditorHandler)
            PORT = try_port
            break
        except OSError:
            continue

    if not server:
        print(f"[CHYBA / ERROR] Nelze obsadit porty 8088-8092. Vsechny porty jsou jiz vyuzity.")
        input("\nStisknete Enter pro ukonceni / Press Enter to exit...")
        return

    url = f"http://localhost:{PORT}"
    print(f"==================================================")
    print(f"  State of War - Interactive Level Editor Server")
    print(f"  URL: {url}")
    for g in GAMES_CONFIG:
        print(f"  - {g['name']}: {g['path']}")
    print(f"  Press Ctrl+C to stop.")
    print(f"==================================================")

    def auto_open_browser():
        time.sleep(1.0)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=auto_open_browser, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        server.server_close()

if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        import traceback
        traceback.print_exc()
        input("\nStisknete Enter pro ukonceni / Press Enter to exit...")
