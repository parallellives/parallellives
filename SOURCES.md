# Where everything came from

The code, the city, the vehicles, the interiors, the music and the writing were made for this game; the photos on the start page (`assets/ui/start`) are pictures of the game itself. The rest is openly licensed:

| What | Source | Licence |
|---|---|---|
| Bodies, faces, clothes and most movement (`assets/people`) | [Microsoft Rocketbox avatars](https://github.com/microsoft/Microsoft-Rocketbox) | MIT, notice in `assets/people/LICENSE` |
| People of Seoul and Bengaluru (`assets/people/seoul`, `assets/people/blr`): faces, hair and clothes changed, saris, coats, skirts, scarves, aprons, caps, helmets and bags added | the same Rocketbox characters as the base, worked over with this project's own code in `tools/people/cities`, the two sushi chefs in `tools/people/chefs.py`; the lettering of the invented firms is set in the fonts listed further down | MIT, as above |
| The characters players make (`assets/people/mix/`): heads, hair, beards and clothes to be put together, saris, kurtis, kurtas and hanboks added | the same Rocketbox characters, taken apart and worked over with `tools/people/cities/pieces.py` | MIT, as above |
| Small people behind the windows of shops far away (`assets/people/crowd.webp`, and one each in `seoul/` and `blr/`) | Pictures of the same Rocketbox characters, drawn with this game's own code | MIT, as above |
| Fighting, falling and weapon movement (`assets/people/fight_*`), swimming, getting in and out, dodging and more (`assets/people/act_*`) | [Mesh2Motion](https://github.com/Mesh2Motion/mesh2motion-app), fitted to these bodies with `tools/fight/retarget.py` | CC0 |
| Tansy Island (`assets/places/island`: town, hills, coast), the boats and the two ferries (`assets/vehicles`: motorboat, jet ski, ferry) | designed and built for this game with `tools/map/island.py`, `tools/vehicles/boats.py`, `tools/vehicles/ferry.py` | our own work |
| 3D drawing library (`vendor`) | [three.js](https://threejs.org) r172 | MIT, notice in `vendor/LICENSE` |
| Lines to the players, multiplayer server (`online/vendor/ws`) | [ws](https://github.com/websockets/ws) 8.23.4 | MIT, notice in `online/vendor/ws/LICENSE` |
| Walls, paving, wood, ground (`assets/mat`) | [Poly Haven](https://polyhaven.com) and [ambientCG](https://ambientcg.com); names in `tools/materials.py` | CC0 |
| Street furniture, plants, furniture (`assets/props`) | listed one by one in `assets/props/SOURCES.md` | CC0; label lettering drawn with OFL and Apache fonts |
| Number plate and destination lettering on the vehicles (`assets/vehicles`) | [DejaVu Sans Bold](https://dejavu-fonts.github.io/) | Bitstream Vera licence |
| Recorded sounds (`assets/audio`) | listed one by one in `assets/audio/SOURCES.md` | CC0 or public domain, as marked by the uploader |
| Voices (`assets/voices`): not people but a speech model, run on our own computer with `tools/voices`; every voice is invented from a description in words, none imitates a real person | [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) by OpenBMB | Apache 2.0, commercial use allowed; its makers ask that the result is marked as made by AI, which this line does |
| The same voices speaking Kannada and Tamil (Bengaluru), made the same way | [ZONOS3-Mini](https://huggingface.co/Zyphra/ZONOS3-Mini) with [ZAC-1](https://huggingface.co/Zyphra/ZAC-1) by Zyphra | Apache 2.0, commercial use allowed |
| Lettering (`fonts`): Figtree, Archivo, Bungee, DM Serif Display, Josefin Sans, Lobster, Oswald, Pacifico, Playfair Display | Google Fonts | SIL Open Font License 1.1 |

Only used while making the voices, not part of the game: [moonshine-base](https://huggingface.co/UsefulSensors/moonshine-base) (MIT) and [whisper-small](https://huggingface.co/openai/whisper-small) (Apache 2.0), speech recognisers that check every recording against its text.

Shop names, brands, street names and people are invented.

## Maps of the real cities

These two sources have other terms than the rest of the game: both ask for a visible credit, which stands under Menu > About.

| Part | Source | Licence |
|---|---|---|
| Streets, buildings, water, parks, old walls, stations and names of Seoul, Suwon, Incheon airport and Bengaluru (`assets/places`) | OpenStreetMap, extracts by Geofabrik (`south-korea`, `india/southern-zone`), December 2026; outlines of some lakes straight from openstreetmap.org (`tools/map/*.lakes.json`). © OpenStreetMap contributors | Open Database License 1.0. The cut and packed tiles in that folder are a derived database and stay under the same licence |
| Houses in Seoul (about 240,000), Suwon and Incheon that OpenStreetMap does not have | "East Asian buildings", doi 10.5281/zenodo.8174931, taken from Overture Maps | CC BY 4.0. Changed: cut to the city, joined with OpenStreetMap, heights estimated |
| Shape of Namsan, Bugaksan, Inwangsan and Ansan in Seoul (`assets/places/seoul/hill.json`) | Terrain Tiles by Mapzen / Tilezen on AWS Open Data (`elevation-tiles-prod`, terrarium, zoom 14), which are made here from SRTM and GMTED2010, courtesy of the U.S. Geological Survey and NASA. Its edge follows the streets of OpenStreetMap | free with attribution; the edge ODbL 1.0, like the tiles. Changed: only the hill, above the ground around it, every 10 m (`tools/map/dem.py`, `tools/map/hill.py`) |
| Route and stations of the elevated metro of Bengaluru (`assets/places/bengaluru/viaduct.json`) | worked out from the same OpenStreetMap data by `tools/map/viaduct.mjs`. © OpenStreetMap contributors | Open Database License 1.0, like the tiles |
| Room between the houses in the small streets of Bengaluru (`assets/places/bengaluru/widths.json`) | worked out from the same OpenStreetMap data by `tools/map/widths.mjs`. © OpenStreetMap contributors | Open Database License 1.0, like the tiles |
| Widths of the one-way streets and the houses cut back beside them, in Bengaluru and Seoul (`assets/places/*/oneway.json`) | worked out from the same OpenStreetMap data by `tools/map/oneway.mjs`. © OpenStreetMap contributors | Open Database License 1.0, like the tiles |
| Lettering on signs in Korean, Kannada and Devanagari (`fonts/signs`) | Black Han Sans, Do Hyeon, Nanum Gothic, Baloo Tamma 2, Baloo 2, Noto Sans Kannada, [Yuji Syuku](https://github.com/Kinutafontfactory/Yuji) (© 2021 The Yuji Project Authors, for the brush letters of Sushi Suiren), cut down to the letters used | SIL Open Font License 1.1 |

Made for this game, no outside material: Bengaluru's auto-rickshaw and scooter (`tools/vehicles`), Bagmane, Vidhana Soudha, the glass house, the High Court, the metro stations and the houses (`src/world/blr`), all names, menus and spoken lines in `content/places/bengaluru`. The position of the High Court is estimated, the map data does not have it.

Shops, companies and people are made up. Names of streets, quarters, stations and sights are the real ones.
