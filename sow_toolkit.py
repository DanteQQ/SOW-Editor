#!/usr/bin/env python3
"""
State of War - Level Toolkit & Modding Utility
Supports:
  - EDT files (entities, units, buildings, resources, limits) <-> JSON
  - MAP files (grid, passability, view) <-> JSON
  - SRF files (custom terrain textures) <-> standard JPEG
"""

import sys
import os
import struct
import json
import io
from enum import IntEnum
from typing import Dict, List, Any, Tuple

# ==============================================================================
# Constants & Enums
# ==============================================================================

class UnitType(IntEnum):
    NONE = 0
    
    # Tanks / Land battle units
    L_ANTIAIR = 1
    M_ANTIAIR = 2
    H_ANTIAIR = 3
    L_ARTI = 4
    M_ARTI = 5
    H_ARTI = 6
    L_ARMOR = 7
    M_ARMOR = 8
    H_ARMOR = 9
    L_FLAME = 10
    M_FLAME = 11
    H_FLAME = 12
    L_SPEC = 13
    M_SPEC = 14
    H_SPEC = 15
    
    # Resources
    GOLD_1 = 16
    GOLD_2 = 17
    GOLD_3 = 18
    RESEARCH_1 = 19
    RESEARCH_2 = 20
    RESEARCH_3 = 21
    POWER_1 = 22
    POWER_2 = 23
    POWER_3 = 24
    
    # Turrets
    TURRET_DEFENCE = 25
    TURRET_ANTIAIR = 26
    TURRET_ION = 27
    TURRET_LED = 28
    TURRET_CLUSTER = 29
    
    # Airforce
    BOMBER = 30
    CARRIER = 31
    FIGHTER = 32
    TRIPLER = 33
    METEOR = 34
    
    # Special Units / Bots
    DISK = 40       # PVT (Advancer / Obsazovací a opravárenský disk)
    CODIAK = 41     # Kodiak
    AVENGER = 42    # Mstitel / A.A. Avenger
    COUGAR = 43     # Jaguár / Cougar
    GATTLING = 44   # Rotačák / Gatling
    ACHILLES = 45   # Achilles
    ROGON = 46      # NAB (Jaderná bomba / Rogon Bomb / Atomovka)
    
    # Buildings
    HEADQUATER = 100
    LIGHT_FACTORY = 101
    MEDIUM_FACTORY = 102
    HEAVY_FACTORY = 103
    RADAR = 104
    MINE = 105
    RESEARCH_STATION = 106
    FAN = 107
    BOT_FACTORY = 108

OWNER_NAMES = {
    0: "player",
    1: "enemy",
    2: "neutral"
}
OWNER_FROM_NAME = {v: k for k, v in OWNER_NAMES.items()}

TIME_LIMIT_TYPES = {
    0: "victory",
    1: "fail",
    2: "reinforcement"
}
TIME_LIMIT_FROM_NAME = {v: k for k, v in TIME_LIMIT_TYPES.items()}

# SRF / JPEG headers
JPEG_HEADER = bytes([
    0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46,
    0x00, 0x01, 0x01, 0x01, 0x01, 0x2C, 0x01, 0x2C, 0x00, 0x00,
    0xFF, 0xFE, 0x00, 0x0F, 0x44, 0x72, 0x61, 0x67, 0x6F, 0x6F,
    0x6E, 0x4B, 0x69, 0x6C, 0x6C, 0x65, 0x72
])

SRF_HEADER = bytes([
    0x41, 0x03, 0xCD, 0xB7, 0x9D, 0x1C, 0x40, 0x1C, 0x81, 0x41,
    0x21, 0x64, 0xB2, 0x30, 0x3F, 0xAF, 0xD2, 0xA8, 0xC8, 0x18,
    0x07, 0xE0, 0xC2, 0x35, 0x82, 0x0F, 0x7D, 0x73, 0x8D, 0xB8,
    0xF6, 0x99, 0xB1, 0xD7, 0x58, 0x34, 0xD4, 0xC4, 0x9B, 0x13,
    0x31, 0x54, 0x10, 0xCC, 0x24, 0x29, 0xE3, 0xFD, 0x00, 0x64,
    0xC0, 0x00, 0x00, 0x00, 0x01
])

# Default templates
DEFAULT_EDT_HEADER = bytearray([
    0x04,0x00,0x8E,0x26,0x01,0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x03,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x02,0x00,0x00,0x00,0x0E,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x03,0x00,0x00,0x00,
    0x0D,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x04,0x00,0x00,0x00,0x0C,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x05,0x00,0x00,0x00,0x0B,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x01,0x01,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x01,0x01,0x00,0x00,0x01,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x0C,0x00,0x00,0x00,
    0x08,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x01,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x90,0x01,0x00,0x00,0x09,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x21,0x00,0x00,0x00,0x01,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00
])
EDT_TAIL = bytes([0xE8, 0x1D, 0x00, 0x00])
EDT_FORMAT_VERSION = 4
KNOWN_EDT_VERSIONS = (3, 4)  # 3 only in Warmonger's M00

def set_edt_mission_number(edt_bytes: bytes, number: int) -> bytes:
    """Return the .edt with its mission number (u32 at 0x04) replaced."""
    out = bytearray(edt_bytes)
    struct.pack_into('<I', out, 4, number)
    return bytes(out)

# ==============================================================================
# Helper functions
# ==============================================================================

def get_unit_type_name(val: int) -> str:
    try:
        return UnitType(val).name
    except ValueError:
        return f"UNKNOWN_{val}"

def get_unit_type_value(name: str or int) -> int:
    if isinstance(name, int):
        return name
    if hasattr(UnitType, name):
        return getattr(UnitType, name).value
    # Try lowercase or digits
    for e in UnitType:
        if e.name.lower() == str(name).lower():
            return e.value
    return int(name)

# ==============================================================================
# EDT Parser & Serializer
# ==============================================================================

