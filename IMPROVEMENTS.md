# Návrhy na vylepšení

Seřazeno podle priority. Odkazy na řádky platí pro první commit.

## 1. Chyby, které je dobré opravit hned

### 1.1 Editor nejde spustit na Pythonu starším než 3.14
`app.py` používá v anotaci `Any` (`send_json(self, data: Any, ...)`), ale nikde ho neimportuje. `sow_toolkit.py` zase používá `Tuple` (`get_building_footprint`) a importuje jen `Dict, List, Any`. Na Pythonu 3.14 to projde, protože anotace se vyhodnocují líně (PEP 649). Na 3.10–3.13 ale import skončí `NameError` a server se vůbec nespustí, i když `Spustit_Editor.bat` hlásí „Python nalezen“.
**Oprava:** `from typing import Any` v `app.py`, doplnit `Tuple` v `sow_toolkit.py`, nebo dát na začátek obou souborů `from __future__ import annotations`. Do launcheru přidat kontrolu minimální verze.

### 1.2 Rozbitá větev spouštění hry na Linuxu (`/api/launch`)
V linuxové větvi je zdvojený blok `elif shutil.which("xdg-open")`. Uvnitř `except` je navíc zapomenutý kód, který po chybě `xdg-open` spouští `wine` s natvrdo zadaným `State of War.exe` (i pro Warmonger), a za ním visí další `except`. Vypadá to jako nepovedený merge.
**Oprava:** nechat jednu čistou posloupnost: wine → xdg-open steam:// → chybová hláška.

### 1.3 `.map` přichází při uložení o data
`parse_map` zredukuje každou dlaždici na 2 bity (zem zablokovaná / věže zakázané) a hodnoty pro vzduch zahodí. `serialize_map` pak zapíše natvrdo `16777213`, `65536` a `air = 0`. Uložením v Zone Painteru se tak z původní mise ztratí původní hodnoty i příznaky pro letectvo.
**Oprava:** držet v paměti původní trojice `(ground, air, turret)` a při uložení měnit jen dlaždice, na které uživatel kreslil.

### 1.4 Pod Windows se volá systémový `convert.exe`
`terrain_generator.convert_bmp_to_jpg_system` zkouší postupně `convert`, `magick` a `ffmpeg`. Na Windows je ale `convert` systémový nástroj `C:\Windows\System32\convert.exe` pro převod FAT na NTFS, ne ImageMagick. S těmito argumenty sice nejspíš jen selže, ale spouštět ho nechceme.
**Oprava:** na Windows `convert` přeskočit a používat jen `magick`. Ještě lepší je Pillow rovnou vyžadovat (viz 3.1).

## 2. Bezpečnost lokálního serveru

### 2.1 Server poslouchá na všech rozhraních
`HOST = "0.0.0.0"` a `Access-Control-Allow-Origin: *` znamenají, že editor je dostupný z celé místní sítě a volat ho může jakákoli webová stránka otevřená v prohlížeči. API přitom zapisuje soubory, přepisuje savegame a spouští procesy (`/api/launch`).
**Oprava:** výchozí `HOST = "127.0.0.1"`, síť jen přes volitelný přepínač `--host`. CORS hlavičku odstranit (frontend jede ze stejného originu) a u POST požadavků kontrolovat hlavičku `Origin`.

### 2.2 Path traversal ve jménech souborů
`name` / `clean_name` z požadavku jde rovnou do `os.path.join` (`/api/install`, `/api/save_custom`, `/api/terrain/upload_image`, …). Stejně tak `rel` u `/static/` a `/cache/`. Hodnota `../../něco` pak může číst nebo zapisovat mimo složku editoru.
**Oprava:** jména validovat whitelistem (`^[A-Za-z0-9_\- ]{1,64}$`) a u statických souborů ověřit, že `os.path.realpath(cesta)` leží uvnitř povoleného adresáře.

### 2.3 Neomezená velikost požadavku
`do_POST` čte celé tělo podle `Content-Length` bez limitu, což se týká hlavně uploadu obrázků v base64. Stačí rozumný strop, třeba 20 MB.

## 3. Struktura kódu a údržba

### 3.1 Rozdělit `app.py` a `app.js`
`do_GET` a `do_POST` jsou dlouhé řetězy `if/elif` přes stovky řádků a `app.js` má skoro 5 000 řádků v jednom souboru. Navrhuji:
- backend: malý router (slovník `cesta → funkce`) a moduly `routes/levels.py`, `routes/terrain.py`, `routes/campaign.py`, `routes/launch.py`;
- frontend: ES moduly (`i18n.js`, `canvas.js`, `history.js`, `terrain.js`, `api.js`), které jdou načíst bez build kroku přes `<script type="module">`.

