# Návrhy na vylepšení

Seřazeno podle priority.

## Hotovo

Tyto chyby a bezpečnostní problémy jsou už opravené:

- **Start na Pythonu 3.10–3.13**: chyběly importy `Any` (`app.py`) a `Tuple` (`sow_toolkit.py`). Na Pythonu starším než 3.14 kvůli tomu server padal hned při startu. Ověřeno na 3.10, 3.12 i 3.14.
- **Spouštění hry na Linuxu**: zdvojený a rozbitý blok kódu v `/api/launch` je nahrazený jednou posloupností wine → `xdg-open steam://` → srozumitelná chybová hláška.
- **`.map` neztrácí data**: Zone Painter teď zapisuje přes `sow_toolkit.apply_tile_flags`. Ta v existujícím `.map` změní jen dlaždice, kde se příznak opravdu změnil, takže původní hodnoty i příznaky pro letectvo zůstanou zachované.
- **`convert.exe` na Windows**: `terrain_generator` už na Windows nevolá systémový `convert` (převod FAT na NTFS), ale jen `magick` nebo `ffmpeg`.
- **Server jen pro tento počítač**: výchozí adresa je `127.0.0.1`. Přístup z místní sítě se zapne proměnnou prostředí `SOW_EDITOR_HOST=0.0.0.0`.
- **Žádný CORS a kontrola `Origin`**: API už nemůže volat cizí webová stránka otevřená v prohlížeči.
- **Ochrana proti path traversal**: názvy levelů a slotů musí být obyčejná jména souborů a `/static/` a `/cache/` neservírují nic mimo svou složku.
- **Limit velikosti požadavku** je 32 MB.
- **Uložení mise už nemění data, která uživatel neupravil**: načtení a uložení `.edt` bez úprav dřív u 7 z 22 původních misí (M04, M05, M07, M08, M15, M17, M19) přepsalo vylepšení továren na jednotné hodnoty a u M19 zahodilo čtvrtou vyráběnou jednotku. Teď se seznam vylepšení zapisuje tak, jak je, a ukládá se až 5 jednotek výroby. Ověřeno: všech 23 misí základní hry a 12 misí Warmongeru projde načtením a uložením bajt po bajtu stejně.
- **Číslo mise v `.edt`**: editor četl a zapisoval „číslo mise“ na offset 0x00, kde je ve skutečnosti verze formátu (4). Číslo mise je u32 na offsetu 0x04. Vygenerované mapy proto měly verzi formátu 1 místo 4. Opraveno čtení i zápis, špatná verze se při uložení sama opraví a při aktivaci sady map se do `.edt` zapíše číslo slotu (stejně jako u všech původních misí).
- **Výchozí hodnoty budov podle originálu**: generátor terénu a nově položené budovy v editoru používaly `health` 1000 / `max_health` 1000, prázdnou výrobu u dolů, elektráren, laboratoří a radarů a výrobu jednotek u HQ. V originálních misích je `health` procento (100) a `max_health` body výdrže (13536 u velkých budov, u věží 900–2600), doly mají výrobu `GOLD_1..3`, elektrárny `POWER_x`, laboratoře `RESEARCH_x`, radary letadla a HQ nemá výrobu a má nastavený příznak `satellite`. Nové funkce `sow_toolkit.make_building` a `BUILDING_FULL_HP` to sjednocují. Zda prázdná výroba dolů ve hře opravdu znamenala nulový příjem, nebylo ve hře ověřeno.
- **Obnova ze zálohy vrací i `.srfa`, `.til` a `.tmi`**: generátor terénu přepisuje minimapu (`.srfa`) a překryv dlaždic (`.tmi`), ale tlačítko obnovy vracelo jen `.edt`, `.map` a `.srf`.
- **Uložení jako vlastní mapa kopíruje i `.til` a `.tmi`**: bez nich si mapa po vložení do slotu kampaně vzala překryv dlaždic z původní mise slotu. Vlastní mapa bez `.tmi` (starší uložení) dostane při aktivaci prázdný překryv správné velikosti.
- **Briefing a název mise**: na kartě Pravidla je nový blok „Briefing mise“ (řádek se souřadnicemi a územím, text briefingu, cíl mise). Hra tyto texty bere z `Data/Language/lang*.txt` (položky 55, 77 a 99 + číslo mise − 1). U vlastní mapy se uloží do `<mapa>.meta.json` a při aktivaci sady map se zapíšou do všech jazykových souborů pro daný slot. Úprava mise kampaně se zapíše hned při uložení. Jazykové soubory se jednou zálohují jako `*.orig` a obnova slotu i celé kampaně je vrací. Video briefingu (`mNN.sgv`) zůstává původní.
- **Časový limit je v minutách**: editor ho popisoval jako sekundy, ale původní mise mají hodnoty 20–50 a briefing M15 mluví o 30 minutách při uloženém čísle 30.
- **Detailnější terén z generátoru**: skály mají stínování (světlo od severozápadu), vržený stín a tmavou patu, takže je vidět, že jsou výš. Tráva má keře a kameny, voda hloubku a písečný břeh. `.srf` a `.srfa` se ukládají s barevným vzorkováním 4:4:4 jako originály.
- **Vykreslení terénu jde použít samostatně**: `terrain_generator.render_terrain_surface` namaluje `.srf`/`.srfa` pro libovolnou mřížku průchodnosti, takže jde vyrobit ručně navržená mapa (ukázka: mise Tři brody).
- **Vlastní kampaň „Nová fronta“** (`campaign/`): 22 misí se stoupající obtížností (1 až 10 z 10) ve čtyřech oblastech: mírné pásmo (1–5), poušť (6–10), sníh (11–15), sopky (16–19) a finále (20–22). Střídají se útočné mise, obrana na čas (výhra po N minutách nebo posily), mise s termínem (prohra po N minutách), výsadek letectvem a postup věžemi. `campaign/sowcamp.py` je knihovna pro ruční návrh map (řeky, valy, kaňony, ostrovy, brody, rozmístění věží a jednotek) s kontrolou překryvů a průchodnosti od HQ hráče. `campaign/missions.py` a `campaign/missions_late.py` popisují jednotlivé mise. `python campaign/build_campaign.py --preview` je postaví do `custom_levels/` i s náhledy a zapíše sadu map `nova_fronta`. Mise 3 je Tři brody. Mapy mají velikost původní mise slotu, aby seděl rámeček radaru.
- **Postupné odemykání misí**: sada map může mít `"lock_progress": true`. Aktivace pak zapíše nový `player.cfg`, kde je otevřená jen mise 1 (`sow_toolkit.generate_locked_player_cfg`), předchozí postup zazálohuje jako `player.cfg.pred_kampani` a vytvoří `Savegame/postup_zamcen.txt`. Dokud ten soubor existuje, spouštěcí `.bat` soubory ani tlačítko Spustit hru mise znovu neodemykají. Tlačítko „Odemknout všechny mise“ a `Odemknout_Vsechny_Mise.bat` zámek ruší.