def parse_edt(file_bytes: bytes) -> Dict[str, Any]:
    if len(file_bytes) < 376:
        raise ValueError("File is too short to be a valid EDT file.")
    
    header = file_bytes[:376]
    
    # 0x00 is the format version (4 in every campaign mission), the mission
    # number is the u32 at 0x04 (1 in M01 ... 22 in M22).
    format_version = struct.unpack('<H', header[0:2])[0]
    number = struct.unpack('<I', header[4:8])[0]
    p_money, n_money = struct.unpack('<II', header[0x08:0x10])
    p_bomber, n_bomber = struct.unpack('<II', header[0x14:0x1C])
    p_meteor, n_meteor = struct.unpack('<II', header[0x20:0x28])
    p_carrier, n_carrier = struct.unpack('<II', header[0x2C:0x34])
    p_tripler, n_tripler = struct.unpack('<II', header[0x38:0x40])
    p_fighter, n_fighter = struct.unpack('<II', header[0x44:0x4C])
    
    p_turrets = {
        "defence": bool(header[0x5C]),
        "antiair": bool(header[0x5D]),
        "ion": bool(header[0x5E]),
        "led": bool(header[0x5F]),
        "cluster": bool(header[0x60])
    }
    n_turrets = {
        "defence": bool(header[0x66]),
        "antiair": bool(header[0x67]),
        "ion": bool(header[0x68]),
        "led": bool(header[0x69]),
        "cluster": bool(header[0x6A])
    }
    
    p_disk_attack, n_disk_attack = struct.unpack('<II', header[0x7C:0x84])
    p_disk_rebuild, n_disk_rebuild = struct.unpack('<II', header[0x88:0x90])
    p_research, n_research = struct.unpack('<II', header[0x94:0x9C])
    
    has_time_limit = bool(header[0x104])
    time_limit = struct.unpack('<I', header[0x108:0x10C])[0]
    time_limit_type_val = struct.unpack('<I', header[0x10C:0x110])[0]
    time_limit_type = TIME_LIMIT_TYPES.get(time_limit_type_val, f"unknown_{time_limit_type_val}")
    
    buildings = []
    units = []
    
    offset = 376
    while offset < len(file_bytes):
        if offset + 4 > len(file_bytes):
            break
        tag = struct.unpack('<I', file_bytes[offset:offset+4])[0]
        
        if tag == 0x7B:  # Building
            chunk = file_bytes[offset:offset+76]
            vals = struct.unpack('<IIIIIIIIIIIIIIIIiii', chunk)
            (btag, b_type, lvl, p0, p1, p2, p3, p4,
             u0, u1, u2, u3, u4, max_hp, owner, sat, x, y, hp) = vals
            
            upgrades_list = [u for u in [u0, u1, u2, u3, u4] if u != 0]
            max_lvl = max(lvl, len(upgrades_list), 1)
            building_entry = {
                "type": get_unit_type_name(b_type),
                "type_id": b_type,
                "owner": OWNER_NAMES.get(owner, str(owner)),
                "x": x,
                "y": y,
                "level": lvl,
                "max_level": max_lvl,
                "health": hp,
                "max_health": max_hp,
                "satellite": bool(sat),
                "production": [get_unit_type_name(p) for p in [p0, p1, p2, p3, p4] if p != 0],
                "upgrades": upgrades_list,
                "pvt_upgrade": len(upgrades_list) > 0
            }
            buildings.append(building_entry)
            offset += 76
            
        elif tag == 0xE0:  # Unit
            chunk = file_bytes[offset:offset+20]
            utag, u_type, owner, x, y = struct.unpack('<IIiii', chunk)
            unit_entry = {
                "type": get_unit_type_name(u_type),
                "type_id": u_type,
                "owner": OWNER_NAMES.get(owner, str(owner)),
                "x": x,
                "y": y
            }
            units.append(unit_entry)
            offset += 20
            
        elif tag == 0x1DE8:  # Tail
            offset += 4
            break
        else:
            print(f"Warning: Unexpected tag {hex(tag)} at offset {offset}, aborting scan.")
            break
            
    return {
        "mission_number": number,
        "format_version": format_version,
        "resources": {
            "player": {"credits": p_money, "research": p_research},
            "enemy": {"credits": n_money, "research": n_research}
        },
        "airforce": {
            "player": {
                "bomber": p_bomber, "meteor": p_meteor, "carrier": p_carrier,
                "tripler": p_tripler, "fighter": p_fighter
            },
            "enemy": {
                "bomber": n_bomber, "meteor": n_meteor, "carrier": n_carrier,
                "tripler": n_tripler, "fighter": n_fighter
            }
        },
        "turrets_allowed": {
            "player": p_turrets,
            "enemy": n_turrets
        },
        "disk": {
            "player": {"attack": p_disk_attack, "rebuild": p_disk_rebuild == 0},
            "enemy": {"attack": n_disk_attack, "rebuild": n_disk_rebuild == 0}
        },
        "time_limit": {
            "enabled": has_time_limit,
            "seconds": time_limit,
            "type": time_limit_type
        },
        "_raw_header_hex": header.hex(),
        "buildings": buildings,
        "units": units
    }

