"""Missions 7-22 of the campaign "Nová fronta"."""
from sowcamp import Mission, LAND, WATER, ROCK
from missions import brief


# ---------------------------------------------------------------------------
# 7  Ztracená oáza (desert, take the base in 35 min, 5/10)
# ---------------------------------------------------------------------------
def m07():
    m = Mission("K07_Ztracena_oaza", 96, 80, "desert", 1707)
    m.blob(66, 36, 7, 5, WATER, rough=2)                   # the oasis
    for cx, cy, rx, ry in [(30, 14, 9, 4), (44, 58, 10, 4), (20, 40, 4, 8), (80, 62, 6, 4),
                           (50, 24, 5, 3), (86, 20, 4, 6)]:
        m.blob(cx, cy, rx, ry, ROCK, rough=2)              # dunes / mesas
    m.ring(66, 36, 15, 17, gaps=[(150, 200), (300, 330), (60, 90)])
    m.keep_clear += [(66, 36, 19)]

    m.hq("player", 6, 66)
    m.bld("MEDIUM_FACTORY", "player", 14, 60, level=2, production=["L_ARMOR", "L_ARTI", "L_FLAME"], upgrades=[1, 1, 1])
    m.bld("MINE", "player", 4, 58)
    m.bld("RADAR", "player", 14, 70, production=["FIGHTER", "BOMBER"])
    m.squad("player", 22, 64, ["M_ARMOR"] * 3 + ["L_ARMOR"] * 3 + ["L_ARTI"] * 3 + ["L_ANTIAIR"] * 2 + ["L_SPEC"])

    m.hq("enemy", 70, 30)
    m.bld("MEDIUM_FACTORY", "enemy", 60, 28, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
    m.bld("LIGHT_FACTORY", "enemy", 72, 40, level=2, production=["L_ARMOR", "L_ANTIAIR"])
    m.bld("MINE", "enemy", 58, 40)
    m.bld("RESEARCH_STATION", "enemy", 76, 24, production=["RESEARCH_1"])
    m.turrets("enemy", 66, 36, {"ion": 4, "def": 6, "aa": 4}, 9, 14)
    m.squad("enemy", 62, 44, ["L_ARMOR", "M_ARMOR", "L_FLAME", "L_FLAME", "L_SPEC"])
    m.squad("enemy", 40, 40, ["L_ARMOR", "L_ARMOR", "L_FLAME"])

    m.bld("MINE", "neutral", 36, 66, production=["GOLD_1", "GOLD_2"])
    m.bld("FAN", "neutral", 30, 30, production=["POWER_1", "POWER_2"])
    m.bld("MEDIUM_FACTORY", "neutral", 84, 70, production=["L_ARTI"], upgrades=[1])

    m.outcrops(0.66)
    m.border()
    m.rules.update(credits=(3000, 3000), time=(35, "fail"), air_player={"fighter": 2, "bomber": 2},
                   air_enemy={"fighter": 1}, turrets_player=("def", "aa", "ion"),
                   turrets_enemy=("def", "aa", "ion"), disk_enemy=(8, True))
    m.briefing = brief("N3F", "Ztracená oáza",
        """Jediná voda na sto kilometrů. Nepřítel obsadil oázu a obehnal ji valem se
        třemi průchody. Než k němu dorazí posily z jihu, musíte oázu dobýt, máte na to
        35 minut. Na jihovýchodě stojí opuštěná továrna na dělostřelectvo, na západě
        větrná elektrárna. Útočte rychle a nenechte se zdržet hlídkou ve středu mapy.""",
        "Do 35 minut zničte nepřátelské velitelství v oáze.")
    return m


# ---------------------------------------------------------------------------
# 8  Písečná bouře (desert, hold 20 min for reinforcements, 5/10)
# ---------------------------------------------------------------------------
def m08():
    m = Mission("K08_Pisecna_boure", 96, 80, "desert", 1808)
    # Old fortress in the south-centre, its walls broken in four places
    m.ring(48, 58, 11, 13, gaps=[(250, 290), (190, 215), (325, 350), (80, 100)])
    for cx, cy, rx, ry in [(20, 22, 8, 5), (74, 22, 8, 5), (48, 30, 6, 3), (12, 60, 4, 7), (84, 58, 4, 7)]:
        m.blob(cx, cy, rx, ry, ROCK, rough=2)
    m.keep_clear += [(48, 58, 15)]

    m.hq("player", 44, 56)
    m.bld("MEDIUM_FACTORY", "player", 51, 52, level=2, production=["L_ARMOR", "L_ARTI"], upgrades=[1, 1])
    m.bld("MINE", "player", 40, 62)
    m.bld("RESEARCH_STATION", "player", 52, 62, production=["RESEARCH_1"])
    m.turrets("player", 48, 58, {"def": 4, "aa": 2}, 9, 11)
    m.squad("player", 48, 64, ["M_ARMOR"] * 2 + ["L_ARMOR"] * 4 + ["L_ARTI"] * 2 + ["L_ANTIAIR"] * 2)

    m.hq("enemy", 84, 6)
    for (hx, hy), fac in [((8, 6), "MEDIUM_FACTORY"), ((84, 6), "MEDIUM_FACTORY")]:
        m.bld(fac, "enemy", hx + (6 if hx < 48 else -6), hy + 2, level=2,
              production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
        m.turrets("enemy", hx + 2, hy + 4, {"def": 4, "ion": 2, "aa": 2}, 4, 9, toward=(48, 58))
    m.bld("LIGHT_FACTORY", "enemy", 6, 14, level=2, production=["L_ARMOR", "L_ANTIAIR"])
    m.bld("RADAR", "enemy", 90, 16, production=["BOMBER", "FIGHTER"])
    m.bld("MINE", "enemy", 46, 4)
    m.squad("enemy", 24, 40, ["L_ARMOR", "L_ARMOR", "L_FLAME", "M_ARMOR"])
    m.squad("enemy", 72, 40, ["L_ARMOR", "L_FLAME", "L_FLAME", "M_ARMOR"])

    m.bld("MINE", "neutral", 26, 72, production=["GOLD_1", "GOLD_2"])
    m.bld("MINE", "neutral", 70, 72, production=["GOLD_1", "GOLD_2"])

    m.outcrops(0.67)
    m.border()
    m.rules.update(credits=(3500, 8000), time=(20, "reinforcement"), air_enemy={"bomber": 2, "fighter": 2},
                   air_player={"fighter": 2}, turrets_player=("def", "aa", "ion"),
                   turrets_enemy=("def", "aa", "ion"), disk_enemy=(10, True))
    m.briefing = brief("D5I", "Písečná bouře",
        """Pevnost v poušti obklíčily dvě nepřátelské skupiny ze severozápadu
        a severovýchodu. Hradby mají čtyři pobořené brány. Bouře na 20 minut
        uzemnila naše letectvo, nepřítel ale bombardéry má. Vydržte, opravujte
        hradby věžemi a šetřete stroje. Až bouře přejde, dorazí posily a zaútočíte
        na velitelství na severovýchodě.""",
        "Udržte pevnost 20 minut do příchodu posil a pak zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 9  Kaňon věží (desert, turret creep, 5/10)
# ---------------------------------------------------------------------------
def m09():
    m = Mission("K09_Kanon_vezi", 64, 64, "desert", 1909)
    m.rect(1, 1, 62, 62, ROCK)
    m.path([(6, 58), (8, 40), (18, 32), (30, 34), (40, 24), (44, 12), (56, 6)], 4.2)
    m.blob(8, 56, 7, 6, LAND)
    m.blob(54, 8, 8, 6, LAND)
    m.blob(30, 34, 6, 5, LAND)
    m.path([(30, 34), (46, 46), (54, 36), (52, 14)], 2.6)   # long flanking canyon

    m.hq("player", 4, 54)
    m.bld("LIGHT_FACTORY", "player", 10, 50, production=["L_ARMOR", "L_ARTI"])
    m.squad("player", 12, 56, ["L_ARTI"] * 3 + ["L_ARMOR"] * 2)

    m.hq("enemy", 54, 4)
    m.bld("MEDIUM_FACTORY", "enemy", 47, 6, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[1, 1])
    m.turrets("enemy", 54, 8, {"ion": 3, "def": 3, "aa": 2}, 3, 7)
    for cx, cy, spec in [(16, 34, {"def": 3}), (30, 34, {"def": 2, "ion": 2}), (40, 24, {"def": 3, "ion": 1}),
                         (44, 14, {"ion": 2, "def": 2}), (52, 36, {"def": 2})]:
        m.turrets("enemy", cx, cy, spec, 1, 4)
    m.squad("enemy", 32, 30, ["L_ARMOR", "L_FLAME"], r_max=3)

    m.bld("MINE", "neutral", 28, 38, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.border()
    m.rules.update(credits=(20000, 1500), turrets_player=("def", "aa", "ion"),
                   turrets_enemy=("def", "aa", "ion"), disk_player=(14, True), disk_enemy=(6, False))
    m.briefing = brief("F1B", "Kaňon věží",
        """Kaňon k nepřátelskému velitelství je posetý věžemi a jednotkami se jím
        neprobijete. Dostali jste ale 20 000 kreditů. Stavte vlastní věže co nejblíž
        nepřátelským a postupujte kaňonem krok za krokem, PVT disk věže opravuje.
        Uprostřed kaňonu je bohatý důl. Delší postranní kaňon na východě je hlídaný
        slaběji.""",
        "Věžemi si prorazte cestu kaňonem a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 10  Dvojí hrozba (desert, two HQs on two plateaus, 6/10)
# ---------------------------------------------------------------------------
def m10():
    m = Mission("K10_Dvoji_hrozba", 96, 80, "desert", 2010)
    m.ring(18, 16, 11, 13, gaps=[(40, 70)])
    m.ring(80, 16, 11, 13, gaps=[(110, 140)])
    m.band([(0, 40), (30, 38), (48, 46), (66, 38), (96, 40)], 2.2, ROCK, wobble=0.4)
    m.path([(16, 34), (16, 44)], 2.5)
    m.path([(48, 40), (48, 51)], 3)
    m.path([(82, 35), (82, 45)], 2.5)
    m.keep_clear += [(16, 39, 5), (48, 45, 6), (82, 40, 5), (18, 16, 14), (80, 16, 14)]

    m.hq("player", 44, 66)
    m.bld("MEDIUM_FACTORY", "player", 36, 62, level=2, production=["L_ARMOR", "L_ARTI", "L_ANTIAIR"], upgrades=[1, 1, 1])
    m.bld("MEDIUM_FACTORY", "player", 52, 62, production=["L_FLAME", "L_SPEC"], upgrades=[1, 1])
    m.bld("MINE", "player", 44, 74)
    m.bld("RADAR", "player", 58, 70, production=["BOMBER", "FIGHTER"])
    m.squad("player", 46, 56, ["M_ARMOR"] * 4 + ["M_ARTI"] * 2 + ["L_ANTIAIR"] * 2 + ["L_SPEC"] * 2)

    for hx, hy in [(16, 14), (78, 14)]:
        m.hq("enemy", hx, hy)
        m.bld("MEDIUM_FACTORY", "enemy", hx + (-8 if hx > 48 else 6), hy + 4, level=2,
              production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
        m.bld("MINE", "enemy", hx - 4 if hx < 48 else hx + 5, hy - 6 if hy > 8 else hy + 6)
        m.turrets("enemy", hx + 2, hy + 2, {"ion": 3, "led": 2, "def": 3, "aa": 4}, 4, 10)
    m.squad("enemy", 30, 28, ["M_ARMOR", "L_ARMOR", "L_FLAME"])
    m.squad("enemy", 66, 28, ["M_ARMOR", "L_ARMOR", "L_SPEC"])

    m.bld("RESEARCH_STATION", "neutral", 8, 56, production=["RESEARCH_1", "RESEARCH_2"])
    m.bld("FAN", "neutral", 86, 56, production=["POWER_1", "POWER_2"])
    m.bld("MINE", "neutral", 48, 28, production=["GOLD_1", "GOLD_2", "GOLD_3"])

    m.outcrops(0.66)
    m.border()
    m.rules.update(credits=(4000, 5000), air_player={"bomber": 2, "fighter": 2},
                   air_enemy={"fighter": 2, "bomber": 1}, turrets_player=("def", "aa", "ion", "led"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_enemy=(10, True))
    m.briefing = brief("B7D", "Dvojí hrozba",
        """Na severu poušti vládnou dvě nepřátelská velitelství, každé na své plošině.
        Plošiny mají jen jeden vstup a nepřítel nově staví laserové věže. Skalní
        hřbet přes mapu lze přejít třemi průsmyky. Zaútočíte-li na jednu plošinu,
        druhá vám vpadne do zad, rozdělte síly nebo postupujte rychle.""",
        "Zničte obě nepřátelská velitelství.")
    return m


# ---------------------------------------------------------------------------
# 11  Zamrzlé jezero (snow, attack around a lake, 6/10)
# ---------------------------------------------------------------------------
def m11():
    m = Mission("K11_Zamrzle_jezero", 64, 64, "snow", 2111)
    m.blob(32, 32, 16, 13, WATER, rough=2)
    m.path([(18, 44), (32, 32), (46, 20)], 1.3, no_turret=True)    # frozen causeway
    m.blob(32, 32, 3, 3, LAND)
    for cx, cy, r in [(10, 14, 6), (54, 50, 6), (50, 4, 3), (4, 30, 3)]:
        m.blob(cx, cy, r, r, ROCK, rough=2)

    m.hq("player", 6, 54)
    m.bld("MEDIUM_FACTORY", "player", 13, 50, level=2, production=["L_ARMOR", "L_ARTI", "L_FLAME"], upgrades=[1, 1, 1])
    m.bld("MINE", "player", 4, 46)
    m.squad("player", 18, 56, ["M_ARMOR"] * 3 + ["M_FLAME"] * 2 + ["L_ARTI"] * 2 + ["L_ANTIAIR"] * 2)

    m.hq("enemy", 52, 6)
    m.bld("MEDIUM_FACTORY", "enemy", 44, 8, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
    m.bld("RADAR", "enemy", 56, 14, production=["FIGHTER", "BOMBER"])
    m.turrets("enemy", 52, 10, {"ion": 3, "led": 2, "def": 3, "aa": 3}, 3, 9)
    m.turrets("enemy", 46, 20, {"def": 2, "ion": 1}, 1, 4)           # end of the causeway
    m.turrets("enemy", 56, 30, {"def": 2, "ion": 1}, 1, 4)           # east shore
    m.squad("enemy", 40, 14, ["M_ARMOR", "L_ARMOR", "L_FLAME", "L_SPEC"])

    m.bld("RESEARCH_STATION", "neutral", 24, 6, production=["RESEARCH_1", "RESEARCH_2"])
    m.bld("MINE", "neutral", 30, 30, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.bld("FAN", "neutral", 52, 56, production=["POWER_1"])

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(3500, 4000), air_player={"fighter": 2}, air_enemy={"fighter": 2, "bomber": 1},
                   turrets_player=("def", "aa", "ion", "led"), turrets_enemy=("def", "aa", "ion", "led"),
                   disk_enemy=(10, True))
    m.briefing = brief("J9G", "Zamrzlé jezero",
        """Sever. Nepřátelská základna leží za zamrzlým jezerem. Přes led vede úzká
        hráz s ostrůvkem, na kterém stojí bohatý důl, na hrázi ale nelze stavět věže.
        Jezero lze také obejít po západním nebo východním břehu. Laboratoř na severu
        vám zrychlí výzkum.""",
        "Zničte nepřátelské velitelství na severovýchodě.")
    return m


# ---------------------------------------------------------------------------
# 12  Horský průsmyk (snow, defend 25 min, 6/10)
# ---------------------------------------------------------------------------
def m12():
    m = Mission("K12_Horsky_prusmyk", 64, 64, "snow", 2212)
    m.rect(1, 1, 62, 62, ROCK)
    m.blob(32, 52, 14, 10, LAND)           # the valley we hold
    m.path([(32, 44), (30, 30), (36, 20), (32, 4)], 3.2)     # the pass to the north
    m.path([(20, 50), (8, 36), (12, 14)], 2.4)              # goat trail west
    m.path([(46, 50), (56, 36), (52, 10)], 2.4)             # trail east
    m.blob(28, 8, 12, 6, LAND)
    m.blob(52, 10, 6, 6, LAND)
    m.blob(12, 12, 5, 5, LAND)

    m.hq("player", 30, 52)
    m.bld("MEDIUM_FACTORY", "player", 22, 52, level=2, production=["L_ARMOR", "L_ARTI", "L_ANTIAIR"], upgrades=[1, 1, 1])
    m.bld("MINE", "player", 37, 56)
    m.bld("RADAR", "player", 38, 49, production=["FIGHTER"])
    m.turrets("player", 32, 42, {"def": 2, "ion": 1}, 1, 3)
    m.squad("player", 32, 46, ["M_ARMOR"] * 3 + ["M_ARTI"] * 2 + ["L_ANTIAIR"] * 2)

    m.hq("enemy", 26, 4)
    m.bld("MEDIUM_FACTORY", "enemy", 32, 6, level=3, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
    m.bld("HEAVY_FACTORY", "enemy", 50, 8, level=1, production=["L_ARMOR", "L_ARTI"], upgrades=[2, 2])
    m.bld("LIGHT_FACTORY", "enemy", 10, 10, level=2, production=["L_ARMOR", "L_FLAME"])
    m.bld("RADAR", "enemy", 20, 8, production=["BOMBER", "FIGHTER"])
    m.turrets("enemy", 28, 8, {"led": 2, "ion": 2, "aa": 4}, 3, 8)
    m.squad("enemy", 32, 24, ["M_ARMOR", "M_ARMOR", "L_FLAME", "L_SPEC"], r_max=3)

    m.border()
    m.rules.update(credits=(4500, 12000), time=(25, "victory"), air_player={"fighter": 3},
                   air_enemy={"bomber": 2, "fighter": 2}, turrets_player=("def", "aa", "ion", "led"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_enemy=(10, True))
    m.briefing = brief("W3C", "Horský průsmyk",
        """Držíme údolí pod průsmykem, kterým chce nepřítel protlačit celou armádu na
        jih. Kromě hlavního průsmyku vedou do údolí dvě úzké stezky ze západu
        a z východu. Nepřítel má tři továrny včetně těžké a hodně kreditů.
        Zablokujte všechny tři cesty věžemi a vydržte 25 minut.""",
        "Udržte údolí 25 minut.")
    return m


# ---------------------------------------------------------------------------
# 13  Polární plošina (snow, air assault on a plateau, 6/10)
# ---------------------------------------------------------------------------
def m13():
    m = Mission("K13_Polarni_plosina", 96, 80, "snow", 2313)
    m.blob(66, 28, 20, 16, ROCK, rough=2)     # plateau cliffs
    m.blob(66, 28, 15, 11, LAND, rough=1)     # plateau top (no ramp: air only)
    m.blob(20, 20, 8, 5, WATER)
    m.blob(80, 66, 9, 5, WATER)
    m.keep_clear += [(66, 28, 22)]

    m.hq("player", 8, 64)
    m.bld("MEDIUM_FACTORY", "player", 16, 58, level=2, production=["L_ARMOR", "L_ANTIAIR", "L_SPEC"], upgrades=[1, 1, 1])
    m.bld("RADAR", "player", 6, 54, production=["CARRIER", "CARRIER"])
    m.bld("RADAR", "player", 18, 68, production=["BOMBER", "FIGHTER"])
    m.bld("MINE", "player", 26, 70)
    m.squad("player", 22, 62, ["M_ARMOR"] * 4 + ["M_ANTIAIR"] * 2 + ["M_SPEC"] * 2)

    m.hq("enemy", 64, 26)
    m.air_only.add((64, 26))
    for x, y, t, prod in [(56, 22, "MEDIUM_FACTORY", ["L_ARMOR", "L_FLAME"]), (72, 30, "RADAR", ["FIGHTER", "FIGHTER"])]:
        m.bld(t, "enemy", x, y, level=2, production=prod, upgrades=[1, 1] if t == "MEDIUM_FACTORY" else None)
        m.air_only.add((x, y))
    m.turrets("enemy", 66, 28, {"aa": 10, "led": 3, "ion": 2}, 3, 12)
    m.squad("enemy", 60, 32, ["M_ARMOR", "M_ANTIAIR", "L_FLAME"], r_max=3)
    m.bld("MEDIUM_FACTORY", "enemy", 86, 50, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[1, 1, 1])
    m.turrets("enemy", 86, 52, {"def": 3, "ion": 2, "aa": 2}, 4, 9, toward=(40, 60))
    m.squad("enemy", 72, 56, ["M_ARMOR", "L_ARMOR", "L_FLAME"])

    m.bld("RADAR", "neutral", 36, 12, production=["TRIPLER"])
    m.bld("MINE", "neutral", 40, 60, production=["GOLD_1", "GOLD_2"])
    m.bld("RESEARCH_STATION", "neutral", 10, 30, production=["RESEARCH_1", "RESEARCH_2"])

    m.outcrops(0.66)
    m.border()
    m.rules.update(credits=(4000, 4000), air_player={"carrier": 2, "bomber": 2, "fighter": 3},
                   air_enemy={"fighter": 3}, turrets_player=("def", "aa", "ion", "led"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_enemy=(10, True))
    m.briefing = brief("Y1G", "Polární plošina",
        """Nepřátelské velitelství stojí na ledové plošině s kolmými srázy, nahoru
        nevede žádná cesta. Máte dva nosiče a bombardéry. Plošinu chrání deset
        protiletadlových věží a laserové věže, výsadek bez přípravy skončí
        v troskách. Radar na severu vyrábí triplery, které se hodí na ničení věží.
        Pozor na továrnu pod plošinou na východě.""",
        "Letecky dopravte jednotky na plošinu a zničte velitelství.")
    return m


# ---------------------------------------------------------------------------
# 14  Ledový fjord (snow, 35 min deadline, 7/10)
# ---------------------------------------------------------------------------
def m14():
    m = Mission("K14_Ledovy_fjord", 64, 64, "snow", 2414)
    m.band([(64, 30), (44, 28), (30, 34), (18, 30), (0, 34)], 4.0, WATER, wobble=1.2)
    m.path([(44, 21), (44, 36)], 1.7, no_turret=True)      # ice bridge east
    m.path([(12, 24), (12, 39)], 1.7, no_turret=True)      # ice bridge west
    m.keep_clear += [(44, 28, 6), (12, 31, 6)]
    m.blob(32, 50, 6, 4, ROCK)
    m.blob(30, 12, 8, 4, ROCK)

    m.hq("player", 26, 56)
    m.bld("MEDIUM_FACTORY", "player", 18, 50, level=2, production=["L_ARMOR", "L_FLAME", "L_ARTI"], upgrades=[1, 1, 1])
    m.bld("MINE", "player", 36, 58)
    m.bld("RADAR", "player", 40, 50, production=["BOMBER", "FIGHTER"])
    m.squad("player", 28, 46, ["M_ARMOR"] * 4 + ["M_FLAME"] * 2 + ["M_ARTI"] * 2 + ["M_ANTIAIR"] * 2 + ["L_SPEC"] * 2)

    m.hq("enemy", 30, 4)
    m.bld("HEAVY_FACTORY", "enemy", 20, 6, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[2, 2])
    m.bld("MEDIUM_FACTORY", "enemy", 40, 6, level=2, production=["L_ARMOR", "L_SPEC", "L_ANTIAIR"], upgrades=[1, 1, 1])
    m.bld("MINE", "enemy", 52, 12)
    m.turrets("enemy", 32, 8, {"led": 3, "ion": 3, "def": 3, "aa": 4}, 3, 10)
    m.turrets("enemy", 44, 23, {"ion": 2, "led": 1}, 1, 4)
    m.turrets("enemy", 12, 25, {"ion": 2, "def": 1}, 1, 4)
    m.squad("enemy", 30, 20, ["M_ARMOR", "M_ARMOR", "M_FLAME", "L_SPEC"])

    m.bld("FAN", "neutral", 56, 52, production=["POWER_1", "POWER_2"])
    m.bld("RESEARCH_STATION", "neutral", 6, 44, production=["RESEARCH_1", "RESEARCH_2"])

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(4000, 5000), time=(35, "fail"), air_player={"bomber": 3, "fighter": 2},
                   air_enemy={"fighter": 2}, turrets_player=("def", "aa", "ion", "led"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_enemy=(10, True))
    m.briefing = brief("U6F", "Ledový fjord",
        """Přes fjord vedou jen dva ledové mosty a led brzy začne praskat. Máte 35
        minut na to, abyste fjord překročili a zničili velitelství na druhém břehu.
        Oba mosty hlídají iontové a laserové věže, nepřítel má těžkou továrnu.
        Bombardéry použijte na věže u mostu, kterým povedete hlavní útok.""",
        "Do 35 minut překročte fjord a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 15  Bílé peklo (snow, 30 min until reinforcements, 7/10)
# ---------------------------------------------------------------------------
def m15():
    m = Mission("K15_Bile_peklo", 96, 80, "snow", 2515)
    m.ring(14, 66, 10, 12, gaps=[(280, 330), (340, 360), (0, 15)])
    for cx, cy, rx, ry in [(40, 40, 10, 6), (64, 56, 7, 5), (56, 20, 6, 8), (30, 14, 8, 4)]:
        m.blob(cx, cy, rx, ry, ROCK, rough=2)
    m.blob(80, 36, 6, 10, WATER)
    m.keep_clear += [(14, 66, 13)]

    m.hq("player", 10, 64)
    m.bld("MEDIUM_FACTORY", "player", 16, 58, level=2, production=["L_ARMOR", "L_ARTI"], upgrades=[1, 1])
    m.bld("MINE", "player", 4, 56)
    m.bld("RESEARCH_STATION", "player", 18, 70, production=["RESEARCH_1"])
    m.turrets("player", 14, 66, {"def": 3, "ion": 2, "aa": 2}, 9, 11)
    m.squad("player", 14, 66, ["M_ARMOR"] * 3 + ["M_ARTI"] * 2 + ["M_ANTIAIR"] * 2, r_max=5)

    m.hq("enemy", 86, 6)
    m.bld("HEAVY_FACTORY", "enemy", 78, 8, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("MEDIUM_FACTORY", "enemy", 86, 18, level=3, production=["L_ARMOR", "L_ARTI", "L_ANTIAIR"], upgrades=[1, 1, 1])
    m.bld("MEDIUM_FACTORY", "enemy", 84, 66, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[1, 1])
    m.bld("RADAR", "enemy", 72, 4, production=["BOMBER", "BOMBER"])
    m.bld("MINE", "enemy", 70, 14)
    m.turrets("enemy", 84, 12, {"led": 4, "ion": 3, "aa": 5, "def": 2}, 4, 12)
    m.turrets("enemy", 86, 68, {"ion": 2, "def": 2, "aa": 2}, 4, 8)
    m.squad("enemy", 46, 60, ["M_ARMOR", "M_ARMOR", "M_FLAME", "L_SPEC"])
    m.squad("enemy", 40, 24, ["M_ARMOR", "M_FLAME", "M_FLAME", "M_ANTIAIR"])

    m.bld("MINE", "neutral", 34, 66, production=["GOLD_1", "GOLD_2"])
    m.bld("FAN", "neutral", 6, 24, production=["POWER_1", "POWER_2"])
    m.bld("HEAVY_FACTORY", "neutral", 52, 72, production=["L_ARMOR"], upgrades=[2])

    m.outcrops(0.67)
    m.border()
    m.rules.update(credits=(3000, 15000), time=(30, "reinforcement"), air_player={"fighter": 2},
                   air_enemy={"bomber": 3, "fighter": 2}, turrets_player=("def", "aa", "ion", "led"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_enemy=(12, True))
    m.briefing = brief("R4G", "Bílé peklo",
        """Sněhová bouře odřízla náš tábor v jihozápadním kotli. Nepřítel ze severovýchodu
        a z jihovýchodu má těžké tanky a bombardéry. Posily dorazí až za 30 minut.
        Na jihu stojí opuštěná těžká továrna, pokud ji obsadíte, získáte těžké tanky
        dřív. Po příchodu posil zničte velitelství nepřítele.""",
        "Vydržte 30 minut do příchodu posil, pak zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 16  Popelavé pole (volcanic, capture the field with the PVT disk, 7/10)
# ---------------------------------------------------------------------------
def m16():
    m = Mission("K16_Popelave_pole", 64, 64, "volcanic", 2616)
    m.band([(0, 22), (22, 26), (40, 18), (64, 24)], 1.8, WATER)    # lava stream
    m.band([(20, 64), (28, 44), (44, 40), (64, 46)], 1.6, WATER)
    for x, y in [(10, 24), (32, 22), (54, 21), (26, 47), (50, 42)]:
        m.path([(x, y - 5), (x, y + 5)], 1.7, no_turret=True)
        m.keep_clear.append((x, y, 5))

    m.hq("player", 4, 54)
    m.bld("LIGHT_FACTORY", "player", 10, 56, level=2, production=["L_ARMOR", "L_ARTI"])
    m.squad("player", 12, 50, ["M_ARMOR"] * 3 + ["M_ARTI"] * 2 + ["M_ANTIAIR"])

    for x, y, t, prod, up in [(20, 34, "MEDIUM_FACTORY", ["L_ARMOR", "L_FLAME"], [1, 1]),
                              (44, 30, "HEAVY_FACTORY", ["L_ARMOR"], [2]),
                              (6, 36, "MINE", None, None), (52, 54, "MINE", None, None),
                              (34, 56, "RESEARCH_STATION", ["RESEARCH_1", "RESEARCH_2"], None)]:
        m.bld(t, "enemy", x, y, level=1, production=prod, upgrades=up)
        if t in ("MEDIUM_FACTORY", "HEAVY_FACTORY"):
            m.turrets("enemy", x + 2, y + 2, {"def": 2, "ion": 1}, 3, 6)
    m.hq("enemy", 52, 6)
    m.bld("HEAVY_FACTORY", "enemy", 42, 6, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("RADAR", "enemy", 58, 12, production=["BOMBER", "FIGHTER"])
    m.turrets("enemy", 52, 10, {"led": 3, "ion": 3, "aa": 3, "def": 2}, 3, 9)
    m.squad("enemy", 32, 34, ["M_ARMOR", "M_FLAME", "L_SPEC"])

    m.outcrops(0.66)
    m.border()
    m.rules.update(credits=(6000, 6000), air_enemy={"bomber": 1}, turrets_player=("def", "aa", "ion", "led"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_player=(16, True), disk_enemy=(10, True))
    m.briefing = brief("A6H", "Popelavé pole",
        """Sopečné pole mezi dvěma lávovými proudy je plné nepřátelských továren
        a dolů, každá s několika věžemi. Lávu lze přejít jen po ztuhlých brodech.
        Váš PVT disk útočí silněji než obvykle: obsazujte budovy jednu po druhé
        a obracejte jejich výrobu proti nepříteli. Velitelství je na severovýchodě
        za druhým proudem.""",
        "Obsaďte továrny na popelavém poli a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 17  Lávové řeky (volcanic, attack across lava, 7/10)
# ---------------------------------------------------------------------------
def m17():
    m = Mission("K17_Lavove_reky", 96, 80, "volcanic", 2717)
    m.band([(30, 0), (34, 30), (26, 52), (32, 80)], 2.2, WATER)
    m.band([(64, 0), (60, 26), (70, 50), (64, 80)], 2.2, WATER)
    for x, y in [(33, 14), (29, 44), (32, 70), (62, 14), (66, 40), (67, 66)]:
        m.path([(x - 5, y), (x + 5, y)], 1.8, no_turret=True)
        m.keep_clear.append((x, y, 6))
    for cx, cy, rx, ry in [(48, 30, 5, 8), (48, 60, 4, 6), (14, 30, 5, 4), (82, 50, 5, 4)]:
        m.blob(cx, cy, rx, ry, ROCK, rough=2)

    m.hq("player", 6, 66)
    m.bld("HEAVY_FACTORY", "player", 14, 60, level=1, production=["L_ARMOR", "L_ARTI"], upgrades=[2, 2])
    m.bld("MEDIUM_FACTORY", "player", 6, 56, level=2, production=["L_ANTIAIR", "L_SPEC"], upgrades=[1, 1])
    m.bld("MINE", "player", 16, 70)
    m.bld("RADAR", "player", 20, 52, production=["BOMBER", "FIGHTER"])
    m.squad("player", 18, 64, ["H_ARMOR"] * 2 + ["M_ARMOR"] * 4 + ["M_ARTI"] * 3 + ["M_ANTIAIR"] * 2)

    # middle island with an outpost
    m.bld("MEDIUM_FACTORY", "enemy", 46, 44, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[1, 1])
    m.turrets("enemy", 48, 46, {"led": 2, "ion": 2, "def": 2, "aa": 2}, 3, 8)
    m.hq("enemy", 84, 8)
    m.bld("HEAVY_FACTORY", "enemy", 76, 10, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("HEAVY_FACTORY", "enemy", 84, 20, level=1, production=["L_ARTI", "L_ANTIAIR"], upgrades=[2, 2])
    m.bld("RADAR", "enemy", 90, 30, production=["BOMBER", "FIGHTER"])
    m.bld("MINE", "enemy", 74, 22)
    m.turrets("enemy", 82, 14, {"led": 4, "ion": 4, "aa": 5, "def": 3}, 5, 14)
    for x, y in [(62, 14), (66, 40), (67, 66)]:
        m.turrets("enemy", x + 4, y, {"ion": 1, "led": 1}, 2, 5)
    m.squad("enemy", 80, 40, ["H_ARMOR", "M_ARMOR", "M_FLAME", "M_SPEC"])

    m.bld("MINE", "neutral", 48, 14, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.bld("FAN", "neutral", 46, 72, production=["POWER_1", "POWER_2"])

    m.outcrops(0.67)
    m.border()
    m.rules.update(credits=(5000, 8000), air_player={"bomber": 2, "fighter": 3}, air_enemy={"fighter": 3, "bomber": 1},
                   turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led"), disk_enemy=(12, True))
    m.briefing = brief("H2E", "Lávové řeky",
        """Mezi námi a nepřítelem tečou dvě lávové řeky. Každou lze přejít třemi
        ztuhlými brody. Mezi řekami je ostrov s nepřátelskou továrnou a bohatým dolem
        na severu. Brody přes druhou řeku hlídají laserové věže. Máte těžkou továrnu
        a poprvé můžete stavět kazetové věže.""",
        "Překročte obě lávové řeky a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 18  Kráter (volcanic, defend 30 min, 8/10)
# ---------------------------------------------------------------------------
def m18():
    m = Mission("K18_Krater", 96, 80, "volcanic", 2818)
    m.ring(48, 42, 14, 17, gaps=[(80, 100), (200, 220), (320, 340)])
    m.blob(48, 42, 3, 3, WATER)                       # lava pool in the middle
    for cx, cy, rx, ry in [(14, 14, 7, 5), (84, 14, 7, 5), (16, 70, 6, 4), (82, 70, 6, 4)]:
        m.blob(cx, cy, rx, ry, WATER, rough=2)
    m.keep_clear += [(48, 42, 20)]

    m.hq("player", 40, 36)
    m.bld("HEAVY_FACTORY", "player", 50, 32, level=1, production=["L_ARMOR", "L_ARTI"], upgrades=[2, 2])
    m.bld("MEDIUM_FACTORY", "player", 52, 44, level=2, production=["L_ANTIAIR", "L_SPEC"], upgrades=[1, 1])
    m.bld("MINE", "player", 40, 47)
    m.bld("RESEARCH_STATION", "player", 34, 42, production=["RESEARCH_1"])
    m.turrets("player", 48, 42, {"ion": 3, "led": 2, "aa": 3}, 10, 13)
    m.squad("player", 46, 40, ["H_ARMOR"] * 2 + ["M_ARMOR"] * 3 + ["M_ARTI"] * 2 + ["M_ANTIAIR"] * 3, r_max=6)

    for hx, hy in [(8, 4), (84, 4), (46, 72)]:
        m.bld("HEAVY_FACTORY", "enemy", hx, hy, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
        m.turrets("enemy", hx + 2, hy + 2, {"led": 2, "ion": 2, "aa": 2}, 4, 8)
    m.hq("enemy", 86, 70)
    m.bld("BOT_FACTORY", "enemy", 6, 66, production=["COUGAR"])
    m.bld("RADAR", "enemy", 90, 40, production=["BOMBER", "BOMBER"])
    m.bld("MINE", "enemy", 4, 40)
    m.squad("enemy", 20, 30, ["H_ARMOR", "M_ARMOR", "M_FLAME", "M_FLAME"])
    m.squad("enemy", 76, 30, ["H_ARMOR", "M_ARMOR", "M_SPEC", "M_FLAME"])

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(6000, 20000), time=(30, "victory"), air_player={"fighter": 4},
                   air_enemy={"bomber": 4, "fighter": 2}, turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led", "cluster"), disk_enemy=(12, True))
    m.briefing = brief("Q2I", "Kráter",
        """Náš výzkumný tábor stojí uvnitř vyhaslého kráteru. Do kráteru vedou tři
        soutěsky a nepřítel na nás pošle všechno: tři těžké továrny, robotické Jaguáry
        a bombardéry. Vydržte 30 minut. Postavte v soutěskách kazetové a laserové věže
        a nezapomeňte na protiletadlovou obranu.""",
        "Udržte kráter 30 minut.")
    return m


# ---------------------------------------------------------------------------
# 19  Ohnivý prstenec (volcanic, 40 min deadline, 8/10)
# ---------------------------------------------------------------------------
def m19():
    m = Mission("K19_Ohnivy_prstenec", 96, 80, "volcanic", 2919)
    m.ring(60, 34, 17, 20, gaps=[(150, 170), (250, 262)], k=WATER)     # lava moat with two causeways
    m.ring(60, 34, 9, 11, gaps=[(190, 210), (60, 80)])                 # inner rock wall
    for cx, cy, rx, ry in [(16, 20, 6, 4), (22, 50, 5, 6), (86, 72, 6, 4)]:
        m.blob(cx, cy, rx, ry, ROCK, rough=2)
    m.keep_clear += [(60, 34, 22)]

    m.hq("player", 8, 66)
    m.bld("HEAVY_FACTORY", "player", 16, 62, level=2, production=["L_ARMOR", "L_FLAME", "L_ARTI"], upgrades=[2, 2, 2])
    m.bld("BOT_FACTORY", "player", 6, 56, production=["AVENGER"])
    m.bld("RADAR", "player", 24, 70, production=["BOMBER", "TRIPLER"])
    m.bld("MINE", "player", 26, 62)
    m.squad("player", 22, 56, ["H_ARMOR"] * 3 + ["M_ARMOR"] * 3 + ["H_ARTI"] * 2 + ["M_ANTIAIR"] * 3 + ["M_SPEC"] * 2)

    m.hq("enemy", 58, 32)
    m.bld("HEAVY_FACTORY", "enemy", 64, 26, level=2, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("RADAR", "enemy", 54, 26, production=["FIGHTER", "BOMBER"])
    m.turrets("enemy", 60, 34, {"led": 4, "cluster": 3, "aa": 4}, 3, 8)
    m.turrets("enemy", 60, 34, {"ion": 4, "led": 2, "def": 3}, 12, 16)
    m.bld("HEAVY_FACTORY", "enemy", 84, 6, level=2, production=["L_ARMOR", "L_ARTI"], upgrades=[2, 2])
    m.bld("MINE", "enemy", 88, 16)
    m.turrets("enemy", 86, 8, {"led": 2, "aa": 2}, 3, 7)
    m.squad("enemy", 36, 40, ["H_ARMOR", "M_ARMOR", "M_FLAME", "M_SPEC"])
    m.squad("enemy", 70, 62, ["H_ARMOR", "M_FLAME", "M_FLAME"])

    m.bld("RESEARCH_STATION", "neutral", 12, 8, production=["RESEARCH_1", "RESEARCH_2", "RESEARCH_3"])
    m.bld("MINE", "neutral", 40, 70, production=["GOLD_1", "GOLD_2", "GOLD_3"])

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(6000, 9000), time=(40, "fail"), air_player={"bomber": 3, "tripler": 2, "fighter": 2},
                   air_enemy={"fighter": 3, "bomber": 2}, turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led", "cluster"), disk_enemy=(12, True))
    m.briefing = brief("E0H", "Ohnivý prstenec",
        """Velitelství nepřítele obklopuje lávový příkop a za ním skalní hradba.
        Příkop lze přejít jen po dvou hrázích na západě a na jihu, hradba má dvě
        brány. Za 40 minut nepřítel dokončí přesun a operace skončí neúspěchem.
        Máte těžkou továrnu, robotické Mstitele a triplery.""",
        "Do 40 minut zničte nepřátelské velitelství v ohnivém prstenci.")
    return m


# ---------------------------------------------------------------------------
# 20  Poslední most (temperate, two HQs over a river, 8/10)
# ---------------------------------------------------------------------------
def m20():
    m = Mission("K20_Posledni_most", 64, 64, "temperate", 3020)
    m.band([(0, 30), (20, 32), (34, 28), (64, 33)], 3.4, WATER, wobble=1)
    m.path([(32, 23), (32, 36)], 2.0, no_turret=True)                 # the last bridge
    m.path([(56, 26), (56, 38)], 1.2, no_turret=True)                 # shallow ford far east
    m.keep_clear += [(32, 29, 6), (56, 32, 5)]
    m.blob(16, 46, 5, 4, ROCK)
    m.blob(46, 50, 5, 4, ROCK)

    m.hq("player", 28, 54)
    m.bld("HEAVY_FACTORY", "player", 20, 52, level=2, production=["L_ARMOR", "L_ARTI", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("MEDIUM_FACTORY", "player", 36, 52, level=2, production=["L_ANTIAIR", "L_FLAME"], upgrades=[1, 1])
    m.bld("RADAR", "player", 6, 56, production=["CARRIER", "BOMBER"])
    m.bld("MINE", "player", 44, 58)
    m.squad("player", 30, 44, ["H_ARMOR"] * 3 + ["M_ARMOR"] * 3 + ["H_ARTI"] * 2 + ["M_ANTIAIR"] * 3)

    for hx, hy in [(8, 6), (52, 6)]:
        m.hq("enemy", hx, hy)
        m.bld("HEAVY_FACTORY", "enemy", hx + (8 if hx < 32 else -8), hy + 2, level=2,
              production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
        m.turrets("enemy", hx + 2, hy + 2, {"led": 3, "cluster": 2, "aa": 3, "ion": 2}, 3, 9)
    m.turrets("enemy", 32, 24, {"led": 2, "ion": 2, "cluster": 1}, 2, 5)
    m.turrets("enemy", 56, 26, {"ion": 1, "led": 1}, 1, 4)
    m.bld("RADAR", "enemy", 30, 10, production=["BOMBER", "FIGHTER"])
    m.squad("enemy", 30, 18, ["H_ARMOR", "M_ARMOR", "M_FLAME", "M_SPEC"])

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(6000, 8000), air_player={"carrier": 1, "bomber": 2, "fighter": 3},
                   air_enemy={"fighter": 3, "bomber": 2}, turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led", "cluster"), disk_enemy=(12, True))
    m.briefing = brief("D5I", "Poslední most",
        """Vracíme se domů. Nepřítel zničil všechny mosty kromě jednoho a za řekou
        postavil dvě velitelství. Most brání laserové a kazetové věže. Na východě je
        mělký brod, širší útok tudy neprojde, ale menší skupina ano. Nosič vám umožní
        přenést tanky přes řeku jinde.""",
        "Zničte obě nepřátelská velitelství za řekou.")
    return m


# ---------------------------------------------------------------------------
# 21  Železná pevnost (desert, 50 min deadline, 9/10)
# ---------------------------------------------------------------------------
def m21():
    m = Mission("K21_Zelezna_pevnost", 96, 80, "desert", 3121)
    m.ring(70, 24, 16, 18, gaps=[(185, 200), (110, 125)])
    m.ring(70, 24, 8, 9, gaps=[(220, 240)])
    for cx, cy, rx, ry in [(24, 20, 9, 5), (36, 46, 6, 8), (60, 62, 10, 4), (12, 44, 4, 6)]:
        m.blob(cx, cy, rx, ry, ROCK, rough=2)
    m.keep_clear += [(70, 24, 20)]

    m.hq("player", 6, 68)
    m.bld("HEAVY_FACTORY", "player", 14, 64, level=2, production=["L_ARMOR", "L_ARTI", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("HEAVY_FACTORY", "player", 22, 70, level=1, production=["L_FLAME", "L_ANTIAIR"], upgrades=[2, 2])
    m.bld("BOT_FACTORY", "player", 6, 58, production=["CODIAK"])
    m.bld("RADAR", "player", 28, 62, production=["BOMBER", "TRIPLER"])
    m.bld("MINE", "player", 14, 74)
    m.squad("player", 24, 56, ["H_ARMOR"] * 4 + ["H_ARTI"] * 3 + ["M_ANTIAIR"] * 3 + ["H_FLAME"] * 2 + ["M_SPEC"] * 2)

    m.hq("enemy", 68, 22)
    m.bld("HEAVY_FACTORY", "enemy", 58, 14, level=3, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("HEAVY_FACTORY", "enemy", 78, 30, level=2, production=["L_ARTI", "L_ANTIAIR"], upgrades=[2, 2])
    m.bld("BOT_FACTORY", "enemy", 80, 12, production=["AVENGER", "COUGAR"])
    m.bld("RADAR", "enemy", 60, 32, production=["BOMBER", "FIGHTER"])
    m.turrets("enemy", 70, 24, {"cluster": 4, "led": 4, "aa": 6}, 2, 7)
    m.turrets("enemy", 70, 24, {"ion": 6, "led": 4, "def": 4, "aa": 4}, 11, 15)
    m.bld("MEDIUM_FACTORY", "enemy", 40, 8, level=2, production=["L_ARMOR", "L_FLAME"], upgrades=[1, 1])
    m.turrets("enemy", 42, 10, {"led": 2, "ion": 2}, 3, 6)
    m.squad("enemy", 50, 40, ["H_ARMOR", "H_ARMOR", "M_FLAME", "M_SPEC", "M_ANTIAIR"])

    m.bld("MINE", "neutral", 44, 70, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.bld("RESEARCH_STATION", "neutral", 8, 30, production=["RESEARCH_1", "RESEARCH_2", "RESEARCH_3"])
    m.bld("FAN", "neutral", 88, 66, production=["POWER_1", "POWER_2", "POWER_3"])

    m.outcrops(0.68)
    m.border()
    m.rules.update(credits=(8000, 15000), time=(50, "fail"),
                   air_player={"bomber": 3, "tripler": 2, "fighter": 3, "meteor": 1},
                   air_enemy={"fighter": 4, "bomber": 2}, turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led", "cluster"), disk_enemy=(14, True))
    m.briefing = brief("M7J", "Železná pevnost",
        """Železná pevnost je sídlo nepřátelského velení. Má dva prstence hradeb,
        vnější se dvěma branami a vnitřní s jedinou bránou na jihozápadě. Uvnitř
        jsou kazetové věže a robotické továrny. Máte 50 minut, pak nepřítel
        dokončí evakuaci. Poprvé můžete použít meteorický úder.""",
        "Do 50 minut dobyjte pevnost a zničte nepřátelské velitelství.")
    return m


# ---------------------------------------------------------------------------
# 22  Srdce nepřítele (volcanic, the final battle, 10/10)
# ---------------------------------------------------------------------------
def m22():
    m = Mission("K22_Srdce_nepritele", 96, 80, "volcanic", 3222)
    m.band([(0, 46), (30, 40), (52, 48), (96, 40)], 2.4, WATER)          # lava rift
    for x, y in [(14, 43), (40, 42), (60, 46), (84, 41)]:
        m.path([(x, y - 5), (x, y + 5)], 1.8, no_turret=True)
        m.keep_clear.append((x, y, 6))
    m.ring(48, 16, 12, 14, gaps=[(80, 100), (150, 165), (15, 30)])
    m.ring(48, 16, 6, 7, gaps=[(85, 100)])
    m.keep_clear += [(48, 16, 16)]
    for cx, cy, rx, ry in [(18, 22, 6, 5), (80, 22, 6, 5), (30, 62, 6, 4), (70, 62, 6, 4)]:
        m.blob(cx, cy, rx, ry, ROCK, rough=2)

    m.hq("player", 44, 66)
    m.bld("HEAVY_FACTORY", "player", 36, 62, level=2, production=["L_ARMOR", "L_ARTI", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("HEAVY_FACTORY", "player", 52, 62, level=2, production=["L_FLAME", "L_ANTIAIR"], upgrades=[2, 2])
    m.bld("BOT_FACTORY", "player", 28, 70, production=["ACHILLES"])
    m.bld("RADAR", "player", 60, 70, production=["BOMBER", "CARRIER", "TRIPLER"])
    m.bld("MINE", "player", 44, 74)
    m.squad("player", 46, 56, ["H_ARMOR"] * 5 + ["H_ARTI"] * 3 + ["H_ANTIAIR"] * 3 + ["H_FLAME"] * 2 + ["H_SPEC"] * 2)

    m.hq("enemy", 46, 14)
    m.bld("HEAVY_FACTORY", "enemy", 36, 6, level=3, production=["L_ARMOR", "L_FLAME", "L_SPEC"], upgrades=[2, 2, 2])
    m.bld("HEAVY_FACTORY", "enemy", 56, 6, level=3, production=["L_ARTI", "L_ANTIAIR", "L_ARMOR"], upgrades=[2, 2, 2])
    m.bld("BOT_FACTORY", "enemy", 8, 8, production=["ACHILLES"])
    m.bld("BOT_FACTORY", "enemy", 84, 8, production=["AVENGER", "CODIAK"])
    m.bld("RADAR", "enemy", 20, 32, production=["BOMBER", "BOMBER"])
    m.bld("RADAR", "enemy", 76, 32, production=["FIGHTER", "TRIPLER"])
    m.bld("MEDIUM_FACTORY", "enemy", 46, 4, production=["ROGON"])
    m.turrets("enemy", 48, 16, {"cluster": 2, "led": 2, "aa": 2}, 2, 5)
    m.turrets("enemy", 48, 16, {"cluster": 5, "led": 7, "ion": 6, "aa": 8}, 9, 18)
    for x, y in [(14, 43), (40, 42), (60, 46), (84, 41)]:
        m.turrets("enemy", x, y - 5, {"led": 1, "ion": 1, "aa": 1}, 1, 4)
    m.squad("enemy", 28, 30, ["H_ARMOR", "H_FLAME", "M_SPEC", "M_ANTIAIR"])
    m.squad("enemy", 68, 30, ["H_ARMOR", "H_ARMOR", "H_FLAME", "M_ANTIAIR"])

    m.bld("MINE", "neutral", 8, 60, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.bld("MINE", "neutral", 86, 60, production=["GOLD_1", "GOLD_2", "GOLD_3"])
    m.bld("RESEARCH_STATION", "neutral", 14, 72, production=["RESEARCH_1", "RESEARCH_2", "RESEARCH_3"])

    m.outcrops(0.69)
    m.border()
    m.rules.update(credits=(10000, 30000),
                   air_player={"bomber": 4, "tripler": 3, "fighter": 4, "carrier": 1, "meteor": 2},
                   air_enemy={"fighter": 5, "bomber": 3, "tripler": 2},
                   turrets_player=("def", "aa", "ion", "led", "cluster"),
                   turrets_enemy=("def", "aa", "ion", "led", "cluster"), disk_enemy=(16, True))
    m.briefing = brief("Z9Z", "Srdce nepřítele",
        """Poslední bitva. Za lávovou trhlinou leží srdce nepřátelské říše: velitelství
        v kráteru se dvěma prstenci hradeb, dvě těžké továrny, robotické továrny
        s Achilly a Mstiteli a výrobna jaderných bomb NAB. Trhlinu lze přejít čtyřmi
        brody. Zničte velitelství a válka skončí.""",
        "Zničte nepřátelské velitelství. Hodně štěstí, veliteli.")
    return m



def all_missions():
    import missions as early
    import missions_narrow as narrow
    return {1: early.m01, 2: early.m02, 4: early.m04, 5: early.m05, 6: early.m06,
            7: m07, 8: m08, 9: m09, 10: m10, 11: narrow.m11, 12: m12, 13: m13, 14: m14, 15: m15,
            16: m16, 17: narrow.m17, 18: m18, 19: m19, 20: narrow.m20, 21: m21, 22: m22}
