# SOW Editor: editor levelů pro State of War

![Nová fronta: 22 nových misí pro State of War](docs/promo/banner.jpg)

Neoficiální editor misí pro klasickou RTS **State of War** (2001) a její datadisk **State of War: Warmonger**. Běží jako malý lokální webový server v Pythonu a ovládá se v prohlížeči. Umí otevřít původní mise, upravit jednotky, budovy, suroviny a pravidla, vygenerovat nový terén a uložit výsledek zpět do hry.

> Repozitář obsahuje **jen editor**. Hra samotná (exe, DLL, `Data/`, `Savegame/`, levely) je chráněná autorským právem a do repozitáře nepatří. K používání editoru potřebujete vlastní legálně pořízenou kopii hry.

## Kampaň Nová fronta

Součástí editoru je vlastní kampaň **Nová fronta**: 22 nových misí se stoupající obtížností, které nahradí sloty M01 až M22. Začíná v mírném pásmu u brodů a jezer, pokračuje přes poušť a zasněžené fjordy a končí v sopečných kráterech a lávových polích u srdce nepřítele. Nainstaluje se jako sada map v editoru (*Sady map → Nová fronta*).

| | | |
|:-:|:-:|:-:|
| ![Ohnivý prstenec](docs/promo/screen_1.jpg) | ![Poslední most](docs/promo/screen_2.jpg) | ![Železná pevnost](docs/promo/screen_3.jpg) |
| ![Polární plošina](docs/promo/screen_4.jpg) | ![Písečná brána](docs/promo/screen_5.jpg) | ![Lávová stezka](docs/promo/screen_6.jpg) |

<details>
<summary>Mapy všech 22 misí</summary>

![Přehled map kampaně Nová fronta](docs/promo/kampan_mapy.jpg)

</details>

<sub>Náhledy jsou vykreslené z dat misí (terén, budovy a jednotky se sprity hry), nejde o záběry ze spuštěné hry.</sub>

## Co editor umí

- **Úprava misí**: načte `.edt` (entity, jednotky, budovy, suroviny, limity), `.map` (mřížka průchodnosti) a `.srf` (textura terénu) přímo ze složky `Data/Levels`.
- **Rozmisťování entit**: tanky, artilerie, protivzdušná obrana, roboti, letectvo, věže, bedny se zlatem/výzkumem/energií a budovy (HQ, továrny, doly, laboratoře, elektrárny). Mazání dvojklikem, undo/redo (Ctrl+Z).
- **Pravidla mise**: počáteční peníze, letecké jednotky a povolené typy věží pro hráče i nepřítele.
- **Zone Painter**: kreslení neprůchodných a „bez věží“ zón do `.map`.
- **Generátor terénu**: procedurální mapy s biomy (zelené údolí, poušť, …), styly, symetrií, hustotou překážek a věží a volitelně se základnami.
- **Vlastní obrázek jako terén**: nahraný obrázek se převede na `.srf` a podle něj se odvodí průchodnost.
- **Kontrola integrity**: validace mise (HQ, překryvy budov, entity mimo mapu, neprůchodné pozice…).
- **Vlastní mapy** ve složce `custom_levels/` a **sady map**: přeskládání kampaně do slotů M01–M22 (původní kampaň, Warmonger mise, vlastní mapy).
- **Zálohy**: před prvním přepsáním souboru hry vznikne `*.orig` a jde ho kdykoli obnovit.
- **Spuštění hry** z editoru se správnou pracovní složkou a odemčením všech misí kampaně.
- Rozhraní v **češtině i angličtině**.

## Požadavky

- **Python 3.10 nebo novější** (otestováno na 3.10, 3.12 a 3.14).
- Volitelně **Pillow** (`pip install Pillow`) pro hezčí procedurální textury. Bez něj editor použije záložní řešení.
- Nainstalovaná hra State of War. Warmonger je volitelný.

Žádné další závislosti, server stojí jen na standardní knihovně Pythonu.

## Instalace a spuštění

Editor očekává, že leží ve složce `Editor` přímo v adresáři hry:

```
State of War/
├── State of War.exe
├── Data/Levels/        ← mise hry
├── Savegame/
└── Editor/             ← tento repozitář
```

