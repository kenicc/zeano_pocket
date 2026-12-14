# Shorty reklamowe: Zeano Pocket na Dzień Babci i Dziadka

4 pionowe filmy 1080x1920 (Shorts / TikTok / Reels), 22-26 s, w `filmy/`:

| Plik | Tło "rozgrywki" | Problemy rozwiązywane co ~2 s |
| --- | --- | --- |
| `zeano_shorts_1_klocki.mp4` | klockowy parkour | odbieranie, leki, małe literki, ciągłe telefony |
| `zeano_shorts_2_strzelanka.mp4` | strzelanka z celownikiem | radio, drżenie dłoni, tęsknota, pogoda |
| `zeano_shorts_3_strefa.mp4` | battle royale, zamykająca się strefa | za trudny smartfon, okulary, nieodebrane, SIM |
| `zeano_shorts_4_miasto.mp4` | pościg po mieście z góry | skarpetki, leki, bateria, kontakty zdalnie |

Wszystko jest generowane od zera: głos (espeak-ng, podkręcony), muzyka i efekty (numpy),
rozgrywka (proceduralnie, bez materiałów z prawdziwych gier), zdjęcia produktu z `hardware/` i `firmware/docs/ekrany/`.

Ponowne wygenerowanie, np. gdy zostanie inna liczba dni:

```bash
apt-get install -y espeak-ng ffmpeg && pip install pillow numpy
python3 marketing/shorts/generuj.py --dni 30
```

`--tylko 2,4` robi wybrane filmy, `--szybko` szybszy podgląd. Teksty są w funkcji `scenariusze()`.
