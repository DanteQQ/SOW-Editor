/**
 * State of War - Interactive Level Editor Frontend
 * Complete Dual Language Support (CZ / EN), Dynamic Map Dimensions,
 * Terrain Build Zones, Undo/Redo, Double-click Delete & Procedural Terrain Generator.
 */

const TILE_SIZE = 32;

const BUILDING_SHORT_NAMES = {
  100: "HQ",
  101: "L-FAC",
  102: "M-FAC",
  103: "H-FAC",
  108: "BOT-F",
  104: "RADAR",
  105: "MINE",
  106: "LAB",
  107: "FAN",
  25: "DEF",
  26: "AA",
  27: "ION",
  28: "LED",
  29: "CLUS"
};

// Accurate building footprints in tiles (width, height)
// State of War engine dimensions:
// Turrets (25-29): 1x1 tiles (32x32 px)
// Support & light factories (101, 104, 105, 106, 107): 3x3 tiles (96x96 px)
// Major factories & HQ (100, 102, 103, 108): 4x4 tiles (128x128 px)
const BUILDING_FOOTPRINTS = {
  // 1x1 Turrets
  25: { w: 1, h: 1 },
  26: { w: 1, h: 1 },
  27: { w: 1, h: 1 },
  28: { w: 1, h: 1 },
  29: { w: 1, h: 1 },

  // 4x4 Major factories & HQ
  100: { w: 4, h: 4 }, // HEADQUATER
  102: { w: 4, h: 4 }, // MEDIUM_FACTORY
  103: { w: 4, h: 4 }, // HEAVY_FACTORY
  108: { w: 4, h: 4 }, // BOT_FACTORY

  // 3x3 Light & Support structures
  101: { w: 3, h: 3 }, // LIGHT_FACTORY
  104: { w: 3, h: 3 }, // RADAR
  105: { w: 3, h: 3 }, // MINE
  106: { w: 3, h: 3 }, // RESEARCH_STATION
  107: { w: 3, h: 3 }, // AIR_FAN
};

function getBuildingFootprint(typeId) {
  if (BUILDING_FOOTPRINTS[typeId]) return BUILDING_FOOTPRINTS[typeId];
  const tid = parseInt(typeId);
  if (BUILDING_FOOTPRINTS[tid]) return BUILDING_FOOTPRINTS[tid];
  return (tid >= 100) ? { w: 3, h: 3 } : { w: 1, h: 1 };
}

const UNIT_SHORT_NAMES = {
  // Disks & Special Bots
  40: "PVT",
  41: "CODI", 42: "AVEN", 43: "COUG", 44: "GATT", 45: "ACHI", 46: "NAB",
  // Anti-Air
  1: "L-AA", 2: "M-AA", 3: "H-AA",
  // Artillery
  4: "L-ART", 5: "M-ART", 6: "H-ART",
  // Battle Tanks
  7: "L-ARM", 8: "M-ARM", 9: "H-ARM",
  // Flame Tanks
  10: "L-FLM", 11: "M-FLM", 12: "H-FLM",
  // Special / Sonic Tanks
  13: "L-SPC", 14: "M-SPC", 15: "H-SPC",
  // Airforce
  30: "BOMB", 31: "CARR", 32: "FIGH", 33: "TRIP", 34: "METE",
  // Resources / Crates
  16: "GLD1", 17: "GLD2", 18: "GLD3",
  19: "RES1", 20: "RES2", 21: "RES3",
  22: "PWR1", 23: "PWR2", 24: "PWR3"
};

const UNIT_LEVEL_FAMILIES = {
  // Artillery
  4: { family: "ARTI", level: 1, levels: { 1: 4, 2: 5, 3: 6 } },
  5: { family: "ARTI", level: 2, levels: { 1: 4, 2: 5, 3: 6 } },
  6: { family: "ARTI", level: 3, levels: { 1: 4, 2: 5, 3: 6 } },
  // Anti-Air
  1: { family: "ANTIAIR", level: 1, levels: { 1: 1, 2: 2, 3: 3 } },
  2: { family: "ANTIAIR", level: 2, levels: { 1: 1, 2: 2, 3: 3 } },
  3: { family: "ANTIAIR", level: 3, levels: { 1: 1, 2: 2, 3: 3 } },
  // Armor / Battle Tanks
  7: { family: "ARMOR", level: 1, levels: { 1: 7, 2: 8, 3: 9 } },
  8: { family: "ARMOR", level: 2, levels: { 1: 7, 2: 8, 3: 9 } },
  9: { family: "ARMOR", level: 3, levels: { 1: 7, 2: 8, 3: 9 } },
  // Flame Tanks
  10: { family: "FLAME", level: 1, levels: { 1: 10, 2: 11, 3: 12 } },
  11: { family: "FLAME", level: 2, levels: { 1: 10, 2: 11, 3: 12 } },
  12: { family: "FLAME", level: 3, levels: { 1: 10, 2: 11, 3: 12 } },
  // Special / Sonic Tanks
  13: { family: "SPEC", level: 1, levels: { 1: 13, 2: 14, 3: 15 } },
  14: { family: "SPEC", level: 2, levels: { 1: 13, 2: 14, 3: 15 } },
  15: { family: "SPEC", level: 3, levels: { 1: 13, 2: 14, 3: 15 } }
};

// Buildings with selectable start level & max level upgrades (HQ & Factories only)
const BUILDINGS_WITH_LEVELS = new Set([100, 101, 102, 103, 108]);
const UNIT_FACTORIES = new Set([101, 102, 103, 108]);
// Values the original missions use (see sow_toolkit.BUILDING_FULL_HP and
// DEFAULT_BUILDING_PRODUCTION): "health" is a percentage, "max_health" the hit points.
const TURRET_FULL_HP = { 25: 900, 26: 1250, 27: 1540, 28: 2100, 29: 2600 };
const buildingFullHp = (typeId) => TURRET_FULL_HP[typeId] || 13536;
const BUILDING_DEFAULT_PRODUCTION = {
  104: ["FIGHTER"],
  105: ["GOLD_1", "GOLD_2", "GOLD_3"],
  106: ["RESEARCH_1", "RESEARCH_2"],
  107: ["POWER_1", "POWER_2"],
};

const FACTORY_PRODUCIBLE_UNITS = [
  // Battle Tanks
  { id: 7, code: "L_ARMOR", nameCs: "Tank Lvl 1 (L_ARMOR)", nameEn: "Tank Lvl 1 (L_ARMOR)", groupCs: "🛡️ Bojové tanky", groupEn: "🛡️ Battle Tanks" },
  { id: 8, code: "M_ARMOR", nameCs: "Tank Lvl 2 (M_ARMOR)", nameEn: "Tank Lvl 2 (M_ARMOR)", groupCs: "🛡️ Bojové tanky", groupEn: "🛡️ Battle Tanks" },
  { id: 9, code: "H_ARMOR", nameCs: "Tank Lvl 3 (H_ARMOR)", nameEn: "Tank Lvl 3 (H_ARMOR)", groupCs: "🛡️ Bojové tanky", groupEn: "🛡️ Battle Tanks" },
  // Artillery
  { id: 4, code: "L_ARTI", nameCs: "Dělostřelectvo Lvl 1 (L_ARTI)", nameEn: "Artillery Lvl 1 (L_ARTI)", groupCs: "🎯 Dělostřelectvo", groupEn: "🎯 Artillery" },
  { id: 5, code: "M_ARTI", nameCs: "Dělostřelectvo Lvl 2 (M_ARTI)", nameEn: "Artillery Lvl 2 (M_ARTI)", groupCs: "🎯 Dělostřelectvo", groupEn: "🎯 Artillery" },
  { id: 6, code: "H_ARTI", nameCs: "Dělostřelectvo Lvl 3 (H_ARTI)", nameEn: "Artillery Lvl 3 (H_ARTI)", groupCs: "🎯 Dělostřelectvo", groupEn: "🎯 Artillery" },
  // Anti-Air
  { id: 1, code: "L_ANTIAIR", nameCs: "Protivzdušná Lvl 1 (L_ANTIAIR)", nameEn: "Anti-Air Lvl 1 (L_ANTIAIR)", groupCs: "🚀 Protivzdušná obrana", groupEn: "🚀 Anti-Air" },
  { id: 2, code: "M_ANTIAIR", nameCs: "Protivzdušná Lvl 2 (M_ANTIAIR)", nameEn: "Anti-Air Lvl 2 (M_ANTIAIR)", groupCs: "🚀 Protivzdušná obrana", groupEn: "🚀 Anti-Air" },
  { id: 3, code: "H_ANTIAIR", nameCs: "Protivzdušná Lvl 3 (H_ANTIAIR)", nameEn: "Anti-Air Lvl 3 (H_ANTIAIR)", groupCs: "🚀 Protivzdušná obrana", groupEn: "🚀 Anti-Air" },
  // Flame Tanks
  { id: 10, code: "L_FLAME", nameCs: "Plamenomet Lvl 1 (L_FLAME)", nameEn: "Flame Tank Lvl 1 (L_FLAME)", groupCs: "🔥 Plamenomety", groupEn: "🔥 Flame Tanks" },
  { id: 11, code: "M_FLAME", nameCs: "Plamenomet Lvl 2 (M_FLAME)", nameEn: "Flame Tank Lvl 2 (M_FLAME)", groupCs: "🔥 Plamenomety", groupEn: "🔥 Flame Tanks" },
  { id: 12, code: "H_FLAME", nameCs: "Plamenomet Lvl 3 (H_FLAME)", nameEn: "Flame Tank Lvl 3 (H_FLAME)", groupCs: "🔥 Plamenomety", groupEn: "🔥 Flame Tanks" },
  // Special Tanks
  { id: 13, code: "L_SPEC", nameCs: "Speciální tank Lvl 1 (L_SPEC)", nameEn: "Special Tank Lvl 1 (L_SPEC)", groupCs: "⚡ Speciální tanky", groupEn: "⚡ Special Tanks" },
  { id: 14, code: "M_SPEC", nameCs: "Speciální tank Lvl 2 (M_SPEC)", nameEn: "Special Tank Lvl 2 (M_SPEC)", groupCs: "⚡ Speciální tanky", groupEn: "⚡ Special Tanks" },
  { id: 15, code: "H_SPEC", nameCs: "Speciální tank Lvl 3 (H_SPEC)", nameEn: "Special Tank Lvl 3 (H_SPEC)", groupCs: "⚡ Speciální tanky", groupEn: "⚡ Special Tanks" },
  // Mechs & Bots
  { id: 45, code: "ACHILLES", nameCs: "Robot Achilles", nameEn: "Achilles Bot", groupCs: "🤖 Boti a roboti", groupEn: "🤖 Mechs & Bots" },
  { id: 46, code: "ROGON", nameCs: "☢️ NAB (Jaderná bomba / Atomovka)", nameEn: "☢️ NAB (Nuclear Bomb / Rogon)", groupCs: "🤖 Boti a roboti", groupEn: "🤖 Mechs & Bots" },
  { id: 41, code: "CODIAK", nameCs: "Robot Kodiak", nameEn: "Kodiak Bot", groupCs: "🤖 Boti a roboti", groupEn: "🤖 Mechs & Bots" },
  { id: 42, code: "AVENGER", nameCs: "Robot Mstitel (Avenger)", nameEn: "Avenger Bot", groupCs: "🤖 Boti a roboti", groupEn: "🤖 Mechs & Bots" },
  { id: 43, code: "COUGAR", nameCs: "Robot Jaguár (Cougar)", nameEn: "Cougar Bot", groupCs: "🤖 Boti a roboti", groupEn: "🤖 Mechs & Bots" },
  { id: 44, code: "GATTLING", nameCs: "Robot Rotačák (Gatling)", nameEn: "Gatling Bot", groupCs: "🤖 Boti a roboti", groupEn: "🤖 Mechs & Bots" },
  // Airforce
  { id: 32, code: "FIGHTER", nameCs: "Stíhač (Fighter)", nameEn: "Fighter", groupCs: "✈️ Letectvo", groupEn: "✈️ Airforce" },
  { id: 30, code: "BOMBER", nameCs: "Bombardér (Bomber)", nameEn: "Bomber", groupCs: "✈️ Letectvo", groupEn: "✈️ Airforce" },
  { id: 31, code: "CARRIER", nameCs: "Nosič (Carrier)", nameEn: "Carrier", groupCs: "✈️ Letectvo", groupEn: "✈️ Airforce" },
  { id: 33, code: "TRIPLER", nameCs: "Trojan (Tripler)", nameEn: "Tripler", groupCs: "✈️ Letectvo", groupEn: "✈️ Airforce" },
  { id: 34, code: "METEOR", nameCs: "Meteor", nameEn: "Meteor", groupCs: "✈️ Letectvo", groupEn: "✈️ Airforce" }
];

const TEAM_COLORS = {
  player: { fill: "rgba(0, 229, 255, 0.35)", stroke: "#00e5ff", text: "#ffffff" },
  enemy: { fill: "rgba(255, 51, 102, 0.4)", stroke: "#ff3366", text: "#ffffff" },
  neutral: { fill: "rgba(255, 204, 0, 0.35)", stroke: "#ffd600", text: "#ffffff" }
};

// ==============================================================================
// Localization (CZ & EN)
// ==============================================================================