## 1. Zbývající drobnosti

- Vlastní mapa bez `.srfa` nebo `.til` si po aktivaci do slotu ponechá soubory původní mise (minimapa pak neodpovídá terénu). Chybějící `.srfa` by šlo dopočítat z `.srf`.
- **Radar ve hře je obrázek v archivu sprajtů, ne v souborech mise (vyřešeno).** Hra kreslí radar z `extras\radar.ps6` v `Data\sprites.data` (a v kopiích `Data\DiffData\<jazyk>\sprites.data`): snímek 5 + číslo mise, 1 pixel na dlaždici (64x64 nebo 96x80), RGB565. Malý nebo velký rámeček radaru volí exe podle pevného seznamu čísel misí (1, 2, 6, 9, 11, 12, 14, 16, 20 jsou 64x64), proto musí mapa zachovat velikost slotu. Nový modul `radar.py` při aktivaci sady map překreslí radar každého nahrazeného slotu z jeho `.srf` a u ostatních vrátí originál. Původní data se jednou zálohují jako `sprites.data.radar.orig`, obnova kampaně je vrací. Ve hře se změna projeví po restartu hry.
- Pole hlavičky `.edt` na offsetu 0x100 má v misích hodnoty 0, 1 a 2 a editor ho nezná (pravděpodobně prostředí nebo hudba). Kontrola překryvů hlásí u M06 a M22 kolize, které jsou v originále, takže půdorysy některých budov asi nejsou přesné.
- Editor nabízí jen 3 vyráběné jednotky na továrnu, formát a původní mise jich mají až 5 (resp. 4).

- `Spustit_Editor.bat` by měl ověřit minimální verzi Pythonu (3.10) a hlásit ji srozumitelně.
- Pillow by mohl být povinný (`requirements.txt`). Odpadlo by tím celé volání externích nástrojů přes `subprocess` v `convert_bmp_to_jpg_system`.

## 2. Struktura kódu a údržba

### 2.1 Rozdělit `app.py` a `app.js`
`do_GET` a `do_POST` jsou dlouhé řetězy `if/elif` přes stovky řádků a `app.js` má skoro 5 000 řádků v jednom souboru. Navrhuji:
- backend: malý router (slovník `cesta → funkce`) a moduly `routes/levels.py`, `routes/terrain.py`, `routes/campaign.py`, `routes/launch.py`;
- frontend: ES moduly (`i18n.js`, `canvas.js`, `history.js`, `terrain.js`, `api.js`), které jdou načíst bez build kroku přes `<script type="module">`.