def serialize_edt(data: Dict[str, Any]) -> bytes:
    # Use raw header if provided to preserve exact binary details, or default
    if "_raw_header_hex" in data:
        header = bytearray(bytes.fromhex(data["_raw_header_hex"]))
    else:
        header = bytearray(DEFAULT_EDT_HEADER)
        
    # Update header with user JSON values
    # Older editor versions wrote the mission number over the format version at
    # 0x00, so repair anything that is not a known version.
    if struct.unpack('<H', header[0:2])[0] not in KNOWN_EDT_VERSIONS:
        header[0:2] = struct.pack('<H', EDT_FORMAT_VERSION)
    if "mission_number" in data:
        header[4:8] = struct.pack('<I', int(data["mission_number"]))
        
    res = data.get("resources", {})
    p_res = res.get("player", {})
    n_res = res.get("enemy", {})
    if "credits" in p_res or "credits" in n_res:
        header[0x08:0x10] = struct.pack('<II', p_res.get("credits", 0), n_res.get("credits", 0))
    if "research" in p_res or "research" in n_res:
        header[0x94:0x9C] = struct.pack('<II', p_res.get("research", 0), n_res.get("research", 0))
        
    air = data.get("airforce", {})
    p_air = air.get("player", {})
    n_air = air.get("enemy", {})
    header[0x14:0x1C] = struct.pack('<II', p_air.get("bomber", 0), n_air.get("bomber", 0))
    header[0x20:0x28] = struct.pack('<II', p_air.get("meteor", 0), n_air.get("meteor", 0))
    header[0x2C:0x34] = struct.pack('<II', p_air.get("carrier", 0), n_air.get("carrier", 0))
    header[0x38:0x40] = struct.pack('<II', p_air.get("tripler", 0), n_air.get("tripler", 0))
    header[0x44:0x4C] = struct.pack('<II', p_air.get("fighter", 0), n_air.get("fighter", 0))
    
    turrets = data.get("turrets_allowed", {})
    p_tur = turrets.get("player", {})
    n_tur = turrets.get("enemy", {})
    header[0x5C] = 1 if p_tur.get("defence", False) else 0
    header[0x5D] = 1 if p_tur.get("antiair", False) else 0
    header[0x5E] = 1 if p_tur.get("ion", False) else 0
    header[0x5F] = 1 if p_tur.get("led", False) else 0
    header[0x60] = 1 if p_tur.get("cluster", False) else 0
    
    header[0x66] = 1 if n_tur.get("defence", False) else 0
    header[0x67] = 1 if n_tur.get("antiair", False) else 0
    header[0x68] = 1 if n_tur.get("ion", False) else 0
    header[0x69] = 1 if n_tur.get("led", False) else 0
    header[0x6A] = 1 if n_tur.get("cluster", False) else 0
    
    disk = data.get("disk", {})
    p_disk = disk.get("player", {})
    n_disk = disk.get("enemy", {})
    header[0x7C:0x84] = struct.pack('<II', p_disk.get("attack", 12), n_disk.get("attack", 8))
    header[0x88:0x90] = struct.pack('<II', 0 if p_disk.get("rebuild", True) else 1,
                                           0 if n_disk.get("rebuild", False) else 1)
                                           
    t_limit = data.get("time_limit", {})
    header[0x104] = 1 if t_limit.get("enabled", False) else 0
    header[0x108:0x10C] = struct.pack('<I', t_limit.get("seconds", 0))
    t_type_name = t_limit.get("type", "victory")
    t_type_val = TIME_LIMIT_FROM_NAME.get(t_type_name, 0)
    header[0x10C:0x110] = struct.pack('<I', t_type_val)
    
    out = bytearray(header)
    
    # Buildings
    for b in data.get("buildings", []):
        b_type = get_unit_type_value(b.get("type_id", b.get("type", 100)))
        owner_str = b.get("owner", "enemy")
        owner = OWNER_FROM_NAME.get(owner_str, owner_str if isinstance(owner_str, int) else 1)
        lvl = b.get("level", 1)
        x = b.get("x", 0)
        y = b.get("y", 0)
        hp = b.get("health", 100)
        max_hp = b.get("max_health", 1000)
        sat = 1 if b.get("satellite", False) else 0
        
        # Production: the record has 5 slots. The editor UI offers up to 3,
        # but original missions use 4 (e.g. M19), so keep everything that fits.
        raw_prods = b.get("production", [])
        if isinstance(raw_prods, list):
            prods = [get_unit_type_value(p) for p in raw_prods[:5]] + [0]*5
        else:
            prods = [0]*5

        # Upgrades (PVT tokens)
        allow_pvt = b.get("pvt_upgrade")
        raw_upgs = b.get("upgrades")
        if allow_pvt is False or raw_upgs == []:
            upgs = [0]*5
        elif isinstance(raw_upgs, list) and raw_upgs:
            # An explicit list (from parse_edt, or rebuilt by the UI whenever the
            # max level changes) is written as-is: original missions mix values
            # 1 and 2 and their count need not equal max_level.
            upgs = ([int(u) for u in raw_upgs] + [0]*5)[:5]
        elif "max_level" in b and b["max_level"] is not None:
            max_lvl = int(b["max_level"])
            upg_val = 2 if b_type == 103 else 1
            if b_type in [101, 108] and not allow_pvt:
                upgs = [0]*5
            else:
                upgs = ([upg_val] * max(1, min(3, max_lvl)) + [0]*5)[:5]
        else:
            upgs = list(b.get("upgrades", []))
            if not upgs and allow_pvt:
                upg_val = 2 if b_type == 103 else 1
                upgs = [upg_val] * max(lvl, 1)
            upgs = (upgs + [0]*5)[:5]
        
        b_chunk = struct.pack(
            '<IIIIIIIIIIIIIIIIiii',
            0x7B, b_type, lvl,
            prods[0], prods[1], prods[2], prods[3], prods[4],
            upgs[0], upgs[1], upgs[2], upgs[3], upgs[4],
            max_hp, owner, sat, x, y, hp
        )
        out.extend(b_chunk)
        
    # Units
    for u in data.get("units", []):
        u_type = get_unit_type_value(u.get("type_id", u.get("type", 7)))
        owner_str = u.get("owner", "enemy")
        owner = OWNER_FROM_NAME.get(owner_str, owner_str if isinstance(owner_str, int) else 1)
        x = u.get("x", 0)
        y = u.get("y", 0)
        
        u_chunk = struct.pack('<IIiii', 0xE0, u_type, owner, x, y)
        out.extend(u_chunk)
        
    # Tail
    out.extend(EDT_TAIL)
    return bytes(out)

# ==============================================================================
# MAP Parser & Serializer
# ==============================================================================

def parse_map(file_bytes: bytes) -> Dict[str, Any]:
    if len(file_bytes) < 21:
        raise ValueError("Invalid MAP file: too short")
    sig = file_bytes[:5]
    vx, vy, w, h = struct.unpack('<IIII', file_bytes[5:21])
    
    offset = 21
    flags = bytearray(w * h)
    for i in range(w * h):
        ty, tx, g, a, t = struct.unpack('<BBIII', file_bytes[offset:offset+14])
        offset += 17
        flag = 0
        if g != 0:
            flag |= 1  # Ground blocked (rock/water/impassable)
        if t != 0:
            flag |= 2  # Turret blocked (no turrets allowed)
        flags[i] = flag
        
    return {
        "signature": sig.decode('latin-1'),
        "view": {"x": vx, "y": vy},
        "width": w,
        "height": h,
        "dimensions": {"width": w, "height": h},
        "tile_count": w * h,
        "tile_flags_hex": flags.hex()
    }