```powershell
cd "C:\...\State of War"
git clone https://github.com/DanteQQ/SOW-Editor.git Editor
```

Pak:

- **Windows**: dvojklik na `Editor\Spustit_Editor.bat`. Najde Python, případně doinstaluje Pillow a spustí server.
- **Linux**: `./Spustit_Editor.sh`. Hru spouští přes Wine nebo přes Steam (`xdg-open`).
- **Ručně**: `python app.py` ve složce `Editor`.

Server poběží na `http://localhost:8088` (pokud je port obsazený, zkusí 8089–8092 a 8080) a sám otevře prohlížeč. Server je ve výchozím stavu dostupný jen z tohoto počítače. Pro přístup z jiného zařízení v místní síti nastavte před spuštěním proměnnou prostředí `SOW_EDITOR_HOST=0.0.0.0`.

Warmonger editor najde automaticky, pokud leží vedle hry ve složce `State of War Warmonger`.

## Struktura

| Soubor | Účel |
|---|---|
| `app.py` | HTTP server a REST API (`/api/levels`, `/api/level`, `/api/install`, `/api/validate`, `/api/terrain/*`, `/api/map_sets/*`, `/api/launch`, …) |
| `sow_toolkit.py` | Čtení a zápis formátů hry: `.edt` ⇄ JSON, `.map`, `.srf` ⇄ JPEG, validace, odemčení misí. Jde použít i z příkazové řádky. |
| `terrain_generator.py` | Procedurální generátor terénu, `.map`, `.srf` a rozmístění základen |
| `static/` | Frontend v čistém HTML/CSS/JS (`index.html`, `app.js`, `style.css`) |
| `custom_levels/` | Vlastní mapy. V gitu je jen `map_sets.json` s definicí sad map. |
| `cache/` | Náhledy map vygenerované editorem (v gitu nejsou) |

### Toolkit z příkazové řádky

```powershell
python sow_toolkit.py export ..\Data\Levels\M01 .\export   # .edt/.map/.srf → JSON + JPG
python sow_toolkit.py build mise.json M01.edt              # JSON → .edt
python sow_toolkit.py install mise.json ..\Data\Levels M01 # nainstaluje se zálohou
python sow_toolkit.py restore ..\Data\Levels M01           # obnoví ze zálohy *.orig
python sow_toolkit.py srf2jpg M01.srf M01.jpg
python sow_toolkit.py jpg2srf terén.jpg M01.srf
python sow_toolkit.py unlock ..\Savegame [--warmonger]
```

## Jak editor souvisí se hrou

State of War ukládá každou misi `Mxx` do několika souborů v `Data/Levels`:

- `Mxx.edt`: hlavička (verze formátu na 0x00, číslo mise na 0x04, peníze, limity letectva, povolené věže) a pak seznam entit (typ, pozice, strana). U budov je `health` procento a `max_health` body výdrže.
- `Mxx.map`: mřížka dlaždic s příznaky průchodnosti pro zem, vzduch a věže.
- `Mxx.srf`: obrázek terénu, v podstatě JPEG s vlastní hlavičkou.
- `.til`, `.tmi`, `.srfa`: další data terénu, editor je kopíruje při přesouvání map mezi sloty.

Editor tyto soubory čte a zapisuje přímo. Hra pak vlastní mise hraje jako běžné mise kampaně, proto editor umí mise odemknout (`Savegame/player.cfg`) a hru spustit. Hra hledá `data\generic.file` relativně k pracovní složce, proto ji editor spouští přes `spustit_hru.bat` s `cwd` nastaveným na složku hry.

Formáty byly zjištěny reverzním inženýrstvím, takže některá pole hlavičky `.edt` a hodnoty v `.map` nejsou plně zdokumentované. Přepis původní mise vždy nejdřív zazálohuje.

## Návrhy na vylepšení

Viz [IMPROVEMENTS.md](IMPROVEMENTS.md).

## Právní poznámka

Neoficiální fanouškovský projekt, nijak nespojený s autory ani vydavateli State of War. Všechny ochranné známky a herní obsah patří jejich vlastníkům.
