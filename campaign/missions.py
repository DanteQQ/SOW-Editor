"""Missions of the custom campaign "Nová fronta".

Every function builds one mission and returns the finished Mission (not yet
written). Slot sizes follow the original campaign (64x64 or 96x80), so the
in-game radar frame keeps its proportions.
"""
import math

from sowcamp import Mission, LAND, WATER, ROCK

# slot -> (width, height) of the original mission in that slot
SLOT_SIZE = {1: (64, 64), 2: (64, 64), 3: (96, 80), 4: (96, 80), 5: (96, 80), 6: (64, 64),
             7: (96, 80), 8: (96, 80), 9: (64, 64), 10: (96, 80), 11: (64, 64), 12: (64, 64),
             13: (96, 80), 14: (64, 64), 15: (96, 80), 16: (64, 64), 17: (96, 80), 18: (96, 80),
             19: (96, 80), 20: (64, 64), 21: (96, 80), 22: (96, 80)}


DIFFICULTY = {1: 1, 2: 2, 3: 3, 4: 3, 5: 4, 6: 4, 7: 5, 8: 5, 9: 5, 10: 6, 11: 6, 12: 6,
              13: 6, 14: 7, 15: 7, 16: 7, 17: 7, 18: 8, 19: 8, 20: 8, 21: 9, 22: 10}


def brief(coord, area, text, objective):
    return {"territory": f"Souřadnice: {coord}   Území: {area}",
            "text": " ".join(text.split()),
            "objective": "Cíl mise: " + objective}


AA_BLOCKS = [(2, 2), (2, 3), (3, 2)]


def campaign_rules(m, n):
    """Rules applied to every mission on top of its own layout:
    - missions 1-5: mines, factories and other producers have at most 2 levels;
    - anti-air turrets in tight 2x2 / 2x3 blocks around every enemy HQ;
    - satellite defence on enemy buildings around the HQ (on all of them later on)."""
    early = n <= 5
    for b in m.buildings:
        if early and b["type_id"] >= 100 and b["type"] != "HEADQUATER" and len(b["production"]) > 2:
            b["production"] = b["production"][:2]
            b["upgrades"] = b["upgrades"][:2]
        if early:
            b["level"] = min(b["level"], 2)
    blocks = 1 if n <= 3 else (2 if n <= 10 else 3)
    for i, (hx, hy) in enumerate(m.enemy_hqs):
        for j in range(blocks):
            w, h = AA_BLOCKS[(i + j) % len(AA_BLOCKS)]
            for size, r_max, pad in [((w, h), 12, 2), ((2, 2), 12, 2), ((w, h), 15, 1), ((2, 2), 15, 1)]:
                if m.turret_block("enemy", "aa", hx + 2, hy + 2, size[0], size[1], 3, r_max, pad):
                    break
            else:
                print(f"  {m.name}: no room for an anti-air block near the HQ at {hx},{hy}")
    radius = 16 if n < 10 else 999
    for b in m.buildings:
        if b["owner"] == "enemy" and b["type_id"] >= 100 and any(
                math.hypot(b["x"] - hx, b["y"] - hy) <= radius for hx, hy in m.enemy_hqs):
            b["satellite"] = True
    return m


def finish_brief(m, n):
    """Prefix the briefing with the difficulty, since the game's own difficulty line
    belongs to the original mission of the slot."""
    if m.briefing and not m.briefing["text"].startswith("Obtížnost"):
        m.briefing["text"] = f"Obtížnost {DIFFICULTY[n]} z 10. " + m.briefing["text"]
    return m