const I18N = {
  cs: {
    // Navigation & Header
    labelGame: "Hra:",
    labelMission: "Mise:",
    btnSaveCustom: "Uložit jako...",
    btnSaveCustomTitle: "Uložit aktuální mapu pod novým názvem do vlastních map",
    btnSaveCustomConfirm: "Uložit mapu",
    saveCustomModalTitle: "💾 Uložit jako vlastní mapu",
    labelCustomMapName: "Název vlastní mapy:",
    customMapNameHint: "Bude uloženo do složky custom_levels a přidáno do nabídky misí a sad map.",
    btnUnlockAll: "Odemknout mise",
    btnUnlockAllTitle: "Odemkne všechna území a mise kampaně v profilu hráče bez nutnosti lineárního postupu",
    btnTerrainGen: "Generátor terénu",
    btnTerrainGenTitle: "Procedurální náhodný generátor terénu a misí",
    btnInstall: "Nainstalovat do hry",
    btnInstallTitle: "Zkompiluje .EDT a nasadí do hry se zálohou",
    btnRestore: "Obnovit originál",
    btnRestoreTitle: "Obnoví původní misi ze zálohy",
    btnLaunch: "Spustit hru",
    btnLaunchTitle: "Spustí State of War přes Steam nebo místní launcher",
    langSwitchTitle: "Přepnout jazyk / Switch Language",

    // Toolbar
    btnUndo: "↩️ Zpět",
    btnUndoTitle: "Krok zpět (Ctrl+Z)",
    btnRedo: "↪️ Vpřed",
    btnRedoTitle: "Krok vpřed (Ctrl+Y)",
    toolPan: "✋ Vybrat / Posunout",
    toolPanTitle: "Prohlížení a výběr (Tah myší / Kolečko)",
    toolAdd: "➕ Přidat entitu",
    toolAddTitle: "Režim přidávání nových entit kliknutím",
    btnGrid: "🏁 Mřížka",
    btnGridTitle: "Zapnout/vypnout mřížku",
    btnZones: "🛡️ Zóny stavění",
    btnZonesTitle: "Zobrazit/skrýt zóny povolené pro stavbu věží a budov",
    btnResetView: "🎯 Reset kamery",
    btnResetViewTitle: "Vycentrovat na střed mapy",

    // Add Entity Bar
    labelEntityType: "Nová entita:",
    labelOwner: "Tým:",
    hintClickMap: "(Klikni do mapy pro umístění)",
    optgroupBases: "Základny a továrny",
    optgroupTurrets: "Obranné věže",
    optgroupUnits: "Bojové jednotky",

    // Tabs
    tabRules: "⚙️ Pravidla mise",
    tabEntity: "🎯 Detail entity",
    tabList: "📋 Seznam",
    tabMapSets: "🗺️ Sady map",

    // Map Sets Tab
    mapSetsCardHeader: "🗺️ Sady map pro kampaň",
    labelActiveSet: "Aktivní sada map:",
    mapSetNew: "Nová sada",
    mapSetSave: "Uložit sadu",
    mapSetActivate: "Aktivovat a hrát tuto sadu",
    mapSetRestore: "Obnovit původní kampaň",
    mapSetSlotsHeader: "Přiřazení misí (Sloty M01 - M22)",
    campaignMissionsGroup: "Mise kampaně",
    customMapsGroup: "Vlastní mapy",
    optCustomNew: "Nová vlastní mapa...",
    labelGenCustomName: "Název nové vlastní mapy:",

    // Integrity Diagnostics
    integrityTitle: "Kontrola integrity a platnosti mapy",
    integrityBadgeOk: "Bez chyb",
    integrityBadgeWarn: (n) => `${n} Varování`,
    integrityBadgeErr: (n) => `${n} Kritických chyb`,
    integrityModalTitle: "🛡️ Kontrola integrity a platnosti mapy",
    integrityModalDesc: "Automatická diagnostika chyb, které by mohly způsobit pád hry nebo okamžitou prohru:",
    integrityAutoFix: "Rychlá automatická oprava",
    integrityNoIssues: "Mapa je v naprostém pořádku! Všechna velitelství, PVT disky a pozice jsou validní.",

    // Mission Rules Tab
    rulesResources: "💰 Startovní suroviny",
    labelPCredits: "Kredity hráče",
    labelPResearch: "Výzkum hráče",
    labelNCredits: "Kredity nepřítele",
    labelNResearch: "Výzkum nepřítele",

    rulesAirforce: "✈️ Vzdušné síly (Airforce)",
    tableAircraft: "Letoun",
    tablePlayer: "Hráč",
    tableEnemy: "Nepřítel",
    aircraftFighter: "Stíhač (Fighter)",
    aircraftBomber: "Bombardér (Bomber)",
    aircraftCarrier: "Výsadek (Carrier)",
    aircraftTripler: "Trojan (Tripler)",
    aircraftMeteor: "Meteority (Meteor)",

    rulesTurrets: "🛡️ Povolené obranné věže",
    playerTurrets: "Hráč",
    enemyTurrets: "Nepřítel",
    turretDefence: "Dělová věž",
    turretAntiair: "Protivzdušná",
    turretIon: "Plazmová (Ion)",
    turretLed: "Laserová (LED)",
    turretCluster: "Kazetová",

    rulesDisk: "🛸 PVT Disk (Advancer)",
    labelPDiskAttack: "Útok disku hráče",
    labelNDiskAttack: "Útok disku nepřítele",
    labelPDiskRebuild: "Auto-oživení hráče",
    labelNDiskRebuild: "Auto-oživení nepřítele",

    rulesTimeLimit: "⏳ Časový limit mise",
    labelTimeLimitEnabled: "Aktivovat časový limit",
    labelTimeLimitSeconds: "Čas (v minutách)",
    rulesBriefing: "📜 Briefing mise",
    briefingHint: "Texty, které hra ukáže před misí. U vlastní mapy se zapíšou do hry až při aktivaci sady map, u mise kampaně hned při uložení (se zálohou). Video briefingu zůstává původní.",
    labelBriefingTerritory: "Název (řádek „Souřadnice / Území“)",
    labelBriefingText: "Text briefingu",
    labelBriefingObjective: "Cíl mise",
    labelTimeLimitType: "Výsledek po vypršení",
    limitVictory: "Vítězství (Victory)",
    limitFail: "Prohra (Defeat)",
    limitReinforcement: "Příchod posil (Reinforcements)",

    // Entity Inspector Tab
    inspSelectPrompt: "👈 Klikni na budovu nebo jednotku na mapě pro její úpravu.",
    inspType: "Typ:",
    inspOwnerLabel: "Vlastník (Tým):",
    inspOwnerPlayer: "Hráč (Modrá)",
    inspOwnerEnemy: "Nepřítel (Červená)",
    inspOwnerNeutral: "Neutrální (Žlutá)",
    inspHealth: "Životy (%)",
    inspLevel: "Aktuální úroveň (Level)",
    inspMaxLevel: "Maximální úroveň (Max Lvl)",
    inspSatellite: "Satelitní režim",
    inspUnitLevel: "Úroveň jednotky (Tier):",
    labelStartLevel: "Level:",
    labelMaxLevel: "Max:",
    labelUnitTier: "Úroveň:",
    inspDeleteBtn: "🗑️ Smazat entitu",
    addCategoryBuilding: "Budova",
    addCategoryUnit: "Jednotka",
    coordTile: "Dlaždice",
    coordPixel: "Pixely",
    filterPlaceholder: "Filtrovat budovy a jednotky...",
    factoryProdTitle: "🛠️ Výroba jednotek v továrně:",
    factoryProdTitlePopup: "🛠️ Vyráběné jednotky (min 1, max 3):",
    prodCount1: "1 jednotka",
    prodCount2: "2 jednotky",
    prodCount3: "3 jednotky",
    slot1Title: "1. Jednotka:",
    slot2Title: "2. Jednotka:",
    slot3Title: "3. Jednotka:",
    slotUnlockedStart: "✅ Od začátku (Lvl 1)",
    slotReqPvtLvl2: "🔒 Vyžaduje PVT upgrade (Lvl 2)",
    slotReqPvtLvl3: "🔒 Vyžaduje PVT upgrade (Lvl 3)",
    allowPvtUpgrade: "🛸 Povolit PVT upgrade továrny (PVT diskem)",

    // Launch Modal
    launchModalTitle: "🚀 Spuštění hry State of War",
    launchModalDesc: "Hru lze spustit dvěma způsoby:",
    launchSteamTitle: "1. Přes Steam (doporučeno na PC):",
    launchSteamDesc: "Kliknutím se aktivuje oficiální Steam spouštěč:",
    launchSteamBtn: "▶️ Otevřít ve Steamu (steam://rungameid/744900)",
    launchBatTitle: "2. Přes BAT skript na Windows:",
    launchBatDesc: "Ve složce hry byl vytvořen skript <code id=\"batPathDisplay\">spustit_hru.bat</code>. Na hostitelském Windows na něj stačí dvakrát kliknout.",

    // Terrain Generator Modal
    terrainModalTitle: "🎲 Náhodný generátor terénu & misí",
    genBiomeLabel: "Biom / Vzhled povrchu:",
    biomeTemperate: "🌲 Zelené údolí (Temperate)",
    biomeDesert: "🏜️ Písečné kaňony (Desert)",
    biomeSnow: "❄️ Arktická pustina (Snow)",
    biomeVolcanic: "🌋 Sopečné peklo (Volcanic)",
    genSizeLabel: "Velikost mapy:",
    size64: "64 × 64 (2048px)",
    size96: "96 × 80 (3072px)",
    genStyleLabel: "Styl terénu:",
    styleValleys: "Kaňony a soutěsky",
    styleIslands: "Ostrovy a jezera",
    styleArena: "Centrální aréna",
    styleHighlands: "Horská plošina",
    genSymmetryLabel: "Symetrie:",
    symRotational: "Rotační 180° (Férové)",
    symHorizontal: "Horizontální",
    symVertical: "Vertikální",
    symNone: "Žádná (Asymetrie)",
    genTargetLabel: "Cílový slot mise:",
    genObstaclesLabel: "Hustota překážek (Hory/Voda):",
    genTurretsLabel: "Hustota stavebních zón (Věže):",
    genSeedLabel: "Semínko generátoru (Seed):",
    btnNewSeed: "🎲 Nové",
    genBasesLabel: "Vygenerovat základny (HQ, továrny, doly, jednotky)",
    genGeneratingText: "Generuji procedurální terén...",
    genPreviewPlaceholder: "Klikněte na „Přegenerovat náhled“ pro zobrazení",
    btnPreview: "Přegenerovat náhled",
    btnApply: "Aplikovat do mise a načíst",
    btnClose: "Zavřít",

    // Dynamic Notifications & Dialogs
    notifUndo: "Krok zpět (Undo)",
    notifRedo: "Krok vpřed (Redo)",
    notifLevelLoaded: (name, w, h) => `Načtena mise ${name} (${w}×${h} dlaždic)`,
    notifDeletedDblClick: (name) => `🗑️ Smazáno dvouklikem: ${name} (lze vrátit pomocí Ctrl+Z)`,
    notifDeleted: (name) => `Smazána entita: ${name}`,
    notifBuildingAdded: (name, x, y) => `Přidána budova ${name} na [${x}, ${y}]`,
    notifUnitAdded: (name, x, y) => `Přidána jednotka ${name} na [${x}, ${y}]`,
    notifCannotPlaceBuilding: (name, reason) => `🚫 Nelze postavit ${name}: ${reason}`,
    notifCannotPlaceUnit: (reason) => `🚫 Nelze umístit jednotku: ${reason}`,
    reasonImpassable: "Neschůdný terén (voda/skála)",
    reasonTurretForbidden: "Na tomto terénu nelze stavět věže",
    reasonOutOfBounds: "Mimo hranice mapy",
    reasonOccupied: (name) => `Místo je obsazeno budovou ${name}`,
    reasonUnitGround: "Neprůchodný terén pro pozemní jednotky",
    confirmRestore: (name) => `Opravdu si přeješ obnovit původní originální misi ${name}?`,
    genApplyConfirm: (name) => `Opravdu chcete přepsat misi ${name.toUpperCase()} nově vygenerovaným terénem?\n\nPůvodní soubory (.edt, .map, .srf) budou bezpečně zazálohovány jako .orig.`,
    genApplyingText: "⏳ Generuji a zapisuji do hry...",
    badgeObstacles: (pct) => `Překážky: ${pct}%`,
    badgeBuildings: (n) => `Budovy: ${n}`,
    badgeUnits: (n) => `Jednotky: ${n}`,
    badgeSeed: (s) => `Semínko mapy: #${s}`,
    notifUnlockedAll: "🎉 Všechny mise kampaně byly úspěšně odemčeny!",
    notifCustomSaved: (name) => `Vlastní mapa '${name}' byla úspěšně uložena!`,
    labelOriginalGame: "Původní hra",
    labelExpansion: "Datadisk",
    btnRepaintSurface: "Překreslit grafiku této mapy",
    repaintSuccess: "Grafika povrchu terénu byla úspěšně překreslena a uložena!",

    // Air Drops, Minimap, Zone Painter & Custom Image Upload
    toolAirDrop: "🪂 Výsadek",
    toolAirDropTitle: "Vytvořit výsadek jednotek (začátek mise nebo posily)",
    optAirDrop: "🪂 Výsadek / Air Drop (Start mise nebo posily)",
    minimapTitle: "🧭 Radar (Minimapa)",
    minimapToggleTitle: "Skrýt / Zobrazit radar",
    minimapHint: "Kliknutím posunout",
    labelDropTime: "⏱️ Čas příletu výsadku (sekundy):",
    hintDropTime: "0s = Ihned při začátku mise | >0s = Posily během mise",
    labelDropUnits: "🪂 Jednotky výsadku (1 až 4 jednotky):",
    btnAddDropUnit: "➕ Přidat jednotku do výsadku",
    toolZones: "🧱 Malovat zóny",
    toolZonesTitle: "Klikem nebo tažením myší nastavte, které čtverce jsou stavitelné (buildable) a které ne",
    labelZoneMode: "Typ čtverce:",
    zoneBuildable: "✅ Buildable + Průchozí (Zelená)",
    zoneTurretOnly: "🛡️ Jen věže / Neprůchozí pro tanky (Modrá)",
    zoneBlocked: "🚫 Nebuildable / Překážka (Červená)",
    labelZoneMethod: "Nástroj:",
    zoneMethodBrush: "🖌️ Štětec (klik / tah)",
    zoneMethodRect: "🟦 Výběr obdélníkem",
    labelBrushSize: "Velikost:",
    btnZoneFillAll: "✅ Vše Buildable",
    btnZoneFillAllTitle: "Nastavit celou mapu jako Buildable",
    btnZoneBlockAll: "🚫 Vše Blocked",
    btnZoneBlockAllTitle: "Nastavit celou mapu jako Blocked",
    hintZonePaint: "👉 Levé tlačítko: malovat | Pravé tlačítko: přepnout opačně (Buildable ↔ Blocked)",
    btnDone: "✖ Hotovo",
    tabModeGenerate: "🎲 Náhodný generátor",
    tabModeUpload: "🖼️ Nahrát vlastní obrázek",
    labelUploadImage: "🖼️ Vybrat vlastní obrázek terénu:",
    uploadDropzoneText: "<span style=\"font-size:1.6rem;\">📂</span><br><strong>Klikněte pro výběr obrázku</strong> nebo jej sem přetáhněte<br><small style=\"color:var(--text-muted);\">PNG, JPG, BMP, WebP (automaticky se přizpůsobí velikosti mapy)</small>",
    labelUploadSize: "Velikost mapy (čtvercová síť):",
    uploadSize64: "64 × 64 čtverců (2048×2048 px)",
    uploadSize96: "96 × 80 čtverců (3072×2560 px)",
    labelUploadDefaultZone: "Výchozí stav čtverců po nahrání:",
    optDefaultBuildable: "✅ Vše stavitelné (klikem/tažením označím překážky)",
    optDefaultBlocked: "🚫 Vše zakázané (klikem/tažením povolím stavební zóny)",
    uploadHintBox: "💡 Po nahrání se obrázek automaticky rozdělí na čtvercovou síť a zapne se nástroj <b>🧱 Malovat zóny</b>, kde si kliknutím nebo tažením myší vyberete, které čtverce jsou buildable a které ne.",
    btnUploadApply: "Vytvořit mapu z obrázku a upravit zóny",
    uploadPreviewPrompt: "Vyberte obrázek vlevo – rozdělí se na čtvercovou síť pro úpravu zón.",
    uploadPreviewReady: (name, w, h) => `🖼️ <b>${name}</b> | Rozděleno na síť <b>${w}×${h}</b> čtverců (${w * 32}×${h * 32} px)`,
    errNoImageSelected: "Nejprve vyberte obrázek!",
    errNoTargetSlot: "Vyberte cílový slot mise!",
    notifAllBuildable: "✅ Celá mapa nastavena jako Buildable",
    notifAllBlocked: "🚫 Celá mapa nastavena jako Blocked",
    notifDropMaxUnits: "Výsadek pojme maximálně 4 jednotky.",
    airDropName: "Výsadek",
    airDropStart: "Start mise",
    airDropUnitsShort: (n) => `${n} jedn.`
  },

  en: {
    // Navigation & Header
    labelGame: "Game:",
    labelMission: "Mission:",
    btnSaveCustom: "Save As...",
    btnSaveCustomTitle: "Save current map with a new name into custom maps",
    btnSaveCustomConfirm: "Save Map",
    saveCustomModalTitle: "💾 Save as Custom Map",
    labelCustomMapName: "Custom Map Name:",
    customMapNameHint: "Will be saved into custom_levels and added to mission and map set menus.",
    btnUnlockAll: "Unlock Missions",
    btnUnlockAllTitle: "Unlock all campaign territories and missions in player profile without linear progression",
    btnTerrainGen: "Terrain Generator",
    btnTerrainGenTitle: "Procedural random terrain and mission generator",
    btnInstall: "Install to Game",
    btnInstallTitle: "Compile .EDT and deploy into game with automatic backup",
    btnRestore: "Restore Original",
    btnRestoreTitle: "Restore original mission files from backup",
    btnLaunch: "Launch Game",
    btnLaunchTitle: "Launch State of War via Steam or local script",
    langSwitchTitle: "Switch Language / Přepnout jazyk",

    // Toolbar
    btnUndo: "↩️ Undo",
    btnUndoTitle: "Step back (Ctrl+Z)",
    btnRedo: "↪️ Redo",
    btnRedoTitle: "Step forward (Ctrl+Y)",
    toolPan: "✋ Select / Pan",
    toolPanTitle: "Inspect & select (Drag / Mouse wheel)",
    toolAdd: "➕ Add Entity",
    toolAddTitle: "Click on map to place new entities",
    btnGrid: "🏁 Grid",
    btnGridTitle: "Toggle grid overlay",
    btnZones: "🛡️ Build Zones",
    btnZonesTitle: "Toggle building & turret buildable zones overlay",
    btnResetView: "🎯 Reset Camera",
    btnResetViewTitle: "Center camera on map",

    // Add Entity Bar
    labelEntityType: "New Entity:",
    labelOwner: "Team:",
    hintClickMap: "(Click map to place)",
    optgroupBases: "Bases & Factories",
    optgroupTurrets: "Defense Turrets",
    optgroupUnits: "Combat Units",

    // Tabs
    tabRules: "⚙️ Mission Rules",
    tabEntity: "🎯 Entity Details",
    tabList: "📋 List",
    tabMapSets: "🗺️ Map Sets",

    // Map Sets Tab
    mapSetsCardHeader: "🗺️ Campaign Map Sets",
    labelActiveSet: "Active Map Set:",
    mapSetNew: "New Set",
    mapSetSave: "Save Set",
    mapSetActivate: "Activate & Play this Set",
    mapSetRestore: "Restore Original Campaign",
    mapSetSlotsHeader: "Mission Assignments (Slots M01 - M22)",
    campaignMissionsGroup: "Campaign Missions",
    customMapsGroup: "Custom Maps",
    optCustomNew: "New Custom Map...",
    labelGenCustomName: "New Custom Map Name:",

    // Integrity Diagnostics
    integrityTitle: "Map Integrity & Sanity Checker",
    integrityBadgeOk: "No Errors",
    integrityBadgeWarn: (n) => `${n} Warnings`,
    integrityBadgeErr: (n) => `${n} Critical Errors`,
    integrityModalTitle: "🛡️ Map Integrity & Sanity Checker",
    integrityModalDesc: "Automated diagnostics of errors that would crash the game or cause immediate defeat:",
    integrityAutoFix: "Quick Auto-Fix",
    integrityNoIssues: "Map is completely valid! All headquarters, PVT disks and positions are verified.",

    // Mission Rules Tab
    rulesResources: "💰 Starting Resources",
    labelPCredits: "Player Credits",
    labelPResearch: "Player Research",
    labelNCredits: "Enemy Credits",
    labelNResearch: "Enemy Research",

    rulesAirforce: "✈️ Airforce Capacity",
    tableAircraft: "Aircraft",
    tablePlayer: "Player",
    tableEnemy: "Enemy",
    aircraftFighter: "Fighter",
    aircraftBomber: "Bomber",
    aircraftCarrier: "Carrier",
    aircraftTripler: "Tripler",
    aircraftMeteor: "Meteor",

    rulesTurrets: "🛡️ Allowed Defense Turrets",
    playerTurrets: "Player",
    enemyTurrets: "Enemy",
    turretDefence: "Gun Turret",
    turretAntiair: "Anti-Air",
    turretIon: "Plasma (Ion)",
    turretLed: "Laser (LED)",
    turretCluster: "Cluster",

    rulesDisk: "🛸 PVT Disk (Advancer)",
    labelPDiskAttack: "Player Disk Attack",
    labelNDiskAttack: "Enemy Disk Attack",
    labelPDiskRebuild: "Player Auto-Rebuild",
    labelNDiskRebuild: "Enemy Auto-Rebuild",

    rulesTimeLimit: "⏳ Mission Time Limit",
    labelTimeLimitEnabled: "Enable Time Limit",
    labelTimeLimitSeconds: "Time (in minutes)",
    rulesBriefing: "📜 Mission briefing",
    briefingHint: "Texts the game shows before the mission. For a custom map they are written into the game when the map set is activated, for a campaign mission when it is saved (with a backup). The briefing video stays the original one.",
    labelBriefingTerritory: "Name (\"Coordinate / Battle ground\" line)",
    labelBriefingText: "Briefing text",
    labelBriefingObjective: "Objective",
    labelTimeLimitType: "Outcome on Expiry",
    limitVictory: "Victory",
    limitFail: "Defeat",
    limitReinforcement: "Reinforcements",

    // Entity Inspector Tab
    inspSelectPrompt: "👈 Click a building or unit on the map to inspect and edit.",
    inspType: "Type:",
    inspOwnerLabel: "Owner (Team):",
    inspOwnerPlayer: "Player (Blue/Gold)",
    inspOwnerEnemy: "Enemy (Red)",
    inspOwnerNeutral: "Neutral (Yellow)",
    inspHealth: "Health (%)",
    inspLevel: "Current Level",
    inspMaxLevel: "Max Level (Upgrades)",
    inspSatellite: "Satellite Mode",
    inspUnitLevel: "Unit Level (Tier):",
    labelStartLevel: "Level:",
    labelMaxLevel: "Max:",
    labelUnitTier: "Tier:",
    inspDeleteBtn: "🗑️ Delete Entity",
    addCategoryBuilding: "Building",
    addCategoryUnit: "Unit",
    coordTile: "Tile",
    coordPixel: "Pixels",
    filterPlaceholder: "Filter buildings and units...",
    factoryProdTitle: "🛠️ Factory Unit Production:",
    factoryProdTitlePopup: "🛠️ Produced Units (min 1, max 3):",
    prodCount1: "1 Unit",
    prodCount2: "2 Units",
    prodCount3: "3 Units",
    slot1Title: "1st Unit:",
    slot2Title: "2nd Unit:",
    slot3Title: "3rd Unit:",
    slotUnlockedStart: "✅ From start (Lvl 1)",
    slotReqPvtLvl2: "🔒 Requires PVT upgrade (Lvl 2)",
    slotReqPvtLvl3: "🔒 Requires PVT upgrade (Lvl 3)",
    allowPvtUpgrade: "🛸 Allow PVT upgrades on this factory (by PVT disk)",

    // Launch Modal
    launchModalTitle: "🚀 Launch State of War",
    launchModalDesc: "The game can be launched in two ways:",
    launchSteamTitle: "1. Via Steam (Recommended on PC):",
    launchSteamDesc: "Clicking opens the official Steam launcher:",
    launchSteamBtn: "▶️ Open in Steam (steam://rungameid/744900)",
    launchBatTitle: "2. Via BAT Script on Windows:",
    launchBatDesc: "A helper script <code id=\"batPathDisplay\">spustit_hru.bat</code> has been created in the game directory. Double-click it on Windows.",

    // Terrain Generator Modal
    terrainModalTitle: "🎲 Random Terrain & Mission Generator",
    genBiomeLabel: "Biome / Surface Theme:",
    biomeTemperate: "🌲 Temperate Valley",
    biomeDesert: "🏜️ Desert Canyons",
    biomeSnow: "❄️ Arctic Tundra",
    biomeVolcanic: "🌋 Volcanic Ash",
    genSizeLabel: "Map Size:",
    size64: "64 × 64 (2048px)",
    size96: "96 × 80 (3072px)",
    genStyleLabel: "Terrain Style:",
    styleValleys: "Canyons & Passes",
    styleIslands: "Islands & Lakes",
    styleArena: "Central Arena",
    styleHighlands: "Highland Plateau",
    genSymmetryLabel: "Symmetry:",
    symRotational: "Rotational 180° (Fair)",
    symHorizontal: "Horizontal Mirror",
    symVertical: "Vertical Mirror",
    symNone: "None (Asymmetric)",
    genTargetLabel: "Target Mission Slot:",
    genObstaclesLabel: "Obstacle Density (Rocks/Water):",
    genTurretsLabel: "Build Zones Density (Turrets):",
    genSeedLabel: "Generator Seed:",
    btnNewSeed: "🎲 Random",
    genBasesLabel: "Generate Starting Bases (HQ, factories, mines, units)",
    genGeneratingText: "Generating procedural terrain...",
    genPreviewPlaceholder: "Click 'Refresh Preview' to generate map preview",
    btnPreview: "Refresh Preview",
    btnApply: "Apply to Mission & Load",
    btnClose: "Close",

    // Dynamic Notifications & Dialogs
    notifUndo: "Step back (Undo)",
    notifRedo: "Step forward (Redo)",
    notifLevelLoaded: (name, w, h) => `Loaded mission ${name} (${w}×${h} tiles)`,
    notifDeletedDblClick: (name) => `🗑️ Deleted by double-click: ${name} (Ctrl+Z to undo)`,
    notifDeleted: (name) => `Deleted entity: ${name}`,
    notifBuildingAdded: (name, x, y) => `Added building ${name} at [${x}, ${y}]`,
    notifUnitAdded: (name, x, y) => `Added unit ${name} at [${x}, ${y}]`,
    notifCannotPlaceBuilding: (name, reason) => `🚫 Cannot place ${name}: ${reason}`,
    notifCannotPlaceUnit: (reason) => `🚫 Cannot place unit: ${reason}`,
    reasonImpassable: "Impassable terrain (water/rocks)",
    reasonTurretForbidden: "Building/turret construction forbidden here",
    reasonOutOfBounds: "Outside map boundaries",
    reasonOccupied: (name) => `Location already occupied by ${name}`,
    reasonUnitGround: "Impassable terrain for ground units",
    confirmRestore: (name) => `Are you sure you want to restore original mission ${name}?`,
    genApplyConfirm: (name) => `Are you sure you want to overwrite mission ${name.toUpperCase()} with this new procedural terrain?\n\nOriginal files (.edt, .map, .srf) will be safely backed up as .orig.`,
    genApplyingText: "⏳ Generating and installing into game...",
    badgeObstacles: (pct) => `Obstacles: ${pct}%`,
    badgeBuildings: (n) => `Buildings: ${n}`,
    badgeUnits: (n) => `Units: ${n}`,
    badgeSeed: (s) => `Map Seed: #${s}`,
    notifUnlockedAll: "🎉 All campaign missions have been successfully unlocked!",
    notifCustomSaved: (name) => `Custom map '${name}' successfully saved!`,
    labelOriginalGame: "Base Game",
    labelExpansion: "Expansion",
    btnRepaintSurface: "Redraw Map Surface",
    repaintSuccess: "Map visual surface successfully repainted and saved!",

    // Air Drops, Minimap, Zone Painter & Custom Image Upload
    toolAirDrop: "🪂 Air Drop",
    toolAirDropTitle: "Create unit air drop (mission start or reinforcements)",
    optAirDrop: "🪂 Air Drop (Mission start or reinforcements)",
    minimapTitle: "🧭 Radar (Minimap)",
    minimapToggleTitle: "Show / Hide radar",
    minimapHint: "Click to pan",
    labelDropTime: "⏱️ Air Drop Arrival Time (seconds):",
    hintDropTime: "0s = Immediate at mission start | >0s = Reinforcements during mission",
    labelDropUnits: "🪂 Air Drop Units (1 to 4 units):",
    btnAddDropUnit: "➕ Add Unit to Air Drop",
    toolZones: "🧱 Paint Zones",
    toolZonesTitle: "Click or drag mouse to set which tiles are buildable and which are blocked",
    labelZoneMode: "Tile Type:",
    zoneBuildable: "✅ Buildable + Passable (Green)",
    zoneTurretOnly: "🛡️ Turrets Only / Ground Blocked (Blue)",
    zoneBlocked: "🚫 Non-Buildable / Obstacle (Red)",
    labelZoneMethod: "Tool:",
    zoneMethodBrush: "🖌️ Brush (Click / Drag)",
    zoneMethodRect: "🟦 Rectangle Selection",
    labelBrushSize: "Size:",
    btnZoneFillAll: "✅ All Buildable",
    btnZoneFillAllTitle: "Set entire map as Buildable",
    btnZoneBlockAll: "🚫 All Blocked",
    btnZoneBlockAllTitle: "Set entire map as Blocked",
    hintZonePaint: "👉 Left click: paint | Right click: toggle opposite (Buildable ↔ Blocked)",
    btnDone: "✖ Done",
    tabModeGenerate: "🎲 Random Generator",
    tabModeUpload: "🖼️ Upload Custom Image",
    labelUploadImage: "🖼️ Select Custom Terrain Image:",
    uploadDropzoneText: "<span style=\"font-size:1.6rem;\">📂</span><br><strong>Click to select an image</strong> or drag &amp; drop it here<br><small style=\"color:var(--text-muted);\">PNG, JPG, BMP, WebP (auto-resized to map dimensions)</small>",
    labelUploadSize: "Map Size (Square Grid):",
    uploadSize64: "64 × 64 tiles (2048×2048 px)",
    uploadSize96: "96 × 80 tiles (3072×2560 px)",
    labelUploadDefaultZone: "Default tile state after upload:",
    optDefaultBuildable: "✅ All Buildable (click/drag to mark obstacles)",
    optDefaultBlocked: "🚫 All Blocked (click/drag to allow build zones)",
    uploadHintBox: "💡 After upload, the image is split into a square grid and the <b>🧱 Paint Zones</b> tool activates so you can click or drag to choose which tiles are buildable.",
    btnUploadApply: "Create Map from Image & Edit Zones",
    uploadPreviewPrompt: "Select an image on the left – it will be divided into a square grid for zone editing.",
    uploadPreviewReady: (name, w, h) => `🖼️ <b>${name}</b> | Split into <b>${w}×${h}</b> tile grid (${w * 32}×${h * 32} px)`,
    errNoImageSelected: "Please select an image first!",
    errNoTargetSlot: "Please select a target mission slot!",
    notifAllBuildable: "✅ Entire map set to Buildable",
    notifAllBlocked: "🚫 Entire map set to Blocked",
    notifDropMaxUnits: "Air drop supports at most 4 units.",
    airDropName: "Air Drop",
    airDropStart: "Start",
    airDropUnitsShort: (n) => `${n} units`
  }
};

class LevelEditor {
  constructor() {
    this.canvas = document.getElementById("mapCanvas");
    this.ctx = this.canvas.getContext("2d");
    this.container = document.getElementById("canvasContainer");
    this.tooltip = document.getElementById("mapTooltip");

    this.currentLang = localStorage.getItem("sow_editor_lang") || "cs";

    this.games = [];
    this.currentGame = "base";
    this.currentLevel = "M01";
    this.customLevels = [];
    this.mapSets = [];
    this.currentMapSet = null;
    this.validationIssues = [];
    this.allUnitTypes = [];

    // Map Dimensions & Data
    this.mapWidth = 64;
    this.mapHeight = 64;
    this.levelData = null;
    this.mapImage = null;
    this.isImageLoaded = false;
    this.tileFlags = null;

    // Viewport & Pan / Zoom State
    this.scale = 0.5;
    this.panX = 0;
    this.panY = 0;
    this.isPanning = false;
    this.startPan = { x: 0, y: 0 };

    // Editor Tools & Overlays
    this.currentTool = "pan";
    this.showGrid = false;
    this.showBuildZones = false;
    this.lastGeneratedTerrainData = null;
    this.lastGeneratedTerrainCanvas = null;
    this.uploadedImageDataUrl = null;
    this.isPaintingZones = null;
    this.zoneRectStart = null;
    this.zoneRectEnd = null;

    // Selection & Drag State
    this.selectedEntity = null;
    this.draggingEntity = null;
    this.hoverCoords = { x: 0, y: 0, tileX: 0, tileY: 0 };
    this.dragSnapshot = null;
    this.hasMovedDrag = false;

    // History (Undo / Redo)
    this.undoStack = [];
    this.redoStack = [];
    this.maxHistory = 50;

    this.init();
  }

  t(key, ...args) {
    const lang = this.currentLang || "cs";
    const dict = I18N[lang] || I18N.cs;
    const val = dict[key] !== undefined ? dict[key] : (I18N.cs[key] !== undefined ? I18N.cs[key] : key);
    if (typeof val === "function") {
      return val(...args);
    }
    return val;
  }

