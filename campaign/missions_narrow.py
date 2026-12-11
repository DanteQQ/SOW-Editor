"""Missions with a single way in (serpentine, one bridge, one road), replacing
the earlier, more open versions of slots 11, 17 and 20."""
from sowcamp import Mission, LAND, WATER, ROCK
from missions import brief


# ---------------------------------------------------------------------------
# 11  Horská serpentina (snow, one switchback road up the mountain, 6/10)
# ---------------------------------------------------------------------------
def m11():
    m = Mission("K11_Horska_serpentina", 64, 64, "snow", 2111)
    m.rect(1, 1, 62, 62, ROCK)
    # the valley (player) and the summit plateau (enemy)
    m.blob(13, 54, 11, 7, LAND, rough=1)
    m.blob(46, 9, 14, 6, LAND, rough=1)
    # switchbacks: every leg runs across the mountain, turns are small ledges
    road = [(16, 48), (54, 45), (55, 38), (9, 35), (8, 28), (54, 25), (55, 19), (44, 13)]
    m.path(road, 1.4)
    for x, y in [(54, 45), (55, 38), (9, 35), (8, 28), (54, 25), (55, 19)]:
        m.blob(x, y, 3.2, 3.2, LAND, rough=0.5)
    m.blob(31, 31, 4, 3, LAND, rough=0.5)    # ledge with the mine, halfway up

    m.hq("player", 6, 54)
    m.bld("MEDIUM_FACTORY", "player", 13, 54, level=2, production=["L_ARMOR", "L_ARTI", "L_FLAME"], upgrades=[1, 1, 1])
    m.bld("MINE", "player", 20, 56)
    m.bld("RADAR", "player", 4, 48, production=["BOMBER", "FIGHTER"])
    m.squad("player", 18, 52, ["M_ARMOR"] * 3 + ["M_ARTI"] * 3 + ["L_ANTIAIR"] * 2 + ["L_SPEC"])

    m.hq("enemy", 50, 5)
    m.bld("MEDIUM_FACTORY", "enemy", 40, 6, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
    m.bld("RADAR", "enemy", 56, 10, production=["FIGHTER", "BOMBER"])
    m.turrets("enemy", 48, 9, {"ion": 3, "led": 2, "aa": 3}, 3, 8)
    # a guard post on every second bend
    for x, y, spec in [(55, 38, {"def": 2}), (8, 28, {"def": 1, "ion": 1}), (55, 19, {"ion": 1, "led": 1})]:
        m.turrets("enemy", x, y, spec, 0, 3)
    m.squad("enemy", 44, 13, ["M_ARMOR", "L_ARMOR", "L_FLAME"], r_max=3)

    m.bld("MINE", "neutral", 30, 30, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.border()
    m.rules.update(credits=(3500, 4000), air_player={"bomber": 2, "fighter": 1}, air_enemy={"fighter": 2, "bomber": 1},
                   turrets_player=("def", "aa", "ion", "led"), turrets_enemy=("def", "aa", "ion", "led"),
                   disk_enemy=(10, True))
    m.briefing = brief("J9G", "Horská serpentina",
        """Nepřátelská základna stojí na vrcholu hory. Nahoru vede jediná úzká
        silnice v serpentinách a na zatáčkách jsou strážní věže. Postupujte zatáčku
        po zatáčce, dělostřelectvem ničte věže z dálky a bombardéry si pomozte tam,
        kam děla nedostřelí. V polovině cesty je na římse bohatý důl.""",
        "Vyjeďte serpentinou na vrchol a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 17  Lávová stezka (volcanic, one road across two lava streams, 7/10)
# ---------------------------------------------------------------------------
def m17():
    m = Mission("K17_Lavova_stezka", 96, 80, "volcanic", 2717)
    m.rect(1, 1, 94, 78, ROCK)
    for cx, cy, rx, ry in [(26, 30, 7, 5), (70, 62, 8, 5), (58, 8, 6, 4), (88, 46, 4, 6)]:
        m.blob(cx, cy, rx, ry, WATER, rough=2)          # lava pools in the rock
    m.blob(14, 66, 13, 10, LAND, rough=1)               # our camp
    m.blob(82, 13, 13, 10, LAND, rough=1)               # enemy base
    m.blob(48, 30, 7, 6, LAND, rough=1)                 # outpost halfway
    road = [(24, 62), (36, 66), (40, 50), (16, 44), (18, 22), (44, 16), (48, 30), (54, 44),
            (74, 46), (76, 28), (80, 20)]
    m.path(road, 1.5)
    # two lava streams the road has to cross on narrow fords
    m.band([(30, 40), (30, 58)], 1.3, WATER, wobble=0.3)
    m.band([(64, 36), (64, 56)], 1.3, WATER, wobble=0.3)
    m.path([(26, 47), (34, 48)], 1.1, no_turret=True)
    m.path([(60, 45), (68, 45)], 1.1, no_turret=True)
    m.keep_clear += [(30, 47, 4), (64, 45, 4)]
    m.blob(37, 52, 2.5, 2.5, LAND, rough=0.3)          # ledges for the ford guards
    m.blob(70, 47, 2.5, 2.5, LAND, rough=0.3)

    m.hq("player", 6, 66)
    m.bld("HEAVY_FACTORY", "player", 14, 60, level=1, production=["L_ARMOR", "L_ARTI"], upgrades=[2, 2])
    m.bld("MEDIUM_FACTORY", "player", 6, 58, level=2, production=["L_ANTIAIR", "L_SPEC"], upgrades=[1, 1])
    m.bld("MINE", "player", 16, 71)
    m.bld("RADAR", "player", 22, 68, production=["BOMBER", "FIGHTER"])
    m.squad("player", 20, 64, ["H_ARMOR"] * 2 + ["M_ARMOR"] * 4 + ["M_ARTI"] * 3 + ["M_ANTIAIR"] * 2)

    m.bld("MEDIUM_FACTORY", "enemy", 46, 28, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[1, 1])
    m.turrets("enemy", 48, 30, {"led": 2, "ion": 2, "aa": 1}, 3, 6)
    m.hq("enemy", 84, 8)
    m.bld("HEAVY_FACTORY", "enemy", 76, 10, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("HEAVY_FACTORY", "enemy", 86, 16, level=1, production=["L_ARTI", "L_ANTIAIR"], upgrades=[2, 2])
    m.bld("RADAR", "enemy", 74, 18, production=["BOMBER", "FIGHTER"])
    m.bld("MINE", "enemy", 90, 4)
    m.turrets("enemy", 82, 14, {"led": 4, "ion": 4, "aa": 5, "def": 3}, 5, 11)
    m.turrets("enemy", 76, 34, {"ion": 1, "led": 1}, 0, 3)      # guard post on the last climb
    m.turrets("enemy", 37, 52, {"def": 1, "ion": 1}, 0, 3)      # first ford
    m.turrets("enemy", 70, 47, {"ion": 1, "led": 1}, 0, 3)      # second ford
    m.squad("enemy", 52, 36, ["H_ARMOR", "M_ARMOR", "M_FLAME", "M_SPEC"], r_max=3)

    m.bld("MINE", "neutral", 18, 23, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.border()
    m.rules.update(credits=(5000, 8000), air_player={"bomber": 2, "fighter": 3}, air_enemy={"fighter": 3, "bomber": 1},
                   turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_enemy=(12, True))
    m.briefing = brief("H2E", "Lávová stezka",
        """Sopečnou krajinou vede k nepřátelské základně jediná stezka. Dvakrát
        překračuje lávový proud po úzkém ztuhlém brodu a v polovině cesty ji
        uzavírá nepřátelská předsunutá továrna. Jinudy cesta nevede, každý brod
        bude krvavý. Máte těžkou továrnu a poprvé můžete stavět kazetové věže.""",
        "Projděte lávovou stezkou a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 20  Poslední most (temperate, a single bridge between cliffs, 8/10)
# ---------------------------------------------------------------------------
def m20():
    m = Mission("K20_Posledni_most", 64, 64, "temperate", 3020)
    m.band([(0, 31), (20, 32), (34, 30), (64, 32)], 3.4, WATER, wobble=0.8)
    # cliffs along both banks, open only around the bridge head
    m.band([(0, 25), (26, 25)], 1.6, ROCK, wobble=0.8)
    m.band([(38, 25), (64, 25)], 1.6, ROCK, wobble=0.8)
    m.band([(0, 38), (26, 38)], 1.6, ROCK, wobble=0.8)
    m.band([(38, 38), (64, 38)], 1.6, ROCK, wobble=0.8)
    m.path([(32, 22), (32, 41)], 1.4, no_turret=True)          # the last bridge
    m.keep_clear += [(32, 31, 10)]
    m.blob(16, 48, 5, 4, ROCK)
    m.blob(48, 50, 5, 4, ROCK)

    m.hq("player", 28, 54)
    m.bld("HEAVY_FACTORY", "player", 20, 52, level=2, production=["L_ARMOR", "L_ARTI", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("MEDIUM_FACTORY", "player", 36, 52, level=2, production=["L_ANTIAIR", "L_FLAME"], upgrades=[1, 1])
    m.bld("RADAR", "player", 6, 56, production=["CARRIER", "BOMBER"])
    m.bld("MINE", "player", 44, 58)
    m.squad("player", 30, 46, ["H_ARMOR"] * 3 + ["M_ARMOR"] * 3 + ["H_ARTI"] * 2 + ["M_ANTIAIR"] * 3)

    for hx, hy in [(8, 6), (52, 6)]:
        m.hq("enemy", hx, hy)
        m.bld("HEAVY_FACTORY", "enemy", hx + (8 if hx < 32 else -8), hy + 2, level=2,
              production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
        m.turrets("enemy", hx + 2, hy + 2, {"led": 3, "cluster": 2, "aa": 3, "ion": 2}, 3, 9)
    m.turrets("enemy", 32, 18, {"led": 2, "ion": 2, "cluster": 1}, 2, 5)     # bridge head
    m.bld("RADAR", "enemy", 30, 8, production=["BOMBER", "FIGHTER"])
    m.squad("enemy", 32, 14, ["H_ARMOR", "M_ARMOR", "M_FLAME", "M_SPEC"])

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(6000, 8000), air_player={"carrier": 1, "bomber": 2, "fighter": 3},
                   air_enemy={"fighter": 3, "bomber": 2}, turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led", "cluster"), disk_enemy=(12, True))
    m.briefing = brief("D5I", "Poslední most",
        """Vracíme se domů. Nepřítel zničil všechny mosty kromě jednoho a za řekou
        postavil dvě velitelství. Oba břehy lemují útesy, jediná cesta vede přes
        most, a ten hlídají laserové a kazetové věže. Nosič vám umožní přenést
        několik tanků přes řeku jinde a napadnout předmostí zezadu.""",
        "Zničte obě nepřátelská velitelství za řekou.")
    return m