# ---------------------------------------------------------------------------
# 1  Předmostí (temperate, attack, 1/10)
# ---------------------------------------------------------------------------
def m01():
    m = Mission("K01_Predmosti", 64, 64, "temperate", 1101)
    # A stream from north to south-east with two crossings
    m.band([(30, 0), (28, 18), (36, 34), (40, 50), (52, 63)], 1.8, WATER)
    m.clear(29, 22, 2.6, no_turret=True)     # north crossing
    m.clear(40, 48, 2.6, no_turret=True)     # south crossing
    m.keep_clear += [(29, 22, 5), (40, 48, 5)]

    m.hq("player", 5, 51)
    m.bld("LIGHT_FACTORY", "player", 12, 46, production=["L_ARMOR", "L_ARTI"])
    m.bld("MINE", "player", 4, 44)
    m.squad("player", 16, 54, ["L_ARMOR"] * 3 + ["L_ARTI"] * 2 + ["L_ANTIAIR"])
    m.turrets("player", 10, 52, {"def": 2}, 3, 6, toward=(30, 30))

    m.hq("enemy", 53, 6)
    m.bld("LIGHT_FACTORY", "enemy", 46, 12, level=2, production=["L_ARMOR", "L_FLAME", "L_ARTI"])
    m.bld("LIGHT_FACTORY", "enemy", 52, 20, production=["L_ARMOR", "L_ARMOR"])
    m.bld("MINE", "enemy", 58, 13)
    m.turrets("enemy", 54, 8, {"def": 5}, 4, 9, toward=(30, 30))
    m.turrets("enemy", 54, 8, {"aa": 2}, 2, 5)
    m.squad("enemy", 44, 18, ["L_ARMOR", "L_ARMOR", "L_ARMOR", "L_FLAME", "L_ARTI"])
    m.squad("enemy", 46, 40, ["L_ARMOR", "L_ARMOR"])                    # forward patrol by the south ford
    m.turrets("enemy", 33, 20, {"def": 2}, 3, 5, toward=(20, 30))      # guard post at the north crossing
    m.turrets("enemy", 45, 46, {"def": 2}, 3, 5, toward=(30, 50))      # and at the south one

    m.bld("MINE", "neutral", 22, 36, production=["GOLD_1", "GOLD_2"])
    m.bld("MINE", "neutral", 8, 30, production=["GOLD_1", "GOLD_2"])

    m.outcrops(0.66)
    m.border()
    m.rules.update(credits=(1400, 1800), air_player={}, turrets_player=("def",),
                   turrets_enemy=("def", "aa"), disk_enemy=(8, True))
    m.briefing = brief("K1A", "Předmostí",
        """Vítejte ve velení. Nepřítel obsadil malé předmostí na severovýchodě a staví tam
        továrnu. Potok mezi námi lze přejít dvěma brody a oba hlídají věže.
        Obsaďte oba opuštěné doly svým PVT diskem, vyrobte pár tanků
        a dělostřelectva a předmostí zničte dřív, než nepřítel posílí. Nepřítel má dvě továrny
        a brzy zaútočí sám, postavte si u základny obranu.""",
        "Zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 2  Zelené údolí (temperate, capture, 2/10)
# ---------------------------------------------------------------------------
def m02():
    m = Mission("K02_Zelene_udoli", 64, 64, "temperate", 1202)
    # Long valley from SW to NE between two ridges
    m.band([(0, 20), (20, 24), (40, 10), (64, 2)], 4.0, ROCK, wobble=1.5)
    m.band([(0, 62), (24, 48), (44, 40), (64, 36)], 4.5, ROCK, wobble=1.5)
    m.blob(30, 30, 4, 3)                                  # rock in the middle of the valley
    m.path([(10, 30), (12, 20), (18, 8)], 2.2)             # side pass over the north ridge
    m.keep_clear += [(18, 8, 6)]

    m.hq("player", 4, 38)
    m.squad("player", 10, 40, ["L_ARMOR", "L_ARMOR", "L_FLAME", "L_FLAME"])
    m.turrets("player", 6, 40, {"def": 1}, 3, 6, toward=(30, 30))

    m.bld("MEDIUM_FACTORY", "neutral", 18, 32, production=["L_ARMOR", "L_ARTI", "L_SPEC"], upgrades=[1, 1, 1])
    m.bld("MINE", "neutral", 14, 4, production=["GOLD_1", "GOLD_2"])
    m.bld("MINE", "neutral", 38, 31, production=["GOLD_1", "GOLD_2"])
    m.bld("RESEARCH_STATION", "neutral", 26, 38, production=["RESEARCH_1", "RESEARCH_2"])
    m.bld("RADAR", "neutral", 44, 22, production=["FIGHTER"])

    m.hq("enemy", 55, 14)
    m.bld("LIGHT_FACTORY", "enemy", 48, 16, level=2, production=["L_ARMOR", "L_FLAME", "L_ANTIAIR"])
    m.turrets("enemy", 52, 18, {"def": 5, "aa": 2}, 4, 9, toward=(30, 30))
    m.squad("enemy", 44, 26, ["L_ARMOR", "L_ARMOR", "L_FLAME", "L_ANTIAIR"])
    m.turrets("enemy", 38, 30, {"def": 1}, 3, 5)

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(600, 800), turrets_player=("def", "aa"), turrets_enemy=("def", "aa"),
                   disk_player=(12, True), disk_enemy=(8, False))
    m.briefing = brief("E2B", "Zelené údolí",
        """Máte jen velitelství, čtyři stroje a PVT disk. V údolí stojí opuštěná střední
        továrna, dva doly, laboratoř a radar. Diskem je postupně obsaďte, továrna vám
        pak začne vyrábět tanky a laboratoř je vylepší. Na sever vede úzký průsmyk k bohatému dolu.
        Nepřítel sídlí na konci údolí na severovýchodě.""",
        "Obsaďte budovy v údolí, postavte armádu a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 4  Lesní val (temperate, defend 20 min, 3/10)
# ---------------------------------------------------------------------------
def m04():
    m = Mission("K04_Lesni_val", 96, 80, "temperate", 1404)
    # Player plateau in the middle-west, ringed by rock with two gates
    m.ring(22, 42, 13, 15, gaps=[(330, 360), (0, 20), (240, 268)])
    # Lakes split the approaches
    m.blob(52, 22, 8, 5, WATER)
    m.blob(58, 60, 9, 6, WATER)
    m.band([(70, 0), (66, 30), (72, 50), (68, 80)], 1.6, WATER)
    m.clear(66, 30, 2.6, no_turret=True)
    m.clear(71, 66, 2.6, no_turret=True)
    m.keep_clear += [(66, 30, 6), (71, 66, 6), (22, 42, 17)]

    m.hq("player", 17, 40)
    m.bld("MEDIUM_FACTORY", "player", 24, 34, production=["L_ARMOR", "L_ARTI"], upgrades=[1, 1])
    m.bld("MINE", "player", 14, 33)
    m.bld("RESEARCH_STATION", "player", 14, 47, production=["RESEARCH_1"])
    m.bld("RADAR", "player", 25, 47, production=["FIGHTER"])
    m.turrets("player", 36, 42, {"def": 3, "aa": 1}, 1, 4)
    m.turrets("player", 22, 28, {"def": 2, "aa": 1}, 1, 4)
    m.squad("player", 28, 42, ["L_ARMOR"] * 3 + ["L_ARTI"] * 3 + ["L_ANTIAIR"] * 2)

    # Two enemy camps send waves: north-east and south-east
    m.hq("enemy", 86, 6)
    m.bld("MEDIUM_FACTORY", "enemy", 80, 12, level=2, production=["L_ARMOR", "L_FLAME", "L_ARTI"], upgrades=[1, 1, 1])
    m.bld("LIGHT_FACTORY", "enemy", 86, 18, level=2, production=["L_ARMOR", "L_SPEC"])
    m.bld("RADAR", "enemy", 76, 4, production=["FIGHTER", "BOMBER"])
    m.turrets("enemy", 84, 10, {"ion": 3, "def": 4, "aa": 3}, 4, 10, toward=(50, 40))
    m.bld("MEDIUM_FACTORY", "enemy", 84, 64, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[1, 1])
    m.bld("LIGHT_FACTORY", "enemy", 78, 70, production=["L_ARMOR", "L_ANTIAIR"])
    m.turrets("enemy", 84, 68, {"def": 4, "aa": 2}, 4, 9, toward=(50, 40))
    m.squad("enemy", 62, 36, ["L_ARMOR", "L_ARMOR", "L_FLAME", "L_SPEC"])
    m.squad("enemy", 62, 72, ["L_ARMOR", "L_FLAME", "L_FLAME"])

    m.bld("MINE", "neutral", 44, 40, production=["GOLD_1", "GOLD_2"])
    m.bld("FAN", "neutral", 8, 70, production=["POWER_1", "POWER_2"])

    m.outcrops(0.63)
    m.border()
    m.rules.update(credits=(3500, 6000), time=(20, "victory"), air_enemy={"fighter": 2, "bomber": 1},
                   air_player={"fighter": 2}, turrets_player=("def", "aa", "ion"),
                   turrets_enemy=("def", "aa", "ion"), disk_enemy=(8, True))
    m.briefing = brief("P4C", "Lesní val",
        """Naše základna na zalesněné plošině je jediné, co zbylo z obranné linie.
        Nepřítel se chystá zaútočit ze dvou táborů, ze severovýchodu i z jihovýchodu,
        a má převahu. Plošinu chrání skalní val se třemi průchody. Postavte v nich
        věže, opravujte je PVT diskem a vydržte, než dorazí hlavní armáda.""",
        "Udržte základnu 20 minut.")
    return m


# ---------------------------------------------------------------------------
# 5  Jezerní ostrov (temperate, air assault, 4/10)
# ---------------------------------------------------------------------------
def m05():
    m = Mission("K05_Jezerni_ostrov", 96, 80, "temperate", 1505)
    m.blob(62, 30, 26, 22, WATER, rough=3)                 # big lake
    m.blob(66, 28, 11, 9, LAND, rough=2)                   # the island
    m.blob(60, 22, 3, 2, ROCK)
    m.keep_clear += [(66, 28, 13)]

    m.hq("player", 8, 62)
    m.bld("MEDIUM_FACTORY", "player", 16, 56, production=["L_ARMOR", "L_ANTIAIR"], upgrades=[1, 1])
    m.bld("RADAR", "player", 6, 52, production=["BOMBER", "CARRIER"])
    m.bld("RADAR", "player", 18, 66, production=["FIGHTER"])
    m.bld("MINE", "player", 26, 68)
    m.squad("player", 22, 60, ["L_ARMOR"] * 3 + ["L_ANTIAIR"] * 2 + ["L_ARTI"] * 2)

    # Island fortress, reachable only by air
    m.hq("enemy", 64, 26)
    m.air_only.add((64, 26))
    m.bld("RADAR", "enemy", 70, 32, production=["FIGHTER"])
    m.air_only.add((70, 32))
    m.turrets("enemy", 66, 28, {"aa": 8, "ion": 2}, 3, 9)
    m.squad("enemy", 61, 31, ["L_ARMOR", "L_ANTIAIR", "L_ANTIAIR"], r_max=3)
    # Shore base with the factories
    m.bld("MEDIUM_FACTORY", "enemy", 86, 64, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[1, 1])
    m.bld("MINE", "enemy", 88, 72)
    m.turrets("enemy", 86, 66, {"def": 4, "aa": 2, "ion": 1}, 4, 9, toward=(40, 70))
    m.squad("enemy", 76, 66, ["L_ARMOR", "L_ARMOR", "L_FLAME"])

    m.bld("MINE", "neutral", 36, 58, production=["GOLD_1", "GOLD_2"])
    m.bld("RESEARCH_STATION", "neutral", 12, 18, production=["RESEARCH_1", "RESEARCH_2"])
    m.bld("RADAR", "neutral", 30, 8, production=["TRIPLER"])

    m.outcrops(0.64)
    m.border()
    m.rules.update(credits=(3000, 2500), air_player={"bomber": 2, "carrier": 1, "fighter": 2},
                   air_enemy={"fighter": 2}, turrets_player=("def", "aa"),
                   turrets_enemy=("def", "aa", "ion"), disk_enemy=(8, True))
    m.briefing = brief("L5D", "Jezerní ostrov",
        """Velitelství nepřítele stojí na ostrově uprostřed jezera, kam se pozemní
        jednotky nedostanou. Ostrov hlídá hustá protivzdušná obrana. Nejprve
        stíhačkami a bombardéry oslabte protiletadlové věže, pak nosičem přeneste
        tanky na ostrov. Na severu stojí opuštěný radar, který umí vyrábět triplery.
        Pozor na továrnu nepřítele na jihovýchodním břehu.""",
        "Zničte velitelství na ostrově.")
    return m


# ---------------------------------------------------------------------------
# 6  Písečná brána (desert, canyon attack, 4/10)
# ---------------------------------------------------------------------------
def m06():
    m = Mission("K06_Pisecna_brana", 64, 64, "desert", 1606)
    m.rect(1, 1, 62, 62, ROCK)
    # Two canyons from the player's camp (SW) to the enemy's (NE), joined in the middle
    m.path([(8, 56), (10, 40), (20, 26), (34, 20), (52, 10)], 3.4)
    m.path([(8, 56), (26, 54), (40, 44), (48, 30), (52, 10)], 3.4)
    m.path([(20, 26), (32, 36), (40, 44)], 2.4)
    m.blob(9, 54, 9, 8, LAND)       # player camp
    m.blob(52, 10, 9, 8, LAND)      # enemy town
    m.blob(32, 36, 4, 4, LAND)      # oasis crossroads
    m.blob(32, 36, 1.5, 1.5, WATER, rough=0.5)

    m.hq("player", 4, 54)
    m.bld("MEDIUM_FACTORY", "player", 10, 47, production=["L_ARMOR", "L_FLAME", "L_ARTI"], upgrades=[1, 1, 1])
    m.bld("MINE", "player", 11, 57)
    m.squad("player", 16, 52, ["L_ARMOR"] * 3 + ["L_FLAME"] * 2 + ["L_ARTI"] * 2 + ["L_ANTIAIR"])

    m.hq("enemy", 52, 6)
    m.bld("MEDIUM_FACTORY", "enemy", 46, 8, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
    m.bld("MINE", "enemy", 57, 12)
    m.bld("FAN", "enemy", 50, 14, production=["POWER_1"])
    m.turrets("enemy", 50, 12, {"ion": 2, "def": 4, "aa": 2}, 3, 8)
    # Canyon checkpoints
    m.turrets("enemy", 26, 23, {"def": 2}, 1, 3)
    m.turrets("enemy", 44, 38, {"def": 1, "ion": 1}, 1, 3)
    m.squad("enemy", 44, 26, ["L_ARMOR", "L_ARMOR", "L_FLAME", "L_SPEC"], r_max=3)

    m.bld("MINE", "neutral", 30, 34, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.bld("RESEARCH_STATION", "neutral", 23, 51, production=["RESEARCH_1"])

    m.border()
    m.rules.update(credits=(2500, 2500), turrets_player=("def", "aa", "ion"),
                   turrets_enemy=("def", "aa", "ion"), disk_enemy=(8, True))
    m.briefing = brief("N1B", "Písečná brána",
        """Vstupujeme do pouště. Do nepřátelského města na severovýchodě vedou jen
        dva kaňony, které se potkávají u malé oázy s bohatým dolem. Obě cesty hlídají
        věže a nepřítel poprvé nasazuje iontová děla. Obsaďte oázu, dobře si
        rozmyslete, kterým kaňonem vést hlavní útok, a dělostřelectvem ničte věže
        z dálky.""",
        "Zničte nepřátelské velitelství.")
    return m