def serialize_map(w: int, h: int, view_x: int, view_y: int, tiles: list) -> bytes:
    out = bytearray()
    out.extend(b'\x04VER7')
    out.extend(struct.pack('<IIII', view_x, view_y, w, h))
    for i, t in enumerate(tiles):
        x = i % w
        y = i // w
        ty = y & 0xFF
        tx = x & 0xFF
        if isinstance(t, (tuple, list)):
            g, a, tur = t[0], t[1], t[2]
        elif isinstance(t, dict):
            g = t.get("ground", 0)
            a = t.get("air", 0)
            tur = t.get("turret", 0)
        else:
            g = 0 if (t & 1) == 0 else 16777213
            a = 0
            tur = 0 if (t & 2) == 0 else 65536
        out.extend(struct.pack('<BBIIIBBB', ty, tx, g, a, tur, 0, 0, 0))
    out.extend(b'\x00\x00\x00\x00\x00')
    return bytes(out)

MAP_HEADER_SIZE = 21
MAP_TILE_SIZE = 17
MAP_GROUND_BLOCKED = 16777213
MAP_TURRET_BLOCKED = 65536

def apply_tile_flags(map_bytes: bytes, tile_flags: list) -> bytes:
    """Patch Zone Painter flags (bit 0 = ground blocked, bit 1 = no turrets) into
    an existing .map. Only tiles whose flag actually changed are rewritten, so the
    original ground/turret values, the air values and all other bytes are kept."""
    w, h = struct.unpack('<II', map_bytes[13:21])
    if len(tile_flags) != w * h:
        raise ValueError(f"Tile flag count {len(tile_flags)} does not match map size {w}x{h}")
    out = bytearray(map_bytes)
    for i, new_flag in enumerate(tile_flags):
        base = MAP_HEADER_SIZE + i * MAP_TILE_SIZE
        g, a, t = struct.unpack('<III', out[base + 2:base + 14])
        if bool(new_flag & 1) != (g != 0):
            g = MAP_GROUND_BLOCKED if new_flag & 1 else 0
        if bool(new_flag & 2) != (t != 0):
            t = MAP_TURRET_BLOCKED if new_flag & 2 else 0
        struct.pack_into('<III', out, base + 2, g, a, t)
    return bytes(out)

# ==============================================================================
# SRF Converter (SRF <-> JPG)
# ==============================================================================

def locate_jpeg_sos(arr: bytes) -> int:
    for i in range(1, len(arr)):
        if arr[i-1] == 0xFF and arr[i] == 0xDB:
            return i - 1
    # Fallback search for other JPEG markers if DQT is structured differently
    for i in range(2, min(len(arr), 256)):
        if arr[i-1] == 0xFF and arr[i] in (0xDB, 0xC0, 0xC4, 0xE0, 0xEE):
            return i - 1
    return 2

def srf_to_jpg(srf_bytes: bytes) -> bytes:
    idx = locate_jpeg_sos(srf_bytes)
    return JPEG_HEADER + srf_bytes[idx:]

def jpg_to_srf(jpg_bytes: bytes) -> bytes:
    idx = locate_jpeg_sos(jpg_bytes)
    return SRF_HEADER + jpg_bytes[idx:]


# ==============================================================================
# Mission briefing texts (Data/Language/lang*.txt)
# ==============================================================================
# The language files are UTF-8 (with BOM) lists of strings separated by '@'.
# For campaign mission n (1..22) the briefing screen uses these entries (checked
# against the contents of M01, M02 and M09). Entries 32..53 ("OBLAST : xx
# OBTÍŽNOST : y z 10") are in a different order and are not edited.
BRIEFING_FIELDS = {
    "territory": 54,   # "Souřadnice: X8A   Území: Kanada" (the mission's name line)
    "text": 76,        # briefing text
    "objective": 98,   # "Cíl mise: ..."
}
BRIEFING_MISSIONS = 22
# Order of lang.dat's language index (as listed in the options menu)
LANGUAGE_FILES = ["langEN.txt", "langSK.txt", "langCZ.txt", "langPL.txt",
                  "langHU.txt", "langRU.txt", "langCS.txt", "langCT.txt"]


def _lang_entries(lang_bytes: bytes):
    bom = lang_bytes.startswith(b"\xef\xbb\xbf")
    return bom, (lang_bytes[3:] if bom else lang_bytes).split(b"@")


def read_briefing(lang_bytes: bytes, mission: int) -> Dict[str, str]:
    _, parts = _lang_entries(lang_bytes)
    out = {}
    for key, base in BRIEFING_FIELDS.items():
        idx = base + mission
        out[key] = parts[idx].decode("utf-8", "replace") if idx < len(parts) else ""
    return out


def patch_briefing(lang_bytes: bytes, mission: int, fields: Dict[str, str]) -> bytes:
    """Replace the briefing entries of one mission; every other byte is kept."""
    if not 1 <= mission <= BRIEFING_MISSIONS:
        raise ValueError(f"Mission {mission} has no briefing entries (1..{BRIEFING_MISSIONS})")
    bom, parts = _lang_entries(lang_bytes)
    for key, base in BRIEFING_FIELDS.items():
        if key in fields and fields[key] is not None:
            text = str(fields[key]).replace("@", " ").replace("\r", " ").replace("\n", " ").strip()
            parts[base + mission] = text.encode("utf-8")
    return (b"\xef\xbb\xbf" if bom else b"") + b"@".join(parts)

def copy_briefing(dst_bytes: bytes, src_bytes: bytes, src_mission: int, dst_mission: int) -> bytes:
    """Copy one mission's briefing entries byte-for-byte (e.g. back from a *.orig)."""
    bom, dst = _lang_entries(dst_bytes)
    _, src = _lang_entries(src_bytes)
    for base in BRIEFING_FIELDS.values():
        dst[base + dst_mission] = src[base + src_mission]
    return (b"\xef\xbb\xbf" if bom else b"") + b"@".join(dst)

# ==============================================================================
# High-Level CLI Actions
# ==============================================================================

