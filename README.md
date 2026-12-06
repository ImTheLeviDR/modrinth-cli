# Modrinth CLI

A CLI a Modrinth hivatalos v2 OpenAPI-leírásának mind a 77 műveletét név szerinti parancsként kínálja. A `request` paranccsal közvetlenül elérhetők a v3 és más API-útvonalak is. A műveletek hozzáférését a PAT jogosultságai és a Modrinth-fiók szerepköre határozza meg.

## Indítás

Python 3.8 vagy újabb szükséges. A `modrinth`, `modrinth.cmd` és `operations.json` fájl maradjon egy mappában.

**Linux**

```bash
./modrinth list
./modrinth search-projects --query sodium --limit 3
./modrinth --ask-token get-user-from-auth
```

Ha a futtatási jogosultság elveszett másoláskor, használd a `python3 modrinth list` parancsot.

**Windows PowerShell**

```powershell
.\modrinth.cmd list
.\modrinth.cmd search-projects --query sodium --limit 3
.\modrinth.cmd --ask-token get-user-from-auth
```

A `.cmd` indító a Windows Python Launchert (`py`) használja. Ha a telepítésedben a `python` parancs érhető el, futtasd így: `python .\modrinth list`. Az összetett JSON-t Windows alatt add át fájlból (`--json '@version.json'`), így a shell nem módosítja az idézőjeleket.

## Hitelesítés

Készíts PAT-ot a Modrinth beállításaiban a művelethez szükséges jogosultságokkal. A `--ask-token` rejtett bevitelt kér. Szkriptekben állítsd be a `MODRINTH_TOKEN` környezeti változót. A `--staging` a staging kiszolgálót és a `MODRINTH_STAGING_TOKEN` változót választja. A nyilvános műveletekhez használható a `--anonymous` kapcsoló. Ezek a kapcsolók a művelet neve elé kerülnek.

A `list` megmutatja a végpontokat. Az egyes parancsok `--help` súgója felsorolja a paramétereket és a hivatalos leírásban szereplő PAT-jogosultságokat. Az OpenAPI műveletazonosítói is működnek parancsnévként, például `getUserFromAuth`.

## Példák Linuxon

Windows alatt ugyanezek a műveletnevek és kapcsolók használhatók a `.\modrinth.cmd` indítóval.

```bash
./modrinth get-project sodium
./modrinth get-project-versions sodium --loaders '["fabric"]' --game-versions '["1.21.1"]'
./modrinth --ask-token modify-project sajat-projekt --json @project-update.json
./modrinth --ask-token create-version --json @version.json --file mod=build/mod.jar
./modrinth --ask-token add-files-to-version VERZIO_ID --file extra=build/extra.jar
./modrinth --ask-token change-project-icon sajat-projekt --ext png --data icon.png
./modrinth request GET /v3/project/sodium --output sodium.json
```

A `create-version` példában a `version.json` fájl `file_parts` tömbjében szerepeljen a `mod` név, a többi kötelező verziómező mellett. A `create-project` műveletnél az ikon `--file icon=icon.png` alakban adható meg.

- A `--json` közvetlen JSON-t, `@fájlt` vagy a standard bemenetről olvasó `@-` értéket fogad.
- A `--file MEZŐ=FÁJL` ismételhető. A multipart kérésben a CLI `data` néven küldi a JSON-metaadatokat.
- A `--data FÁJL` nyers fájlt küld. A MIME-típus a kiterjesztésből származik és a `--content-type` kapcsolóval felülírható.
- A `request` útvonalában add meg az API-verziót is. Query paraméterhez használd a többször megadható `-q NÉV=ÉRTÉK` kapcsolót. A `--multipart` csatolmány nélkül is multipart kérést küld.
- A válasz törzse a standard kimenetre kerül. A `--output` fájlba írja, a `--include` pedig a státuszt és a fejléceket a standard hibakimeneten jeleníti meg. HTTP-hibánál a CLI hibaüzenetet ad és nem nulla kóddal lép ki.

[Modrinth API dokumentáció](https://docs.modrinth.com/api/) · [OpenAPI-leírás](https://docs.modrinth.com/openapi.yaml)
