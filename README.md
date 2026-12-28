# Routeplanner voor pistes in Val Cenis

Plan een skiroute over de pistes en liften van Val Cenis: rondjes, tussenstops, tijden, delen via WhatsApp, een speld voor lunch of pauze en de status van liften en pistes.

De app is één bestand, `index.html`. Zet hem online met GitHub Pages (Settings, Pages, branch `main`, map `/`). Gps werkt alleen op zo'n eigen https-adres, niet binnen Claude.

## Bestanden
- `index.html`: de app zoals hij online staat, gemaakt uit `src/`. Niet met de hand aanpassen.
- `status.json`: laatste stand van liften en pistes. `python3 status.py` haalt een nieuwe op.
- `src/app.html`: de broncode van de app. Na een wijziging: `cd src && python3 emit.py` (vereist `networkx`, `numpy` en `shapely`).
- `src/build.py`, `q.py`, `far.py`, `sat.py`, `satimg.py`, `pano.py`: maken het pistenetwerk en de kaartbeelden. De zware ruwe hoogte- en satellietdata staan niet in deze map.
- `tests/`: Playwright-tests. `node tests/alles.js` draait ze allemaal.
- `sw.js`, `manifest.webmanifest`: de app werkt ook zonder bereik en kan op je beginscherm.
- `.github/workflows/status.yml`: haalt in het seizoen overdag de stand op (een gestarte beurt ververst drie uur lang elk kwartier) en zet die in de tak `status`.
- `.github/workflows/controle.yml`: bouwt en test alles bij elke wijziging en elke ochtend.

## Goed om te weten
- Tijden zijn schattingen. Volg altijd de borden en de pistedienst.
- De pistenummers zijn van deze app; Val Cenis gebruikt namen.

## Bronnen
- Pistes, liften en gebouwen: © OpenStreetMap-bijdragers (ODbL), via Overture Maps.
- Status: [Open Lifts](https://openlifts.com/en/resorts/val-cenis-lanslevillard-lanslebourg-termignon/piste-map/) (CC BY 4.0).
- Satellietbeeld: bevat gewijzigde Copernicus Sentinel-gegevens (2026).
- Hoogte: Terrain Tiles op AWS.