  setLanguage(lang) {
    if (!I18N[lang]) lang = "cs";
    this.currentLang = lang;
    localStorage.setItem("sow_editor_lang", lang);
    document.documentElement.lang = lang;

    // Update switcher buttons
    document.querySelectorAll(".lang-btn").forEach(btn => {
      btn.classList.toggle("active", btn.dataset.lang === lang);
    });

    // Update text elements
    document.querySelectorAll("[data-i18n]").forEach(el => {
      const key = el.dataset.i18n;
      const text = this.t(key);
      if (text) {
        if (text.includes("<") || text.includes("&")) {
          el.innerHTML = text;
        } else {
          el.textContent = text;
        }
      }
    });

    // Update title tooltips
    document.querySelectorAll("[data-i18n-title]").forEach(el => {
      const key = el.dataset.i18nTitle;
      const text = this.t(key);
      if (text) el.title = text;
    });

    // Update placeholders
    document.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
      const key = el.dataset.i18nPlaceholder;
      const text = this.t(key);
      if (text) el.placeholder = text;
    });

    // Update optgroup labels
    document.querySelectorAll("[data-i18n-label]").forEach(el => {
      const key = el.dataset.i18nLabel;
      const text = this.t(key);
      if (text) el.label = text;
    });

    this.updateGameSelectLabels();
    this.updateMapSetSelectLabels();
    this.renderMapSetSlots();
    this.populateFactoryProdSelects();
    this.updateEntityInspector();
    this.updateEntitiesList();
    if (this.selectedEntity?.type === "air_drop" && this.levelData?.air_drops) {
      const drop = this.levelData.air_drops[this.selectedEntity.index];
      if (drop) this.renderDropUnitsList(drop);
    }
    this.updateEntitiesList();
  }

  updateGameSelectLabels() {
    const sel = document.getElementById("gameSelect");
    Array.from(sel.options).forEach(opt => {
      if (opt.value === "base") {
        opt.textContent = `State of War (${this.t("labelOriginalGame")})`;
      } else if (opt.value === "warmonger") {
        opt.textContent = `Warmonger (${this.t("labelExpansion")})`;
      }
    });
  }

  updateMapSetSelectLabels() {
    const sel = document.getElementById("mapSetSelect");
    if (!sel || !this.mapSets) return;
    Array.from(sel.options).forEach(opt => {
      const s = this.mapSets.find(item => item.id === opt.value);
      if (s) {
        opt.textContent = this.currentLang === "cs" ? s.name_cs : s.name_en;
      }
    });
  }

  async init() {
    this.setupCanvas();
    this.setupMinimapEvents();
    this.initEvents();
    this.populateFactoryProdSelects();
    this.setLanguage(this.currentLang);
    await this.loadUnitTypes();
    await this.loadGames();
    await this.loadMapSets();
  }

  setupCanvas() {
    const resize = () => {
      this.canvas.width = this.container.clientWidth;
      this.canvas.height = this.container.clientHeight;
      this.render();
    };
    window.addEventListener("resize", resize);
    resize();
  }

  // ============================================================================
  // History (Undo / Redo) Management
  // ============================================================================

  getTileFlagsHex() {
    if (!this.tileFlags) return "";
    let hex = "";
    for (let i = 0; i < this.tileFlags.length; i++) {
      hex += this.tileFlags[i].toString(16).padStart(2, "0");
    }
    return hex;
  }

  pushHistory() {
    if (!this.levelData) return;
    const snapshot = JSON.stringify({
      levelData: this.levelData,
      tileFlagsHex: this.getTileFlagsHex()
    });
    this.undoStack.push(snapshot);
    if (this.undoStack.length > this.maxHistory) {
      this.undoStack.shift();
    }
    this.redoStack = [];
    this.updateUndoRedoButtons();
  }

  undo() {
    if (this.undoStack.length === 0 || !this.levelData) return;
    const currentState = JSON.stringify({
      levelData: this.levelData,
      tileFlagsHex: this.getTileFlagsHex()
    });
    this.redoStack.push(currentState);

    const parsed = JSON.parse(this.undoStack.pop());
    if (parsed && parsed.levelData) {
      this.levelData = parsed.levelData;
      if (parsed.tileFlagsHex) this.parseTileFlags(parsed.tileFlagsHex);
    } else {
      this.levelData = parsed;
    }
    this.selectedEntity = null;

    this.syncRulesToUI();
    this.updateEntityInspector();
    this.updateEntitiesList();
    this.updateUndoRedoButtons();
    this.render();
    this.showNotification(this.t("notifUndo"), "info");
  }

  redo() {
    if (this.redoStack.length === 0 || !this.levelData) return;
    const currentState = JSON.stringify({
      levelData: this.levelData,
      tileFlagsHex: this.getTileFlagsHex()
    });
    this.undoStack.push(currentState);

    const parsed = JSON.parse(this.redoStack.pop());
    if (parsed && parsed.levelData) {
      this.levelData = parsed.levelData;
      if (parsed.tileFlagsHex) this.parseTileFlags(parsed.tileFlagsHex);
    } else {
      this.levelData = parsed;
    }
    this.selectedEntity = null;

    this.syncRulesToUI();
    this.updateEntityInspector();
    this.updateEntitiesList();
    this.updateUndoRedoButtons();
    this.render();
    this.showNotification(this.t("notifRedo"), "info");
  }

  updateUndoRedoButtons() {
    const btnUndo = document.getElementById("btnUndo");
    const btnRedo = document.getElementById("btnRedo");
    if (btnUndo) btnUndo.disabled = this.undoStack.length === 0;
    if (btnRedo) btnRedo.disabled = this.redoStack.length === 0;
  }

  // ============================================================================
  // Terrain & Build Zone Validation
  // ============================================================================

  decodeTileFlags(hexString) {
    if (!hexString) {
      this.tileFlags = new Uint8Array(this.mapWidth * this.mapHeight);
      return;
    }
    const len = this.mapWidth * this.mapHeight;
    this.tileFlags = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
      if (i * 2 < hexString.length) {
        this.tileFlags[i] = parseInt(hexString.substr(i * 2, 2), 16);
      }
    }
  }

  isGroundBlocked(tileX, tileY) {
    if (tileX < 0 || tileX >= this.mapWidth || tileY < 0 || tileY >= this.mapHeight) return true;
    if (!this.tileFlags) return false;
    return (this.tileFlags[tileY * this.mapWidth + tileX] & 1) !== 0;
  }

  isTurretBlocked(tileX, tileY) {
    if (tileX < 0 || tileX >= this.mapWidth || tileY < 0 || tileY >= this.mapHeight) return true;
    if (!this.tileFlags) return false;
    return (this.tileFlags[tileY * this.mapWidth + tileX] & 2) !== 0;
  }

  canBuildAt(tileX, tileY, ignoreIndex = -1, bw = 1, bh = 1) {
    if (tileX < 0 || tileX + bw > this.mapWidth || tileY < 0 || tileY + bh > this.mapHeight) {
      return { ok: false, reason: this.t("reasonOutOfBounds") };
    }
    for (let dy = 0; dy < bh; dy++) {
      for (let dx = 0; dx < bw; dx++) {
        const tx = tileX + dx;
        const ty = tileY + dy;
        if (this.isGroundBlocked(tx, ty)) {
          return { ok: false, reason: this.t("reasonImpassable") };
        }
        if (bw === 1 && bh === 1 && this.isTurretBlocked(tx, ty)) {
          return { ok: false, reason: this.t("reasonTurretForbidden") };
        }
      }
    }
    const buildings = this.levelData?.buildings || [];
    for (let i = 0; i < buildings.length; i++) {
      if (i === ignoreIndex) continue;
      const b = buildings[i];
      const otherFp = getBuildingFootprint(b.type_id);
      if (!(tileX + bw <= b.x || tileX >= b.x + otherFp.w || tileY + bh <= b.y || tileY >= b.y + otherFp.h)) {
        return { ok: false, reason: this.t("reasonOccupied", b.type) };
      }
    }
    return { ok: true };
  }

  canPlaceUnitAt(px, py) {
    const tileX = Math.floor(px / TILE_SIZE);
    const tileY = Math.floor(py / TILE_SIZE);
    if (tileX < 0 || tileX >= this.mapWidth || tileY < 0 || tileY >= this.mapHeight) {
      return { ok: false, reason: this.t("reasonOutOfBounds") };
    }
    if (this.isGroundBlocked(tileX, tileY)) {
      return { ok: false, reason: this.t("reasonUnitGround") };
    }
    return { ok: true };
  }

  // ============================================================================
  // API Calls & Data Loading
  // ============================================================================

  async loadGames() {
    try {
      const res = await fetch("/api/games");
      this.games = await res.json();
      const sel = document.getElementById("gameSelect");
      sel.innerHTML = "";
      this.games.forEach(g => {
        const opt = document.createElement("option");
        opt.value = g.id;
        opt.textContent = `${g.name} (${g.id === "warmonger" ? this.t("labelExpansion") : this.t("labelOriginalGame")})`;
        sel.appendChild(opt);
      });
      this.currentGame = this.games[0] ? this.games[0].id : "base";
      await this.loadLevels(this.currentGame);
    } catch (e) {
      console.error("Failed to load games:", e);
    }
  }

  async loadLevels(gameId) {
    try {
      const res = await fetch(`/api/levels?game=${gameId}`);
      const data = await res.json();
      const list = Array.isArray(data) ? data : (data.levels || []);
      this.levels = list.map(item => typeof item === "string" ? item : item.name);
      this.customLevels = (data.custom_levels || []).map(item => typeof item === "string" ? item : item.name);
      
      const sel = document.getElementById("levelSelect");
      sel.innerHTML = "";

      const grpOfficial = document.createElement("optgroup");
      grpOfficial.label = this.t("campaignMissionsGroup");
      this.levels.forEach(lvl => {
        const opt = document.createElement("option");
        opt.value = lvl;
        opt.textContent = lvl.toUpperCase();
        grpOfficial.appendChild(opt);
      });
      sel.appendChild(grpOfficial);

      if (this.customLevels.length > 0) {
        const grpCustom = document.createElement("optgroup");
        grpCustom.label = this.t("customMapsGroup");
        this.customLevels.forEach(c => {
          const opt = document.createElement("option");
          opt.value = `custom:${c}`;
          opt.textContent = `★ ${c}`;
          grpCustom.appendChild(opt);
        });
        sel.appendChild(grpCustom);
      }

      this.updateGenTargetSlots();
      this.renderMapSetSlots();

      const isCurrentValid = (this.levels.includes(this.currentLevel) || 
        (this.currentLevel.startsWith("custom:") && this.customLevels.includes(this.currentLevel.replace("custom:", ""))));
      
      if (!this.currentLevel || !isCurrentValid) {
        this.currentLevel = this.levels.includes("M01") ? "M01" : (this.levels[0] || "");
      }
      
      sel.value = this.currentLevel;
      if (this.currentLevel) {
        await this.loadLevel(this.currentGame, this.currentLevel);
      }
    } catch (e) {
      console.error("Failed to load levels:", e);
    }
  }

  async loadUnitTypes() {
    try {
      const res = await fetch("/api/unit_types");
      this.allUnitTypes = await res.json();
      const inspSelect = document.getElementById("inspType");
      if (!inspSelect) return;
      inspSelect.innerHTML = "";

      const groups = [
        { labelCs: "🏰 Základny a továrny", labelEn: "🏰 Bases & Factories", ids: [100, 101, 102, 103, 108, 104, 105, 106, 107] },
        { labelCs: "🛡️ Obranné věže", labelEn: "🛡️ Defensive Turrets", ids: [25, 26, 27, 28, 29] },
        { labelCs: "🎯 Dělostřelectvo (Artillery)", labelEn: "🎯 Artillery", ids: [4, 5, 6] },
        { labelCs: "🚀 Protivzdušná obrana", labelEn: "🚀 Anti-Air Tanks", ids: [1, 2, 3] },
        { labelCs: "🛡️ Bojové tanky", labelEn: "🛡️ Battle Tanks", ids: [7, 8, 9] },
        { labelCs: "🔥 Plamenomety", labelEn: "🔥 Flame Tanks", ids: [10, 11, 12] },
        { labelCs: "⚡ Speciální tanky", labelEn: "⚡ Special / Sonic Tanks", ids: [13, 14, 15] },
        { labelCs: "🤖 Boti a roboti", labelEn: "🤖 Mechs & Bots", ids: [40, 41, 42, 43, 44, 45, 46] },
        { labelCs: "✈️ Letectvo", labelEn: "✈️ Airforce", ids: [32, 30, 31, 33, 34] },
        { labelCs: "📦 Suroviny a bedny", labelEn: "📦 Resources & Crates", ids: [16, 17, 18, 19, 20, 21, 22, 23, 24] }
      ];

      const isCs = this.currentLang === "cs";

      groups.forEach(g => {
        const og = document.createElement("optgroup");
        og.label = isCs ? g.labelCs : g.labelEn;
        g.ids.forEach(id => {
          const t = this.allUnitTypes.find(ut => ut.id === id);
          if (t) {
            const opt = document.createElement("option");
            opt.value = t.id;
            opt.textContent = isCs ? (t.name_cs || `${t.name} (${t.id})`) : (t.name_en || `${t.name} (${t.id})`);
            og.appendChild(opt);
          }
        });
        if (og.children.length > 0) {
          inspSelect.appendChild(og);
        }
      });
    } catch (e) {
      console.error("Failed to load unit types:", e);
    }
  }

  async loadLevel(gameId, levelName) {
    try {
      this.showNotification(`Načítám ${levelName}...`, "info");
      const res = await fetch(`/api/level?game=${gameId}&name=${levelName}`);
      const data = await res.json();

      this.levelData = data.data;
      this.selectedEntity = null;
      this.undoStack = [];
      this.redoStack = [];
      this.updateUndoRedoButtons();

      const mapMeta = data.map || {};
      this.mapWidth = mapMeta.width || (mapMeta.dimensions ? mapMeta.dimensions.width : 64);
      this.mapHeight = mapMeta.height || (mapMeta.dimensions ? mapMeta.dimensions.height : 64);

      if (mapMeta.tile_flags_hex) {
        this.decodeTileFlags(mapMeta.tile_flags_hex);
      } else {
        this.tileFlags = new Uint8Array(this.mapWidth * this.mapHeight);
      }

      if (data.image_url) {
        this.mapImage = new Image();
        this.mapImage.onload = () => {
          this.isImageLoaded = true;
          this.centerView();
          this.render();
        };
        this.mapImage.src = data.image_url + "?t=" + Date.now();
      } else {
        this.mapImage = null;
        this.isImageLoaded = false;
        this.centerView();
        this.render();
      }

      this.syncRulesToUI();
      this.updateEntityInspector();
      this.updateEntitiesList();
      this.validateMap();
      this.showNotification(this.t("notifLevelLoaded", levelName, this.mapWidth, this.mapHeight));
    } catch (e) {
      this.showNotification("Chyba při načítání: " + e.message, "error");
    }
  }

  async installLevel() {
    this.syncUIToRules();
    this.validateMap();
    const errors = this.validationIssues.filter(i => i.severity === "error");
    if (errors.length > 0) {
      const errList = errors.map(e => "• " + (this.currentLang === "cs" ? e.message_cs : e.message_en)).join("\n");
      const warningPrompt = this.currentLang === "cs"
        ? `Pozor! Mapa obsahuje ${errors.length} závažných chyb, které mohou způsobit pád hry nebo okamžitou prohru:\n\n${errList}\n\nChcete misi přesto uložit/nainstalovat do hry?`
        : `Warning! Map contains ${errors.length} critical errors that may crash the game or cause defeat:\n\n${errList}\n\nDo you want to proceed and save/install anyway?`;
      if (!confirm(warningPrompt)) {
        this.showIntegrityModal();
        return;
      }
    }

    try {
      const res = await fetch("/api/install", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          game: this.currentGame,
          name: this.currentLevel,
          is_custom: this.currentLevel.startsWith("custom:"),
          data: this.levelData,
          tile_flags_hex: this.getTileFlagsHex(),
          map_width: this.mapWidth,
          map_height: this.mapHeight
        })
      });
      const result = await res.json();
      if (result.status === "ok") {
        this.showNotification(result.message, "success");
      } else {
        this.showNotification("Chyba: " + result.message, "error");
      }
    } catch (e) {
      this.showNotification("Chyba: " + e, "error");
    }
  }

  async restoreLevel() {
    if (!confirm(this.t("confirmRestore", this.currentLevel))) return;
    try {
      const res = await fetch("/api/restore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          game: this.currentGame,
          name: this.currentLevel
        })
      });
      const result = await res.json();
      if (result.status === "ok") {
        this.showNotification(result.message, "success");
        await this.loadLevel(this.currentGame, this.currentLevel);
      } else {
        this.showNotification(result.message, "error");
      }
    } catch (e) {
      this.showNotification("Chyba: " + e, "error");
    }
  }

  async launchGame() {
    try {
      const res = await fetch("/api/launch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ game: this.currentGame })
      });
      const result = await res.json();

      if (result.launched) {
        this.showNotification("🚀 " + (result.launch_info || "Hra byla úspěšně spuštěna!"), "success");
      }

      document.getElementById("steamLink").href = result.steam_url;
      document.getElementById("steamLink").textContent = `▶️ Otevřít ve Steamu (${result.steam_url})`;
      document.getElementById("batPathDisplay").textContent = result.bat_path;
      document.getElementById("launchModal").classList.remove("hidden");
    } catch (e) {
      this.showNotification("Chyba při spouštění: " + e, "error");
    }
  }

  // ============================================================================
  // Rules Synchronization
  // ============================================================================

  syncRulesToUI() {
    if (!this.levelData) return;

    const res = this.levelData.resources || {};
    document.getElementById("pCredits").value = res.player?.credits ?? 0;
    document.getElementById("pResearch").value = res.player?.research ?? 0;
    document.getElementById("nCredits").value = res.enemy?.credits ?? 0;
    document.getElementById("nResearch").value = res.enemy?.research ?? 0;

    const air = this.levelData.airforce || {};
    document.getElementById("pFighter").value = air.player?.fighter ?? 0;
    document.getElementById("nFighter").value = air.enemy?.fighter ?? 0;
    document.getElementById("pBomber").value = air.player?.bomber ?? 0;
    document.getElementById("nBomber").value = air.enemy?.bomber ?? 0;
    document.getElementById("pCarrier").value = air.player?.carrier ?? 0;
    document.getElementById("nCarrier").value = air.enemy?.carrier ?? 0;
    document.getElementById("pTripler").value = air.player?.tripler ?? 0;
    document.getElementById("nTripler").value = air.enemy?.tripler ?? 0;
    document.getElementById("pMeteor").value = air.player?.meteor ?? 0;
    document.getElementById("nMeteor").value = air.enemy?.meteor ?? 0;

    const tur = this.levelData.turrets_allowed || {};
    document.getElementById("pTurretDefence").checked = !!tur.player?.defence;
    document.getElementById("pTurretAntiair").checked = !!tur.player?.antiair;
    document.getElementById("pTurretIon").checked = !!tur.player?.ion;
    document.getElementById("pTurretLed").checked = !!tur.player?.led;
    document.getElementById("pTurretCluster").checked = !!tur.player?.cluster;

    document.getElementById("nTurretDefence").checked = !!tur.enemy?.defence;
    document.getElementById("nTurretAntiair").checked = !!tur.enemy?.antiair;
    document.getElementById("nTurretIon").checked = !!tur.enemy?.ion;
    document.getElementById("nTurretLed").checked = !!tur.enemy?.led;
    document.getElementById("nTurretCluster").checked = !!tur.enemy?.cluster;

    const disk = this.levelData.disk || {};
    document.getElementById("pDiskAttack").value = disk.player?.attack ?? 12;
    document.getElementById("nDiskAttack").value = disk.enemy?.attack ?? 8;
    document.getElementById("pDiskRebuild").checked = disk.player?.rebuild ?? true;
    document.getElementById("nDiskRebuild").checked = disk.enemy?.rebuild ?? false;

    const tl = this.levelData.time_limit || {};
    document.getElementById("timeLimitEnabled").checked = !!tl.enabled;
    document.getElementById("timeLimitSeconds").value = tl.seconds ?? 0;
    document.getElementById("timeLimitType").value = tl.type ?? "victory";

    const br = this.levelData.briefing || {};
    document.getElementById("briefingTerritory").value = br.territory ?? "";
    document.getElementById("briefingText").value = br.text ?? "";
    document.getElementById("briefingObjective").value = br.objective ?? "";
  }

  syncUIToRules() {
    if (!this.levelData) return;

    this.levelData.resources = {
      player: {
        credits: parseInt(document.getElementById("pCredits").value) || 0,
        research: parseInt(document.getElementById("pResearch").value) || 0
      },
      enemy: {
        credits: parseInt(document.getElementById("nCredits").value) || 0,
        research: parseInt(document.getElementById("nResearch").value) || 0
      }
    };

    this.levelData.airforce = {
      player: {
        fighter: parseInt(document.getElementById("pFighter").value) || 0,
        bomber: parseInt(document.getElementById("pBomber").value) || 0,
        carrier: parseInt(document.getElementById("pCarrier").value) || 0,
        tripler: parseInt(document.getElementById("pTripler").value) || 0,
        meteor: parseInt(document.getElementById("pMeteor").value) || 0
      },
      enemy: {
        fighter: parseInt(document.getElementById("nFighter").value) || 0,
        bomber: parseInt(document.getElementById("nBomber").value) || 0,
        carrier: parseInt(document.getElementById("nCarrier").value) || 0,
        tripler: parseInt(document.getElementById("nTripler").value) || 0,
        meteor: parseInt(document.getElementById("nMeteor").value) || 0
      }
    };

    this.levelData.turrets_allowed = {
      player: {
        defence: document.getElementById("pTurretDefence").checked,
        antiair: document.getElementById("pTurretAntiair").checked,
        ion: document.getElementById("pTurretIon").checked,
        led: document.getElementById("pTurretLed").checked,
        cluster: document.getElementById("pTurretCluster").checked
      },
      enemy: {
        defence: document.getElementById("nTurretDefence").checked,
        antiair: document.getElementById("nTurretAntiair").checked,
        ion: document.getElementById("nTurretIon").checked,
        led: document.getElementById("nTurretLed").checked,
        cluster: document.getElementById("nTurretCluster").checked
      }
    };

    this.levelData.disk = {
      player: {
        attack: parseInt(document.getElementById("pDiskAttack").value) || 12,
        rebuild: document.getElementById("pDiskRebuild").checked
      },
      enemy: {
        attack: parseInt(document.getElementById("nDiskAttack").value) || 8,
        rebuild: document.getElementById("nDiskRebuild").checked
      }
    };

    this.levelData.time_limit = {
      enabled: document.getElementById("timeLimitEnabled").checked,
      seconds: parseInt(document.getElementById("timeLimitSeconds").value) || 0,
      type: document.getElementById("timeLimitType").value
    };

    const briefing = {
      territory: document.getElementById("briefingTerritory").value.trim(),
      text: document.getElementById("briefingText").value.trim(),
      objective: document.getElementById("briefingObjective").value.trim()
    };
    if (briefing.territory || briefing.text || briefing.objective) {
      this.levelData.briefing = briefing;
    } else {
      delete this.levelData.briefing;
    }
  }

  // ============================================================================
  // Inspector & Entities List
  // ============================================================================

  selectEntity(type, index) {
    this.selectedEntity = { type, index };
    this.updateEntityInspector();
    this.updateEntitiesList();
    this.render();
  }

  updateEntityInspector() {
    const noSel = document.getElementById("noEntitySelected");
    const insp = document.getElementById("entityInspector");

    if (!this.selectedEntity || !this.levelData) {
      noSel.classList.remove("hidden");
      insp.classList.add("hidden");
      this.updateFactoryProductionUI(null);
      return;
    }

    noSel.classList.add("hidden");
    insp.classList.remove("hidden");

    const { type, index } = this.selectedEntity;
    const bFields = document.getElementById("buildingFields");
    const uFields = document.getElementById("unitFields");
    const aFields = document.getElementById("airDropFields");
    const lblX = document.getElementById("lblInspX");
    const lblY = document.getElementById("lblInspY");
    const delBtn = document.getElementById("btnDeleteEntity");

    if (type === "air_drop") {
      const drop = this.levelData.air_drops ? this.levelData.air_drops[index] : null;
      if (!drop) return;

      document.getElementById("inspTitle").textContent = "🪂 Výsadek / Air Drop";
      const badge = document.getElementById("inspBadge");
      badge.textContent = drop.owner;
      badge.className = `badge ${drop.owner}`;

      document.getElementById("inspType").value = "air_drop";
      document.getElementById("inspOwner").value = drop.owner;
      document.getElementById("inspX").value = drop.x;
      document.getElementById("inspY").value = drop.y;

      lblX.textContent = "Pozice X (pixely)";
      lblY.textContent = "Pozice Y (pixely)";

      bFields.classList.add("hidden");
      if (uFields) uFields.classList.add("hidden");
      if (aFields) {
        aFields.classList.remove("hidden");
        document.getElementById("inspDropTime").value = drop.time || 0;
        this.renderDropUnitsList(drop);
      }
      this.updateFactoryProductionUI(null);
      if (delBtn) delBtn.textContent = "🗑️ Zrušit výsadek";
      return;
    }

    const ent = type === "building" ? this.levelData.buildings[index] : this.levelData.units[index];
    if (!ent) return;

    if (aFields) aFields.classList.add("hidden");

    document.getElementById("inspTitle").textContent = `${type === "building" ? this.t("addCategoryBuilding") : this.t("addCategoryUnit")}: ${ent.type}`;
    const badge = document.getElementById("inspBadge");
    badge.textContent = ent.owner;
    badge.className = `badge ${ent.owner}`;

    document.getElementById("inspType").value = ent.type_id;
    document.getElementById("inspOwner").value = ent.owner;
    document.getElementById("inspX").value = ent.x;
    document.getElementById("inspY").value = ent.y;

    if (type === "building") {
      if (delBtn) delBtn.textContent = "🗑️ Smazat budovu";
      bFields.classList.remove("hidden");
      if (uFields) uFields.classList.add("hidden");
      lblX.textContent = `${this.t("coordTile")} X (0 - ${this.mapWidth - 1})`;
      lblY.textContent = `${this.t("coordTile")} Y (0 - ${this.mapHeight - 1})`;
      document.getElementById("inspHealth").value = ent.health !== undefined ? ent.health : 100;
      document.getElementById("inspSatellite").value = ent.satellite ? "true" : "false";

      const bLvlRow = document.getElementById("buildingLevelRow");
      if (BUILDINGS_WITH_LEVELS.has(ent.type_id)) {
        if (bLvlRow) bLvlRow.classList.remove("hidden");
        document.getElementById("inspLevel").value = ent.level !== undefined ? ent.level : 1;
        const maxLvl = ent.max_level || (ent.upgrades && ent.upgrades.length ? Math.max(ent.level || 1, ent.upgrades.length) : 3);
        document.getElementById("inspMaxLevel").value = Math.min(3, Math.max(1, maxLvl));
      } else {
        if (bLvlRow) bLvlRow.classList.add("hidden");
      }
      this.updateFactoryProductionUI(ent);
    } else {
      if (delBtn) delBtn.textContent = "🗑️ Smazat jednotku";
      bFields.classList.add("hidden");
      this.updateFactoryProductionUI(null);
      lblX.textContent = `${this.t("coordPixel")} X (0 - ${this.mapWidth * TILE_SIZE})`;
      lblY.textContent = `${this.t("coordPixel")} Y (0 - ${this.mapHeight * TILE_SIZE})`;
      const fam = UNIT_LEVEL_FAMILIES[ent.type_id];
      if (fam && uFields) {
        uFields.classList.remove("hidden");
        document.getElementById("inspUnitLevel").value = fam.level;
      } else if (uFields) {
        uFields.classList.add("hidden");
      }
    }
  }

  renderDropUnitsList(drop) {
    const listEl = document.getElementById("inspDropUnitsList");
    if (!listEl) return;
    listEl.innerHTML = "";
    const units = drop.units || [];

    units.forEach((uVal, uIdx) => {
      const item = document.createElement("div");
      item.className = "drop-unit-item";

      const sel = document.createElement("select");
      FACTORY_PRODUCIBLE_UNITS.forEach(pu => {
        const opt = document.createElement("option");
        opt.value = pu.id;
        opt.textContent = this.currentLang === "cs" ? pu.nameCs : pu.nameEn;
        if (pu.id === uVal || pu.code === uVal) opt.selected = true;
        sel.appendChild(opt);
      });
      sel.onchange = (e) => {
        this.pushHistory();
        drop.units[uIdx] = parseInt(e.target.value);
        this.render();
      };

      const remBtn = document.createElement("button");
      remBtn.type = "button";
      remBtn.className = "drop-unit-remove-btn";
      remBtn.textContent = "✖";
      remBtn.title = "Odstranit jednotku z výsadku";
      remBtn.onclick = () => {
        this.pushHistory();
        drop.units.splice(uIdx, 1);
        this.renderDropUnitsList(drop);
        this.render();
      };

      item.appendChild(sel);
      item.appendChild(remBtn);
      listEl.appendChild(item);
    });
  }

  updateEntitiesList() {
    const listEl = document.getElementById("entitiesList");
    const totalCountEl = document.getElementById("totalEntitiesCount");
    listEl.innerHTML = "";

    if (!this.levelData) return;

    const filter = (document.getElementById("filterInput").value || "").toLowerCase();
    const buildings = this.levelData.buildings || [];
    const units = this.levelData.units || [];
    const airDrops = this.levelData.air_drops || [];

    totalCountEl.textContent = buildings.length + units.length + airDrops.length;

    // Air Drops
    airDrops.forEach((d, idx) => {
      const timeStr = d.time === 0 ? this.t("airDropStart") : `${d.time}s`;
      const uCount = (d.units || []).length;
      const title = `🪂 ${this.t("airDropName")} (${timeStr}) [${this.t("airDropUnitsShort", uCount)}]`;
      if (filter && !title.toLowerCase().includes(filter) && !d.owner.toLowerCase().includes(filter)) return;

      const item = document.createElement("div");
      item.className = "entity-item" + (this.selectedEntity?.type === "air_drop" && this.selectedEntity?.index === idx ? " active" : "");
      item.innerHTML = `
        <div class="entity-info">
          <span class="entity-name">${title}</span>
          <span class="entity-coords">[${d.x}, ${d.y}]</span>
        </div>
        <span class="badge ${d.owner}">${d.owner}</span>
      `;
      item.onclick = () => {
        this.selectEntity("air_drop", idx);
        this.panToPixel(d.x, d.y);
      };
      listEl.appendChild(item);
    });

    buildings.forEach((b, idx) => {
      const maxL = b.max_level || (b.upgrades && b.upgrades.length ? Math.max(b.level || 1, b.upgrades.length) : 3);
      const lvlStr = b.level !== undefined ? ` [Lvl ${b.level}/${maxL}]` : "";
      const prodStr = (UNIT_FACTORIES.has(b.type_id) && b.production?.length) ? ` (${b.production.join(', ')})` : "";
      const title = `[B] ${b.type}${lvlStr}${prodStr}`;
      if (filter && !title.toLowerCase().includes(filter) && !b.owner.toLowerCase().includes(filter)) return;

      const item = document.createElement("div");
      item.className = "entity-item" + (this.selectedEntity?.type === "building" && this.selectedEntity?.index === idx ? " active" : "");
      item.innerHTML = `
        <div class="entity-info">
          <span class="entity-name">${title}</span>
          <span class="entity-coords">[${b.x}, ${b.y}]</span>
        </div>
        <span class="badge ${b.owner}">${b.owner}</span>
      `;
      item.onclick = () => {
        this.selectEntity("building", idx);
        this.panToTile(b.x, b.y);
      };
      listEl.appendChild(item);
    });

    units.forEach((u, idx) => {
      const fam = UNIT_LEVEL_FAMILIES[u.type_id];
      const tierStr = fam ? ` [Lvl ${fam.level}]` : "";
      const title = `[U] ${u.type}${tierStr}`;
      if (filter && !title.toLowerCase().includes(filter) && !u.owner.toLowerCase().includes(filter)) return;

      const item = document.createElement("div");
      item.className = "entity-item" + (this.selectedEntity?.type === "unit" && this.selectedEntity?.index === idx ? " active" : "");
      item.innerHTML = `
        <div class="entity-info">
          <span class="entity-name">${title}</span>
          <span class="entity-coords">[${Math.round(u.x)}, ${Math.round(u.y)}]</span>
        </div>
        <span class="badge ${u.owner}">${u.owner}</span>
      `;
      item.onclick = () => {
        this.selectEntity("unit", idx);
        this.panToPixel(u.x, u.y);
      };
      listEl.appendChild(item);
    });
  }

  panToTile(tx, ty) {
    const px = tx * TILE_SIZE + TILE_SIZE / 2;
    const py = ty * TILE_SIZE + TILE_SIZE / 2;
    this.panToPixel(px, py);
  }

  panToPixel(px, py) {
    this.panX = this.canvas.width / 2 - px * this.scale;
    this.panY = this.canvas.height / 2 - py * this.scale;
    this.render();
  }

  centerView() {
    const mapPxW = this.mapWidth * TILE_SIZE;
    const mapPxH = this.mapHeight * TILE_SIZE;

    const scaleX = (this.canvas.width * 0.9) / mapPxW;
    const scaleY = (this.canvas.height * 0.9) / mapPxH;
    this.scale = Math.min(scaleX, scaleY, 1.0);

    this.panX = (this.canvas.width - mapPxW * this.scale) / 2;
    this.panY = (this.canvas.height - mapPxH * this.scale) / 2;
  }

  // ============================================================================
  // Rendering
  // ============================================================================

  render() {
    this.validateMap();
    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

    ctx.save();
    ctx.translate(this.panX, this.panY);
    ctx.scale(this.scale, this.scale);

    const mapPxW = this.mapWidth * TILE_SIZE;
    const mapPxH = this.mapHeight * TILE_SIZE;

    // 1. Draw Map Image or Placeholder
    if (this.isImageLoaded && this.mapImage) {
      ctx.drawImage(this.mapImage, 0, 0, mapPxW, mapPxH);
    } else {
      ctx.fillStyle = "#162033";
      ctx.fillRect(0, 0, mapPxW, mapPxH);
      ctx.strokeStyle = "#253452";
      ctx.lineWidth = 4;
      ctx.strokeRect(0, 0, mapPxW, mapPxH);
    }

    // 2. Draw Build Zones (Diagnostic Overlay - when enabled or painting zones)
    if (this.showBuildZones && this.tileFlags) {
      for (let y = 0; y < this.mapHeight; y++) {
        for (let x = 0; x < this.mapWidth; x++) {
          const idx = y * this.mapWidth + x;
          const flag = this.tileFlags[idx];
          const isGroundBlocked = (flag & 1) !== 0;
          const isTurretBlocked = (flag & 2) !== 0;

          if (!isGroundBlocked && !isTurretBlocked) {
            ctx.fillStyle = "rgba(16, 185, 129, 0.22)";
            ctx.fillRect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
            ctx.strokeStyle = "rgba(16, 185, 129, 0.65)";
            ctx.lineWidth = 1 / this.scale;
            ctx.strokeRect(x * TILE_SIZE + 1, y * TILE_SIZE + 1, TILE_SIZE - 2, TILE_SIZE - 2);
          } else if (isGroundBlocked && !isTurretBlocked) {
            ctx.fillStyle = "rgba(59, 130, 246, 0.28)";
            ctx.fillRect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
            ctx.strokeStyle = "rgba(59, 130, 246, 0.75)";
            ctx.lineWidth = 1 / this.scale;
            ctx.strokeRect(x * TILE_SIZE + 1, y * TILE_SIZE + 1, TILE_SIZE - 2, TILE_SIZE - 2);
          } else {
            ctx.fillStyle = "rgba(239, 68, 68, 0.34)";
            ctx.fillRect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
            ctx.strokeStyle = "rgba(239, 68, 68, 0.65)";
            ctx.lineWidth = 1 / this.scale;
            ctx.strokeRect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
          }
        }
      }
    }

    // 3. Draw Grid
    if (this.showGrid) {
      ctx.strokeStyle = "rgba(255, 255, 255, 0.18)";
      ctx.lineWidth = 1 / this.scale;
      ctx.beginPath();
      for (let x = 0; x <= mapPxW; x += TILE_SIZE) {
        ctx.moveTo(x, 0);
        ctx.lineTo(x, mapPxH);
      }
      for (let y = 0; y <= mapPxH; y += TILE_SIZE) {
        ctx.moveTo(0, y);
        ctx.lineTo(mapPxW, y);
      }
      ctx.stroke();
    }

    // 4a. Zone Paint Hover / Rectangle Selection Overlay (when toolZones is active)
    if (this.currentTool === "zones") {
      if (this.zoneRectStart && this.zoneRectEnd) {
        const minX = Math.max(0, Math.min(this.zoneRectStart.tx, this.zoneRectEnd.tx));
        const maxX = Math.min(this.mapWidth - 1, Math.max(this.zoneRectStart.tx, this.zoneRectEnd.tx));
        const minY = Math.max(0, Math.min(this.zoneRectStart.ty, this.zoneRectEnd.ty));
        const maxY = Math.min(this.mapHeight - 1, Math.max(this.zoneRectStart.ty, this.zoneRectEnd.ty));
        const rw = (maxX - minX + 1) * TILE_SIZE;
        const rh = (maxY - minY + 1) * TILE_SIZE;
        const isBlock = (this.zoneRectStart.flag & 2) !== 0;

        ctx.fillStyle = isBlock ? "rgba(239, 68, 68, 0.35)" : "rgba(16, 185, 129, 0.35)";
        ctx.fillRect(minX * TILE_SIZE, minY * TILE_SIZE, rw, rh);
        ctx.strokeStyle = isBlock ? "#ff4d4f" : "#00e5ff";
        ctx.lineWidth = 2.5 / this.scale;
        ctx.setLineDash([6 / this.scale, 4 / this.scale]);
        ctx.strokeRect(minX * TILE_SIZE, minY * TILE_SIZE, rw, rh);
        ctx.setLineDash([]);

        const cntW = maxX - minX + 1;
        const cntH = maxY - minY + 1;
        ctx.fillStyle = "#ffffff";
        ctx.font = `bold ${Math.round(13 / Math.max(0.5, this.scale))}px Orbitron, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`${cntW}×${cntH} (${cntW * cntH})`, minX * TILE_SIZE + rw / 2, minY * TILE_SIZE + rh / 2);
      } else if (this.hoverCoords) {
        const method = document.getElementById("zonePaintMethod")?.value || "brush";
        const size = method === "rect" ? 1 : (parseInt(document.getElementById("zoneBrushSize")?.value) || 1);
        const half = Math.floor(size / 2);
        const startX = Math.max(0, this.hoverCoords.tileX - half);
        const startY = Math.max(0, this.hoverCoords.tileY - half);
        const endX = Math.min(this.mapWidth - 1, startX + size - 1);
        const endY = Math.min(this.mapHeight - 1, startY + size - 1);
        if (startX < this.mapWidth && startY < this.mapHeight) {
          ctx.strokeStyle = "#00e5ff";
          ctx.lineWidth = 2.5 / this.scale;
          ctx.strokeRect(startX * TILE_SIZE, startY * TILE_SIZE, (endX - startX + 1) * TILE_SIZE, (endY - startY + 1) * TILE_SIZE);
        }
      }
    }

    // 4. Hover Placement Indicator (when toolAdd is active)
    if (this.currentTool === "add") {
      const hx = this.hoverCoords.tileX;
      const hy = this.hoverCoords.tileY;
      const rawType = document.getElementById("addEntityType").value;

      if (rawType === "air_drop") {
        ctx.beginPath();
        ctx.arc(this.hoverCoords.x, this.hoverCoords.y, 22, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(0, 229, 255, 0.35)";
        ctx.fill();
        ctx.strokeStyle = "#00e5ff";
        ctx.lineWidth = 2 / this.scale;
        ctx.setLineDash([4 / this.scale, 4 / this.scale]);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.font = `${Math.round(18 / Math.max(0.6, this.scale))}px sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("🪂", this.hoverCoords.x, this.hoverCoords.y - 2);
      } else {
        const typeId = parseInt(rawType);
        const isBld = (typeId >= 25 && typeId <= 29) || (typeId >= 100 && typeId <= 108);

        if (isBld) {
          const fp = getBuildingFootprint(typeId);
          const bw = fp.w * TILE_SIZE;
          const bh = fp.h * TILE_SIZE;
          const canBuild = this.canBuildAt(hx, hy, -1, fp.w, fp.h);
          ctx.fillStyle = canBuild.ok ? "rgba(0, 229, 255, 0.45)" : "rgba(255, 51, 51, 0.55)";
          ctx.fillRect(hx * TILE_SIZE, hy * TILE_SIZE, bw, bh);
          ctx.strokeStyle = canBuild.ok ? "#00e5ff" : "#ff3333";
          ctx.lineWidth = 2 / this.scale;
          ctx.strokeRect(hx * TILE_SIZE, hy * TILE_SIZE, bw, bh);
        } else {
          const canPlace = this.canPlaceUnitAt(this.hoverCoords.x, this.hoverCoords.y);
          ctx.beginPath();
          ctx.arc(this.hoverCoords.x, this.hoverCoords.y, 8, 0, Math.PI * 2);
          ctx.fillStyle = canPlace.ok ? "rgba(0, 229, 255, 0.5)" : "rgba(255, 51, 51, 0.6)";
          ctx.fill();
          ctx.strokeStyle = canPlace.ok ? "#00e5ff" : "#ff3333";
          ctx.lineWidth = 2 / this.scale;
          ctx.stroke();
        }
      }
    }

    // 5. Draw Drag Destination Validity Box
    if (this.draggingEntity && this.hasMovedDrag) {
      const isBld = this.draggingEntity.type === "building";
      const hx = this.hoverCoords.tileX;
      const hy = this.hoverCoords.tileY;

      if (isBld) {
        const b = this.levelData.buildings[this.draggingEntity.index];
        const fp = getBuildingFootprint(b.type_id);
        const bw = fp.w * TILE_SIZE;
        const bh = fp.h * TILE_SIZE;
        const check = this.canBuildAt(hx, hy, this.draggingEntity.index, fp.w, fp.h);
        ctx.fillStyle = check.ok ? "rgba(0, 255, 128, 0.35)" : "rgba(255, 30, 30, 0.55)";
        ctx.fillRect(hx * TILE_SIZE, hy * TILE_SIZE, bw, bh);
        ctx.strokeStyle = check.ok ? "#00ff80" : "#ff1e1e";
        ctx.lineWidth = 2 / this.scale;
        ctx.strokeRect(hx * TILE_SIZE, hy * TILE_SIZE, bw, bh);
      }
    }

    // 6. Draw Buildings (Authentic dimensions & footprints)
    if (this.levelData?.buildings) {
      this.levelData.buildings.forEach((b, idx) => {
        const isSel = this.selectedEntity?.type === "building" && this.selectedEntity?.index === idx;
        const color = TEAM_COLORS[b.owner] || TEAM_COLORS.neutral;

        const fp = getBuildingFootprint(b.type_id);
        const bw = fp.w * TILE_SIZE;
        const bh = fp.h * TILE_SIZE;
        const bx = b.x * TILE_SIZE;
        const by = b.y * TILE_SIZE;

        ctx.fillStyle = color.fill;
        ctx.fillRect(bx, by, bw, bh);

        ctx.strokeStyle = isSel ? "#ffffff" : color.stroke;
        ctx.lineWidth = (isSel ? 3 : 1.5) / this.scale;
        ctx.strokeRect(bx, by, bw, bh);

        // Grid sub-lines for multi-tile structures
        if (fp.w > 1) {
          ctx.strokeStyle = "rgba(255, 255, 255, 0.1)";
          ctx.lineWidth = 1 / this.scale;
          for (let gx = 1; gx < fp.w; gx++) {
            ctx.beginPath();
            ctx.moveTo(bx + gx * TILE_SIZE, by);
            ctx.lineTo(bx + gx * TILE_SIZE, by + bh);
            ctx.stroke();
          }
          for (let gy = 1; gy < fp.h; gy++) {
            ctx.beginPath();
            ctx.moveTo(bx, by + gy * TILE_SIZE);
            ctx.lineTo(bx + bw, by + gy * TILE_SIZE);
            ctx.stroke();
          }
        }

        const label = BUILDING_SHORT_NAMES[b.type_id] || "BLD";
        let starStr = "";
        if (b.level === 0 || b.satellite) starStr = "SAT";
        else if (b.level === 2) starStr = "★";
        else if (b.level === 3) starStr = "★★";

        const centerX = bx + bw / 2;
        const centerY = by + bh / 2;

        if (starStr) {
          ctx.fillStyle = "#ffffff";
          ctx.font = `bold ${fp.w > 1 ? 11 : 7}px Orbitron, sans-serif`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(label, centerX, centerY - (fp.w > 1 ? 6 : 4));

          ctx.fillStyle = starStr === "SAT" ? "#a0aec0" : "#ffd700";
          ctx.font = `bold ${starStr === "SAT" ? (fp.w > 1 ? 9 : 6) : (fp.w > 1 ? 14 : 9)}px Orbitron, sans-serif`;
          ctx.fillText(starStr, centerX, centerY + (fp.w > 1 ? 8 : 6));
        } else {
          ctx.fillStyle = "#ffffff";
          ctx.font = `bold ${fp.w > 1 ? 12 : 8}px Orbitron, sans-serif`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(label, centerX, centerY);
        }

        // Footprint tag on multi-tile buildings
        if (fp.w > 1) {
          ctx.fillStyle = "rgba(255, 255, 255, 0.45)";
          ctx.font = `600 8px Orbitron, sans-serif`;
          ctx.textAlign = "left";
          ctx.textBaseline = "top";
          ctx.fillText(`${fp.w}×${fp.h}`, bx + 4, by + 3);
        }

        if (isSel) {
          ctx.strokeStyle = "#00e5ff";
          ctx.lineWidth = 2 / this.scale;
          ctx.strokeRect(bx - 3, by - 3, bw + 6, bh + 6);
        }
      });
    }

    // 7. Draw Units
    if (this.levelData?.units) {
      this.levelData.units.forEach((u, idx) => {
        const isSel = this.selectedEntity?.type === "unit" && this.selectedEntity?.index === idx;
        const color = TEAM_COLORS[u.owner] || TEAM_COLORS.neutral;

        ctx.beginPath();
        const radius = 7;
        ctx.fillStyle = color.stroke;
        ctx.arc(u.x, u.y, radius, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = isSel ? "#ffffff" : "#000000";
        ctx.lineWidth = (isSel ? 3 : 1.5) / this.scale;
        ctx.stroke();

        const label = UNIT_SHORT_NAMES[u.type_id] || "U";
        const fam = UNIT_LEVEL_FAMILIES[u.type_id];

        ctx.fillStyle = "#000000";
        ctx.font = `bold 7px Orbitron, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(label.slice(0, 3), u.x, u.y);

        if (fam && fam.level > 1) {
          ctx.font = "bold 8px Orbitron, sans-serif";
          ctx.fillStyle = "#ffd700";
          const dots = fam.level === 2 ? "★" : "★★";
          ctx.fillText(dots, u.x, u.y - 10);
        }

        if (isSel) {
          ctx.strokeStyle = "#00e5ff";
          ctx.beginPath();
          ctx.arc(u.x, u.y, radius + 4, 0, Math.PI * 2);
          ctx.stroke();
        }
      });
    }

    // 8. Draw Air Drops (Výsadky)
    if (this.levelData?.air_drops) {
      this.levelData.air_drops.forEach((drop, idx) => {
        const isSel = this.selectedEntity?.type === "air_drop" && this.selectedEntity?.index === idx;
        const color = TEAM_COLORS[drop.owner] || TEAM_COLORS.player;
        const radius = 22;

        // Landing target dashed circle
        ctx.beginPath();
        ctx.arc(drop.x, drop.y, radius, 0, Math.PI * 2);
        ctx.fillStyle = drop.owner === "player" ? "rgba(0, 229, 255, 0.2)" : "rgba(239, 68, 68, 0.2)";
        ctx.fill();
        ctx.strokeStyle = color.stroke;
        ctx.lineWidth = (isSel ? 3 : 1.8) / this.scale;
        ctx.setLineDash([4 / this.scale, 3 / this.scale]);
        ctx.stroke();
        ctx.setLineDash([]);

        // Center Parachute Icon
        ctx.font = `${Math.round(18 / Math.max(0.6, this.scale))}px sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("🪂", drop.x, drop.y - 2);

        // Time badge
        const timeText = drop.time === 0 ? "START" : `${drop.time}s`;
        ctx.font = `bold ${Math.max(7, Math.round(9 / Math.max(0.6, this.scale)))}px Orbitron, sans-serif`;
        ctx.fillStyle = "#ffd700";
        ctx.fillText(timeText, drop.x, drop.y + 14);

        // Dropped units count badge
        const unitCount = (drop.units || []).length;
        if (unitCount > 0) {
          ctx.fillStyle = "rgba(0, 0, 0, 0.75)";
          ctx.fillRect(drop.x - 14, drop.y - 26, 28, 11);
          ctx.strokeStyle = color.stroke;
          ctx.lineWidth = 1 / this.scale;
          ctx.strokeRect(drop.x - 14, drop.y - 26, 28, 11);

          ctx.font = "bold 8px Orbitron, sans-serif";
          ctx.fillStyle = "#ffffff";
          ctx.fillText(`x${unitCount} ⚔️`, drop.x, drop.y - 20);
        }

        if (isSel) {
          ctx.strokeStyle = "#00e5ff";
          ctx.lineWidth = 2 / this.scale;
          ctx.beginPath();
          ctx.arc(drop.x, drop.y, radius + 5, 0, Math.PI * 2);
          ctx.stroke();
        }
      });
    }

    ctx.restore();
    this.renderMinimap();
  }

  // ============================================================================
  // Radar Minimap
  // ============================================================================

  renderMinimap() {
    if (!this.minimapCanvas || !this.minimapCtx) {
      this.minimapCanvas = document.getElementById("minimapCanvas");
      if (this.minimapCanvas) this.minimapCtx = this.minimapCanvas.getContext("2d");
      else return;
    }
    const ctx = this.minimapCtx;
    const mw = this.minimapCanvas.width;
    const mh = this.minimapCanvas.height;
    ctx.clearRect(0, 0, mw, mh);

    const mapPxW = this.mapWidth * TILE_SIZE;
    const mapPxH = this.mapHeight * TILE_SIZE;

    // Background terrain or fallback
    if (this.isImageLoaded && this.mapImage) {
      ctx.drawImage(this.mapImage, 0, 0, mw, mh);
    } else {
      ctx.fillStyle = "#0b1120";
      ctx.fillRect(0, 0, mw, mh);
    }

    const sx = mw / mapPxW;
    const sy = mh / mapPxH;

    // Draw buildings with real footprints
    if (this.levelData?.buildings) {
      this.levelData.buildings.forEach(b => {
        const fp = getBuildingFootprint(b.type_id);
        const col = b.owner === "player" ? "#00e5ff" : (b.owner === "enemy" ? "#ef4444" : "#eab308");
        ctx.fillStyle = col;
        ctx.fillRect(b.x * TILE_SIZE * sx, b.y * TILE_SIZE * sy, Math.max(2, fp.w * TILE_SIZE * sx), Math.max(2, fp.h * TILE_SIZE * sy));
      });
    }

    // Draw units
    if (this.levelData?.units) {
      this.levelData.units.forEach(u => {
        const col = u.owner === "player" ? "#38bdf8" : (u.owner === "enemy" ? "#f87171" : "#facc15");
        ctx.fillStyle = col;
        ctx.fillRect(u.x * sx - 1, u.y * sy - 1, 2.5, 2.5);
      });
    }

    // Draw air drops
    if (this.levelData?.air_drops) {
      this.levelData.air_drops.forEach(d => {
        ctx.fillStyle = "#ffd700";
        ctx.beginPath();
        ctx.arc(d.x * sx, d.y * sy, 3.5, 0, Math.PI * 2);
        ctx.fill();
      });
    }

    // Draw Viewport Camera Rectangle
    const vx = Math.max(0, (-this.panX / this.scale) * sx);
    const vy = Math.max(0, (-this.panY / this.scale) * sy);
    const vw = Math.min(mw - vx, (this.canvas.width / this.scale) * sx);
    const vh = Math.min(mh - vy, (this.canvas.height / this.scale) * sy);

    ctx.strokeStyle = "#00e5ff";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(vx, vy, vw, vh);
    ctx.fillStyle = "rgba(0, 229, 255, 0.15)";
    ctx.fillRect(vx, vy, vw, vh);
  }

  setupMinimapEvents() {
    this.minimapCanvas = document.getElementById("minimapCanvas");
    if (!this.minimapCanvas) return;
    this.minimapCtx = this.minimapCanvas.getContext("2d");

    const handleMinimapPan = (e) => {
      const rect = this.minimapCanvas.getBoundingClientRect();
      const mx = Math.max(0, Math.min(this.minimapCanvas.width, e.clientX - rect.left));
      const my = Math.max(0, Math.min(this.minimapCanvas.height, e.clientY - rect.top));

      const mapPxW = this.mapWidth * TILE_SIZE;
      const mapPxH = this.mapHeight * TILE_SIZE;
      const targetMapX = (mx / this.minimapCanvas.width) * mapPxW;
      const targetMapY = (my / this.minimapCanvas.height) * mapPxH;

      this.panX = this.canvas.width / 2 - targetMapX * this.scale;
      this.panY = this.canvas.height / 2 - targetMapY * this.scale;

      const coordsEl = document.getElementById("minimapCoords");
      if (coordsEl) {
        coordsEl.textContent = `${Math.round(targetMapX / 32)}, ${Math.round(targetMapY / 32)}`;
      }

      this.render();
    };

    this.minimapCanvas.addEventListener("mousedown", (e) => {
      this.isMinimapDragging = true;
      handleMinimapPan(e);
    });

    window.addEventListener("mousemove", (e) => {
      if (this.isMinimapDragging) {
        handleMinimapPan(e);
      }
    });

    window.addEventListener("mouseup", () => {
      this.isMinimapDragging = false;
    });

    const toggleBtn = document.getElementById("toggleMinimapBtn");
    if (toggleBtn) {
      toggleBtn.addEventListener("click", () => {
        const body = document.getElementById("minimapBody");
        if (body) {
          const isCollapsed = body.classList.toggle("collapsed");
          toggleBtn.textContent = isCollapsed ? "▲" : "▼";
        }
      });
    }
  }

  // ============================================================================
  // Event Handlers & Interaction
  // ============================================================================

  initEvents() {
    // Language Switcher
    document.querySelectorAll(".lang-btn").forEach(btn => {
      btn.onclick = () => {
        this.setLanguage(btn.dataset.lang);
      };
    });

    // Undo / Redo buttons
    document.getElementById("btnUndo").onclick = () => this.undo();
    document.getElementById("btnRedo").onclick = () => this.redo();

    // Terrain Generator Modal Events
    document.getElementById("btnTerrainGen").onclick = () => this.openTerrainGenerator();
    document.getElementById("btnCloseTerrainModal").onclick = () => this.closeTerrainGenerator();
    document.getElementById("btnCancelGen").onclick = () => this.closeTerrainGenerator();

    document.getElementById("btnRandomSeed").onclick = () => {
      document.getElementById("genSeed").value = Math.floor(Math.random() * 900000) + 100000;
      this.generateTerrainPreview();
    };

    document.getElementById("btnGenPreview").onclick = () => this.generateTerrainPreview();
    document.getElementById("btnGenApply").onclick = () => this.applyGeneratedTerrain();
    const btnRepaint = document.getElementById("btnRepaintCurrent");
    if (btnRepaint) btnRepaint.onclick = () => this.repaintCurrentMapSurface();

    // Terrain Modal Mode Tabs & Custom Image Upload
    const tabGen = document.getElementById("tabModeGenerate");
    const tabUpl = document.getElementById("tabModeUpload");
    if (tabGen) tabGen.onclick = () => this.setTerrainModalMode("generate");
    if (tabUpl) tabUpl.onclick = () => this.setTerrainModalMode("upload");

    const dropzone = document.getElementById("uploadDropzone");
    const fileInput = document.getElementById("customImageInput");
    if (dropzone && fileInput) {
      dropzone.onclick = () => fileInput.click();
      fileInput.onchange = (e) => {
        if (e.target.files && e.target.files[0]) {
          this.handleCustomImageFile(e.target.files[0]);
        }
      };
      dropzone.ondragover = (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      };
      dropzone.ondragleave = () => dropzone.classList.remove("dragover");
      dropzone.ondrop = (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
          this.handleCustomImageFile(e.dataTransfer.files[0]);
        }
      };
    }

    const uploadSizeSel = document.getElementById("uploadSize");
    if (uploadSizeSel) {
      uploadSizeSel.onchange = () => this.drawUploadGridOverlay();
    }
    const btnUploadApply = document.getElementById("btnUploadApply");
    if (btnUploadApply) {
      btnUploadApply.onclick = () => this.applyUploadedImage();
    }

    document.getElementById("genObstacles").oninput = (e) => {
      document.getElementById("genObstaclesVal").textContent = `${e.target.value} %`;
    };
    document.getElementById("genTurrets").oninput = (e) => {
      document.getElementById("genTurretsVal").textContent = `${e.target.value} %`;
    };

    ["genBiome", "genSize", "genStyle", "genSymmetry"].forEach(id => {
      document.getElementById(id).onchange = () => this.generateTerrainPreview();
    });

    document.getElementById("btnInstall").onclick = () => this.installLevel();
    document.getElementById("btnRestore").onclick = () => this.restoreLevel();
    document.getElementById("btnUnlockAll").onclick = () => this.unlockAllMissions();
    document.getElementById("btnLaunch").onclick = () => this.launchGame();
    document.getElementById("btnCloseLaunchModal").onclick = () => {
      document.getElementById("launchModal").classList.add("hidden");
    };

    // Custom Map Saving Events
    document.getElementById("btnSaveCustom").onclick = () => this.openSaveCustomModal();
    document.getElementById("btnConfirmSaveCustom").onclick = () => this.saveCustomMap();
    document.getElementById("btnCancelSaveCustom").onclick = () => {
      document.getElementById("saveCustomModal").classList.add("hidden");
    };
    document.getElementById("btnCloseSaveCustomModal").onclick = () => {
      document.getElementById("saveCustomModal").classList.add("hidden");
    };

    // Integrity Diagnostics Events
    document.getElementById("btnIntegrityBadge").onclick = () => this.showIntegrityModal();
    document.getElementById("btnAutoFixIssues").onclick = () => this.autoFixIntegrity();
    document.getElementById("btnCloseIntegrityModal").onclick = () => {
      document.getElementById("integrityModal").classList.add("hidden");
    };
    document.getElementById("btnCloseIntegrityModal2").onclick = () => {
      document.getElementById("integrityModal").classList.add("hidden");
    };

    // Map Sets Events
    document.getElementById("btnActivateMapSet").onclick = () => this.activateMapSet();
    document.getElementById("btnSaveMapSet").onclick = () => this.saveMapSet();
    document.getElementById("btnNewMapSet").onclick = () => this.newMapSet();
    document.getElementById("btnRestoreCampaign").onclick = () => this.restoreCampaign();
    document.getElementById("mapSetSelect").onchange = (e) => {
      const selectedId = e.target.value;
      this.currentMapSet = this.mapSets.find(s => s.id === selectedId) || null;
      this.renderMapSetSlots();
    };

    document.getElementById("gameSelect").onchange = (e) => {
      this.currentGame = e.target.value;
      this.loadLevels(this.currentGame);
    };

    document.getElementById("levelSelect").onchange = (e) => {
      this.currentLevel = e.target.value;
      this.loadLevel(this.currentGame, this.currentLevel);
    };

    document.getElementById("toolPan").onclick = () => this.setTool("pan");
    document.getElementById("toolAdd").onclick = () => this.setTool("add");
    const btnToolZones = document.getElementById("toolZones");
    if (btnToolZones) {
      btnToolZones.onclick = () => this.setTool(this.currentTool === "zones" ? "pan" : "zones");
    }
    const btnCloseZoneBar = document.getElementById("btnCloseZoneBar");
    if (btnCloseZoneBar) {
      btnCloseZoneBar.onclick = () => this.setTool("pan");
    }
    const zoneMethodSel = document.getElementById("zonePaintMethod");
    if (zoneMethodSel) {
      zoneMethodSel.onchange = (e) => {
        const brushGrp = document.getElementById("zoneBrushSizeGroup");
        if (brushGrp) brushGrp.classList.toggle("hidden", e.target.value === "rect");
        this.render();
      };
    }
    const btnFillAll = document.getElementById("btnZoneFillAll");
    if (btnFillAll) {
      btnFillAll.onclick = () => this.fillAllZones(0);
    }
    const btnBlockAll = document.getElementById("btnZoneBlockAll");
    if (btnBlockAll) {
      btnBlockAll.onclick = () => this.fillAllZones(3);
    }
    const btnAirDrop = document.getElementById("toolAirDrop");
    if (btnAirDrop) {
      btnAirDrop.onclick = () => {
        const sel = document.getElementById("addEntityType");
        if (sel) sel.value = "air_drop";
        this.setTool("add");
        this.showAddEntityBar(true);
      };
    }
    document.getElementById("btnToggleGrid").onclick = () => {
      this.showGrid = !this.showGrid;
      document.getElementById("btnToggleGrid").classList.toggle("active", this.showGrid);
      this.render();
    };
    document.getElementById("btnToggleZones").onclick = (e) => {
      this.showBuildZones = !this.showBuildZones;
      document.getElementById("btnToggleZones").classList.toggle("active", this.showBuildZones);
      this.render();
    };
    document.getElementById("btnResetView").onclick = () => {
      this.centerView();
      this.render();
    };

    // Air Drop Events
    const dropTimeInput = document.getElementById("inspDropTime");
    if (dropTimeInput) {
      dropTimeInput.onchange = (e) => {
        if (!this.selectedEntity || this.selectedEntity.type !== "air_drop" || !this.levelData) return;
        this.pushHistory();
        const drop = this.levelData.air_drops ? this.levelData.air_drops[this.selectedEntity.index] : null;
        if (drop) {
          drop.time = Math.max(0, parseInt(e.target.value) || 0);
          if (drop.time > 0 && this.levelData.time_limit) {
            this.levelData.time_limit.enabled = true;
            this.levelData.time_limit.seconds = drop.time;
            this.levelData.time_limit.type = "reinforcement";
            this.syncRulesToUI();
          }
          this.render();
          this.updateEntitiesList();
        }
      };
    }

    const btnAddDropUnit = document.getElementById("btnAddDropUnit");
    if (btnAddDropUnit) {
      btnAddDropUnit.onclick = () => {
        if (!this.selectedEntity || this.selectedEntity.type !== "air_drop" || !this.levelData) return;
        const drop = this.levelData.air_drops ? this.levelData.air_drops[this.selectedEntity.index] : null;
        if (drop) {
          drop.units = drop.units || [];
          if (drop.units.length >= 4) {
            this.showNotification(this.t("notifDropMaxUnits"), "warning");
            return;
          }
          this.pushHistory();
          drop.units.push(7); // Default L_ARMOR
          this.renderDropUnitsList(drop);
          this.render();
        }
      };
    }

    // Sidebar Tabs
    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.onclick = () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(btn.dataset.tab).classList.add("active");
      };
    });

    // Inspector Live Updates with History Tracking
    document.getElementById("inspType").onchange = (e) => {
      if (!this.selectedEntity || !this.levelData) return;
      if (this.selectedEntity.type === "air_drop") return;
      this.pushHistory();
      const typeId = parseInt(e.target.value);
      const opt = this.allUnitTypes.find(t => t.id === typeId);
      const name = opt ? opt.name : "UNKNOWN";
      const { type, index } = this.selectedEntity;
      const ent = type === "building" ? this.levelData.buildings[index] : this.levelData.units[index];
      ent.type_id = typeId;
      ent.type = name;
      if (type === "building" && !ent.max_level) {
        ent.max_level = 3;
        ent.upgrades = Array(3).fill(typeId === 103 ? 2 : 1);
      }
      this.updateEntityInspector();
      this.updateEntitiesList();
      this.render();
    };

    document.getElementById("inspOwner").onchange = (e) => {
      if (!this.selectedEntity || !this.levelData) return;
      this.pushHistory();
      const { type, index } = this.selectedEntity;
      const ent = type === "air_drop" ? this.levelData.air_drops[index] : (type === "building" ? this.levelData.buildings[index] : this.levelData.units[index]);
      if (ent) ent.owner = e.target.value;
      this.updateEntityInspector();
      this.updateEntitiesList();
      this.render();
    };

    document.getElementById("inspX").onchange = (e) => {
      if (!this.selectedEntity || !this.levelData) return;
      const { type, index } = this.selectedEntity;
      const ent = type === "air_drop" ? this.levelData.air_drops[index] : (type === "building" ? this.levelData.buildings[index] : this.levelData.units[index]);
      if (!ent) return;
      const val = parseInt(e.target.value) || 0;
      if (type === "building") {
        const fp = getBuildingFootprint(ent.type_id);
        const check = this.canBuildAt(val, ent.y, index, fp.w, fp.h);
        if (!check.ok) {
          this.showNotification(`Neplatná souřadnice X: ${check.reason}`, "error");
          e.target.value = ent.x;
          return;
        }
      }
      this.pushHistory();
      ent.x = val;
      this.render();
    };

    document.getElementById("inspY").onchange = (e) => {
      if (!this.selectedEntity || !this.levelData) return;
      const { type, index } = this.selectedEntity;
      const ent = type === "air_drop" ? this.levelData.air_drops[index] : (type === "building" ? this.levelData.buildings[index] : this.levelData.units[index]);
      if (!ent) return;
      const val = parseInt(e.target.value) || 0;
      if (type === "building") {
        const fp = getBuildingFootprint(ent.type_id);
        const check = this.canBuildAt(ent.x, val, index, fp.w, fp.h);
        if (!check.ok) {
          this.showNotification(`Neplatná souřadnice Y: ${check.reason}`, "error");
          e.target.value = ent.y;
          return;
        }
      }
      this.pushHistory();
      ent.y = val;
      this.render();
    };

    document.getElementById("inspHealth").onchange = (e) => {
      if (!this.selectedEntity || !this.levelData) return;
      this.pushHistory();
      const ent = this.levelData.buildings[this.selectedEntity.index];
      ent.health = Math.min(100, Math.max(1, parseInt(e.target.value) || 100));
      this.render();
    };

    document.getElementById("inspLevel").onchange = (e) => {
      if (!this.selectedEntity || !this.levelData) return;
      this.pushHistory();
      const ent = this.levelData.buildings[this.selectedEntity.index];
      const newLvl = Math.min(3, Math.max(0, parseInt(e.target.value) || 0));
      ent.level = newLvl;
      if (newLvl > (ent.max_level || 1)) {
        ent.max_level = newLvl;
        const maxSel = document.getElementById("inspMaxLevel");
        if (maxSel) maxSel.value = newLvl;
        ent.upgrades = Array(newLvl).fill(ent.type_id === 103 ? 2 : 1);
      }
      if (newLvl === 0) {
        ent.satellite = true;
        const satSel = document.getElementById("inspSatellite");
        if (satSel) satSel.value = "true";
      } else if (ent.satellite) {
        ent.satellite = false;
        const satSel = document.getElementById("inspSatellite");
        if (satSel) satSel.value = "false";
      }
      this.updateFactoryProductionUI(ent);
      this.updateEntitiesList();
      this.render();
    };

    const inspMaxLvl = document.getElementById("inspMaxLevel");
    if (inspMaxLvl) {
      inspMaxLvl.onchange = (e) => {
        if (!this.selectedEntity || !this.levelData) return;
        this.pushHistory();
        const ent = this.levelData.buildings[this.selectedEntity.index];
        const maxLvl = Math.min(3, Math.max(1, parseInt(e.target.value) || 1));
        ent.max_level = maxLvl;
        if (ent.level > maxLvl) {
          ent.level = maxLvl;
          const lvlSel = document.getElementById("inspLevel");
          if (lvlSel) lvlSel.value = maxLvl;
        }
        ent.upgrades = Array(maxLvl).fill(ent.type_id === 103 ? 2 : 1);
        this.updateFactoryProductionUI(ent);
        this.updateEntitiesList();
        this.render();
      };
    }

    const inspSat = document.getElementById("inspSatellite");
    if (inspSat) {
      inspSat.onchange = (e) => {
        if (!this.selectedEntity || !this.levelData) return;
        this.pushHistory();
        const ent = this.levelData.buildings[this.selectedEntity.index];
        ent.satellite = (e.target.value === "true");
        this.render();
      };
    }

    const inspUnitLvl = document.getElementById("inspUnitLevel");
    if (inspUnitLvl) {
      inspUnitLvl.onchange = (e) => {
        if (!this.selectedEntity || !this.levelData || this.selectedEntity.type !== "unit") return;
        this.pushHistory();
        const ent = this.levelData.units[this.selectedEntity.index];
        const fam = UNIT_LEVEL_FAMILIES[ent.type_id];
        if (fam) {
          const targetLvl = parseInt(e.target.value) || 1;
          const targetTypeId = fam.levels[targetLvl];
          if (targetTypeId) {
            ent.type_id = targetTypeId;
            const opt = this.allUnitTypes.find(t => t.id === targetTypeId);
            if (opt) ent.type = opt.name;
            const inspTypeSel = document.getElementById("inspType");
            if (inspTypeSel) inspTypeSel.value = targetTypeId;
            this.updateEntityInspector();
            this.updateEntitiesList();
            this.render();
          }
        }
      };
    }

    // Add Entity Bar Listeners
    const addTypeSel = document.getElementById("addEntityType");
    if (addTypeSel) {
      addTypeSel.onchange = () => this.updateAddEntityBarState();
    }

    const addUnitLvlSel = document.getElementById("addUnitLevel");
    if (addUnitLvlSel) {
      addUnitLvlSel.onchange = (e) => {
        const curTypeId = parseInt(document.getElementById("addEntityType").value);
        const fam = UNIT_LEVEL_FAMILIES[curTypeId];
        if (fam) {
          const targetLvl = parseInt(e.target.value) || 1;
          const targetTypeId = fam.levels[targetLvl];
          if (targetTypeId) {
            document.getElementById("addEntityType").value = targetTypeId;
          }
        }
      };
    }

    const addEntLvlSel = document.getElementById("addEntityLevel");
    const addEntMaxLvlSel = document.getElementById("addEntityMaxLevel");
    if (addEntLvlSel && addEntMaxLvlSel) {
      addEntLvlSel.onchange = (e) => {
        const lvl = parseInt(e.target.value) || 0;
        const curMax = parseInt(addEntMaxLvlSel.value) || 1;
        if (lvl > curMax) {
          addEntMaxLvlSel.value = Math.min(3, Math.max(1, lvl));
        }
      };
      addEntMaxLvlSel.onchange = (e) => {
        const maxLvl = parseInt(e.target.value) || 1;
        const curLvl = parseInt(addEntLvlSel.value) || 0;
        if (curLvl > maxLvl) {
          addEntLvlSel.value = maxLvl;
        }
      };
    }

    document.getElementById("btnDeleteEntity").onclick = () => {
      this.deleteSelectedEntity();
    };

    // Sub-bar close button
    const btnCloseAdd = document.getElementById("btnCloseAddBar");
    if (btnCloseAdd) {
      btnCloseAdd.onclick = () => this.setTool("pan");
    }

    // Inspector quick popup button
    const btnInspPopup = document.getElementById("btnOpenPopupFromInsp");
    if (btnInspPopup) {
      btnInspPopup.onclick = () => {
        if (this.selectedEntity) {
          this.openFactoryPopup(this.selectedEntity.type, this.selectedEntity.index);
        }
      };
    }

    // Factory & Unit Quick Edit Popup Window Events
    const btnCloseFact = document.getElementById("btnCloseFactoryPopup");
    const btnCloseFact2 = document.getElementById("btnPopupClose");
    if (btnCloseFact) btnCloseFact.onclick = () => this.closeFactoryPopup();
    if (btnCloseFact2) btnCloseFact2.onclick = () => this.closeFactoryPopup();

    const popupModal = document.getElementById("factoryPopupModal");
    if (popupModal) {
      popupModal.onclick = (e) => {
        if (e.target === popupModal) this.closeFactoryPopup();
      };
    }

    document.querySelectorAll("#popupLevelBtns .level-btn").forEach(btn => {
      btn.onclick = () => {
        if (!this.popupEntity || !this.levelData) return;
        const { type, index } = this.popupEntity;
        if (type !== "building") return;
        const ent = this.levelData.buildings[index];
        this.pushHistory();

        const newLvl = parseInt(btn.dataset.lvl);
        ent.level = newLvl;
        if (newLvl > (ent.max_level || 1)) {
          ent.max_level = newLvl;
          ent.upgrades = Array(newLvl).fill(ent.type_id === 103 ? 2 : 1);
        }
        if (newLvl === 0) {
          ent.satellite = true;
        } else if (ent.satellite) {
          ent.satellite = false;
        }

        this.updatePopupLevelBtns(ent.level, ent.max_level || 3);
        this.updatePopupProductionUI(ent);
        this.updateEntityInspector();
        this.updateEntitiesList();
        this.render();
      };
    });

    document.querySelectorAll("#popupMaxLevelBtns .level-btn").forEach(btn => {
      btn.onclick = () => {
        if (!this.popupEntity || !this.levelData) return;
        const { type, index } = this.popupEntity;
        if (type !== "building") return;
        const ent = this.levelData.buildings[index];
        this.pushHistory();

        const newMax = parseInt(btn.dataset.max);
        ent.max_level = newMax;
        if (ent.level > newMax) {
          ent.level = newMax;
        }
        ent.upgrades = Array(newMax).fill(ent.type_id === 103 ? 2 : 1);

        this.updatePopupLevelBtns(ent.level, ent.max_level);
        this.updatePopupProductionUI(ent);
        this.updateEntityInspector();
        this.updateEntitiesList();
        this.render();
      };
    });

    document.querySelectorAll("#popupUnitLevelBtns .level-btn").forEach(btn => {
      btn.onclick = () => {
        if (!this.popupEntity || !this.levelData) return;
        const { type, index } = this.popupEntity;
        if (type !== "unit") return;
        const ent = this.levelData.units[index];
        const fam = UNIT_LEVEL_FAMILIES[ent.type_id];
        if (!fam) return;

        this.pushHistory();
        const targetTier = parseInt(btn.dataset.tier);
        const targetTypeId = fam.levels[targetTier];
        if (targetTypeId) {
          ent.type_id = targetTypeId;
          const opt = this.allUnitTypes.find(t => t.id === targetTypeId);
          if (opt) ent.type = opt.name;
          this.updatePopupUnitBtns(targetTier);
          const titleEl = document.getElementById("popupBuildingTitle");
          if (titleEl) titleEl.textContent = `🚀 ${ent.type}`;
          this.updateEntityInspector();
          this.updateEntitiesList();
          this.render();
        }
      };
    });

    const popOwner = document.getElementById("popupOwnerSelect");
    if (popOwner) {
      popOwner.onchange = (e) => {
        if (!this.popupEntity || !this.levelData) return;
        const { type, index } = this.popupEntity;
        const ent = type === "building" ? this.levelData.buildings[index] : this.levelData.units[index];
        this.pushHistory();
        ent.owner = e.target.value;
        const badgeEl = document.getElementById("popupBuildingOwnerBadge");
        if (badgeEl) {
          badgeEl.textContent = ent.owner;
          badgeEl.className = `badge ${ent.owner}`;
        }
        this.updateEntityInspector();
        this.updateEntitiesList();
        this.render();
      };
    }

    const popHealth = document.getElementById("popupHealthInput");
    if (popHealth) {
      popHealth.onchange = (e) => {
        if (!this.popupEntity || !this.levelData) return;
        const { type, index } = this.popupEntity;
        if (type !== "building") return;
        const ent = this.levelData.buildings[index];
        this.pushHistory();
        ent.health = Math.min(100, Math.max(1, parseInt(e.target.value) || 100));
        this.updateEntityInspector();
        this.render();
      };
    }

    const btnPopDel = document.getElementById("btnPopupDelete");
    if (btnPopDel) {
      btnPopDel.onclick = () => {
        this.closeFactoryPopup();
        this.deleteSelectedEntity();
      };
    }

    // Factory Production Count Buttons (Inspector & Popup)
    document.querySelectorAll("#inspProdCountBtns .level-btn").forEach(btn => {
      btn.onclick = () => {
        if (!this.selectedEntity || !this.levelData) return;
        const { type, index } = this.selectedEntity;
        if (type !== "building") return;
        const ent = this.levelData.buildings[index];
        this.setFactoryProductionCount(ent, parseInt(btn.dataset.pcount));
      };
    });

    document.querySelectorAll("#popupProdCountBtns .level-btn").forEach(btn => {
      btn.onclick = () => {
        if (!this.popupEntity || !this.levelData) return;
        const { type, index } = this.popupEntity;
        if (type !== "building") return;
        const ent = this.levelData.buildings[index];
        this.setFactoryProductionCount(ent, parseInt(btn.dataset.pcount));
      };
    });

    // Factory Production Unit Selectors (Slots 1, 2, 3)
    [1, 2, 3].forEach(slotNum => {
      const idx = slotNum - 1;
      const inspSel = document.getElementById(`inspProdUnit${slotNum}`);
      const popupSel = document.getElementById(`popupProdUnit${slotNum}`);

      const onUnitChange = (val) => {
        const ent = (this.popupEntity && this.popupEntity.type === "building")
          ? this.levelData.buildings[this.popupEntity.index]
          : (this.selectedEntity && this.selectedEntity.type === "building" ? this.levelData.buildings[this.selectedEntity.index] : null);
        if (!ent) return;
        this.pushHistory();
        if (!Array.isArray(ent.production)) ent.production = [];
        ent.production[idx] = val;
        if (inspSel) inspSel.value = val;
        if (popupSel) popupSel.value = val;
        this.updateEntitiesList();
        this.render();
      };

      if (inspSel) inspSel.onchange = (e) => onUnitChange(e.target.value);
      if (popupSel) popupSel.onchange = (e) => onUnitChange(e.target.value);
    });

    // PVT Upgrade Required Checkboxes for Slots 2 & 3
    [2, 3].forEach(slotNum => {
      const inspReq = document.getElementById(`inspProdPvtReq${slotNum}`);
      const popupReq = document.getElementById(`popupProdPvtReq${slotNum}`);

      const onReqChange = (isChecked) => {
        const ent = (this.popupEntity && this.popupEntity.type === "building")
          ? this.levelData.buildings[this.popupEntity.index]
          : (this.selectedEntity && this.selectedEntity.type === "building" ? this.levelData.buildings[this.selectedEntity.index] : null);
        if (!ent) return;
        this.pushHistory();
        if (isChecked) {
          ent.pvt_upgrade = true;
          ent.max_level = Math.max(ent.max_level || 1, slotNum);
          if (slotNum === 2 && ent.level >= 2) ent.level = 1;
          if (slotNum === 3 && ent.level >= 3) ent.level = Math.min(ent.level || 1, 2);
          const upgVal = ent.type_id === 103 ? 2 : 1;
          ent.upgrades = Array(ent.max_level).fill(upgVal);
        } else {
          // Unchecked -> unit available from start
          ent.level = Math.max(ent.level || 1, slotNum);
          ent.max_level = Math.max(ent.max_level || 1, ent.level);
        }
        if (inspReq) inspReq.checked = isChecked;
        if (popupReq) popupReq.checked = isChecked;
        this.updateFactoryProductionUI(ent);
        this.updatePopupProductionUI(ent);
        this.updatePopupLevelBtns(ent.level, ent.max_level || 3);
        const lvlSel = document.getElementById("inspLevel");
        if (lvlSel) lvlSel.value = ent.level;
        const maxSel = document.getElementById("inspMaxLevel");
        if (maxSel) maxSel.value = ent.max_level;
        this.updateEntitiesList();
        this.render();
      };

      if (inspReq) inspReq.onchange = (e) => onReqChange(e.target.checked);
      if (popupReq) popupReq.onchange = (e) => onReqChange(e.target.checked);
    });

    // General PVT Upgrade Toggle for the Factory
    const inspAllowPvt = document.getElementById("inspAllowPvtUpgrade");
    const popupAllowPvt = document.getElementById("popupAllowPvtUpgrade");

    const onAllowPvtChange = (isChecked) => {
      const ent = (this.popupEntity && this.popupEntity.type === "building")
        ? this.levelData.buildings[this.popupEntity.index]
        : (this.selectedEntity && this.selectedEntity.type === "building" ? this.levelData.buildings[this.selectedEntity.index] : null);
      if (!ent) return;
      this.pushHistory();
      ent.pvt_upgrade = isChecked;
      if (isChecked) {
        ent.max_level = Math.max(ent.max_level || 1, 3);
        ent.upgrades = Array(ent.max_level).fill(ent.type_id === 103 ? 2 : 1);
      } else {
        ent.upgrades = [];
        ent.max_level = ent.level || 1;
      }
      if (inspAllowPvt) inspAllowPvt.checked = isChecked;
      if (popupAllowPvt) popupAllowPvt.checked = isChecked;
      this.updateFactoryProductionUI(ent);
      this.updatePopupProductionUI(ent);
      this.updatePopupLevelBtns(ent.level, ent.max_level || 3);
      const maxSel = document.getElementById("inspMaxLevel");
      if (maxSel) maxSel.value = ent.max_level;
      this.updateEntitiesList();
      this.render();
    };

    if (inspAllowPvt) inspAllowPvt.onchange = (e) => onAllowPvtChange(e.target.checked);
    if (popupAllowPvt) popupAllowPvt.onchange = (e) => onAllowPvtChange(e.target.checked);

    // Filter list input
    document.getElementById("filterInput").oninput = () => {
      this.updateEntitiesList();
    };

    // Canvas Mouse & Interaction Events
    this.canvas.addEventListener("wheel", (e) => this.onWheel(e));
    this.canvas.addEventListener("mousedown", (e) => this.onMouseDown(e));
    this.canvas.addEventListener("dblclick", (e) => this.onDoubleClick(e));
    this.canvas.addEventListener("contextmenu", (e) => {
      if (this.currentTool === "zones") e.preventDefault();
    });
    window.addEventListener("mousemove", (e) => this.onMouseMove(e));
    window.addEventListener("mouseup", (e) => this.onMouseUp(e));

    // Keyboard Shortcuts (Undo/Redo & Delete)
    window.addEventListener("keydown", (e) => {
      if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
        e.preventDefault();
        if (e.shiftKey) {
          this.redo();
        } else {
          this.undo();
        }
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {
        e.preventDefault();
        this.redo();
      } else if (e.key === "Escape") {
        this.closeFactoryPopup();
      } else if (e.key === "Delete" || e.key === "Backspace") {
        if (this.selectedEntity) {
          e.preventDefault();
          this.deleteSelectedEntity();
        }
      }
    });
  }

  setTool(tool) {
    this.currentTool = tool;
    document.getElementById("toolPan").classList.toggle("active", tool === "pan");
    document.getElementById("toolAdd").classList.toggle("active", tool === "add");
    const btnZ = document.getElementById("toolZones");
    if (btnZ) btnZ.classList.toggle("active", tool === "zones");
    document.getElementById("addEntityBar").classList.toggle("hidden", tool !== "add");
    const zBar = document.getElementById("zonePaintBar");
    if (zBar) zBar.classList.toggle("hidden", tool !== "zones");

    if (tool === "add") {
      this.updateAddEntityBarState();
    } else if (tool === "zones") {
      this.showGrid = true;
      this.showBuildZones = true;
      document.getElementById("btnToggleGrid").classList.add("active");
      document.getElementById("btnToggleZones").classList.add("active");
    }
    this.render();
  }

  paintZoneAt(tileX, tileY, flagValue) {
    if (!this.tileFlags) return;
    const method = document.getElementById("zonePaintMethod")?.value || "brush";
    const size = method === "rect" ? 1 : (parseInt(document.getElementById("zoneBrushSize")?.value) || 1);
    const half = Math.floor(size / 2);
    const startX = tileX - half;
    const startY = tileY - half;
    for (let dy = 0; dy < size; dy++) {
      for (let dx = 0; dx < size; dx++) {
        const tx = startX + dx;
        const ty = startY + dy;
        if (tx >= 0 && tx < this.mapWidth && ty >= 0 && ty < this.mapHeight) {
          this.tileFlags[ty * this.mapWidth + tx] = flagValue;
        }
      }
    }
  }

  fillAllZones(flagValue) {
    if (!this.tileFlags) return;
    this.pushHistory();
    this.tileFlags.fill(flagValue);
    this.render();
    this.renderMinimap();
    this.validateMap();
    this.showNotification(flagValue === 0 ? this.t("notifAllBuildable") : this.t("notifAllBlocked"), "info");
  }

  updateAddEntityBarState() {
    const sel = document.getElementById("addEntityType");
    if (!sel) return;
    const typeId = parseInt(sel.value);
    const bGroup = document.getElementById("addBuildingLevelGroup");
    const uGroup = document.getElementById("addUnitLevelGroup");

    if (BUILDINGS_WITH_LEVELS.has(typeId)) {
      if (bGroup) bGroup.classList.remove("hidden");
      if (uGroup) uGroup.classList.add("hidden");
    } else {
      if (bGroup) bGroup.classList.add("hidden");
      const fam = UNIT_LEVEL_FAMILIES[typeId];
      if (fam && uGroup) {
        uGroup.classList.remove("hidden");
        const uLvlSel = document.getElementById("addUnitLevel");
        if (uLvlSel) uLvlSel.value = fam.level;
      } else if (uGroup) {
        uGroup.classList.add("hidden");
      }
    }
  }

  deleteSelectedEntity() {
    if (!this.selectedEntity || !this.levelData) return;
    this.pushHistory();
    const { type, index } = this.selectedEntity;
    let name = "Entita";

    if (type === "air_drop") {
      name = "Výsadek";
      this.levelData.air_drops.splice(index, 1);
    } else if (type === "building") {
      name = this.levelData.buildings[index].type;
      this.levelData.buildings.splice(index, 1);
    } else {
      name = this.levelData.units[index].type;
      this.levelData.units.splice(index, 1);
    }
    this.selectedEntity = null;
    this.updateEntityInspector();
    this.updateEntitiesList();
    this.render();
    this.showNotification(this.t("notifDeleted", name));
  }

  screenToMap(screenX, screenY) {
    const rect = this.canvas.getBoundingClientRect();
    const cx = screenX - rect.left;
    const cy = screenY - rect.top;
    const mapX = (cx - this.panX) / this.scale;
    const mapY = (cy - this.panY) / this.scale;
    return {
      x: mapX,
      y: mapY,
      tileX: Math.floor(mapX / TILE_SIZE),
      tileY: Math.floor(mapY / TILE_SIZE)
    };
  }

  onWheel(e) {
    e.preventDefault();
    const zoomFactor = e.deltaY < 0 ? 1.15 : 0.85;
    const rect = this.canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;

    const newScale = Math.min(3.0, Math.max(0.1, this.scale * zoomFactor));

    this.panX = mouseX - (mouseX - this.panX) * (newScale / this.scale);
    this.panY = mouseY - (mouseY - this.panY) * (newScale / this.scale);
    this.scale = newScale;

    document.getElementById("zoomLevel").textContent = `Zoom: ${Math.round(this.scale * 100)}%`;
    this.render();
  }

  onDoubleClick(e) {
    if (e.button !== 0) return;
    const mapCoords = this.screenToMap(e.clientX, e.clientY);
    const hit = this.findEntityAt(mapCoords.x, mapCoords.y);
    if (hit) {
      this.pushHistory();
      let entityName = "Entita";
      if (hit.type === "air_drop") {
        entityName = "Výsadek";
        this.levelData.air_drops.splice(hit.index, 1);
      } else if (hit.type === "building") {
        entityName = hit.data.type;
        this.levelData.buildings.splice(hit.index, 1);
      } else {
        entityName = hit.data.type;
        this.levelData.units.splice(hit.index, 1);
      }
      this.selectedEntity = null;
      this.updateEntityInspector();
      this.updateEntitiesList();
      this.render();
      this.showNotification(this.t("notifDeletedDblClick", entityName));
    }
  }

  onMouseDown(e) {
    const mapCoords = this.screenToMap(e.clientX, e.clientY);

    if (this.currentTool === "zones" && (e.button === 0 || e.button === 2)) {
      if (!this.tileFlags) return;
      const selMode = parseInt(document.getElementById("zonePaintMode")?.value) || 0;
      const targetFlag = (e.button === 2) ? (selMode === 0 ? 3 : 0) : selMode;
      const method = document.getElementById("zonePaintMethod")?.value || "brush";

      this.pushHistory();
      if (method === "rect") {
        this.zoneRectStart = { tx: mapCoords.tileX, ty: mapCoords.tileY, flag: targetFlag };
        this.zoneRectEnd = { tx: mapCoords.tileX, ty: mapCoords.tileY };
      } else {
        this.isPaintingZones = { flag: targetFlag };
        this.paintZoneAt(mapCoords.tileX, mapCoords.tileY, targetFlag);
      }
      this.render();
      return;
    }

    if (e.button !== 0 && e.button !== 1) return;

    if (this.currentTool === "add") {
      this.addNewEntity(mapCoords);
      return;
    }

    const hit = this.findEntityAt(mapCoords.x, mapCoords.y);
    if (hit) {
      this.selectEntity(hit.type, hit.index);
      this.dragSnapshot = JSON.stringify(this.levelData);
      this.draggingEntity = {
        type: hit.type,
        index: hit.index,
        startClientX: e.clientX,
        startClientY: e.clientY,
        origX: hit.data.x,
        origY: hit.data.y
      };
      this.hasMovedDrag = false;
    } else {
      this.isPanning = true;
      this.startPan = { x: e.clientX - this.panX, y: e.clientY - this.panY };
      this.container.classList.add("grabbing");
    }
  }

  onMouseMove(e) {
    const mapCoords = this.screenToMap(e.clientX, e.clientY);
    this.hoverCoords = mapCoords;

    document.getElementById("coordTile").textContent = `${this.t("coordTile")}: [${mapCoords.tileX}, ${mapCoords.tileY}]`;
    document.getElementById("coordPixel").textContent = `${this.t("coordPixel")}: [${Math.round(mapCoords.x)}, ${Math.round(mapCoords.y)}]`;

    if (this.draggingEntity) {
      const dx = (e.clientX - this.draggingEntity.startClientX) / this.scale;
      const dy = (e.clientY - this.draggingEntity.startClientY) / this.scale;

      if (Math.hypot(dx, dy) > 4) {
        this.hasMovedDrag = true;
      }

      const { type, index } = this.draggingEntity;
      let ent;

      if (type === "air_drop") {
        ent = this.levelData.air_drops[index];
        ent.x = Math.max(0, Math.min(this.mapWidth * TILE_SIZE, Math.round(mapCoords.x)));
        ent.y = Math.max(0, Math.min(this.mapHeight * TILE_SIZE, Math.round(mapCoords.y)));
        document.getElementById("inspX").value = ent.x;
        document.getElementById("inspY").value = ent.y;
      } else if (type === "building") {
        ent = this.levelData.buildings[index];
        ent.x = Math.max(0, Math.min(this.mapWidth - 1, mapCoords.tileX));
        ent.y = Math.max(0, Math.min(this.mapHeight - 1, mapCoords.tileY));
        document.getElementById("inspX").value = ent.x;
        document.getElementById("inspY").value = ent.y;
      } else {
        ent = this.levelData.units[index];
        ent.x = Math.max(0, Math.min(this.mapWidth * TILE_SIZE, Math.round(mapCoords.x)));
        ent.y = Math.max(0, Math.min(this.mapHeight * TILE_SIZE, Math.round(mapCoords.y)));
        document.getElementById("inspX").value = ent.x;
        document.getElementById("inspY").value = ent.y;
      }

      this.render();
      return;
    }

    if (this.isPanning) {
      this.panX = e.clientX - this.startPan.x;
      this.panY = e.clientY - this.startPan.y;
      this.render();
      return;
    }

    if (this.currentTool === "zones") {
      if (this.isPaintingZones) {
        this.paintZoneAt(mapCoords.tileX, mapCoords.tileY, this.isPaintingZones.flag);
      } else if (this.zoneRectStart) {
        this.zoneRectEnd = { tx: mapCoords.tileX, ty: mapCoords.tileY };
      }
      this.canvas.style.cursor = "crosshair";
      this.render();
      return;
    }

    if (this.currentTool === "add") {
      this.render();
      return;
    }

    const hit = this.findEntityAt(mapCoords.x, mapCoords.y);
    if (hit) {
      this.tooltip.classList.remove("hidden");
      this.tooltip.style.left = `${e.clientX + 15}px`;
      this.tooltip.style.top = `${e.clientY + 15}px`;

      let extraInfo = "";
      if (hit.type === "air_drop") {
        const timeStr = hit.data.time === 0 ? "Start mise (0s)" : `${hit.data.time}s`;
        const uCount = (hit.data.units || []).length;
        this.tooltip.innerHTML = `<strong>🪂 Výsadek / Air Drop</strong><br>Vlastník: ${hit.data.owner}<br>Čas: ${timeStr}<br>Jednotky: ${uCount} ks<br>Pozice: [${hit.data.x}, ${hit.data.y}]`;
        this.canvas.style.cursor = "pointer";
        return;
      } else if (hit.type === "building") {
        if (hit.data.level !== undefined) {
          const maxL = hit.data.max_level || (hit.data.upgrades && hit.data.upgrades.length ? hit.data.upgrades.length : 3);
          extraInfo += `<br>Level: ${hit.data.level}/${maxL}`;
        }
        if (UNIT_FACTORIES.has(hit.data.type_id) && Array.isArray(hit.data.production) && hit.data.production.length > 0) {
          const prodList = hit.data.production.map((p, idx) => {
            const isLocked = (idx === 1 && hit.data.level < 2) || (idx === 2 && hit.data.level < 3);
            return `${isLocked ? '🔒' : '⚡'}${p}`;
          }).join(", ");
          extraInfo += `<br>Výroba: ${prodList}`;
          if (hit.data.pvt_upgrade === false || (hit.data.upgrades && hit.data.upgrades.length === 0)) {
            extraInfo += ` <span style="color:#ff6b6b">(Bez PVT)</span>`;
          }
        }
      }
      this.tooltip.innerHTML = `<strong>${hit.data.type}</strong><br>Owner: ${hit.data.owner}<br>Pos: [${hit.data.x}, ${hit.data.y}]${extraInfo}`;
      this.canvas.style.cursor = "pointer";
    } else {
      this.tooltip.classList.add("hidden");
      this.canvas.style.cursor = "default";
    }
  }

  onMouseUp(e) {
    if (this.isPaintingZones) {
      this.isPaintingZones = null;
      this.render();
      this.renderMinimap();
      this.validateMap();
      return;
    }

    if (this.zoneRectStart && this.zoneRectEnd) {
      const minX = Math.max(0, Math.min(this.zoneRectStart.tx, this.zoneRectEnd.tx));
      const maxX = Math.min(this.mapWidth - 1, Math.max(this.zoneRectStart.tx, this.zoneRectEnd.tx));
      const minY = Math.max(0, Math.min(this.zoneRectStart.ty, this.zoneRectEnd.ty));
      const maxY = Math.min(this.mapHeight - 1, Math.max(this.zoneRectStart.ty, this.zoneRectEnd.ty));
      const f = this.zoneRectStart.flag;
      if (this.tileFlags) {
        for (let y = minY; y <= maxY; y++) {
          for (let x = minX; x <= maxX; x++) {
            this.tileFlags[y * this.mapWidth + x] = f;
          }
        }
      }
      this.zoneRectStart = null;
      this.zoneRectEnd = null;
      this.render();
      this.renderMinimap();
      this.validateMap();
      return;
    }

    if (this.draggingEntity) {
      if (this.hasMovedDrag) {
        const { type, index } = this.draggingEntity;
        const ent = type === "air_drop" ? this.levelData.air_drops[index] : (type === "building" ? this.levelData.buildings[index] : this.levelData.units[index]);

        let isValid = true;
        let rejectReason = "";

        if (type === "air_drop") {
          isValid = true;
        } else if (type === "building") {
          const fp = getBuildingFootprint(ent.type_id);
          const check = this.canBuildAt(ent.x, ent.y, index, fp.w, fp.h);
          if (!check.ok) {
            isValid = false;
            rejectReason = check.reason;
          }
        } else {
          const check = this.canPlaceUnitAt(ent.x, ent.y);
          if (!check.ok) {
            isValid = false;
            rejectReason = check.reason;
          }
        }

        if (!isValid) {
          ent.x = this.draggingEntity.origX;
          ent.y = this.draggingEntity.origY;
          document.getElementById("inspX").value = ent.x;
          document.getElementById("inspY").value = ent.y;
          this.showNotification(`🚫 ${rejectReason}`, "error");
        } else {
          if (this.dragSnapshot) {
            this.undoStack.push(this.dragSnapshot);
            if (this.undoStack.length > this.maxHistory) this.undoStack.shift();
            this.redoStack = [];
            this.updateUndoRedoButtons();
          }
        }

        this.updateEntityInspector();
        this.updateEntitiesList();
        this.render();
      } else {
        // Direct click on entity without drag -> Open Quick Edit Popup Window!
        const { type, index } = this.draggingEntity;
        this.openFactoryPopup(type, index);
      }
    }

    this.isPanning = false;
    this.draggingEntity = null;
    this.dragSnapshot = null;
    this.container.classList.remove("grabbing");
  }

  openFactoryPopup(type, index) {
    if (!this.levelData) return;
    const ent = type === "building" ? this.levelData.buildings[index] : this.levelData.units[index];
    if (!ent) return;

    this.popupEntity = { type, index };
    const modal = document.getElementById("factoryPopupModal");
    if (!modal) return;

    const isBuilding = (type === "building");
    const typeId = ent.type_id;

    // Header Title
    const titleEl = document.getElementById("popupBuildingTitle");
    const opt = this.allUnitTypes.find(t => t.id === typeId);
    const typeName = opt ? opt.name : ent.type;
    titleEl.textContent = isBuilding ? `🏭 ${typeName}` : `🚀 ${typeName}`;

    // Coords & Owner badge
    const coordsEl = document.getElementById("popupBuildingCoords");
    coordsEl.textContent = isBuilding ? `[${ent.x}, ${ent.y}]` : `[${Math.round(ent.x)}, ${Math.round(ent.y)}]`;

    const badgeEl = document.getElementById("popupBuildingOwnerBadge");
    badgeEl.textContent = ent.owner;
    badgeEl.className = `badge ${ent.owner}`;

    // Team selector
    const ownerSel = document.getElementById("popupOwnerSelect");
    if (ownerSel) ownerSel.value = ent.owner;

    // Health input
    const healthGroup = document.getElementById("popupHealthGroup");
    const healthInput = document.getElementById("popupHealthInput");
    if (isBuilding) {
      if (healthGroup) healthGroup.classList.remove("hidden");
      if (healthInput) healthInput.value = ent.health !== undefined ? ent.health : 100;
    } else {
      if (healthGroup) healthGroup.classList.add("hidden");
    }

    // Level sections
    const lvlSec = document.getElementById("popupLevelSection");
    const uSec = document.getElementById("popupUnitSection");

    if (isBuilding && BUILDINGS_WITH_LEVELS.has(typeId)) {
      if (lvlSec) lvlSec.classList.remove("hidden");
      if (uSec) uSec.classList.add("hidden");

      const curLvl = ent.level !== undefined ? ent.level : 1;
      const curMax = ent.max_level || (ent.upgrades && ent.upgrades.length ? Math.max(curLvl || 1, ent.upgrades.length) : 3);
      this.updatePopupLevelBtns(curLvl, curMax);
    } else if (!isBuilding && UNIT_LEVEL_FAMILIES[typeId]) {
      if (lvlSec) lvlSec.classList.add("hidden");
      if (uSec) uSec.classList.remove("hidden");

      const fam = UNIT_LEVEL_FAMILIES[typeId];
      this.updatePopupUnitBtns(fam.level);
    } else {
      if (lvlSec) lvlSec.classList.add("hidden");
      if (uSec) uSec.classList.add("hidden");
    }

    this.updatePopupProductionUI(isBuilding ? ent : null);
    modal.classList.remove("hidden");
  }

  updatePopupLevelBtns(curLvl, curMax) {
    document.querySelectorAll("#popupLevelBtns .level-btn").forEach(btn => {
      const lvl = parseInt(btn.dataset.lvl);
      btn.classList.toggle("active", lvl === curLvl);
    });
    document.querySelectorAll("#popupMaxLevelBtns .level-btn").forEach(btn => {
      const maxL = parseInt(btn.dataset.max);
      btn.classList.toggle("active", maxL === curMax);
    });
    if (this.popupEntity && this.popupEntity.type === "building" && this.levelData) {
      this.updatePopupProductionUI(this.levelData.buildings[this.popupEntity.index]);
    }
  }

  updatePopupUnitBtns(curTier) {
    document.querySelectorAll("#popupUnitLevelBtns .level-btn").forEach(btn => {
      const tier = parseInt(btn.dataset.tier);
      btn.classList.toggle("active", tier === curTier);
    });
  }

  closeFactoryPopup() {
    const modal = document.getElementById("factoryPopupModal");
    if (modal) modal.classList.add("hidden");
    this.popupEntity = null;
  }

  addNewEntity(coords) {
    if (!this.levelData) return;

    const rawType = document.getElementById("addEntityType").value;
    const owner = document.getElementById("addEntityOwner").value;

    if (rawType === "air_drop") {
      this.pushHistory();
      this.levelData.air_drops = this.levelData.air_drops || [];
      const newDrop = {
        id: "drop_" + Date.now(),
        x: Math.round(coords.x),
        y: Math.round(coords.y),
        owner: owner,
        time: 0,
        units: [7, 7, 44] // Standard drop: 2x L_ARMOR + 1x GATT
      };
      this.levelData.air_drops.push(newDrop);
      this.selectEntity("air_drop", this.levelData.air_drops.length - 1);
      this.showNotification("Výsadek jednotek (🪂) byl umístěn na mapu!");
      return;
    }

    const typeId = parseInt(rawType);
    const opt = this.allUnitTypes.find(t => t.id === typeId);
    const typeName = opt ? opt.name : "UNKNOWN";

    const isBuilding = (typeId >= 25 && typeId <= 29) || (typeId >= 100 && typeId <= 108);

    if (isBuilding) {
      const tileX = coords.tileX;
      const tileY = coords.tileY;
      const fp = getBuildingFootprint(typeId);

      const check = this.canBuildAt(tileX, tileY, -1, fp.w, fp.h);
      if (!check.ok) {
        this.showNotification(this.t("notifCannotPlaceBuilding", typeName, check.reason), "error");
        return;
      }

      this.pushHistory();

      const hasLevels = BUILDINGS_WITH_LEVELS.has(typeId);
      const isFactory = UNIT_FACTORIES.has(typeId);
      const lvlInput = document.getElementById("addEntityLevel");
      const maxLvlInput = document.getElementById("addEntityMaxLevel");
      const startLevel = hasLevels && lvlInput ? parseInt(lvlInput.value) || 0 : 1;
      const maxLevel = hasLevels && maxLvlInput ? Math.max(startLevel || 1, parseInt(maxLvlInput.value) || 3) : 1;
      const upgVal = typeId === 103 ? 2 : 1;
      const upgrades = hasLevels ? Array(maxLevel).fill(upgVal) : [];
      const isSat = hasLevels ? (startLevel === 0) : false;

      let defaultProd = [];
      if (isFactory) {
        if (typeId === 101) defaultProd = ["L_ARMOR"];
        else if (typeId === 102) defaultProd = ["L_ARMOR", "L_SPEC"];
        else if (typeId === 103) defaultProd = ["L_ARTI", "L_SPEC", "L_FLAME"];
        else if (typeId === 108) defaultProd = ["ACHILLES", "ROGON", "CODIAK"];
      } else if (BUILDING_DEFAULT_PRODUCTION[typeId]) {
        // Mines, fans, research stations and radars list their output per level,
        // exactly like in the original missions.
        defaultProd = [...BUILDING_DEFAULT_PRODUCTION[typeId]];
      }

      const newBuilding = {
        type: typeName,
        type_id: typeId,
        owner: owner,
        x: tileX,
        y: tileY,
        level: startLevel,
        max_level: maxLevel,
        health: 100,
        max_health: buildingFullHp(typeId),
        satellite: isSat || typeId === 100,
        production: defaultProd,
        pvt_upgrade: true,
        upgrades: upgrades
      };
      this.levelData.buildings.push(newBuilding);
      this.selectEntity("building", this.levelData.buildings.length - 1);
      this.showNotification(this.t("notifBuildingAdded", typeName, tileX, tileY));
    } else {
      const pxX = Math.round(coords.x);
      const pxY = Math.round(coords.y);

      const check = this.canPlaceUnitAt(pxX, pxY);
      if (!check.ok) {
        this.showNotification(this.t("notifCannotPlaceUnit", check.reason), "error");
        return;
      }

      this.pushHistory();

      const newUnit = {
        type: typeName,
        type_id: typeId,
        owner: owner,
        x: pxX,
        y: pxY
      };
      this.levelData.units.push(newUnit);
      this.selectEntity("unit", this.levelData.units.length - 1);
      this.showNotification(this.t("notifUnitAdded", typeName, pxX, pxY));
    }

    this.render();
  }

  findEntityAt(mapX, mapY) {
    if (!this.levelData) return null;

    // 1. Check Air Drops (Výsadky)
    if (this.levelData.air_drops) {
      for (let i = this.levelData.air_drops.length - 1; i >= 0; i--) {
        const drop = this.levelData.air_drops[i];
        const dist = Math.hypot(drop.x - mapX, drop.y - mapY);
        if (dist <= 22) {
          return { type: "air_drop", index: i, data: drop };
        }
      }
    }

    // 2. Check Units
    if (this.levelData.units) {
      for (let i = this.levelData.units.length - 1; i >= 0; i--) {
        const u = this.levelData.units[i];
        const dist = Math.hypot(u.x - mapX, u.y - mapY);
        if (dist <= 12) {
          return { type: "unit", index: i, data: u };
        }
      }
    }

    // 3. Check Buildings (Testing full multi-tile footprint)
    const tileX = Math.floor(mapX / TILE_SIZE);
    const tileY = Math.floor(mapY / TILE_SIZE);

    if (this.levelData.buildings) {
      for (let i = this.levelData.buildings.length - 1; i >= 0; i--) {
        const b = this.levelData.buildings[i];
        const fp = getBuildingFootprint(b.type_id);
        if (tileX >= b.x && tileX < b.x + fp.w && tileY >= b.y && tileY < b.y + fp.h) {
          return { type: "building", index: i, data: b };
        }
      }
    }

    return null;
  }

  // ============================================================================
  // Terrain Generator Methods
  // ============================================================================

  openTerrainGenerator() {
    const modal = document.getElementById("terrainGenModal");
    modal.classList.remove("hidden");

    this.updateGenTargetSlots();

    const sizeSelect = document.getElementById("genSize");
    const uploadSize = document.getElementById("uploadSize");
    if (this.mapWidth === 96 && this.mapHeight === 80) {
      sizeSelect.value = "96x80";
      if (uploadSize) uploadSize.value = "96x80";
    } else {
      sizeSelect.value = "64x64";
      if (uploadSize) uploadSize.value = "64x64";
    }

    const seedInput = document.getElementById("genSeed");
    if (!seedInput.value) {
      seedInput.value = Math.floor(Math.random() * 900000) + 100000;
    }

    this.setTerrainModalMode("generate");
  }

  setTerrainModalMode(mode) {
    const isUpload = (mode === "upload");
    document.getElementById("tabModeGenerate")?.classList.toggle("active", !isUpload);
    document.getElementById("tabModeUpload")?.classList.toggle("active", isUpload);
    document.getElementById("genSettingsPanel")?.classList.toggle("hidden", isUpload);
    document.getElementById("uploadSettingsPanel")?.classList.toggle("hidden", !isUpload);

    document.getElementById("btnGenPreview")?.classList.toggle("hidden", isUpload);
    document.getElementById("btnRepaintCurrent")?.classList.toggle("hidden", isUpload);
    document.getElementById("btnGenApply")?.classList.toggle("hidden", isUpload);
    document.getElementById("btnUploadApply")?.classList.toggle("hidden", !isUpload);
    document.getElementById("uploadGridOverlay")?.classList.toggle("hidden", !isUpload || !this.uploadedImageDataUrl);

    if (isUpload) {
      if (this.uploadedImageDataUrl) {
        document.getElementById("genPreviewImg").src = this.uploadedImageDataUrl;
        this.drawUploadGridOverlay();
      } else {
        document.getElementById("genStatsBadge").textContent = this.t("uploadPreviewPrompt");
      }
    } else {
      this.generateTerrainPreview();
    }
  }

  handleCustomImageFile(file) {
    const reader = new FileReader();
    reader.onload = (ev) => {
      this.uploadedImageDataUrl = ev.target.result;
      const img = document.getElementById("genPreviewImg");
      img.onload = () => this.drawUploadGridOverlay();
      img.src = this.uploadedImageDataUrl;
      document.getElementById("uploadGridOverlay")?.classList.remove("hidden");
      const [w, h] = (document.getElementById("uploadSize")?.value || "64x64").split("x").map(Number);
      document.getElementById("genStatsBadge").innerHTML = this.t("uploadPreviewReady", file.name, w, h);
    };
    reader.readAsDataURL(file);
  }

  drawUploadGridOverlay() {
    const canvas = document.getElementById("uploadGridOverlay");
    const img = document.getElementById("genPreviewImg");
    if (!canvas || !img || !this.uploadedImageDataUrl) return;
    const [w, h] = (document.getElementById("uploadSize")?.value || "64x64").split("x").map(Number);
    canvas.width = img.clientWidth || 400;
    canvas.height = img.clientHeight || 400;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "rgba(0, 229, 255, 0.45)";
    ctx.lineWidth = 1;
    const stepX = canvas.width / w;
    const stepY = canvas.height / h;
    ctx.beginPath();
    for (let x = 0; x <= w; x++) {
      ctx.moveTo(x * stepX, 0);
      ctx.lineTo(x * stepX, canvas.height);
    }
    for (let y = 0; y <= h; y++) {
      ctx.moveTo(0, y * stepY);
      ctx.lineTo(canvas.width, y * stepY);
    }
    ctx.stroke();
  }

  async applyUploadedImage() {
    if (!this.uploadedImageDataUrl) {
      alert(this.t("errNoImageSelected"));
      return;
    }
    const targetSelect = document.getElementById("uploadTarget");
    const targetVal = targetSelect ? targetSelect.value : "";
    const isCustom = targetVal === "__custom__";
    let targetName = targetVal;
    if (isCustom) {
      targetName = document.getElementById("uploadCustomName").value.trim() || `CustomImg_${Math.floor(Math.random() * 9000) + 1000}`;
    }
    if (!targetName) {
      alert(this.t("errNoTargetSlot"));
      return;
    }
    if (!isCustom && !confirm(this.t("genApplyConfirm", targetName))) {
      return;
    }

    const btn = document.getElementById("btnUploadApply");
    if (btn) btn.disabled = true;
    const [w, h] = (document.getElementById("uploadSize")?.value || "64x64").split("x").map(Number);

    try {
      const res = await fetch("/api/terrain/upload_image", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          game: this.currentGame,
          name: targetName,
          save_as_custom: isCustom,
          width: w,
          height: h,
          default_buildable: document.getElementById("uploadDefaultZone")?.value !== "blocked",
          generate_bases: document.getElementById("uploadGenBases")?.checked !== false,
          image_data_url: this.uploadedImageDataUrl
        })
      });
      const data = await res.json();
      if (data.status === "ok") {
        this.closeTerrainGenerator();
        this.showNotification(`🖼️ ${data.message}`, "success");
        await this.loadLevels(this.currentGame);
        this.currentLevel = isCustom ? `custom:${data.name}` : targetName;
        document.getElementById("levelSelect").value = this.currentLevel;
        await this.loadLevel(this.currentGame, this.currentLevel);
        this.setTool("zones");
      } else {
        alert("Chyba: " + data.message);
      }
    } catch (err) {
      alert("Chyba při nahrávání: " + err.message);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  updateGenTargetSlots() {
    const populateSelect = (targetSelect, customGroupId) => {
      if (!targetSelect) return;
      targetSelect.innerHTML = "";

      const grpOfficial = document.createElement("optgroup");
      grpOfficial.label = this.t("campaignMissionsGroup");
      (this.levels || []).forEach(lvl => {
        const opt = document.createElement("option");
        opt.value = lvl;
        opt.textContent = `${lvl.toUpperCase()} (${this.currentGame === "warmonger" ? this.t("labelExpansion") : this.t("labelOriginalGame")})`;
        if (lvl.toLowerCase() === (this.currentLevel || "").toLowerCase()) {
          opt.selected = true;
        }
        grpOfficial.appendChild(opt);
      });
      targetSelect.appendChild(grpOfficial);

      const optCustom = document.createElement("option");
      optCustom.value = "__custom__";
      optCustom.textContent = `★ ${this.t("optCustomNew")}`;
      targetSelect.appendChild(optCustom);

      targetSelect.onchange = () => {
        const isCustom = targetSelect.value === "__custom__";
        const customGroup = document.getElementById(customGroupId);
        if (customGroup) {
          customGroup.classList.toggle("hidden", !isCustom);
        }
      };
    };

    populateSelect(document.getElementById("genTarget"), "genCustomNameGroup");
    populateSelect(document.getElementById("uploadTarget"), "uploadCustomNameGroup");
  }

  closeTerrainGenerator() {
    document.getElementById("terrainGenModal").classList.add("hidden");
  }

  generateProceduralTerrainCanvas(params) {
    const width = params.width || 64;
    const height = params.height || 64;
    const biome = params.biome || "temperate";
    const ground_grid = params.ground_grid;
    const turret_grid = params.turret_grid;
    const elev = params.elev;
    const p_spawn = params.p_spawn || [10, height - 10];
    const e_spawn = params.e_spawn || [width - 10, 10];

    const tilePx = 32;
    const imgW = width * tilePx;
    const imgH = height * tilePx;

    const canvas = document.createElement("canvas");
    canvas.width = imgW;
    canvas.height = imgH;
    const ctx = canvas.getContext("2d");

    const palettes = {
      temperate: {
        passable: ["#3b5e28", "#496f32", "#5c8a3f", "#334f22"],
        trail: "#786548",
        blocked: ["#2d3238", "#434a54", "#5d6775", "#242930"],
        buildZone: "#5f7a4d",
        buildPlate: "#3d4849",
        buildPlateBorder: "#eab308",
        basePlate: "#334155",
        light: "rgba(255, 255, 230, 0.20)",
        shadow: "rgba(15, 20, 25, 0.35)"
      },
      desert: {
        passable: ["#c49458", "#d1a368", "#b58448", "#deaf74"],
        trail: "#9e7042",
        blocked: ["#7a3822", "#94482c", "#5c2818", "#b05737"],
        buildZone: "#bfa075",
        buildPlate: "#4a3c31",
        buildPlateBorder: "#f59e0b",
        basePlate: "#45382e",
        light: "rgba(255, 245, 220, 0.22)",
        shadow: "rgba(35, 18, 12, 0.40)"
      },
      snow: {
        passable: ["#d9e4ee", "#e8eff7", "#c8d8e6", "#f2f7fc"],
        trail: "#b0c2d4",
        blocked: ["#2c3545", "#3d4b61", "#4f5f7a", "#222a38"],
        buildZone: "#b8ccd8",
        buildPlate: "#263238",
        buildPlateBorder: "#00e5ff",
        basePlate: "#1e293b",
        light: "rgba(255, 255, 255, 0.25)",
        shadow: "rgba(15, 25, 40, 0.38)"
      },
      volcanic: {
        passable: ["#2e2b2f", "#3b373d", "#242125", "#4a454d"],
        trail: "#3d3230",
        blocked: ["#161417", "#1f1b21", "#2b262e", "#0f0e10"],
        liquid: ["#ff4500", "#ff6b00", "#ffaa00", "#b30000"],
        buildZone: "#3d3640",
        buildPlate: "#211f24",
        buildPlateBorder: "#ef4444",
        basePlate: "#18181b",
        light: "rgba(255, 180, 120, 0.20)",
        shadow: "rgba(10, 8, 12, 0.45)"
      }
    };

    const pal = palettes[biome] || palettes.temperate;

    // 1. Draw base terrain per tile
    for (let ty = 0; ty < height; ty++) {
      for (let tx = 0; tx < width; tx++) {
        const x = tx * tilePx;
        const y = ty * tilePx;
        const e = (elev && elev[ty]) ? elev[ty][tx] : 0.5;
        const isBlocked = ground_grid ? (ground_grid[ty][tx] !== 0) : false;
        const isBuild = turret_grid ? (turret_grid[ty][tx] === 0) : false;

        if (isBlocked) {
          const colIdx = Math.floor(Math.abs(e * 10 + tx + ty)) % pal.blocked.length;
          ctx.fillStyle = pal.blocked[colIdx];
          ctx.fillRect(x, y, tilePx, tilePx);

          if (biome === "volcanic" && (tx * 7 + ty * 13) % 9 === 0) {
            ctx.fillStyle = pal.liquid[colIdx % pal.liquid.length];
            ctx.fillRect(x + 6, y + 6, 20, 20);
          }
        } else if (isBuild) {
          ctx.fillStyle = pal.buildZone;
          ctx.fillRect(x, y, tilePx, tilePx);
        } else {
          const colIdx = Math.floor(Math.abs(e * 8 + tx * 3 + ty * 5)) % pal.passable.length;
          ctx.fillStyle = pal.passable[colIdx];
          ctx.fillRect(x, y, tilePx, tilePx);
        }
      }
    }

    // 2. Add organic noise / grit
    try {
      const imgData = ctx.getImageData(0, 0, imgW, imgH);
      const data = imgData.data;
      for (let i = 0; i < data.length; i += 4) {
        const n = (((i * 1337) ^ (i >> 5)) & 31) - 15;
        data[i] = Math.max(0, Math.min(255, data[i] + n));
        data[i + 1] = Math.max(0, Math.min(255, data[i + 1] + n));
        data[i + 2] = Math.max(0, Math.min(255, data[i + 2] + n));
      }
      ctx.putImageData(imgData, 0, 0);
    } catch (e) {
      // Fallback if cross-origin or canvas security issue
    }

    // 3. 3D Mountain / Cliff relief & shading
    for (let ty = 0; ty < height; ty++) {
      for (let tx = 0; tx < width; tx++) {
        const isBlocked = ground_grid ? (ground_grid[ty][tx] !== 0) : false;
        if (isBlocked) {
          const x = tx * tilePx;
          const y = ty * tilePx;
          const abovePassable = ty > 0 && ground_grid[ty - 1][tx] === 0;
          const leftPassable = tx > 0 && ground_grid[ty][tx - 1] === 0;
          const belowPassable = ty < height - 1 && ground_grid[ty + 1][tx] === 0;
          const rightPassable = tx < width - 1 && ground_grid[ty][tx + 1] === 0;

          if (abovePassable) {
            ctx.fillStyle = pal.light;
            ctx.fillRect(x, y, tilePx, 4);
          }
          if (leftPassable) {
            ctx.fillStyle = pal.light;
            ctx.fillRect(x, y, 4, tilePx);
          }
          if (belowPassable) {
            ctx.fillStyle = pal.shadow;
            ctx.fillRect(x, y + tilePx - 6, tilePx, 6);
          }
          if (rightPassable) {
            ctx.fillStyle = pal.shadow;
            ctx.fillRect(x + tilePx - 6, y, 6, tilePx);
          }
        }
      }
    }

    // 4. Smooth organic blend (no drawn squares, no turret pads, no HQ shapes - pure terrain texture)
    const smoothCanvas = document.createElement("canvas");
    smoothCanvas.width = imgW;
    smoothCanvas.height = imgH;
    const sctx = smoothCanvas.getContext("2d");
    sctx.filter = "blur(10px)";
    sctx.drawImage(canvas, 0, 0);
    sctx.filter = "none";
    ctx.drawImage(smoothCanvas, 0, 0);

    return canvas;
  }

  async generateTerrainPreview() {
    const loading = document.getElementById("genPreviewLoading");
    const img = document.getElementById("genPreviewImg");
    const statsBadge = document.getElementById("genStatsBadge");
    loading.classList.remove("hidden");

    const sizeVal = document.getElementById("genSize").value;
    const [w, h] = sizeVal.split("x").map(v => parseInt(v));

    const payload = {
      game: this.currentGame,
      width: w,
      height: h,
      biome: document.getElementById("genBiome").value,
      style: document.getElementById("genStyle").value,
      symmetry: document.getElementById("genSymmetry").value,
      obstacle_density: parseInt(document.getElementById("genObstacles").value) / 100,
      turret_density: parseInt(document.getElementById("genTurrets").value) / 100,
      generate_bases: document.getElementById("genBases").checked,
      seed: parseInt(document.getElementById("genSeed").value) || undefined
    };

    try {
      const res = await fetch("/api/terrain/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (data.status === "ok") {
        this.lastGeneratedTerrainData = data;
        if (data.thumbnail && data.thumbnail.startsWith("data:image/jpeg")) {
          this.lastGeneratedTerrainCanvas = null;
          img.src = data.thumbnail;
        } else {
          this.lastGeneratedTerrainCanvas = this.generateProceduralTerrainCanvas(data);
          img.src = this.lastGeneratedTerrainCanvas.toDataURL("image/jpeg", 0.85);
        }

        if (data.seed) {
          document.getElementById("genSeed").value = data.seed;
        }
        statsBadge.innerHTML = `📐 <b>${data.width}×${data.height}</b> (${data.width * 32}×${data.height * 32} px) | ` +
          `${this.t("badgeObstacles", data.obstacle_density)} | ` +
          `🏛️ ${this.t("badgeBuildings", data.entity_counts.buildings)} | 🚜 ${this.t("badgeUnits", data.entity_counts.units)}<br>` +
          `<span style="color:var(--player-color);font-weight:bold;">${this.t("badgeSeed", data.seed)}</span>`;
      } else {
        statsBadge.textContent = `Error: ${data.message}`;
      }
    } catch (err) {
      statsBadge.textContent = `Error: ${err.message}`;
    } finally {
      loading.classList.add("hidden");
    }
  }

  async applyGeneratedTerrain() {
    const targetSelect = document.getElementById("genTarget");
    const targetVal = targetSelect ? targetSelect.value : "";
    const isCustom = targetVal === "__custom__";

    let targetName = targetVal;
    if (isCustom) {
      targetName = document.getElementById("genCustomName").value.trim() || `Procedural_${Math.floor(Math.random() * 9000) + 1000}`;
    }

    if (!targetName) {
      alert("Please select target slot or enter custom map name!");
      return;
    }

    if (!isCustom && !confirm(this.t("genApplyConfirm", targetName))) {
      return;
    }

    // Ensure preview/seed has been generated
    if (!this.lastGeneratedTerrainData) {
      await this.generateTerrainPreview();
    }

    const btnApply = document.getElementById("btnGenApply");
    btnApply.disabled = true;
    btnApply.textContent = this.t("genApplyingText");

    const sizeVal = document.getElementById("genSize").value;
    const [w, h] = sizeVal.split("x").map(v => parseInt(v));

    const payload = {
      game: this.currentGame,
      name: targetName,
      save_as_custom: isCustom,
      width: w,
      height: h,
      biome: document.getElementById("genBiome").value,
      style: document.getElementById("genStyle").value,
      symmetry: document.getElementById("genSymmetry").value,
      obstacle_density: parseInt(document.getElementById("genObstacles").value) / 100,
      turret_density: parseInt(document.getElementById("genTurrets").value) / 100,
      generate_bases: document.getElementById("genBases").checked,
      seed: parseInt(document.getElementById("genSeed").value) || undefined,
      image_data_url: this.lastGeneratedTerrainCanvas ? this.lastGeneratedTerrainCanvas.toDataURL("image/jpeg", 0.88) : null
    };

    try {
      const res = await fetch("/api/terrain/apply", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (data.status === "ok") {
        this.closeTerrainGenerator();
        this.showNotification(`🎉 ${data.message}`, "success");
        await this.loadLevels(this.currentGame);
        this.currentLevel = isCustom ? `custom:${data.name}` : targetName;
        document.getElementById("levelSelect").value = this.currentLevel;
        await this.loadLevel(this.currentGame, this.currentLevel);
      } else {
        alert(`Error: ${data.message}`);
      }
    } catch (err) {
      alert(`Error: ${err.message}`);
    } finally {
      btnApply.disabled = false;
      btnApply.innerHTML = `<span class="btn-icon">🚀</span> <span data-i18n="btnApply">${this.t("btnApply")}</span>`;
    }
  }

  async repaintCurrentMapSurface() {
    if (!this.tileFlags || !this.levelData) {
      alert("No active map loaded to repaint!");
      return;
    }

    const btn = document.getElementById("btnRepaintCurrent");
    if (btn) btn.disabled = true;

    try {
      const w = this.mapWidth;
      const h = this.mapHeight;
      const biome = document.getElementById("genBiome").value;

      const ground_grid = [];
      const turret_grid = [];
      for (let y = 0; y < h; y++) {
        const grow = [];
        const trow = [];
        for (let x = 0; x < w; x++) {
          const idx = y * w + x;
          const flag = this.tileFlags[idx];
          grow.push((flag & 1) !== 0 ? 16777213 : 0);
          trow.push((flag & 2) !== 0 ? 65536 : 0);
        }
        ground_grid.push(grow);
        turret_grid.push(trow);
      }

      let p_spawn = [10, h - 10];
      let e_spawn = [w - 10, 10];
      const buildings = this.levelData.buildings || [];
      const pHQ = buildings.find(b => (b.type_id === 100 || b.type === "HEADQUATER") && b.owner === "player");
      const eHQ = buildings.find(b => (b.type_id === 100 || b.type === "HEADQUATER") && b.owner === "enemy");
      if (pHQ) p_spawn = [pHQ.x, pHQ.y];
      if (eHQ) e_spawn = [eHQ.x, eHQ.y];

      const canvas = this.generateProceduralTerrainCanvas({
        width: w,
        height: h,
        biome: biome,
        ground_grid: ground_grid,
        turret_grid: turret_grid,
        elev: null,
        p_spawn: p_spawn,
        e_spawn: e_spawn
      });

      const dataUrl = canvas.toDataURL("image/jpeg", 0.88);

      const res = await fetch("/api/terrain/update_surface", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          game: this.currentGame,
          name: this.currentLevel,
          image_data_url: dataUrl
        })
      });
      const result = await res.json();
      if (result.status === "ok") {
        this.closeTerrainGenerator();
        this.showNotification(`🎨 ${this.t("repaintSuccess")}`, "success");
        await this.loadLevel(this.currentGame, this.currentLevel);
      } else {
        alert("Error: " + result.message);
      }
    } catch (err) {
      alert("Error: " + err.message);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  // ============================================================================
  // Map Integrity Validation & Diagnostics
  // ============================================================================

  validateMap() {
    if (!this.levelData) return [];
    const buildings = this.levelData.buildings || [];
    const units = this.levelData.units || [];
    const issues = [];

    const getBType = (b) => b.type || b.type_name || (b.type_id ? BUILDING_SHORT_NAMES[b.type_id] : "Budova");
    const getUType = (u) => u.type || u.type_name || (u.type_id ? UNIT_SHORT_NAMES[u.type_id] : "Jednotka");

    // 1. Player HQ Presence (Critical game crash/loss preventer)
    const playerHQs = buildings.filter(b => (b.type_id === 100 || b.type === "HEADQUATER") && b.owner === "player");
    if (playerHQs.length === 0) {
      issues.push({
        severity: "error",
        code: "NO_PLAYER_HQ",
        message_cs: "Hráč nemá žádné velitelství (HQ)! Hra okamžitě skončí prohrou nebo pádem.",
        message_en: "Player has no Headquarters (HQ)! The mission will immediately end in defeat or crash.",
        entity_type: "player"
      });
    }

    // 2. PVT Disks vs Headquarters Ratio (State of War Respawn Rule: each Disk requires 1 HQ)
    for (const owner of ["player", "enemy"]) {
      const disks = units.filter(u => (u.type_id === 40 || u.type === "DISK") && u.owner === owner);
      const hqs = buildings.filter(b => (b.type_id === 100 || b.type === "HEADQUATER") && b.owner === owner);
      if (disks.length > hqs.length) {
        const ownerCs = owner === "player" ? "Hráč" : "Nepřítel";
        const ownerEn = owner === "player" ? "Player" : "Enemy";
        issues.push({
          severity: "error",
          code: "PVT_HQ_MISMATCH",
          owner: owner,
          disks: disks.length,
          hqs: hqs.length,
          message_cs: `Tým ${ownerCs} má ${disks.length} PVT disků, ale pouze ${hqs.length} velitelství (HQ)! Každé PVT musí mít své velitelství pro respawn.`,
          message_en: `Team ${ownerEn} has ${disks.length} PVT disks, but only ${hqs.length} Headquarters! Each PVT requires its own HQ to respawn.`,
          entity_type: "unit"
        });
      }
    }

    // 3. Overlapping Buildings (Same tile coordinates)
    const seenTiles = new Map();
    buildings.forEach((b, idx) => {
      const tx = b.x;
      const ty = b.y;
      const key = `${tx},${ty}`;
      if (seenTiles.has(key)) {
        const prev = seenTiles.get(key);
        issues.push({
          severity: "error",
          code: "BUILDING_OVERLAP",
          message_cs: `Překrývající se budovy na dlaždici [${tx}, ${ty}]! (${getBType(b)} a ${getBType(prev.b)}). Způsobuje pád enginu hry.`,
          message_en: `Overlapping buildings at tile [${tx}, ${ty}]! (${getBType(b)} and ${getBType(prev.b)}). Causes engine crash.`,
          entity_type: "building",
          entity_index: idx,
          pos: { x: tx * TILE_SIZE, y: ty * TILE_SIZE, tx, ty }
        });
      } else {
        seenTiles.set(key, { b, idx });
      }
    });

    // 4. Buildings out of bounds & on invalid terrain
    buildings.forEach((b, idx) => {
      const tx = b.x;
      const ty = b.y;
      const typeId = b.type_id || 0;
      const isTurret = (typeId >= 20 && typeId <= 35) || (b.type && b.type.includes("TURRET"));

      if (tx < 0 || tx >= this.mapWidth || ty < 0 || ty >= this.mapHeight) {
        issues.push({
          severity: "error",
          code: "BUILDING_OUT_OF_BOUNDS",
          message_cs: `Budova ${getBType(b)} je mimo mapu [dlaždice ${tx}, ${ty}]!`,
          message_en: `Building ${getBType(b)} is outside map boundaries [tile ${tx}, ${ty}]!`,
          entity_type: "building",
          entity_index: idx,
          pos: { x: tx * TILE_SIZE, y: ty * TILE_SIZE, tx, ty }
        });
      } else if (this.tileFlags) {
        const flag = this.tileFlags[ty * this.mapWidth + tx];
        if (flag & 1) {
          issues.push({
            severity: "error",
            code: "BUILDING_ON_WATER_OR_ROCK",
            message_cs: `Budova ${getBType(b)} stojí na neprůchodném terénu / vodě [${tx}, ${ty}]!`,
            message_en: `Building ${getBType(b)} is placed on impassable terrain / water [${tx}, ${ty}]!`,
            entity_type: "building",
            entity_index: idx,
            pos: { x: tx * TILE_SIZE, y: ty * TILE_SIZE, tx, ty }
          });
        }
        if ((flag & 2) && isTurret) {
          issues.push({
            severity: "error",
            code: "TURRET_IN_FORBIDDEN_ZONE",
            message_cs: `Věž ${getBType(b)} stojí v zóně zakázané pro stavbu věží [${tx}, ${ty}]!`,
            message_en: `Turret ${getBType(b)} is in a forbidden turret zone [${tx}, ${ty}]!`,
            entity_type: "building",
            entity_index: idx,
            pos: { x: tx * TILE_SIZE, y: ty * TILE_SIZE, tx, ty }
          });
        }
      }
    });

    // 5. Units out of bounds & impassable terrain
    units.forEach((u, idx) => {
      const ux = u.x;
      const uy = u.y;
      const tx = Math.floor(ux / TILE_SIZE);
      const ty = Math.floor(uy / TILE_SIZE);
      const isFlying = (u.type_id === 40 || u.type === "DISK");

      if (ux < 0 || ux >= this.mapWidth * TILE_SIZE || uy < 0 || uy >= this.mapHeight * TILE_SIZE) {
        issues.push({
          severity: "error",
          code: "UNIT_OUT_OF_BOUNDS",
          message_cs: `Jednotka ${getUType(u)} je mimo mapu [pixely ${ux}, ${uy}]!`,
          message_en: `Unit ${getUType(u)} is outside map boundaries [pixels ${ux}, ${uy}]!`,
          entity_type: "unit",
          entity_index: idx,
          pos: { x: ux, y: uy, tx, ty }
        });
      } else if (this.tileFlags && !isFlying) {
        if (tx >= 0 && tx < this.mapWidth && ty >= 0 && ty < this.mapHeight) {
          const flag = this.tileFlags[ty * this.mapWidth + tx];
          if (flag & 1) {
            issues.push({
              severity: "warning",
              code: "GROUND_UNIT_IN_WATER",
              message_cs: `Pozemní jednotka ${getUType(u)} je uvězněna ve vodě nebo skále [${tx}, ${ty}].`,
              message_en: `Ground unit ${getUType(u)} is trapped in water or rock [${tx}, ${ty}].`,
              entity_type: "unit",
              entity_index: idx,
              pos: { x: ux, y: uy, tx, ty }
            });
          }
        }
      }
    });

    // 6. Economy Warning
    const goldmines = buildings.filter(b => b.type_id === 105 || b.type === "MINE" || b.type === "GOLDMINE" || b.type === "GOLD_MINE");
    if (goldmines.length === 0) {
      issues.push({
        severity: "warning",
        code: "NO_GOLDMINES",
        message_cs: "Na mapě není žádný zlatý důl. Hráči ani AI nebudou mít přísun surovin.",
        message_en: "No gold mine on map. Teams will not earn resource income.",
        entity_type: "economy"
      });
    }

    this.validationIssues = issues;
    this.updateIntegrityBadge();
    return issues;
  }

  updateIntegrityBadge() {
    const badge = document.getElementById("btnIntegrityBadge");
    const icon = document.getElementById("integrityIcon");
    const text = document.getElementById("integrityText");
    if (!badge || !text) return;

    const errors = this.validationIssues.filter(i => i.severity === "error");
    const warnings = this.validationIssues.filter(i => i.severity === "warning");

    badge.className = "tool-btn";
    if (errors.length > 0) {
      badge.classList.add("badge-error");
      icon.textContent = "❌";
      text.textContent = this.t("integrityBadgeErr", errors.length);
    } else if (warnings.length > 0) {
      badge.classList.add("badge-warning");
      icon.textContent = "⚠️";
      text.textContent = this.t("integrityBadgeWarn", warnings.length);
    } else {
      badge.classList.add("badge-valid");
      icon.textContent = "🛡️";
      text.textContent = this.t("integrityBadgeOk");
    }
  }

  showIntegrityModal() {
    this.validateMap();
    const modal = document.getElementById("integrityModal");
    const list = document.getElementById("integrityIssuesList");
    list.innerHTML = "";

    if (this.validationIssues.length === 0) {
      list.innerHTML = `
        <div style="text-align: center; padding: 2rem; color: #00ff88;">
          <div style="font-size: 3rem; margin-bottom: 0.5rem;">🛡️</div>
          <h4 style="font-size: 1.1rem; font-weight: 700;">${this.t("integrityNoIssues")}</h4>
          <p style="color: var(--text-muted); font-size: 0.9rem; margin-top: 0.4rem;">
            ${this.currentLang === "cs" ? "Všechna velitelství, PVT disky, pozice budov i jednotek jsou v pořádku." : "All headquarters, PVT disks, building and unit positions are valid."}
          </p>
        </div>
      `;
    } else {
      this.validationIssues.forEach(iss => {
        const item = document.createElement("div");
        item.className = `issue-item ${iss.severity === "error" ? "issue-critical" : "issue-warning"}`;
        const icon = iss.severity === "error" ? "❌" : "⚠️";
        const msg = this.currentLang === "cs" ? iss.message_cs : iss.message_en;
        
        item.innerHTML = `
          <div class="issue-icon">${icon}</div>
          <div class="issue-body">
            <div class="issue-title" style="color: ${iss.severity === "error" ? "#ff3366" : "#ffd600"}">
              ${iss.code}
            </div>
            <div class="issue-msg">${msg}</div>
            ${iss.pos ? `<span class="issue-jump">🎯 ${this.currentLang === "cs" ? "Přejít na pozici" : "Focus on map"} [${iss.pos.tx !== undefined ? iss.pos.tx : Math.floor(iss.pos.x / 32)}, ${iss.pos.ty !== undefined ? iss.pos.ty : Math.floor(iss.pos.y / 32)}]</span>` : ""}
          </div>
        `;

        if (iss.pos) {
          item.onclick = () => {
            modal.classList.add("hidden");
            this.panX = this.canvas.width / 2 - (iss.pos.x + 16) * this.scale;
            this.panY = this.canvas.height / 2 - (iss.pos.y + 16) * this.scale;
            if (iss.entity_type === "building" && iss.entity_index !== undefined) {
              this.selectEntity("building", iss.entity_index);
            } else if (iss.entity_type === "unit" && iss.entity_index !== undefined) {
              this.selectEntity("unit", iss.entity_index);
            }
            this.render();
          };
        }
        list.appendChild(item);
      });
    }

    modal.classList.remove("hidden");
  }

  autoFixIntegrity() {
    if (!this.levelData) return;
    this.pushHistory();
    let fixedCount = 0;

    const findSafeTile = (startTx, startTy, needTurretOk = false) => {
      for (let r = 0; r < 25; r++) {
        for (let dy = -r; dy <= r; dy++) {
          for (let dx = -r; dx <= r; dx++) {
            const tx = startTx + dx;
            const ty = startTy + dy;
            if (tx >= 1 && tx < this.mapWidth - 1 && ty >= 1 && ty < this.mapHeight - 1) {
              const flag = this.tileFlags ? this.tileFlags[ty * this.mapWidth + tx] : 0;
              if ((flag & 1) === 0 && (!needTurretOk || (flag & 2) === 0)) {
                const occ = this.levelData.buildings.some(b => b.x === tx && b.y === ty);
                if (!occ) return { tx, ty };
              }
            }
          }
        }
      }
      return null;
    };

    // 1. Missing Player HQ
    const pHQs = this.levelData.buildings.filter(b => (b.type_id === 100 || b.type === "HEADQUATER") && b.owner === "player");
    if (pHQs.length === 0) {
      const tile = findSafeTile(Math.floor(this.mapWidth * 0.75), Math.floor(this.mapHeight * 0.75));
      if (tile) {
        this.levelData.buildings.push({
          type: "HEADQUATER",
          type_id: 100,
          owner: "player",
          x: tile.tx,
          y: tile.ty,
          level: 1,
          health: 100,
          max_health: buildingFullHp(100),
          satellite: true,
          production: ["L_ARMOR"],
          upgrades: []
        });
        fixedCount++;
      }
    }

    // 2. PVT > HQ: add needed HQs
    for (const owner of ["player", "enemy"]) {
      const disks = this.levelData.units.filter(u => (u.type_id === 40 || u.type === "DISK") && u.owner === owner);
      const hqs = this.levelData.buildings.filter(b => (b.type_id === 100 || b.type === "HEADQUATER") && b.owner === owner);
      let diff = disks.length - hqs.length;
      if (diff > 0) {
        const baseTx = hqs.length > 0 ? hqs[0].x : (owner === "player" ? Math.floor(this.mapWidth * 0.75) : Math.floor(this.mapWidth * 0.25));
        const baseTy = hqs.length > 0 ? hqs[0].y : (owner === "player" ? Math.floor(this.mapHeight * 0.75) : Math.floor(this.mapHeight * 0.25));
        while (diff > 0) {
          const tile = findSafeTile(baseTx, baseTy);
          if (tile) {
            this.levelData.buildings.push({
              type: "HEADQUATER",
              type_id: 100,
              owner: owner,
              x: tile.tx,
              y: tile.ty,
              level: 1,
              health: 100,
              max_health: buildingFullHp(100),
              satellite: true,
              production: [],
              upgrades: []
            });
            fixedCount++;
          }
          diff--;
        }
      }
    }

    // 3. Overlapping buildings
    const seen = new Set();
    this.levelData.buildings.forEach(b => {
      const k = `${b.x},${b.y}`;
      if (seen.has(k)) {
        const tile = findSafeTile(b.x, b.y);
        if (tile) {
          b.x = tile.tx;
          b.y = tile.ty;
          fixedCount++;
        }
      }
      seen.add(`${b.x},${b.y}`);
    });

    // 4. Buildings in water or out of bounds
    this.levelData.buildings.forEach(b => {
      const flag = this.tileFlags ? this.tileFlags[b.y * this.mapWidth + b.x] : 0;
      if (b.x < 0 || b.x >= this.mapWidth || b.y < 0 || b.y >= this.mapHeight || (flag & 1)) {
        const tile = findSafeTile(Math.max(0, Math.min(this.mapWidth - 1, b.x)), Math.max(0, Math.min(this.mapHeight - 1, b.y)));
        if (tile) {
          b.x = tile.tx;
          b.y = tile.ty;
          fixedCount++;
        }
      }
    });

    this.validateMap();
    this.render();
    this.updateEntitiesList();
    this.showIntegrityModal();
    this.showNotification(`⚡ Automatická oprava vyřešila ${fixedCount} problémů!`, "success");
  }

  // ============================================================================
  // Custom Map Saving & Unlocking
  // ============================================================================

  openSaveCustomModal() {
    const modal = document.getElementById("saveCustomModal");
    const input = document.getElementById("customMapNameInput");
    const defaultName = this.currentLevel.replace("custom:", "") + "_upravena";
    input.value = defaultName;
    modal.classList.remove("hidden");
    input.focus();
    input.select();
  }

  async saveCustomMap() {
    const input = document.getElementById("customMapNameInput");
    const name = input.value.trim();
    if (!name) {
      alert(this.currentLang === "cs" ? "Zadejte název mapy!" : "Enter map name!");
      return;
    }
    this.syncUIToRules();
    const btn = document.getElementById("btnConfirmSaveCustom");
    btn.disabled = true;

    try {
      const res = await fetch("/api/save_custom", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name,
          game: this.currentGame,
          source_level: this.currentLevel,
          data: this.levelData,
          tile_flags_hex: this.getTileFlagsHex(),
          map_width: this.mapWidth,
          map_height: this.mapHeight
        })
      });
      const data = await res.json();
      if (data.status === "ok") {
        document.getElementById("saveCustomModal").classList.add("hidden");
        this.showNotification(this.t("notifCustomSaved", data.name), "success");
        await this.loadLevels(this.currentGame);
        this.currentLevel = `custom:${data.name}`;
        document.getElementById("levelSelect").value = this.currentLevel;
        await this.loadLevel(this.currentGame, this.currentLevel);
      } else {
        alert("Error: " + data.message);
      }
    } catch (e) {
      alert("Error: " + e.message);
    } finally {
      btn.disabled = false;
    }
  }

  async unlockAllMissions() {
    const btn = document.getElementById("btnUnlockAll");
    if (btn) btn.disabled = true;
    try {
      const res = await fetch("/api/unlock_all", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ game: this.currentGame })
      });
      const data = await res.json();
      if (data.status === "ok") {
        this.showNotification("🎉 " + (this.currentLang === "cs" ? data.message : "All campaign missions unlocked!"), "success");
      } else {
        alert("Error: " + data.message);
      }
    } catch (e) {
      alert("Error: " + e.message);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  // ============================================================================
  // Map Sets / Campaign Playlist Methods
  // ============================================================================

  async loadMapSets() {
    try {
      const res = await fetch("/api/map_sets");
      this.mapSets = await res.json();
      const sel = document.getElementById("mapSetSelect");
      if (!sel) return;
      sel.innerHTML = "";
      this.mapSets.forEach(s => {
        const opt = document.createElement("option");
        opt.value = s.id;
        opt.textContent = this.currentLang === "cs" ? s.name_cs : s.name_en;
        sel.appendChild(opt);
      });

      this.currentMapSet = this.mapSets[0] || null;
      this.renderMapSetSlots();
    } catch (e) {
      console.error("Error loading map sets:", e);
    }
  }

  renderMapSetSlots() {
    const tbody = document.getElementById("mapSetSlotsBody");
    if (!tbody || !this.currentMapSet) return;
    tbody.innerHTML = "";

    const slots = this.currentMapSet.slots || {};
    for (let i = 1; i <= 22; i++) {
      const slotKey = `M${String(i).padStart(2, "0")}`;
      const tr = document.createElement("tr");

      const tdSlot = document.createElement("td");
      tdSlot.innerHTML = `<span class="slot-badge">${slotKey}</span>`;
      tr.appendChild(tdSlot);

      const tdMap = document.createElement("td");
      const sel = document.createElement("select");
      sel.className = "slot-select";
      sel.dataset.slot = slotKey;

      const grpOfficial = document.createElement("optgroup");
      grpOfficial.label = `🏰 ${this.t("campaignMissionsGroup")} (${this.t("labelOriginalGame")})`;
      for (let j = 1; j <= 22; j++) {
        const mKey = `M${String(j).padStart(2, "0")}`;
        const opt = document.createElement("option");
        opt.value = mKey;
        opt.textContent = `${mKey} - ${this.t("labelOriginalGame")}`;
        if (slots[slotKey] === mKey) opt.selected = true;
        grpOfficial.appendChild(opt);
      }
      sel.appendChild(grpOfficial);

      // Warmonger Datadisk (11 missions)
      const wmLevels = ["m01", "m02", "m03", "m04", "m06", "m07", "m11", "m12", "m15", "m20", "m22"];
      const grpWarmonger = document.createElement("optgroup");
      grpWarmonger.label = `⚔️ ${this.t("labelExpansion")} (Warmonger)`;
      wmLevels.forEach(wmLvl => {
        const opt = document.createElement("option");
        const wmKey = `wm:${wmLvl}`;
        opt.value = wmKey;
        opt.textContent = `${wmLvl.toUpperCase()} - Warmonger`;
        if (slots[slotKey] === wmKey || slots[slotKey] === `warmonger:${wmLvl}`) opt.selected = true;
        grpWarmonger.appendChild(opt);
      });
      sel.appendChild(grpWarmonger);

      if (this.customLevels && this.customLevels.length > 0) {
        const grpCustom = document.createElement("optgroup");
        grpCustom.label = this.t("customMapsGroup");
        this.customLevels.forEach(c => {
          const opt = document.createElement("option");
          opt.value = `custom:${c}`;
          opt.textContent = `★ ${c}`;
          if (slots[slotKey] === `custom:${c}`) opt.selected = true;
          grpCustom.appendChild(opt);
        });
        sel.appendChild(grpCustom);
      }

      sel.onchange = (e) => {
        if (!this.currentMapSet.slots) this.currentMapSet.slots = {};
        this.currentMapSet.slots[slotKey] = e.target.value;
      };

      tdMap.appendChild(sel);
      tr.appendChild(tdMap);
      tbody.appendChild(tr);
    }
  }

  async activateMapSet() {
    if (!this.currentMapSet) return;
    const btn = document.getElementById("btnActivateMapSet");
    btn.disabled = true;
    if (this.currentMapSet.lock_progress && !confirm(this.currentLang === "cs"
        ? "Tato sada začíná kampaň od 1. mise a další mise se odemykají postupně. Současný postup ve hře se zazálohuje a přepíše. Pokračovat?"
        : "This set starts the campaign over from mission 1 and unlocks missions one by one. Your current progress is backed up and replaced. Continue?")) { btn.disabled = false; return; }
    this.showNotification("⏳ Aktivuji sadu map...", "info");

    try {
      const res = await fetch("/api/map_sets/activate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          game: this.currentGame,
          slots: this.currentMapSet.slots || {},
          lock_progress: !!this.currentMapSet.lock_progress
        })
      });
      const data = await res.json();
      if (data.status === "ok") {
        this.showNotification(`🎉 ${data.message}`, "success");
        this.launchGame();
      } else {
        alert("Chyba: " + data.message);
      }
    } catch (e) {
      alert("Chyba při aktivaci: " + e.message);
    } finally {
      btn.disabled = false;
    }
  }

  async saveMapSet() {
    if (!this.currentMapSet) return;
    try {
      const res = await fetch("/api/map_sets/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sets: this.mapSets })
      });
      const data = await res.json();
      if (data.status === "ok") {
        this.showNotification("💾 Sada map byla úspěšně uložena!", "success");
      }
    } catch (e) {
      alert("Chyba při ukládání sady: " + e.message);
    }
  }

  newMapSet() {
    const name = prompt(this.currentLang === "cs" ? "Zadejte název nové sady map:" : "Enter name for new map set:");
    if (!name) return;
    const newSet = {
      id: "set_" + Date.now(),
      name_cs: name,
      name_en: name,
      slots: { ... (this.currentMapSet ? this.currentMapSet.slots : {}) }
    };
    this.mapSets.push(newSet);
    this.currentMapSet = newSet;
    const sel = document.getElementById("mapSetSelect");
    const opt = document.createElement("option");
    opt.value = newSet.id;
    opt.textContent = name;
    opt.selected = true;
    sel.appendChild(opt);
    this.renderMapSetSlots();
    this.saveMapSet();
  }

  async restoreCampaign() {
    if (!confirm(this.currentLang === "cs" ? "Opravdu chcete obnovit celou kampaň na původní originální mise ze záloh?" : "Restore entire campaign to original missions from backups?")) {
      return;
    }
    const btn = document.getElementById("btnRestoreCampaign");
    btn.disabled = true;
    try {
      const res = await fetch("/api/map_sets/restore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ game: this.currentGame })
      });
      const data = await res.json();
      if (data.status === "ok") {
        this.showNotification(`🔄 ${data.message}`, "success");
        await this.loadLevels(this.currentGame);
      } else {
        alert("Chyba: " + data.message);
      }
    } catch (e) {
      alert("Chyba: " + e.message);
    } finally {
      btn.disabled = false;
    }
  }

  populateFactoryProdSelects() {
    const isCs = this.currentLang === "cs";
    const groups = {};
    FACTORY_PRODUCIBLE_UNITS.forEach(u => {
      const gName = isCs ? u.groupCs : u.groupEn;
      if (!groups[gName]) groups[gName] = [];
      groups[gName].push(u);
    });

    const selects = [
      document.getElementById("inspProdUnit1"),
      document.getElementById("inspProdUnit2"),
      document.getElementById("inspProdUnit3"),
      document.getElementById("popupProdUnit1"),
      document.getElementById("popupProdUnit2"),
      document.getElementById("popupProdUnit3")
    ].filter(Boolean);

    selects.forEach(sel => {
      const currentVal = sel.value;
      sel.innerHTML = "";
      for (const [groupName, units] of Object.entries(groups)) {
        const optgroup = document.createElement("optgroup");
        optgroup.label = groupName;
        units.forEach(u => {
          const opt = document.createElement("option");
          opt.value = u.code;
          opt.textContent = isCs ? u.nameCs : u.nameEn;
          optgroup.appendChild(opt);
        });
        sel.appendChild(optgroup);
      }
      if (currentVal) sel.value = currentVal;
    });
  }

  setFactoryProductionCount(ent, newCount) {
    if (!ent || !UNIT_FACTORIES.has(ent.type_id)) return;
    this.pushHistory();
    newCount = Math.min(3, Math.max(1, newCount));
    if (!Array.isArray(ent.production)) ent.production = [];

    const defUnits = ent.type_id === 108
      ? ["ACHILLES", "ROGON", "CODIAK"]
      : (ent.type_id === 103 ? ["L_ARTI", "L_SPEC", "L_FLAME"] : ["L_ARMOR", "L_SPEC", "L_ARTI"]);

    while (ent.production.length < newCount) {
      const nextIdx = ent.production.length;
      ent.production.push(defUnits[nextIdx] || "L_ARMOR");
    }
    ent.production = ent.production.slice(0, newCount);

    this.updateFactoryProductionUI(ent);
    this.updatePopupProductionUI(ent);
    this.updateEntitiesList();
    this.render();
  }

  updateFactoryProductionUI(ent) {
    const sec = document.getElementById("factoryProdSection");
    if (!sec) return;
    if (!ent || !UNIT_FACTORIES.has(ent.type_id)) {
      sec.classList.add("hidden");
      return;
    }
    sec.classList.remove("hidden");

    if (!Array.isArray(ent.production) || ent.production.length === 0) {
      if (ent.type_id === 101) ent.production = ["L_ARMOR"];
      else if (ent.type_id === 102) ent.production = ["L_ARMOR", "L_SPEC"];
      else if (ent.type_id === 103) ent.production = ["L_ARTI", "L_SPEC", "L_FLAME"];
      else if (ent.type_id === 108) ent.production = ["ACHILLES", "ROGON", "CODIAK"];
      else ent.production = ["L_ARMOR"];
    }

    const count = Math.min(3, Math.max(1, ent.production.length));
    document.querySelectorAll("#inspProdCountBtns .level-btn").forEach(btn => {
      btn.classList.toggle("active", parseInt(btn.dataset.pcount) === count);
    });

    // Slot 1
    const s1 = document.getElementById("inspProdSlot1");
    if (s1) s1.classList.remove("hidden");
    const u1 = document.getElementById("inspProdUnit1");
    if (u1 && ent.production[0]) u1.value = ent.production[0];

    // Slot 2
    const s2 = document.getElementById("inspProdSlot2");
    if (s2) s2.classList.toggle("hidden", count < 2);
    const u2 = document.getElementById("inspProdUnit2");
    if (u2 && ent.production[1]) u2.value = ent.production[1];
    const req2 = document.getElementById("inspProdPvtReq2");
    if (req2) {
      req2.checked = (ent.level < 2) && (ent.max_level >= 2) && (ent.pvt_upgrade !== false);
    }

    // Slot 3
    const s3 = document.getElementById("inspProdSlot3");
    if (s3) s3.classList.toggle("hidden", count < 3);
    const u3 = document.getElementById("inspProdUnit3");
    if (u3 && ent.production[2]) u3.value = ent.production[2];
    const req3 = document.getElementById("inspProdPvtReq3");
    if (req3) {
      req3.checked = (ent.level < 3) && (ent.max_level >= 3) && (ent.pvt_upgrade !== false);
    }

    // Factory PVT Upgrade toggle
    const pvtChk = document.getElementById("inspAllowPvtUpgrade");
    if (pvtChk) {
      pvtChk.checked = ent.pvt_upgrade !== false && (!ent.upgrades || ent.upgrades.length > 0);
    }
  }

  updatePopupProductionUI(ent) {
    const sec = document.getElementById("popupProdSection");
    if (!sec) return;
    if (!ent || !UNIT_FACTORIES.has(ent.type_id)) {
      sec.classList.add("hidden");
      return;
    }
    sec.classList.remove("hidden");

    if (!Array.isArray(ent.production) || ent.production.length === 0) {
      if (ent.type_id === 101) ent.production = ["L_ARMOR"];
      else if (ent.type_id === 102) ent.production = ["L_ARMOR", "L_SPEC"];
      else if (ent.type_id === 103) ent.production = ["L_ARTI", "L_SPEC", "L_FLAME"];
      else if (ent.type_id === 108) ent.production = ["ACHILLES", "ROGON", "CODIAK"];
      else ent.production = ["L_ARMOR"];
    }

    const count = Math.min(3, Math.max(1, ent.production.length));
    document.querySelectorAll("#popupProdCountBtns .level-btn").forEach(btn => {
      btn.classList.toggle("active", parseInt(btn.dataset.pcount) === count);
    });

    // Slot 1
    const s1 = document.getElementById("popupProdSlot1");
    if (s1) s1.classList.remove("hidden");
    const u1 = document.getElementById("popupProdUnit1");
    if (u1 && ent.production[0]) u1.value = ent.production[0];

    // Slot 2
    const s2 = document.getElementById("popupProdSlot2");
    if (s2) s2.classList.toggle("hidden", count < 2);
    const u2 = document.getElementById("popupProdUnit2");
    if (u2 && ent.production[1]) u2.value = ent.production[1];
    const req2 = document.getElementById("popupProdPvtReq2");
    if (req2) {
      req2.checked = (ent.level < 2) && (ent.max_level >= 2) && (ent.pvt_upgrade !== false);
    }

    // Slot 3
    const s3 = document.getElementById("popupProdSlot3");
    if (s3) s3.classList.toggle("hidden", count < 3);
    const u3 = document.getElementById("popupProdUnit3");
    if (u3 && ent.production[2]) u3.value = ent.production[2];
    const req3 = document.getElementById("popupProdPvtReq3");
    if (req3) {
      req3.checked = (ent.level < 3) && (ent.max_level >= 3) && (ent.pvt_upgrade !== false);
    }

    // Factory PVT Upgrade toggle
    const pvtChk = document.getElementById("popupAllowPvtUpgrade");
    if (pvtChk) {
      pvtChk.checked = ent.pvt_upgrade !== false && (!ent.upgrades || ent.upgrades.length > 0);
    }
  }

  showNotification(text, type = "info") {
    const el = document.getElementById("notification");
    el.textContent = text;
    el.className = `notification ${type}`;
    el.classList.remove("hidden");

    if (this.notifTimeout) clearTimeout(this.notifTimeout);
    this.notifTimeout = setTimeout(() => {
      el.classList.add("hidden");
    }, 4500);
  }
}

window.addEventListener("DOMContentLoaded", () => {
  window.editor = new LevelEditor();
});