### 3.2 Odstranit duplicity
- Tabulka názvů jednotek (`UNIT_NAMES_MAP`) je v `app.py`, `UnitType` v `sow_toolkit.py` a další názvy jsou v `app.js`. Lepší je jeden zdroj, třeba `units.json`.
- Obsah `.bat` launcherů je natvrdo ve stringu v `/api/launch` a zapisuje se pod třemi jmény (`spustit_hru.bat`, `spusti hru.bat`, `Run_Game.bat`). Stačí jeden soubor, nebo hru spouštět přímo přes `subprocess.Popen([exe], cwd=game_dir)` bez BATu.
- Invalidace cache je v kódu několikrát. Patří do jedné funkce.

### 3.3 Konfigurace místo natvrdo zadaných cest
Záložní cesta `/mnt/hgfs/WMWareShared/...` (sdílená složka VMware) a název `State of War Warmonger` jsou přímo v kódu. Navrhuji `config.json` (nebo proměnné prostředí `SOW_GAME_DIR`, `SOW_WARMONGER_DIR`) a v UI dialog pro výběr složky hry, když se nenajde automaticky.

### 3.4 Testy formátů
Pro `sow_toolkit` přidat `pytest` testy typu „parse → serialize → parse dá stejná data“ pro `.edt`, `.map` a `.srf`. Protože herní soubory nesmí do repozitáře, testy by:
- používaly malé syntetické fixtures vygenerované kódem, a
- volitelně jely i nad skutečnými misemi, pokud je nastavená proměnná `SOW_GAME_DIR` (lokálně, ne v CI).

### 3.5 Dokumentace formátů
Popsat zjištěnou strukturu `.edt` (offsety hlavičky 0x08–0x6A, záznam entity), `.map` (hlavička `\x04VER7`, 17bajtový záznam dlaždice) a `.srf` v `docs/formats.md`. Teď jsou tyto znalosti jen v kódu a lidé z komunity by je ocenili.

### 3.6 Logování
Místo `print` použít modul `logging` s úrovněmi a volitelně zapisovat do `editor.log`. Hodí se při ladění pádů na cizích počítačích.

## 4. Funkce pro uživatele

### 4.1 Export a import vlastních map jako jeden balíček
Jedno tlačítko, které zabalí `.edt`, `.map`, `.srf` a `.meta.json` vlastní mapy do `.zip` (`.sowmap`), a import takového balíčku. Mapy by se pak daly snadno sdílet s ostatními hráči.

### 4.2 Automatické ukládání rozpracované mapy
Průběžně ukládat stav do `localStorage` nebo do `custom_levels/.autosave`, aby se práce neztratila po zavření prohlížeče nebo pádu serveru. Upozornit na neuložené změny (`beforeunload`).

### 4.3 Lepší práce s plátnem
- výběr více entit obdélníkem, hromadný přesun, kopírování a vkládání (Ctrl+C / Ctrl+V);
- zrcadlení nebo otočení výběru pro symetrické multiplayer mapy;
- minimapa a zoom kolečkem myši ke kurzoru;
- přichytávání budov k mřížce s náhledem jejich půdorysu a barevným varováním při kolizi (validace už půdorysy zná přes `get_building_footprint`).

### 4.4 Validace přímo při editaci
Kontrolu integrity spouštět průběžně (s debounce) a chyby ukazovat přímo na mapě, ne jen v modálním okně. Typicky: entita na neprůchodné dlaždici, chybějící HQ, nedosažitelná základna (BFS přes průchodnou mřížku).

### 4.5 Generátor terénu
- uložit „recept“ (seed a parametry) do metadat mapy, aby šla mapa přegenerovat;
- nastavitelná vzdálenost základen a férovost rozmístění surovin, ověřená spočtením vzdálenosti po cestě.

### 4.6 Správa záloh
Přehled všech `*.orig` souborů v UI s datem, obnovou po jednotlivých misích a tlačítkem „vrátit hru do původního stavu“. Zvážit i verzované zálohy s časovým razítkem místo jediné `.orig`.

### 4.7 Přístupnost a UX
- přepínač tmavého a světlého motivu, klávesové zkratky pro nástroje a nápověda zkratek (`?`);
- jasnější hlášky při chybějící hře (teď se tiše použije neexistující cesta).

## 5. Distribuce

- **Release jako jeden soubor**: zabalit editor přes PyInstaller do `SOW-Editor.exe`, aby uživatel nepotřeboval Python. Případně Python embeddable package se skriptem.
- **GitHub Actions**: lint (`ruff`), testy toolkitu na syntetických datech a kontrola, že se do repozitáře nedostal žádný herní soubor (`*.edt`, `*.srf`, `*.exe`, …).
- **`requirements.txt`** s volitelným `Pillow` a **`CHANGELOG.md`**.
- **Licence**: přidat `LICENSE` (např. MIT) pro kód editoru, aby bylo jasné, co smí ostatní s kódem dělat.
