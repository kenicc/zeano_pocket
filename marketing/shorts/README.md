# Shorty reklamowe: Zeano Pocket na Dzień Babci i Dziadka

4 pionowe filmy 1080x1920 (Shorts / TikTok / Reels), 22-26 s, w `filmy/`:

| Plik | Tło "rozgrywki" | Problemy rozwiązywane co ~2 s |
| --- | --- | --- |
| `zeano_shorts_1_klocki.mp4` | klockowy parkour | odbieranie, leki, małe literki, ciągłe telefony |
| `zeano_shorts_2_strzelanka.mp4` | strzelanka z celownikiem | radio, drżenie dłoni, tęsknota, pogoda |
| `zeano_shorts_3_strefa.mp4` | battle royale, zamykająca się strefa | za trudny smartfon, okulary, nieodebrane, SIM |
| `zeano_shorts_4_miasto.mp4` | pościg po mieście z góry | skarpetki, leki, bateria, kontakty zdalnie |

Lektor: neuronowe polskie głosy Piper (`darkman` we wszystkich filmach; do wyboru też `gosia` i `mc_speech`), pobierane same do `glosy/`.
Tła: sceny 3D w three.js (`gry/scena.html`), nagrywane klatka po klatce w Chromium (`gry/render.js`); modele i tekstury są generowane, bez materiałów z prawdziwych gier.
Muzyka i efekty: syntezowane w numpy. Zdjęcia produktu z `hardware/` i `firmware/docs/ekrany/`.

Ponowne wygenerowanie, np. gdy zostanie inna liczba dni:

```bash
pip install pillow numpy piper-tts && (cd marketing/shorts/gry && npm install)
python3 marketing/shorts/generuj.py --dni 30
```

`--tylko 2,4` robi wybrane filmy, `--glos gosia` jeden lektor do wszystkich, `--szybko` szybszy podgląd. Render 3D trwa ok. 10 min na film. Teksty są w funkcji `scenariusze()`.