### 2.2 Odstranit duplicity
- Tabulka názvů jednotek (`UNIT_NAMES_MAP`) je v `app.py`, `UnitType` v `sow_toolkit.py` a další názvy jsou v `app.js`. Lepší je jeden zdroj, třeba `units.json`.
- Obsah `.bat` launcherů je natvrdo ve stringu v `/api/launch` a zapisuje se pod třemi jmény (`spustit_hru.bat`, `spusti hru.bat`, `Run_Game.bat`). Stačí jeden soubor, nebo hru spouštět přímo přes `subprocess.Popen([exe], cwd=game_dir)` bez BATu.
- Invalidace cache je v kódu několikrát. Patří do jedné funkce.

### 2.3 Konfigurace místo natvrdo zadaných cest
Záložní cesta `/mnt/hgfs/WMWareShared/...` (sdílená složka VMware) a název `State of War Warmonger` jsou přímo v kódu. Navrhuji `config.json` (nebo proměnné prostředí `SOW_GAME_DIR`, `SOW_WARMONGER_DIR`) a v UI dialog pro výběr složky hry, když se nenajde automaticky.

### 2.4 Testy formátů
Pro `sow_toolkit` přidat `pytest` testy typu „parse → serialize → parse dá stejná data“ pro `.edt`, `.map` a `.srf`. Protože herní soubory nesmí do repozitáře, testy by:
- používaly malé syntetické fixtures vygenerované kódem, a
- volitelně jely i nad skutečnými misemi, pokud je nastavená proměnná `SOW_GAME_DIR` (lokálně, ne v CI).

### 2.5 Dokumentace formátů
Popsat zjištěnou strukturu `.edt` (offsety hlavičky 0x08–0x6A, záznam entity), `.map` (hlavička `\x04VER7`, 17bajtový záznam dlaždice) a `.srf` v `docs/formats.md`. Teď jsou tyto znalosti jen v kódu a lidé z komunity by je ocenili.

### 2.6 Logování
Místo `print` použít modul `logging` s úrovněmi a volitelně zapisovat do `editor.log`. Hodí se při ladění pádů na cizích počítačích.

## 3. Funkce pro uživatele

### 3.1 Export a import vlastních map jako jeden balíček
Jedno tlačítko, které zabalí `.edt`, `.map`, `.srf` a `.meta.json` vlastní mapy do `.zip` (`.sowmap`), a import takového balíčku. Mapy by se pak daly snadno sdílet s ostatními hráči.

### 3.2 Automatické ukládání rozpracované mapy
Průběžně ukládat stav do `localStorage` nebo do `custom_levels/.autosave`, aby se práce neztratila po zavření prohlížeče nebo pádu serveru. Upozornit na neuložené změny (`beforeunload`).

### 3.3 Lepší práce s plátnem
- výběr více entit obdélníkem, hromadný přesun, kopírování a vkládání (Ctrl+C / Ctrl+V);
- zrcadlení nebo otočení výběru pro symetrické multiplayer mapy;
- minimapa a zoom kolečkem myši ke kurzoru;
- přichytávání budov k mřížce s náhledem jejich půdorysu a barevným varováním při kolizi (validace už půdorysy zná přes `get_building_footprint`).

### 3.4 Validace přímo při editaci
Kontrolu integrity spouštět průběžně (s debounce) a chyby ukazovat přímo na mapě, ne jen v modálním okně. Typicky: entita na neprůchodné dlaždici, chybějící HQ, nedosažitelná základna (BFS přes průchodnou mřížku).

### 3.5 Generátor terénu
- uložit „recept“ (seed a parametry) do metadat mapy, aby šla mapa přegenerovat;
- nastavitelná vzdálenost základen a férovost rozmístění surovin, ověřená spočtením vzdálenosti po cestě.

### 3.6 Správa záloh
Přehled všech `*.orig` souborů v UI s datem, obnovou po jednotlivých misích a tlačítkem „vrátit hru do původního stavu“. Zvážit i verzované zálohy s časovým razítkem místo jediné `.orig`.

### 3.7 Přístupnost a UX
- přepínač tmavého a světlého motivu, klávesové zkratky pro nástroje a nápověda zkratek (`?`);
- jasnější hlášky při chybějící hře (teď se tiše použije neexistující cesta).

## 4. Distribuce

- **Release jako jeden soubor**: zabalit editor přes PyInstaller do `SOW-Editor.exe`, aby uživatel nepotřeboval Python. Případně Python embeddable package se skriptem.
- **GitHub Actions**: lint (`ruff`), testy toolkitu na syntetických datech a kontrola, že se do repozitáře nedostal žádný herní soubor (`*.edt`, `*.srf`, `*.exe`, …).
- **`requirements.txt`** s volitelným `Pillow` a **`CHANGELOG.md`**.
- **Licence**: přidat `LICENSE` (např. MIT) pro kód editoru, aby bylo jasné, co smí ostatní s kódem dělat.
