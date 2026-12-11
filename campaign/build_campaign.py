#!/usr/bin/env python3
"""Builds the custom campaign "Nová fronta" into custom_levels/ and registers it
as a map set (custom_levels/map_sets.json).

    python campaign/build_campaign.py            # all missions
    python campaign/build_campaign.py 1 4 6      # only some
    python campaign/build_campaign.py --preview  # also write <name>_nahled.jpg with entities
"""
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sowcamp import OUT_DIR, T          # noqa: E402
from missions import finish_brief, campaign_rules   # noqa: E402
from missions_late import all_missions        # noqa: E402

MISSIONS = all_missions()

SET_ID = "nova_fronta"
# The game opens missions in its own order (sow_toolkit.PLAY_ORDER), not by slot
# number. Mission n of the campaign (n = difficulty rank) goes to the slot the game
# opens at about that point, keeping the slot's map size (64x64 or 96x80) so the
# radar frame fits. M01, M02 and M09 are open from the start.
SLOT_OF = {1: 1, 2: 2, 6: 9, 9: 6, 3: 4, 4: 7, 5: 3, 7: 10, 11: 11, 12: 12, 8: 13, 14: 14,
           10: 15, 13: 5, 16: 16, 15: 17, 17: 18, 18: 19, 19: 8, 20: 20, 21: 21, 22: 22}
# Slots that use an existing custom map instead of one built here
EXTRA_SLOTS = {3: "custom:Tri_Brody"}


def preview(name):
    from PIL import Image, ImageDraw
    with open(os.path.join(OUT_DIR, name + ".srf"), "rb") as f:
        im = Image.open(io.BytesIO(T.srf_to_jpg(f.read()))).convert("RGB")
    with open(os.path.join(OUT_DIR, name + ".edt"), "rb") as f:
        d = T.parse_edt(f.read())
    dr = ImageDraw.Draw(im)
    col = {"player": (40, 110, 255), "enemy": (230, 40, 40), "neutral": (250, 250, 250)}
    for b in d["buildings"]:
        w, h = T.get_building_footprint(b["type_id"])
        dr.rectangle([b["x"] * 32, b["y"] * 32, (b["x"] + w) * 32 - 1, (b["y"] + h) * 32 - 1],
                     outline=col[b["owner"]], width=4 if w > 1 else 3)
    for u in d["units"]:
        dr.ellipse([u["x"] - 9, u["y"] - 9, u["x"] + 9, u["y"] + 9], fill=col[u["owner"]], outline="black")
    im = im.resize((im.width // 4, im.height // 4))
    im.save(os.path.join(OUT_DIR, name + "_nahled.jpg"), quality=88)
    return im


def register_set(names):
    path = os.path.join(OUT_DIR, "map_sets.json")
    with open(path, encoding="utf-8") as f:
        sets = json.load(f)
    refs = {n: f"custom:{nm}" for n, nm in names.items()}
    for n, ref in EXTRA_SLOTS.items():
        if os.path.exists(os.path.join(OUT_DIR, ref.split(":", 1)[1] + ".edt")):
            refs[n] = ref
    slots = {f"M{n:02d}": f"M{n:02d}" for n in range(1, 23)}
    for n, ref in refs.items():
        slots[f"M{SLOT_OF[n]:02d}"] = ref
    entry = {
        "id": SET_ID,
        "name_cs": "Nová fronta (vlastní kampaň)",
        "name_en": "New Front (custom campaign)",
        "description_cs": "Vlastní kampaň se stoupající obtížností: mírné pásmo, poušť, sníh a sopky. "
                          "Sloty bez nové mise mají původní mise.",
        "description_en": "Custom campaign with rising difficulty. Slots without a new mission keep the originals.",
        "slots": slots,
        "lock_progress": True,
    }
    sets = [s for s in sets if s.get("id") != SET_ID] + [entry]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sets, f, indent=2, ensure_ascii=False)


def main(argv):
    want_preview = "--preview" in argv
    nums = [int(a) for a in argv if a.isdigit()] or sorted(MISSIONS)
    built = {}
    for n in nums:
        t0 = time.time()
        m = campaign_rules(finish_brief(MISSIONS[n](), n), n)
        rep = m.finish(mission_number=n)
        built[n] = m.name
        print(f"M{n:02d} {rep['name']}: {rep['size']} blocked {rep['blocked']:.0%}, "
              f"buildings {rep['buildings']} (enemy turrets {rep['enemy_turrets']}), units {rep['units']}, "
              f"HQ paths {rep['hq_paths']}, issues {rep['issues'] or 'none'} [{time.time() - t0:.0f}s]")
        if want_preview:
            preview(m.name)
    all_names = {n: MISSIONS[n]().name for n in MISSIONS} if len(nums) < len(MISSIONS) else built
    register_set(all_names)


if __name__ == "__main__":
    main(sys.argv[1:])