def export_level(level_base_path: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    base_name = os.path.basename(level_base_path)
    
    edt_path = level_base_path + ".edt"
    map_path = level_base_path + ".map"
    srf_path = level_base_path + ".srf"
    
    # 1. Export EDT
    if os.path.exists(edt_path):
        print(f"Reading EDT: {edt_path}")
        with open(edt_path, 'rb') as f:
            edt_bytes = f.read()
        edt_data = parse_edt(edt_bytes)
        json_path = os.path.join(out_dir, f"{base_name}_edt.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(edt_data, f, indent=2, ensure_ascii=False)
        print(f"-> Saved {json_path} (Buildings: {len(edt_data['buildings'])}, Units: {len(edt_data['units'])})")
    else:
        print(f"EDT file not found: {edt_path}")
        
    # 2. Export MAP info
    if os.path.exists(map_path):
        print(f"Reading MAP: {map_path}")
        with open(map_path, 'rb') as f:
            map_bytes = f.read()
        map_info = parse_map(map_bytes)
        map_json_path = os.path.join(out_dir, f"{base_name}_map.json")
        with open(map_json_path, 'w', encoding='utf-8') as f:
            json.dump(map_info, f, indent=2)
        print(f"-> Saved {map_json_path} ({map_info['dimensions']['width']}x{map_info['dimensions']['height']})")
        
    # 3. Export SRF to standard JPEG
    if os.path.exists(srf_path):
        print(f"Reading SRF: {srf_path}")
        with open(srf_path, 'rb') as f:
            srf_bytes = f.read()
        jpg_bytes = srf_to_jpg(srf_bytes)
        jpg_out_path = os.path.join(out_dir, f"{base_name}.jpg")
        with open(jpg_out_path, 'wb') as f:
            f.write(jpg_bytes)
        print(f"-> Saved standard JPEG: {jpg_out_path}")

def build_level(json_path: str, out_edt_path: str):
    print(f"Compiling JSON: {json_path}")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    edt_bytes = serialize_edt(data)
    with open(out_edt_path, 'wb') as f:
        f.write(edt_bytes)
    print(f"-> Built EDT ({len(edt_bytes)} bytes): {out_edt_path}")

def install_level(json_path: str, game_levels_dir: str, target_name: str = None, backup: bool = True):
    if not target_name:
        base = os.path.basename(json_path).replace("_edt.json", "").replace(".json", "")
        target_name = base
        
    target_edt = os.path.join(game_levels_dir, f"{target_name}.edt")
    orig_backup = os.path.join(game_levels_dir, f"{target_name}.edt.orig")
    
    if backup and os.path.exists(target_edt) and not os.path.exists(orig_backup):
        import shutil
        shutil.copyfile(target_edt, orig_backup)
        print(f"Created permanent original backup: {orig_backup}")
        
    build_level(json_path, target_edt)
    print(f"-> Successfully installed modified {target_name}.edt into {game_levels_dir}!")

def restore_level(game_levels_dir: str, target_name: str):
    import shutil
    target_edt = os.path.join(game_levels_dir, f"{target_name}.edt")
    orig_backup = os.path.join(game_levels_dir, f"{target_name}.edt.orig")
    if os.path.exists(orig_backup):
        shutil.copyfile(orig_backup, target_edt)
        print(f"Restored original {target_name}.edt from backup!")
    else:
        print(f"No backup found at {orig_backup}")

def generate_unlocked_player_cfg(is_warmonger: bool = False, unlock_all: bool = True) -> bytes:
    """
    Generates a valid player.cfg (or player2.cfg for Warmonger) with all missions unlocked.
    Checksum sum mod 256 is exactly 0xac.
    """
    import random
    header = b'\x01\x00\x6c\x1d'
    noise1_len = 2000 if is_warmonger else 79
    noise1 = bytes(random.randint(0, 255) for _ in range(noise1_len))
    
    # 21-byte checksum block where sum(chk) & 0xff == 0xac
    chk_rand = [random.randint(0, 255) for _ in range(20)]
    last_byte = (0xac - (sum(chk_rand) & 0xff)) & 0xff
    chk = bytes(chk_rand + [last_byte])
    
    # 50 mission statuses: 1 = completed (unlocked and selectable from map)
    level_bytes = bytearray()
    for i in range(50):
        status = 1 if unlock_all else (1 if i == 0 else 0)
        if is_warmonger:
            val = 0x0f if status == 1 else (0x21 if status == 2 else 0x15)
        else:
            val = 0x2d if status == 1 else (0x4c if status == 2 else 0x17)
        enc = (val + i * 0x86) & 0xff
        rnd = random.randint(0, 255)
        level_bytes.append(enc)
        level_bytes.append(rnd)
        
    noise2 = bytes(random.randint(0, 255) for _ in range(113))
    return header + noise1 + chk + bytes(level_bytes) + noise2

# Mission status bytes in player.cfg (index i = mission Mi, 0 = tutorial). Values
# read from real save files: 0x2d completed, 0x4c available (next to play), 0x17 locked.
PROGRESS_STATUS = {"done": (0x2d, 0x0f), "open": (0x4c, 0x21), "locked": (0x17, 0x15)}
PROGRESS_LOCK_FLAG = "postup_zamcen.txt"


# Base game unlock order, read from the exe (code at file offset 0x559a0): a new
# campaign starts with M01, M02 and M09 open; every won mission opens the first
# still-locked mission of UNLOCK_ORDER, and M22 opens once M01-M21 are all won.
START_OPEN = (1, 2, 9)
UNLOCK_ORDER = (6, 4, 7, 3, 10, 11, 12, 13, 14, 15, 5, 16, 17, 18, 19, 8, 20, 21)
PLAY_ORDER = START_OPEN + UNLOCK_ORDER + (22,)


def generate_locked_player_cfg(is_warmonger: bool = False, open_missions=None) -> bytes:
    """player.cfg of a fresh campaign: the missions in `open_missions` available
    (M01, M02 and M09 in the base game, as in a new game), the rest locked."""
    if open_missions is None:
        open_missions = (1,) if is_warmonger else START_OPEN
    data = bytearray(generate_unlocked_player_cfg(is_warmonger=is_warmonger, unlock_all=True))
    base = 4 + (2000 if is_warmonger else 79) + 21
    col = 1 if is_warmonger else 0
    for i in range(50):
        st = "open" if i in open_missions else "locked"
        data[base + 2 * i] = (PROGRESS_STATUS[st][col] + i * 0x86) & 0xff
    return bytes(data)


def read_player_progress(cfg_bytes: bytes, is_warmonger: bool = False) -> List[str]:
    base = 4 + (2000 if is_warmonger else 79) + 21
    col = 1 if is_warmonger else 0
    names = {v[col]: k for k, v in PROGRESS_STATUS.items()}
    return [names.get((cfg_bytes[base + 2 * i] - i * 0x86) & 0xff, "?") for i in range(50)]


def lock_campaign_progress(savegame_dir: str, is_warmonger: bool = False) -> str:
    """Start the campaign over with only mission 1 open. The previous player.cfg is
    kept as player.cfg.pred_kampani (once) and a flag file tells the launchers not to
    unlock everything again."""
    import shutil
    cfg_name = "player2.cfg" if is_warmonger else "player.cfg"
    os.makedirs(savegame_dir, exist_ok=True)
    target = os.path.join(savegame_dir, cfg_name)
    keep = target + ".pred_kampani"
    if os.path.exists(target) and not os.path.exists(keep):
        shutil.copyfile(target, keep)
    with open(target, "wb") as f:
        f.write(generate_locked_player_cfg(is_warmonger))
    with open(os.path.join(savegame_dir, PROGRESS_LOCK_FLAG), "w", encoding="utf-8") as f:
        f.write("Postup kampane je zamceny editorem (mise se odemykaji postupne).\n"
                "Smazanim tohoto souboru nebo tlacitkem Odemknout mise v editoru se zamek zrusi.\n")
    return target


def progress_locked(savegame_dir: str) -> bool:
    return bool(savegame_dir) and os.path.exists(os.path.join(savegame_dir, PROGRESS_LOCK_FLAG))


def clear_progress_lock(savegame_dir: str):
    f = os.path.join(savegame_dir or "", PROGRESS_LOCK_FLAG)
    if savegame_dir and os.path.exists(f):
        os.remove(f)


def unlock_all_campaign_missions(savegame_dir: str, is_warmonger: bool = False) -> str:
    """
    Safely unlocks all campaign missions by writing a verified unlocked player.cfg/player2.cfg.
    Also creates player_unlocked.cfg as an offline fallback template.
    """
    import shutil
    cfg_name = "player2.cfg" if is_warmonger else "player.cfg"
    unlocked_template = "player2_unlocked.cfg" if is_warmonger else "player_unlocked.cfg"
    
    os.makedirs(savegame_dir, exist_ok=True)
    target_path = os.path.join(savegame_dir, cfg_name)
    backup_path = os.path.join(savegame_dir, f"{cfg_name}.bak")
    template_path = os.path.join(savegame_dir, unlocked_template)
    
    # Backup original once
    if os.path.exists(target_path) and not os.path.exists(backup_path):
        try:
            shutil.copyfile(target_path, backup_path)
        except Exception as e:
            print(f"Warning: could not backup player.cfg: {e}")
        
    data = generate_unlocked_player_cfg(is_warmonger=is_warmonger, unlock_all=True)
    with open(target_path, "wb") as f:
        f.write(data)
    with open(template_path, "wb") as f:
        f.write(data)
    return target_path

# Building footprints in tiles (width, height)
# In State of War engine:
# Turrets: 1x1 tiles (32x32 px)
# Light factories, Radar, Mine, Research Lab, Air Fan: 3x3 tiles (96x96 px)
# Headquarters, Medium Factory, Heavy Factory, Bot Factory: 4x4 tiles (128x128 px)
BUILDING_FOOTPRINTS: Dict[int, Tuple[int, int]] = {
    25: (1, 1), # DEFENCE_TOWER
    26: (1, 1), # ANTIAIR_TOWER
    27: (1, 1), # ION_CANNON
    28: (1, 1), # LED_TOWER
    29: (1, 1), # CLUSTER_TOWER

    100: (4, 4), # HEADQUATER
    102: (4, 4), # MEDIUM_FACTORY
    103: (4, 4), # HEAVY_FACTORY
    108: (4, 4), # BOT_FACTORY

    101: (3, 3), # LIGHT_FACTORY
    104: (3, 3), # RADAR
    105: (3, 3), # MINE
    106: (3, 3), # RESEARCH_STATION
    107: (3, 3), # AIR_FAN
}

# Values every original mission uses for an undamaged building. In the record,
# "health" is a percentage (100 = intact) and "max_health" holds the hit points
# for that percentage (all large buildings 13536, half-damaged ones 6768).
BUILDING_FULL_HP: Dict[int, int] = {
    25: 900,    # TURRET_DEFENCE
    26: 1250,   # TURRET_ANTIAIR
    27: 1540,   # TURRET_ION
    28: 2100,   # TURRET_LED
    29: 2600,   # TURRET_CLUSTER
}
LARGE_BUILDING_FULL_HP = 13536

# Production slots of non-factory buildings, as in the original missions: one
# entry per building level (a mine yields GOLD_1 at level 1, GOLD_2 at level 2...).
DEFAULT_BUILDING_PRODUCTION: Dict[int, List[str]] = {
    104: ["FIGHTER"],                                  # RADAR
    105: ["GOLD_1", "GOLD_2", "GOLD_3"],               # MINE
    106: ["RESEARCH_1", "RESEARCH_2"],                 # RESEARCH_STATION
    107: ["POWER_1", "POWER_2"],                       # FAN
}

def building_full_hp(type_id: int) -> int:
    return BUILDING_FULL_HP.get(type_id, LARGE_BUILDING_FULL_HP)

def make_building(type_name: str, owner: str, x: int, y: int, level: int = 1,
                  production: List[str] = None, upgrades: List[int] = None,
                  health: int = 100) -> Dict[str, Any]:
    """A building record shaped like the ones in the original missions."""
    tid = get_unit_type_value(type_name)
    if production is None:
        production = list(DEFAULT_BUILDING_PRODUCTION.get(tid, []))
    if upgrades is None:
        upgrades = []
    return {
        "type": get_unit_type_name(tid),
        "type_id": tid,
        "owner": owner,
        "x": x,
        "y": y,
        "level": level,
        "health": health,
        "max_health": building_full_hp(tid) * health // 100,
        # Every HQ in the original campaign has this flag set
        "satellite": tid == UnitType.HEADQUATER,
        "production": production,
        "upgrades": upgrades,
    }

def get_building_footprint(type_id_or_name: Any) -> Tuple[int, int]:
    tid = None
    if isinstance(type_id_or_name, int):
        tid = type_id_or_name
    elif isinstance(type_id_or_name, str):
        try:
            tid = int(type_id_or_name)
        except ValueError:
            tid = get_unit_type_value(type_id_or_name)
    if tid is not None and tid in BUILDING_FOOTPRINTS:
        return BUILDING_FOOTPRINTS[tid]
    name = str(type_id_or_name).upper()
    if any(k in name for k in ["HEADQUATER", "MEDIUM", "HEAVY", "BOT"]):
        return (4, 4)
    if any(k in name for k in ["LIGHT", "RADAR", "MINE", "RESEARCH", "FAN"]):
        return (3, 3)
    return (1, 1)

def validate_level(edt_data: Dict[str, Any], map_data: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    """
    Comprehensive sanity checks to identify any issue that would break or unbalance the mission.
    Checks:
      - Player Headquarters presence (critical game-over preventer)
      - PVT Disk (Advancer) vs Headquarters ratio per owner (each PVT requires 1 HQ for respawn)
      - Overlapping buildings (prevents engine crashes)
      - Buildings on invalid/blocked terrain (water/rocks/turret-forbidden zones)
      - Units out of bounds or inside impassable water/cliffs
      - Basic economy/factory existence
    """
    issues = []
    buildings = edt_data.get("buildings", [])
    units = edt_data.get("units", [])
    
    map_w = 64
    map_h = 64
    tile_flags = None
    if map_data:
        map_w = map_data.get("width", 64)
        map_h = map_data.get("height", 64)
        flags_hex = map_data.get("tile_flags_hex", "")
        if flags_hex and len(flags_hex) >= map_w * map_h * 2:
            try:
                tile_flags = bytes.fromhex(flags_hex)
            except Exception:
                tile_flags = None

    def get_b_type(b):
        return b.get("type") or b.get("type_name") or get_unit_type_name(b.get("type_id", 0))

    def get_u_type(u):
        return u.get("type") or u.get("type_name") or get_unit_type_name(u.get("type_id", 0))

    # 1. Player HQ count
    player_hqs = [b for b in buildings if (b.get("type_id") == 100 or get_b_type(b) == "HEADQUATER") and b.get("owner") == "player"]
    if len(player_hqs) == 0:
        issues.append({
            "severity": "error",
            "code": "NO_PLAYER_HQ",
            "message_cs": "Hráč nemá žádné velitelství (HQ)! Mise okamžitě skončí prohrou nebo pádem hry.",
            "message_en": "Player has no Headquarters (HQ)! The mission will immediately end in defeat or crash.",
            "entity_type": "player"
        })

    # 2. PVT Disks vs Headquarters per team (State of War Respawn Rule)
    for owner in ["player", "enemy"]:
        owner_disks = [u for u in units if (u.get("type_id") == 40 or get_u_type(u) == "DISK") and u.get("owner") == owner]
        owner_hqs = [b for b in buildings if (b.get("type_id") == 100 or get_b_type(b) == "HEADQUATER") and b.get("owner") == owner]
        num_d = len(owner_disks)
        num_h = len(owner_hqs)
        
        if num_d > num_h:
            owner_label_cs = "Hráč" if owner == "player" else "Nepřítel"
            owner_label_en = "Player" if owner == "player" else "Enemy"
            issues.append({
                "severity": "error",
                "code": "PVT_HQ_MISMATCH",
                "owner": owner,
                "disks": num_d,
                "hqs": num_h,
                "message_cs": f"Tým {owner_label_cs} má {num_d} PVT disků, ale pouze {num_h} velitelství (HQ)! Každé PVT musí mít své velitelství pro respawn po zničení.",
                "message_en": f"Team {owner_label_en} has {num_d} PVT disks, but only {num_h} Headquarters! Each PVT requires its own HQ to respawn after destruction.",
                "entity_type": "unit"
            })

    # 3. Overlapping buildings (Building coordinates are in TILES, taking actual footprints into account)
    seen_tiles: Dict[Tuple[int, int], Tuple[Dict[str, Any], int]] = {}
    for idx, b in enumerate(buildings):
        tx = b.get("x", 0)
        ty = b.get("y", 0)
        b_name = get_b_type(b)
        bw, bh = get_building_footprint(b.get("type_id", b_name))
        
        has_overlap = False
        for dy in range(bh):
            for dx in range(bw):
                tile_pos = (tx + dx, ty + dy)
                if tile_pos in seen_tiles:
                    prev_b, prev_idx = seen_tiles[tile_pos]
                    if prev_idx != idx:
                        issues.append({
                            "severity": "error",
                            "code": "BUILDING_OVERLAP",
                            "message_cs": f"Překrývající se budovy na dlaždici [{tile_pos[0]}, {tile_pos[1]}]! ({b_name} [{bw}x{bh}] a {get_b_type(prev_b)}). To způsobuje kolizi a pád enginu.",
                            "message_en": f"Overlapping buildings at tile [{tile_pos[0]}, {tile_pos[1]}]! ({b_name} [{bw}x{bh}] and {get_b_type(prev_b)}). This causes collisions and engine crashes.",
                            "entity_type": "building",
                            "entity_index": idx,
                            "pos": {"x": tile_pos[0] * 32, "y": tile_pos[1] * 32, "tx": tile_pos[0], "ty": tile_pos[1]}
                        })
                        has_overlap = True
                        break
                else:
                    seen_tiles[tile_pos] = (b, idx)
            if has_overlap:
                break

    # 4. Buildings out of bounds & on forbidden terrain
    for idx, b in enumerate(buildings):
        tx = b.get("x", 0)
        ty = b.get("y", 0)
        type_id = b.get("type_id", 0)
        is_turret = (20 <= type_id <= 35) or ("TURRET" in str(get_b_type(b)))
        b_name = get_b_type(b)
        bw, bh = get_building_footprint(type_id or b_name)
        
        if tx < 0 or tx + bw > map_w or ty < 0 or ty + bh > map_h:
            issues.append({
                "severity": "error",
                "code": "BUILDING_OUT_OF_BOUNDS",
                "message_cs": f"Budova {b_name} [{bw}x{bh}] zasahuje mimo mapu [{tx}, {ty}]!",
                "message_en": f"Building {b_name} [{bw}x{bh}] extends outside map boundaries [{tx}, {ty}]!",
                "entity_type": "building",
                "entity_index": idx,
                "pos": {"x": tx * 32, "y": ty * 32, "tx": tx, "ty": ty}
            })
        elif tile_flags:
            blocked_tiles = []
            forbidden_turret_tiles = []
            for dy in range(bh):
                for dx in range(bw):
                    cx, cy = tx + dx, ty + dy
                    if 0 <= cx < map_w and 0 <= cy < map_h:
                        flag = tile_flags[cy * map_w + cx]
                        if flag & 1:
                            blocked_tiles.append((cx, cy))
                        if (flag & 2) and is_turret:
                            forbidden_turret_tiles.append((cx, cy))
            
            if blocked_tiles:
                sample = blocked_tiles[0]
                issues.append({
                    "severity": "error",
                    "code": "BUILDING_ON_WATER_OR_ROCK",
                    "message_cs": f"Budova {b_name} [{bw}x{bh}] zasahuje na neprůchodný terén / vodu na [{sample[0]}, {sample[1]}]!",
                    "message_en": f"Building {b_name} [{bw}x{bh}] is placed on impassable terrain or water at [{sample[0]}, {sample[1]}]!",
                    "entity_type": "building",
                    "entity_index": idx,
                    "pos": {"x": sample[0] * 32, "y": sample[1] * 32, "tx": sample[0], "ty": sample[1]}
                })
            if forbidden_turret_tiles:
                sample = forbidden_turret_tiles[0]
                issues.append({
                    "severity": "error",
                    "code": "TURRET_IN_FORBIDDEN_ZONE",
                    "message_cs": f"Věž {b_name} stojí v zóně zakázané pro stavbu věží na [{sample[0]}, {sample[1]}]!",
                    "message_en": f"Turret {b_name} is placed in a forbidden turret zone at [{sample[0]}, {sample[1]}]!",
                    "entity_type": "building",
                    "entity_index": idx,
                    "pos": {"x": sample[0] * 32, "y": sample[1] * 32, "tx": sample[0], "ty": sample[1]}
                })

    # 5. Units out of bounds & impassable water (Unit coordinates are in PIXELS)
    for idx, u in enumerate(units):
        ux = u.get("x", 0)
        uy = u.get("y", 0)
        tx = ux // 32
        ty = uy // 32
        type_id = u.get("type_id", 0)
        u_name = get_u_type(u)
        is_flying = (type_id == 40 or u_name == "DISK")
        
        if ux < 0 or ux >= map_w * 32 or uy < 0 or uy >= map_h * 32:
            issues.append({
                "severity": "error",
                "code": "UNIT_OUT_OF_BOUNDS",
                "message_cs": f"Jednotka {u_name} je mimo mapu [pixely {ux}, {uy}]!",
                "message_en": f"Unit {u_name} is outside map boundaries [pixels {ux}, {uy}]!",
                "entity_type": "unit",
                "entity_index": idx,
                "pos": {"x": ux, "y": uy, "tx": tx, "ty": ty}
            })
        elif tile_flags and not is_flying:
            if 0 <= tx < map_w and 0 <= ty < map_h:
                flag = tile_flags[ty * map_w + tx]
                if flag & 1:
                    issues.append({
                        "severity": "warning",
                        "code": "GROUND_UNIT_IN_WATER",
                        "message_cs": f"Pozemní jednotka {u_name} stojí v neprůchodné vodě/skále [{tx}, {ty}].",
                        "message_en": f"Ground unit {u_name} is stuck inside water/rock [{tx}, {ty}].",
                        "entity_type": "unit",
                        "entity_index": idx,
                        "pos": {"x": ux, "y": uy, "tx": tx, "ty": ty}
                    })

    # 6. Economic Balance Warnings
    goldmines = [b for b in buildings if b.get("type_id") == 105 or get_b_type(b) == "GOLD_MINE" or get_b_type(b) == "GOLDMINE"]
    if len(goldmines) == 0:
        issues.append({
            "severity": "warning",
            "code": "NO_GOLDMINES",
            "message_cs": "Na mapě není žádný zlatý důl (Goldmine). Hráči nebudou mít zdroj příjmů surovin.",
            "message_en": "No gold mine found on the map. Teams will not earn resource income.",
            "entity_type": "economy"
        })

    return issues

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python3 sow_toolkit.py export <level_path_without_ext> [out_dir]")
        print("  python3 sow_toolkit.py build <in_json> <out_edt>")
        print("  python3 sow_toolkit.py install <in_json> <game_levels_dir> [target_name]")
        print("  python3 sow_toolkit.py restore <game_levels_dir> <target_name>")
        print("  python3 sow_toolkit.py srf2jpg <in_srf> <out_jpg>")
        print("  python3 sow_toolkit.py jpg2srf <in_jpg> <out_srf>")
        sys.exit(1)
        
    cmd = sys.argv[1]
    if cmd == "export":
        level_base = sys.argv[2]
        out_dir = sys.argv[3] if len(sys.argv) > 3 else "./exported_levels"
        export_level(level_base, out_dir)
    elif cmd == "build":
        in_json = sys.argv[2]
        out_edt = sys.argv[3]
        build_level(in_json, out_edt)
    elif cmd == "install":
        in_json = sys.argv[2]
        game_levels = sys.argv[3]
        target = sys.argv[4] if len(sys.argv) > 4 else None
        install_level(in_json, game_levels, target)
    elif cmd == "restore":
        game_levels = sys.argv[2]
        target = sys.argv[3]
        restore_level(game_levels, target)
    elif cmd == "srf2jpg":
        with open(sys.argv[2], 'rb') as f:
            jpg = srf_to_jpg(f.read())
        with open(sys.argv[3], 'wb') as f:
            f.write(jpg)
        print(f"Saved JPG: {sys.argv[3]}")
    elif cmd == "jpg2srf":
        with open(sys.argv[2], 'rb') as f:
            srf = jpg_to_srf(f.read())
        with open(sys.argv[3], 'wb') as f:
            f.write(srf)
        print(f"Saved SRF: {sys.argv[3]}")
    elif cmd == "unlock":
        save_dir = sys.argv[2] if len(sys.argv) > 2 else "./Savegame"
        is_wm = "--warmonger" in sys.argv
        res = unlock_all_campaign_missions(save_dir, is_wm)
        print(f"All missions unlocked successfully: {res}")
    else:
        print(f"Unknown command: {cmd}")

if __name__ == "__main__":
    main()
