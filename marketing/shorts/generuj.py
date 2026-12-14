#!/usr/bin/env python3
"""Generator krótkich reklam (Shorts / TikTok / Reels) Zeano Pocket na Dzień Babci i Dziadka.

Wszystko powstaje lokalnie, bez cudzych materiałów:
- głos: espeak-ng (polski), podkręcony w górę i przyspieszony -> celowo natrętny,
- muzyka i efekty: syntezowane w numpy,
- "rozgrywka": generowana proceduralnie (klocki, strzelanka, strefa, miasto z góry),
- zdjęcia produktu: rendery obudowy i zrzuty ekranów z tego repo.

Użycie:  python3 generuj.py [--dni 30] [--tylko 1,3] [--szybko]
Wymaga: ffmpeg, espeak-ng, Pillow, numpy.
"""
import argparse, math, os, random, subprocess, sys, tempfile, wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TU = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(TU, "..", ".."))
WYJ = os.path.join(TU, "filmy")
W, H, FPS, SR = 1080, 1920, 30, 44100
SPLIT = 1040  # górna część: produkt; dolna: "rozgrywka"

FONT_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

LICZBY = {1: "jeden", 2: "dwa", 3: "trzy", 4: "cztery", 5: "pięć", 6: "sześć", 7: "siedem", 8: "osiem",
          9: "dziewięć", 10: "dziesięć", 11: "jedenaście", 12: "dwanaście", 13: "trzynaście",
          14: "czternaście", 15: "piętnaście", 16: "szesnaście", 17: "siedemnaście", 18: "osiemnaście",
          19: "dziewiętnaście", 20: "dwadzieścia", 30: "trzydzieści", 40: "czterdzieści", 50: "pięćdziesiąt"}


def slownie(n):
    if n in LICZBY:
        return LICZBY[n]
    return LICZBY[n // 10 * 10] + " " + LICZBY[n % 10]


def dni_slowo(n):
    if n == 1:
        return "dzień"
    return "dni"


# ---------------------------------------------------------------- scenariusze
# (napis, tekst do przeczytania, obraz, rodzaj)  rodzaj: hook / problem / ok / cta
def scenariusze(dni):
    D, DS = str(dni), slownie(dni)
    dn = dni_slowo(dni)
    return [
        dict(id=1, glos="darkman", gra="klocki", tytul="zeano_shorts_1_klocki", linie=[
            ("STOP! NIE SCROLLUJ! BABCIA PATRZY 👀", "Stop! Nie skroluj! Babcia patrzy!", "render", "hook"),
            (f"ZOSTAŁO {D} {dn.upper()} DO DNIA BABCI ⏰", f"Zostało tylko {DS} {dn} do Dnia Babci i Dziadka!", "render", "hook"),
            ("A TY DALEJ BEZ PREZENTU?! 😱", "A ty dalej nie masz prezentu?!", "pudlo", "problem"),
            ("BABCIA NIE UMIE ODEBRAĆ SMARTFONA ❌", "Problem! Babcia nie umie odebrać smartfona!", "smartfon", "problem"),
            ("ZEANO POCKET: JEDEN ZIELONY PRZYCISK ✅", "Zeano Pocket! Jeden zielony przycisk!", "rozmowa", "ok"),
            ("DZIADEK ZAPOMINA O LEKACH ❌", "Problem! Dziadek zapomina o lekach!", "tabletki", "problem"),
            ("PRZYPOMNIENIA: ZROBIONE / PÓŹNIEJ ✅", "Przypomnienia! Zrobione albo później!", "przypomnienie", "ok"),
            ("LITERKI JAK MRÓWKI 🐜❌", "Problem! Literki jak mrówki!", "mrowki", "problem"),
            ("DUŻY TEKST + MEGA KONTRAST ✅", "Duży tekst i mega kontrast!", "kontrast", "ok"),
            ("DZWONI 40 RAZY ŻE NIE DZIAŁA ❌", "Dzwoni czterdzieści razy, że nie działa!", "telefon", "problem"),
            ("TY USTAWIASZ WSZYSTKO Z TELEFONU ✅", "Ty ustawiasz wszystko zdalnie, z telefonu!", "kontakty", "ok"),
            ("21 STYCZNIA. NIE ZAWAL. 🫵", "Dwudziesty pierwszy stycznia! Nie zawal!", "render", "hook"),
            ("ZEANO.SHOP 🎁 WBIJAJ!", "Wbijaj na zeano kropka szop! Teraz! Już!", "render", "cta"),
        ]),
        dict(id=2, glos="mc_speech", gra="fps", tytul="zeano_shorts_2_strzelanka", linie=[
            ("3... 2... 1... HEADSHOT W PROBLEM 🎯", "Trzy, dwa, jeden! Hedszot w problem!", "render", "hook"),
            (f"{D} {dn.upper()} DO DNIA BABCI I DZIADKA 💀", f"{DS} {dn} do Dnia Babci i Dziadka!", "render", "hook"),
            ("DZIADEK SZUKA RADIA OD 1987 ❌", "Problem! Dziadek szuka radia od tysiąc dziewięćset osiemdziesiątego siódmego!", "radio_stare", "problem"),
            ("RADIO FM I INTERNETOWE ✅ ELIMINATED", "Radio ef em i internetowe! Wyeliminowane!", "radio", "ok"),
            ("TRZĘSĄ SIĘ RĘCE ❌", "Problem! Trzęsą się ręce!", "rece", "problem"),
            ("FILTR DRŻENIA DŁONI ✅ +100", "Filtr drżenia dłoni! Plus sto!", "render", "ok"),
            ("BABCIA TĘSKNI ZA WNUKAMI ❌", "Problem! Babcia tęskni za wnukami!", "serce", "problem"),
            ("WIADOMOŚCI I MUZYKA OD RODZINY ✅", "Wiadomości i muzyka od rodziny!", "wiadomosc", "ok"),
            ("„JAKA DZIŚ POGODA?” x50 ❌", "Problem! Jaka dziś pogoda? Pięćdziesiąt razy dziennie!", "chmura", "problem"),
            ("ZEGAR + POGODA Z JEDNĄ RADĄ ✅", "Zegar i pogoda z jedną radą!", "pogoda", "ok"),
            ("TEAM BABCIA WYGRYWA RUNDĘ 🏆", "Tim babcia wygrywa rundę!", "render", "hook"),
            ("ZEANO.SHOP 🎁 GG EZ", "Zeano kropka szop! Dżi dżi izi!", "render", "cta"),
        ]),
        dict(id=3, glos="darkman", gra="strefa", tytul="zeano_shorts_3_strefa", linie=[
            ("STREFA SIĘ ZAMYKA!!! 🌀", "Strefa się zamyka! Uciekaj!", "render", "hook"),
            (f"ZOSTAŁO {D} {dn.upper()} DO 21 STYCZNIA ⏳", f"Zostało {DS} {dn} do dwudziestego pierwszego stycznia!", "render", "hook"),
            ("SMARTFON DLA BABCI = 47 IKONEK ❌", "Problem! Smartfon dla babci to czterdzieści siedem ikonek!", "smartfon", "problem"),
            ("TRYB JEDNEGO PRZYCISKU ✅", "Tryb jednego przycisku! Zbudowane!", "ekran_glowny", "ok"),
            ("ZGUBIONE OKULARY 👓❌", "Problem! Zgubione okulary!", "okulary", "problem"),
            ("KONTAKTY ZE ZDJĘCIAMI ✅", "Kontakty ze zdjęciami! Klik i dzwoni!", "kontakty", "ok"),
            ("NIEODEBRANE OD WNUCZKA ❌", "Problem! Nieodebrane od wnuczka!", "telefon", "problem"),
            ("WIDZI KTO DZWONIŁ + ODDZWANIA ✅", "Widzi kto dzwonił i oddzwania!", "nieodebrane", "ok"),
            ("ROZMOWY PRZEZ KARTĘ SIM ✅", "Rozmowy przez kartę sim! Bez wifi!", "rozmowa", "ok"),
            ("VICTORY ROYALE DLA DZIADKA 👑", "Zwycięstwo dla dziadka!", "render", "hook"),
            ("ZEANO.SHOP 🎁 ZANIM STREFA CIĘ ZJE", "Zeano kropka szop! Zanim strefa cię zje!", "render", "cta"),
        ]),
        dict(id=4, glos="gosia", gra="miasto", tytul="zeano_shorts_4_miasto", linie=[
            ("⭐⭐⭐⭐⭐ ŚCIGA CIĘ POLICJA PREZENTOWA", "Pięć gwiazdek! Ściga cię policja prezentowa!", "render", "hook"),
            (f"BO DO DNIA BABCI ZOSTAŁO {D} {dn.upper()} 🚨", f"Bo do Dnia Babci zostało {DS} {dn}!", "render", "hook"),
            ("ZNOWU SKARPETKI? 🧦❌", "Problem! Znowu skarpetki?!", "skarpetki", "problem"),
            ("ZEANO POCKET 🎁 ZMIEŚCI SIĘ W KIESZENI", "Zeano Pocket! Mieści się w kieszeni!", "render", "ok"),
            ("„WZIĘŁA LEKI?” NIKT NIE WIE ❌", "Problem! Wzięła leki? Nikt nie wie!", "tabletki", "problem"),
            ("PUSH DO RODZINY: NIEPOTWIERDZONE ✅", "Powiadomienie do rodziny, jak przypomnienie nie jest potwierdzone!", "przypomnienie", "ok"),
            ("BATERIA PADŁA I CISZA ❌", "Problem! Bateria padła i cisza!", "bateria", "problem"),
            ("ALERT: SŁABA BATERIA / BRAK ZASIĘGU ✅", "Alert o baterii i braku zasięgu!", "render", "ok"),
            ("RODZINA DODAJE KONTAKTY ZDALNIE ✅", "Rodzina dodaje kontakty zdalnie!", "zmiana", "ok"),
            ("MISJA: DZIEŃ BABCI 21.01 ✔️", "Misja: Dzień Babci, dwudziesty pierwszy stycznia!", "render", "hook"),
            ("ZEANO.SHOP 🎁 ZGUBIŁEŚ POŚCIG", "Zeano kropka szop! Zgubiłeś pościg!", "render", "cta"),
        ]),
    ]


# ---------------------------------------------------------------- pomocnicze
_fonty = {}


def font(path, size):
    k = (path, size)
    if k not in _fonty:
        _fonty[k] = ImageFont.truetype(path, size)
    return _fonty[k]


_emoji = {}


def emoji_img(ch, size):
    size = max(2, int(size))
    k = (ch, size)
    if k in _emoji:
        return _emoji[k]
    f = ImageFont.truetype(FONT_EMOJI, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    im = im.resize((size, max(1, int(size * im.height / max(1, im.width)))), Image.LANCZOS)
    _emoji[k] = im
    return im


def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0x2B50, 0x23F0, 0x23F3, 0xFE0F, 0x200D)


def tokeny(tekst):
    """Dzieli napis na słowa; emoji jako osobne tokeny."""
    out = []
    for slowo in tekst.split(" "):
        buf = ""
        i = 0
        while i < len(slowo):
            ch = slowo[i]
            if is_emoji(ch):
                if buf:
                    out.append(("t", buf)); buf = ""
                seq = ch
                while i + 1 < len(slowo) and ord(slowo[i + 1]) in (0xFE0F, 0x200D, 0x1F3FB):
                    i += 1; seq += slowo[i]
                if ord(ch) not in (0xFE0F, 0x200D):
                    out.append(("e", seq.replace("️", "")))
            else:
                buf += ch
            i += 1
        if buf:
            out.append(("t", buf))
    return out


def zaokraglij(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    out = im.convert("RGBA")
    out.putalpha(m)
    return out


def ease_out_back(x):
    c1, c3 = 1.70158, 2.70158
    x = min(1, max(0, x))
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------------------------------------------------------------- obrazy produktu
def przygotuj_obrazy():
    ob = {}
    render = Image.open(os.path.join(REPO, "hardware/obudowa_v3/podglad.png")).convert("RGBA")
    a = np.array(render)
    jasne = (a[..., 0] > 236) & (a[..., 1] > 236) & (a[..., 2] > 236)
    a[jasne, 3] = 0
    render = Image.fromarray(a)
    render = render.crop(render.getbbox())
    ob["render"] = render

    ramka = Image.open(os.path.join(REPO, "firmware/docs/ekrany/08_rozmowa_przychodzaca_obudowa.png")).convert("RGBA")
    ob["rozmowa"] = zaokraglij(ramka, 40)

    def w_obudowie(plik):
        scr = Image.open(os.path.join(REPO, "firmware/docs/ekrany", plik)).convert("RGBA")
        r = ramka.copy()
        scr = scr.resize((346, 260), Image.LANCZOS)
        r.alpha_composite(zaokraglij(scr, 10), (56, 71))
        return zaokraglij(r, 40)

    for k, plik in [("przypomnienie", "22_przypomnienie.png"), ("kontrast", "14_duzy_kontrast_rozmowa.png"),
                    ("radio", "04_radio_gra.png"), ("wiadomosc", "25_wiadomosc.png"),
                    ("kontakty", "02_kontakty.png"), ("pogoda", "05_pogoda.png"),
                    ("nieodebrane", "10_nieodebrane.png"), ("ekran_glowny", "01_ekran_glowny.png"),
                    ("zmiana", "12_komunikat_zmiany.png")]:
        ob[k] = w_obudowie(plik)
    # "problemy" jako wielkie emoji
    for k, e in [("smartfon", "📱"), ("tabletki", "💊"), ("mrowki", "🐜"), ("telefon", "📞"), ("radio_stare", "📻"),
                 ("rece", "🫨"), ("serce", "💔"), ("chmura", "🌧"), ("okulary", "👓"), ("skarpetki", "🧦"),
                 ("bateria", "🪫"), ("pudlo", "📦")]:
        ob[k] = emoji_img(e, 520)
    return ob


# ---------------------------------------------------------------- audio
def wav_czytaj(p):
    with wave.open(p) as w:
        n = w.getnframes(); sr = w.getframerate(); ch = w.getnchannels()
        d = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if ch == 2:
        d = d.reshape(-1, 2).mean(1)
    assert sr == SR, sr
    return d


GLOSY_DIR = os.path.join(TU, "glosy")
GLOSY_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pl_PL-{}-medium.tar.bz2"


def model_glosu(nazwa):
    """Neuronowy polski głos Piper; pobierany przy pierwszym użyciu do marketing/shorts/glosy/."""
    d = os.path.join(GLOSY_DIR, f"vits-piper-pl_PL-{nazwa}-medium")
    m = os.path.join(d, f"pl_PL-{nazwa}-medium.onnx")
    if not os.path.exists(m):
        os.makedirs(GLOSY_DIR, exist_ok=True)
        subprocess.run(f"curl -sSL --fail {GLOSY_URL.format(nazwa)} | tar xj -C {GLOSY_DIR}", shell=True, check=True)
    return m


def tts(tekst, tmp, i, glos):
    surowy = os.path.join(tmp, f"tts{i}_r.wav"); gotowy = os.path.join(tmp, f"tts{i}.wav")
    subprocess.run([sys.executable, "-m", "piper", "-m", model_glosu(glos["v"]), "-f", surowy,
                    "--length-scale", str(glos["dl"]), "--noise-scale", "0.75", "--noise-w-scale", "0.9",
                    "--sentence-silence", "0.05"], input=tekst.encode(), check=True, capture_output=True)
    # lekko wyżej i szybciej, mocna kompresja i "obecność" jak u lektora reklam, ale bez robota
    filtr = (f"asetrate=22050*{glos['pitch']},aresample={SR},atempo={glos['tempo']},"
             "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
             "highpass=f=90,equalizer=f=3500:t=q:w=1:g=4,acompressor=threshold=-22dB:ratio=5:attack=3:release=80,"
             "volume=2.0,alimiter=limit=0.95")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", surowy, "-af", filtr, "-ac", "1", "-ar", str(SR),
                    gotowy], check=True)
    return wav_czytaj(gotowy)


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def sfx(rodzaj, rng):
    n = lambda s: int(s * SR)
    t = lambda s: np.arange(n(s)) / SR
    if rodzaj == "boom":
        tt = t(1.2); f = 40 + 80 * np.exp(-tt * 18)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 3)
        return np.tanh(x * 3) * 0.9
    if rodzaj == "buzz":
        tt = t(0.35)
        return (np.sign(np.sin(2 * np.pi * 140 * tt)) * 0.35 + np.sign(np.sin(2 * np.pi * 147 * tt)) * 0.35) * env(len(tt), 0.005, 0.2)
    if rodzaj == "ding":
        tt = t(0.6)
        return (np.sin(2 * np.pi * 1568 * tt) + 0.5 * np.sin(2 * np.pi * 2093 * tt)) * env(len(tt), 0.001, 0.18) * 0.45
    if rodzaj == "whoosh":
        tt = t(0.45); x = rng.standard_normal(len(tt))
        k = np.linspace(2, 40, len(tt)).astype(int)
        y = np.convolve(x, np.ones(8) / 8, "same") * np.sin(np.pi * tt / tt[-1]) ** 2
        return y * 0.35
    if rodzaj == "strzal":
        tt = t(0.25); x = rng.standard_normal(len(tt)) * env(len(tt), 0.0005, 0.04)
        x += np.sin(2 * np.pi * 70 * tt) * env(len(tt), 0.001, 0.08)
        return np.tanh(x * 2) * 0.55
    if rodzaj == "hit":
        tt = t(0.08)
        return np.sin(2 * np.pi * 3200 * tt) * env(len(tt), 0.0005, 0.02) * 0.35
    if rodzaj == "trabka":
        tt = t(1.3); y = np.zeros(len(tt))
        for st in (0, 0.18, 0.36):
            m = (tt >= st) & (tt < st + (0.15 if st < 0.36 else 0.9))
            for f in (466, 587, 698):
                y[m] += ((tt[m] * f) % 1 * 2 - 1) * 0.12
        return np.tanh(y * 2.5) * 0.6
    if rodzaj == "syrena":
        tt = t(1.0); f = 700 + 250 * np.sin(2 * np.pi * 3 * tt)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.18
    return np.zeros(1)


def muzyka(dl, bpm, rng, styl):
    N = int(dl * SR); y = np.zeros(N)
    beat = 60 / bpm
    def wstaw(sig, t0, g=1.0):
        i = int(t0 * SR)
        if i >= N:
            return
        k = min(len(sig), N - i); y[i:i + k] += sig[:k] * g
    tk = np.arange(int(0.35 * SR)) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 140 * np.exp(-tk * 30)) / SR) * np.exp(-tk * 7)
    hat = rng.standard_normal(int(0.05 * SR)); hat = np.diff(np.concatenate([[0], hat])) * env(len(hat), 0.0005, 0.012)
    tc = np.arange(int(0.22 * SR)) / SR
    cow = (np.sign(np.sin(2 * np.pi * 562 * tc)) + np.sign(np.sin(2 * np.pi * 845 * tc))) * env(len(tc), 0.001, 0.06) * 0.13
    melodia = [0, 0, 3, 0, 5, 3, 7, 5] if styl % 2 else [0, 3, 0, 5, 0, 7, 5, 3]
    baza = [220, 196, 247, 233][styl % 4]
    i = 0; t0 = 0.0
    while t0 < dl:
        wstaw(np.tanh(kick * 2.5) * 0.55, t0)
        wstaw(hat * 0.25, t0 + beat / 2)
        if i % 2 == 1:
            wstaw(rng.standard_normal(int(0.12 * SR)) * env(int(0.12 * SR), 0.001, 0.04) * 0.25, t0)  # klaśnięcie
        for s in range(2):
            f = baza * 2 ** (melodia[(i * 2 + s) % 8] / 12)
            wstaw(cow * (1 if s == 0 else 0.7), t0 + s * beat / 2, 1.0)
            wstaw(np.sin(2 * np.pi * f / 4 * tc) * env(len(tc), 0.002, 0.12) * 0.35, t0 + s * beat / 2)
        i += 1; t0 += beat
    return y


# ---------------------------------------------------------------- "rozgrywka"
def gra_klocki(d, ox, oy, gw, gh, t, rng_seed, ev):
    # niebo
    for yy in range(0, gh, 8):
        c = int(120 + 80 * yy / gh)
        d.rectangle((ox, oy + yy, ox + gw, oy + yy + 8), fill=(90, c, 255))
    # klockowe chmury
    for k in range(5):
        cx = ox + ((k * 300 - t * 40) % (gw + 400)) - 200
        cy = oy + 60 + (k * 37) % 120
        d.rectangle((cx, cy, cx + 180, cy + 40), fill=(245, 248, 255))
        d.rectangle((cx + 40, cy - 30, cx + 140, cy), fill=(245, 248, 255))
    f = 520; camy = 2.3 + 0.12 * abs(math.sin(t * 9)); cz = t * 9.0
    cx0, cy0 = ox + gw / 2 + 30 * math.sin(t * 1.3), oy + gh * 0.38
    rnd = random.Random(rng_seed)
    bloki = []
    z0 = int(cz) + 1
    for zi in range(z0, z0 + 26):
        r = random.Random(zi * 7919 + rng_seed)
        for xi in range(-3, 4):
            gora = 0
            if abs(xi) == 3:
                gora = r.choice([0, 1, 1, 2])
            elif r.random() < 0.06 and zi > z0 + 3:
                gora = 1
            if r.random() < 0.12 and abs(xi) != 0:
                continue  # dziury -> parkour
            for yi in range(gora + 1):
                bloki.append((xi, yi - 1, zi, r.random()))
    bloki.sort(key=lambda b: -(b[2]))
    def P(x, y, z):
        zz = z - cz
        return (cx0 + f * x / zz, cy0 - f * (y - camy) / zz)
    for (x, y, z, rv) in bloki:
        zz = z - cz
        if zz < 0.6:
            continue
        mgla = min(1, max(0, (zz - 10) / 16))
        def mix(c):
            return tuple(int(c[i] * (1 - mgla) + (150, 190, 255)[i] * mgla) for i in range(3))
        x0, x1, y1, z1 = x - 0.5, x + 0.5, y + 1, z + 1
        trawa = y == -1 or rv > 0.5
        gora_c = mix((96, 190, 70) if trawa else (130, 130, 130))
        bok_c = mix((134, 96, 60) if trawa else (100, 100, 105))
        front = [P(x0, y, z), P(x1, y, z), P(x1, y1, z), P(x0, y1, z)]
        top = [P(x0, y1, z), P(x1, y1, z), P(x1, y1, z1), P(x0, y1, z1)]
        if x0 > 0:
            side = [P(x0, y, z), P(x0, y1, z), P(x0, y1, z1), P(x0, y, z1)]
            d.polygon(side, fill=tuple(int(c * 0.75) for c in bok_c))
        elif x1 < 0:
            side = [P(x1, y, z), P(x1, y1, z), P(x1, y1, z1), P(x1, y, z1)]
            d.polygon(side, fill=tuple(int(c * 0.75) for c in bok_c))
        if y1 < camy:
            d.polygon(top, fill=gora_c, outline=mix((70, 150, 50)))
        d.polygon(front, fill=bok_c, outline=mix((90, 64, 40)))
        if trawa:
            a, b = front[3], front[2]
            hh = (front[0][1] - front[3][1]) * 0.18
            d.polygon([a, b, (b[0], b[1] + hh), (a[0], a[1] + hh)], fill=gora_c)
    # ręka gracza (kloc)
    sw = 14 * math.sin(t * 9)
    d.polygon([(ox + gw - 260, oy + gh), (ox + gw - 170 + sw, oy + gh - 260), (ox + gw - 60 + sw, oy + gh - 230),
               (ox + gw - 110, oy + gh)], fill=(232, 182, 140), outline=(180, 130, 95))
    # celownik + pasek przedmiotów
    cx, cy = ox + gw / 2, oy + gh / 2
    d.rectangle((cx - 3, cy - 22, cx + 3, cy + 22), fill=(255, 255, 255)); d.rectangle((cx - 22, cy - 3, cx + 22, cy + 3), fill=(255, 255, 255))
    bx = ox + gw / 2 - 9 * 40
    for k in range(9):
        sel = k == int(t * 2) % 9
        d.rectangle((bx + k * 80, oy + gh - 92, bx + k * 80 + 76, oy + gh - 16), fill=(60, 60, 60) if not sel else (200, 200, 200),
                    outline=(20, 20, 20), width=4)
        kol = [(220, 40, 60), (60, 200, 90), (250, 210, 40), (90, 140, 255), (200, 80, 220), (255, 140, 0), (40, 210, 220), (240, 240, 240), (120, 80, 40)][k]
        d.rectangle((bx + k * 80 + 18, oy + gh - 74, bx + k * 80 + 58, oy + gh - 34), fill=kol)
    # serduszka
    for k in range(10):
        d.regular_polygon((ox + 50 + k * 42, oy + gh - 120, 15), 4, rotation=45, fill=(230, 30, 50))


def gra_fps(d, ox, oy, gw, gh, t, seed, ev):
    sway = 18 * math.sin(t * 2.1); swy = 8 * math.sin(t * 4.2)
    hy = oy + gh * 0.45 + swy
    d.rectangle((ox, oy, ox + gw, hy), fill=(176, 160, 130))
    d.rectangle((ox, hy, ox + gw, oy + gh), fill=(92, 84, 72))
    vx = ox + gw / 2 + sway
    for k in range(-8, 9):
        d.line((vx, hy, vx + k * 260, oy + gh), fill=(80, 72, 62), width=3)
    for k in range(1, 8):
        yy = hy + (oy + gh - hy) * (k / 8) ** 2
        d.line((ox, yy, ox + gw, yy), fill=(80, 72, 62), width=3)
    # budynki / skrzynie
    for k, (bx, bw, bh, c) in enumerate([(-420, 260, 300, (150, 120, 90)), (220, 300, 240, (130, 135, 140)), (-60, 140, 110, (160, 110, 60)),
                                         (420, 180, 380, (170, 150, 120)), (-560, 160, 200, (120, 100, 80))]):
        x = vx + bx; y = hy
        d.rectangle((x, y - bh, x + bw, y + 20), fill=c, outline=(60, 50, 40), width=4)
        if bh < 150:
            d.line((x, y - bh, x + bw, y + 20), fill=(90, 60, 30), width=5); d.line((x + bw, y - bh, x, y + 20), fill=(90, 60, 30), width=5)
        else:
            for wy in range(int(y - bh + 30), int(y - 20), 70):
                for wx in range(int(x + 20), int(x + bw - 40), 70):
                    d.rectangle((wx, wy, wx + 36, wy + 40), fill=(40, 50, 60))
    # cele: wyskakujące tarcze z napisem problemu
    rnd = random.Random(seed + int(t * 2))
    faza = (t * 2) % 1
    tx = vx + rnd.uniform(-380, 380); ty = hy - rnd.uniform(-10, 120)
    s = 1.0 if faza < 0.6 else max(0, 1 - (faza - 0.6) * 4)
    if s > 0:
        r = 70 * s
        d.ellipse((tx - r, ty - r * 2.2, tx + r, ty + r * 0.2), fill=(200, 40, 40), outline=(255, 255, 255), width=6)
        d.ellipse((tx - r * 0.5, ty - r * 1.6, tx + r * 0.5, ty - r * 0.6), fill=(255, 255, 255))
        d.ellipse((tx - r * 0.2, ty - r * 1.3, tx + r * 0.2, ty - r * 0.9), fill=(200, 40, 40))
    if 0.55 < faza < 0.75:
        for a in range(4):
            ang = math.pi / 4 + a * math.pi / 2
            d.line((ox + gw / 2 + 18 * math.cos(ang), oy + gh / 2 + 18 * math.sin(ang), ox + gw / 2 + 46 * math.cos(ang), oy + gh / 2 + 46 * math.sin(ang)),
                   fill=(255, 255, 255), width=7)
    # broń (ogólna bryła) z odrzutem
    rec = 30 * max(0, 1 - ((t * 2) % 1) * 6)
    gx, gy = ox + gw - 420 + rec * 0.5, oy + gh - 260 + rec
    d.polygon([(gx, gy + 120), (gx + 320, gy - 40), (gx + 420, gy + 10), (gx + 420, gy + 260), (gx + 60, gy + 260)], fill=(46, 48, 52), outline=(20, 20, 20))
    d.polygon([(gx + 20, gy + 100), (gx + 300, gy - 50), (gx + 330, gy - 20), (gx + 60, gy + 140)], fill=(70, 74, 80))
    if ((t * 2) % 1) < 0.08:
        d.regular_polygon((gx + 10, gy + 105, 70), 7, rotation=t * 300, fill=(255, 220, 90))
        d.regular_polygon((gx + 10, gy + 105, 38), 7, rotation=t * 500, fill=(255, 255, 220))
    # celownik
    cx, cy = ox + gw / 2, oy + gh / 2
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        d.line((cx + dx * 14, cy + dy * 14, cx + dx * 40, cy + dy * 40), fill=(80, 255, 120), width=5)
    # HUD
    d.rectangle((ox + 30, oy + gh - 90, ox + 330, oy + gh - 50), fill=(0, 0, 0))
    d.rectangle((ox + 34, oy + gh - 86, ox + 34 + 292 * (0.6 + 0.4 * abs(math.sin(t))), oy + gh - 54), fill=(80, 230, 120))
    d.text((ox + gw - 260, oy + gh - 110), f"{ev.get('dni', 30)}/∞", font=font(FONT_BLACK, 70), fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
    # killfeed
    kf = ev.get("killfeed", [])
    for k, tekst in enumerate(kf[-3:]):
        tw = d.textlength(tekst, font=font(FONT_BOLD, 34))
        d.rectangle((ox + gw - tw - 60, oy + 190 + k * 56, ox + gw - 20, oy + 238 + k * 56), fill=(0, 0, 0, 150))
        d.text((ox + gw - tw - 40, oy + 196 + k * 56), tekst, font=font(FONT_BOLD, 34), fill=(255, 90, 90) if "→" in tekst else (255, 255, 255))


def gra_strefa(d, ox, oy, gw, gh, t, seed, ev):
    hy = oy + gh * 0.36
    for yy in range(int(oy), int(hy), 6):
        k = (yy - oy) / (hy - oy)
        d.rectangle((ox, yy, ox + gw, yy + 6), fill=(int(110 + 60 * k), int(160 + 50 * k), 255))
    d.rectangle((ox, hy, ox + gw, oy + gh), fill=(88, 196, 90))
    # perspektywiczna siatka ziemi
    cz = t * 6
    for k in range(-10, 11):
        d.line((ox + gw / 2, hy, ox + gw / 2 + k * 300, oy + gh), fill=(70, 170, 72), width=3)
    for k in range(1, 18):
        z = k - (cz % 1)
        yy = hy + 420 / z
        if yy < oy + gh:
            d.line((ox, yy, ox + gw, yy), fill=(70, 170, 72), width=3)
    # drzewa
    rnd = random.Random(seed)
    for k in range(8):
        z = ((k * 3.1 - cz) % 22) + 1.2
        xw = (-1 if k % 2 else 1) * (3 + (k * 1.7) % 4)
        sx = ox + gw / 2 + 520 * xw / z; sy = hy + 420 / z
        s = 300 / z
        d.rectangle((sx - s * 0.12, sy - s * 0.9, sx + s * 0.12, sy), fill=(110, 70, 40))
        d.ellipse((sx - s * 0.55, sy - s * 1.9, sx + s * 0.55, sy - s * 0.7), fill=(40, 140, 60))
    # budowanie: drewniane ściany pojawiają się przed graczem
    cykl = (t * 2.5) % 4
    for i in range(int(cykl) + 1):
        bw = 360 - i * 40; bh = 260 - i * 30
        bx = ox + gw / 2 - bw / 2 + (i - 1.5) * 40; by = oy + gh * 0.73 - i * 80
        prog = 1 if i < int(cykl) else min(1, (cykl % 1) * 3)
        if prog < 1:
            d.rectangle((bx, by - bh, bx + bw, by), outline=(80, 200, 255), width=6)
        hb = bh * prog
        d.rectangle((bx, by - hb, bx + bw, by), fill=(190, 140, 80), outline=(110, 70, 30), width=6)
        for p in range(1, 4):
            d.line((bx, by - hb + hb * p / 4, bx + bw, by - hb + hb * p / 4), fill=(140, 95, 50), width=4)
    # gracz (od tyłu)
    px, py = ox + gw / 2, oy + gh * 0.93
    bob = 8 * math.sin(t * 12)
    d.ellipse((px - 70, py - 300 + bob, px + 70, py - 160 + bob), fill=(255, 205, 160))
    d.rounded_rectangle((px - 95, py - 180 + bob, px + 95, py + 30), 40, fill=(250, 120, 40))
    d.rounded_rectangle((px - 75, py - 320 + bob, px + 75, py - 255 + bob), 30, fill=(40, 40, 60))
    # burza zamyka się z boków
    zam = 0.5 + 0.5 * math.sin(t * 0.6)
    szer = 120 + 200 * zam
    for strona in (0, 1):
        for k in range(12):
            x0 = ox + (k / 12) * szer if strona == 0 else ox + gw - szer + (k / 12) * szer
            al = int(220 * (1 - k / 12)) if strona == 0 else int(220 * (k / 12))
            d.rectangle((x0, oy, x0 + szer / 12 + 1, oy + gh), fill=(150, 50, 230, al))
    for k in range(6):
        lx = ox + (szer * 0.5 if k % 2 else gw - szer * 0.5) + 30 * math.sin(t * 7 + k)
        ly = oy + ((k * 160 + t * 400) % gh)
        d.line((lx, ly, lx + 20, ly + 50, lx - 10, ly + 90), fill=(230, 200, 255), width=5)
    # HUD
    d.rectangle((ox + 40, oy + gh - 70, ox + 440, oy + gh - 40), fill=(30, 30, 30))
    d.rectangle((ox + 44, oy + gh - 66, ox + 436, oy + gh - 44), fill=(90, 230, 90))
    d.rectangle((ox + 40, oy + gh - 110, ox + 440, oy + gh - 80), fill=(30, 30, 30))
    d.rectangle((ox + 44, oy + gh - 106, ox + 44 + 392 * (0.5 + 0.5 * abs(math.sin(t * 2))), oy + gh - 84), fill=(70, 170, 255))
    d.ellipse((ox + gw - 230, oy + 190, ox + gw - 30, oy + 390), fill=(40, 120, 60), outline=(255, 255, 255), width=5)
    rr = 50 + 40 * (1 - zam)
    d.ellipse((ox + gw - 130 - rr, oy + 290 - rr, ox + gw - 130 + rr, oy + 290 + rr), outline=(255, 255, 255), width=4)
    d.text((ox + gw - 300, oy + 400), f"STREFA 0:{ev.get('dni', 30):02d}", font=font(FONT_BLACK, 40), fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))


def gra_miasto(d, ox, oy, gw, gh, t, seed, ev):
    d.rectangle((ox, oy, ox + gw, oy + gh), fill=(70, 70, 76))
    blok = 420; dro = 150
    przes = (t * 700) % blok
    rnd = random.Random(seed)
    for r in range(-1, gh // blok + 2):
        for c in range(-1, gw // blok + 2):
            x = ox + c * blok + dro / 2 - 60
            y = oy + r * blok + przes - blok + dro / 2
            rr = random.Random((r - int(t * 700 // blok)) * 131 + c * 17 + seed)
            kol = rr.choice([(196, 120, 90), (120, 150, 190), (210, 190, 120), (150, 190, 140), (180, 110, 160)])
            d.rectangle((x, y, x + blok - dro, y + blok - dro), fill=(60, 140, 70))
            d.rectangle((x + 20, y + 20, x + blok - dro - 20, y + blok - dro - 20), fill=kol, outline=(40, 40, 40), width=6)
            d.rectangle((x + 60, y + 60, x + 120, y + 120), fill=tuple(int(v * 0.7) for v in kol))
    # przerywane linie
    for c in range(-1, gw // blok + 2):
        xl = ox + c * blok - 60 - dro / 2 + dro / 2 + blok - dro / 2 - blok + blok  # środek drogi
    for c in range(0, 4):
        xl = ox + c * blok - 60 + dro / 2 - dro / 2 - 5
        for k in range(-2, 14):
            y = oy + ((k * 90 + t * 700) % (gh + 180)) - 90
            d.rectangle((xl - 4 + dro / 2 - 70, y, xl + 4 + dro / 2 - 70, y + 45), fill=(240, 220, 90))
    def auto(cx, cy, kol, w=90, h=170, policja=False):
        d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 22, fill=kol, outline=(20, 20, 20), width=4)
        d.rounded_rectangle((cx - w / 2 + 12, cy - h / 2 + 28, cx + w / 2 - 12, cy - h / 2 + 62), 8, fill=(40, 60, 90))
        d.rounded_rectangle((cx - w / 2 + 12, cy + h / 2 - 50, cx + w / 2 - 12, cy + h / 2 - 22), 8, fill=(40, 60, 90))
        if policja:
            mig = int(t * 10) % 2
            d.rectangle((cx - w / 2 + 10, cy - 8, cx, cy + 8), fill=(255, 40, 40) if mig else (40, 80, 255))
            d.rectangle((cx, cy - 8, cx + w / 2 - 10, cy + 8), fill=(40, 80, 255) if mig else (255, 40, 40))
    # gracz slalomem
    droga_x = ox + 2 * blok - 60
    px = droga_x + 50 * math.sin(t * 3); py = oy + gh * 0.45
    for k in range(4):
        rr = random.Random(seed + k * 99)
        ty = oy + ((rr.uniform(0, gh) + t * 380) % (gh + 300)) - 150
        tx = droga_x + rr.choice([-50, 50]) + (blok if k % 2 else -blok)
        auto(tx, ty, rr.choice([(240, 240, 240), (60, 120, 220), (220, 200, 60), (40, 160, 90)]))
    auto(px, py, (250, 130, 30))
    for k in range(2):
        auto(px + (-70 + 140 * k) + 30 * math.sin(t * 3 - 0.6), py + 260 + 60 * k + 20 * math.sin(t * 5 + k), (30, 30, 40), policja=True)
    # gwiazdki
    for k in range(5):
        on = (k < 5) and (int(t * 6) % 2 == 0 or k < 3)
        gx, gy = ox + gw - 340 + k * 64, oy + 210
        pkt = [(gx + (30 if j % 2 == 0 else 13) * math.cos(math.radians(-90 + j * 36)), gy + (30 if j % 2 == 0 else 13) * math.sin(math.radians(-90 + j * 36))) for j in range(10)]
        d.polygon(pkt, fill=(255, 210, 40) if on else (90, 90, 90), outline=(0, 0, 0))
    # minimapa
    d.ellipse((ox + 30, oy + gh - 250, ox + 250, oy + gh - 30), fill=(30, 40, 40), outline=(255, 255, 255), width=5)
    for k in range(4):
        d.line((ox + 30, oy + gh - 250 + 55 * k + (t * 30) % 55, ox + 250, oy + gh - 250 + 55 * k + (t * 30) % 55), fill=(90, 90, 90), width=6)
    d.regular_polygon((ox + 140, oy + gh - 140, 16), 3, rotation=90, fill=(255, 255, 255))
    d.text((ox + gw - 420, oy + 250), "CEL: PREZENT 0/1", font=font(FONT_BLACK, 40), fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))


GRY = dict(klocki=gra_klocki, fps=gra_fps, strefa=gra_strefa, miasto=gra_miasto)


# ---------------------------------------------------------------- tekst napisów
def uloz_napis(tekst, maks_w, rozm):
    tok = tokeny(tekst)
    f = font(FONT_BLACK, rozm)
    wiersze, akt, aw = [], [], 0
    spacja = rozm * 0.28
    for typ, val in tok:
        w = rozm * 1.05 if typ == "e" else f.getlength(val)
        if akt and aw + spacja + w > maks_w:
            wiersze.append(akt); akt, aw = [], 0
        akt.append((typ, val, w)); aw += (spacja if akt[:-1] else 0) + w
    if akt:
        wiersze.append(akt)
    return wiersze, f, spacja


def rysuj_napis(img, tekst, cy, postep, t, akcent):
    rozm = 92
    wiersze, f, sp = uloz_napis(tekst, W - 120, rozm)
    while len(wiersze) > 3 and rozm > 60:
        rozm -= 8; wiersze, f, sp = uloz_napis(tekst, W - 120, rozm)
    d = ImageDraw.Draw(img)
    lh = rozm * 1.18
    y = cy - lh * len(wiersze) / 2
    wszystkie = sum(len(w) for w in wiersze)
    pokaz = max(1, math.ceil(postep * wszystkie * 1.35))
    idx = 0
    for wiersz in wiersze:
        szer = sum(w for _, _, w in wiersz) + sp * (len(wiersz) - 1)
        x = W / 2 - szer / 2
        for typ, val, w in wiersz:
            if idx < pokaz:
                aktualny = idx == min(pokaz, wszystkie) - 1
                skala_y = -10 if aktualny else 0
                if typ == "e":
                    em = emoji_img(val, int(rozm * 1.05))
                    img.alpha_composite(em, (int(x), int(y + skala_y + (lh - em.height) / 2 - 8)))
                else:
                    kol = akcent if aktualny else (255, 255, 255)
                    d.text((x + 6, y + skala_y + 8), val, font=f, fill=(0, 0, 0))
                    d.text((x, y + skala_y), val, font=f, fill=kol, stroke_width=max(6, rozm // 11), stroke_fill=(0, 0, 0))
            idx += 1
            x += w + sp
        y += lh


# ---------------------------------------------------------------- jeden film
def zrob_film(arg):
    sc, dni, szybko, plaskie = arg
    rng = np.random.default_rng(sc["id"] * 1000 + 7)
    tmp = tempfile.mkdtemp(prefix="zeano_")
    glos = dict(darkman=dict(v="darkman", dl=0.72, pitch=1.05, tempo=1.10),
                gosia=dict(v="gosia", dl=0.74, pitch=1.04, tempo=1.10),
                mc_speech=dict(v="mc_speech", dl=0.74, pitch=1.04, tempo=1.10))[sc["glos"]]
    # --- audio: kolejne linie, każda zaczyna nowy "problem" co ~2 s
    glosy = [tts(sp, tmp, i, glos) for i, (_, sp, _, _) in enumerate(sc["linie"])]
    czasy, t0 = [], 0.35
    for g in glosy:
        dl = max(1.5, len(g) / SR + 0.08)
        czasy.append((t0, t0 + dl)); t0 += dl
    koniec = t0 + 1.4
    N = int(koniec * SR)
    voice = np.zeros(N); fx = np.zeros(N)
    def wstaw(buf, sig, ts, g=1.0):
        i = int(ts * SR); k = min(len(sig), N - i)
        if k > 0:
            buf[i:i + k] += sig[:k] * g
    killfeed = []
    zdarz = []
    for i, ((a, b), g, (napis, _, obr, rodz)) in enumerate(zip(czasy, glosy, sc["linie"])):
        wstaw(voice, g, a + 0.05)
        wstaw(fx, sfx("whoosh", rng), a - 0.15, 0.8)
        wstaw(fx, sfx({"problem": "buzz", "ok": "ding", "hook": "boom", "cta": "trabka"}[rodz], rng), a, 0.9)
        if rodz == "ok":
            wstaw(fx, sfx("boom", rng), a + 0.02, 0.55)
        if sc["gra"] == "miasto" and i in (0, 1):
            wstaw(fx, sfx("syrena", rng), a, 1.0)
    if sc["gra"] == "fps":
        tt = 0.0
        while tt < koniec - 0.5:
            wstaw(fx, sfx("strzal", rng), tt + 0.02, 0.45); wstaw(fx, sfx("hit", rng), tt + 0.30, 0.8); tt += 0.5
    mus = muzyka(koniec, [150, 160, 145, 155][sc["id"] - 1], rng, sc["id"])
    # ducking muzyki pod głosem
    obw = np.convolve(np.abs(voice), np.ones(2205) / 2205, "same")
    duck = 1 - 0.55 * np.clip(obw * 8, 0, 1)
    mix = voice * 1.0 + fx * 0.8 + mus * 0.55 * duck
    mix = np.tanh(mix * 1.15) * 0.92
    sciezka = os.path.join(tmp, "mix.wav")
    with wave.open(sciezka, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())

    # --- obraz
    ob = przygotuj_obrazy()
    os.makedirs(WYJ, exist_ok=True)
    plik = os.path.join(WYJ, sc["tytul"] + ".mp4")
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", sciezka, "-c:v", "libx264", "-preset", "veryfast" if szybko else "medium",
                           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                           "-movflags", "+faststart", plik], stdin=subprocess.PIPE)
    palety = [((255, 40, 120), (255, 200, 0)), ((0, 200, 255), (120, 0, 255)), ((255, 90, 0), (255, 230, 0)),
              ((40, 220, 120), (0, 120, 255)), ((255, 0, 60), (40, 0, 120)), ((250, 250, 0), (255, 60, 200))]
    gra = GRY[sc["gra"]]
    nklatek = int(koniec * FPS)
    # tło 3D: scena three.js nagrana w przeglądarce (gry/scena.html); płaskie rysunki tylko awaryjnie
    czytnik = None
    if not plaskie:
        import json
        kill = [dict(t=round(czasy[i][0], 2), tekst=f"TY → {l[0].split('❌')[0].strip()[:24]}")
                for i, l in enumerate(sc["linie"]) if l[3] == "problem"]
        kp = os.path.join(tmp, "kill.json"); json.dump(kill, open(kp, "w"), ensure_ascii=False)
        klip = os.path.join(tmp, "gra.mp4")
        subprocess.run(["node", os.path.join(TU, "gry", "render.js"), sc["gra"], str(koniec + 0.2), klip, str(dni), kp], check=True)
        czytnik = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", klip, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    rozm_dol = W * (H - SPLIT) * 3
    naklejki = ["🔥", "💯", "😳", "🤯", "⚡", "💥", "👵", "👴", "🎁", "❤️", "🚨", "😂", "🗿", "✨"]
    killfeed_teksty = []
    for fi in range(nklatek):
        t = fi / FPS
        li = 0
        for i, (a, b) in enumerate(czasy):
            if t >= a - 0.02:
                li = i
        a, b = czasy[li]
        napis, _, obr, rodz = sc["linie"][li]
        lt = max(0.0, t - a)
        postep = min(1, lt / max(0.4, (b - a) * 0.8))
        if t < czasy[0][0]:
            postep = 0
        # wstrząs na starcie każdej linii
        shake = max(0, 1 - lt / 0.25) * (28 if rodz in ("hook", "cta", "problem") else 16)
        sx, sy = random.uniform(-shake, shake), random.uniform(-shake, shake)

        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        d = ImageDraw.Draw(img, "RGBA")
        # --- góra: promienie w kolorach zmieniających się co linię
        c1, c2 = palety[(li + sc["id"]) % len(palety)]
        if rodz == "problem":
            c1, c2 = (200, 0, 20), (40, 0, 0)
        d.rectangle((0, 0, W, SPLIT), fill=c2)
        cx, cy = W / 2, SPLIT * 0.52
        rot = t * (60 if rodz != "problem" else -120)
        for k in range(16):
            a1 = math.radians(rot + k * 22.5); a2 = math.radians(rot + k * 22.5 + 11)
            d.polygon([(cx, cy), (cx + 2000 * math.cos(a1), cy + 2000 * math.sin(a1)), (cx + 2000 * math.cos(a2), cy + 2000 * math.sin(a2))], fill=c1)
        # produkt / problem
        im = ob[obr]
        wej = ease_out_back(lt / 0.35)
        puls = 1 + 0.04 * math.sin(t * 2 * math.pi * 2.5)
        maksw = 900 if obr in ob and im.width > im.height else 640
        sk = maksw / im.width * wej * puls
        if im.height * sk > 700:
            sk = 700 / im.height * wej * puls
        if sk > 0.02:
            kat = 6 * math.sin(t * 3) + (random.uniform(-8, 8) if rodz == "problem" else 0)
            im2 = im.resize((max(1, int(im.width * sk)), max(1, int(im.height * sk))), Image.BILINEAR).rotate(kat, expand=True, resample=Image.BILINEAR)
            cien = Image.new("RGBA", im2.size, (0, 0, 0, 0)); cien.putalpha(im2.getchannel("A").point(lambda v: v * 0.5))
            img.alpha_composite(cien, (int(cx - im2.width / 2 + 20 + sx), int(cy - im2.height / 2 + 30 + sy)))
            img.alpha_composite(im2, (int(cx - im2.width / 2 + sx), int(cy - im2.height / 2 + sy)))
        if rodz == "problem" and lt > 0.15:
            r = 300 * min(1, (lt - 0.15) / 0.15)
            d.line((cx - r, cy - r, cx + r, cy + r), fill=(255, 0, 0), width=40); d.line((cx + r, cy - r, cx - r, cy + r), fill=(255, 0, 0), width=40)
        if rodz == "ok" and lt > 0.2:
            em = emoji_img("✅", int(200 * ease_out_back((lt - 0.2) / 0.3)) or 1)
            img.alpha_composite(em, (W - em.width - 50, SPLIT - em.height - 160))
        # --- dół: rozgrywka
        if czytnik:
            dane = czytnik.stdout.read(rozm_dol)
            dol = Image.frombytes("RGB", (W, H - SPLIT), dane).convert("RGBA") if len(dane) == rozm_dol else dol
        else:
            dol = Image.new("RGBA", (W, H - SPLIT), (0, 0, 0, 255))
            dd = ImageDraw.Draw(dol, "RGBA")
            if sc["gra"] == "fps":
                if rodz == "problem" and (not killfeed_teksty or killfeed_teksty[-1][0] != li):
                    killfeed_teksty.append((li, f"TY → {napis.split('❌')[0].strip()[:22]}"))
            gra(dd, 0, 0, W, H - SPLIT, t, sc["id"] * 31, dict(dni=dni, killfeed=[k for _, k in killfeed_teksty]))
        img.alpha_composite(dol, (0, SPLIT))
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle((0, SPLIT - 8, W, SPLIT + 8), fill=(255, 255, 255))
        # --- pasek odliczania na górze
        pas = f"⏳ {dni} {dni_slowo(dni).upper()} DO DNIA BABCI I DZIADKA"
        mig = int(t * 4) % 2 == 0
        d.rounded_rectangle((40, 70, W - 40, 170), 30, fill=(255, 230, 0) if mig else (255, 255, 255), outline=(0, 0, 0), width=6)
        ft = font(FONT_BLACK, 46)
        tok = pas[2:]
        tw = ft.getlength(tok) + 70
        x0 = W / 2 - tw / 2
        img.alpha_composite(emoji_img("⏳", 56), (int(x0), 92))
        d.text((x0 + 70, 94), tok, font=ft, fill=(220, 0, 40))
        # pasek postępu
        d.rectangle((0, 0, W * t / koniec, 16), fill=(255, 40, 80))
        # --- naklejki co 0.6 s
        for k in range(3):
            nt = t - (int(t / 0.6) - k) * 0.6
            ni = int(t / 0.6) - k
            if ni < 0 or nt > 1.2:
                continue
            rr = random.Random(ni * 77 + sc["id"])
            em = emoji_img(rr.choice(naklejki), int(150 * ease_out_back(nt / 0.25)) or 1)
            ex = rr.choice([rr.uniform(10, 220), rr.uniform(W - 370, W - 160)])
            ey = rr.uniform(220, SPLIT - 300) - nt * 120
            img.alpha_composite(em, (int(ex), int(ey)))
        # --- napis na łączeniu
        akcent = (255, 230, 0) if rodz != "problem" else (255, 80, 80)
        if rodz == "ok":
            akcent = (60, 255, 120)
        if t >= czasy[0][0] - 0.05:
            rysuj_napis(img, napis, SPLIT + 10, postep, t, akcent)
        # --- końcówka: wielkie ZEANO.SHOP
        if rodz == "cta":
            k = ease_out_back(lt / 0.4)
            fcta = font(FONT_BLACK, max(10, int(150 * k)))
            tekst = "ZEANO.SHOP"
            tw = fcta.getlength(tekst)
            yy = SPLIT - 330
            d.rounded_rectangle((W / 2 - tw / 2 - 40, yy - 20, W / 2 + tw / 2 + 40, yy + 190 * k), 40, fill=(0, 0, 0, 220))
            d.text((W / 2 - tw / 2 + sx, yy + sy), tekst, font=fcta, fill=(255, 230, 0) if mig else (60, 255, 120), stroke_width=8, stroke_fill=(0, 0, 0))
        # błysk przy zmianie linii
        if lt < 0.08 and li > 0:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(170 * (1 - lt / 0.08)))))
        # zoom punch
        z = 1 + 0.06 * max(0, 1 - lt / 0.2)
        if z > 1.001:
            cw, ch = int(W / z), int(H / z)
            img = img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
        ff.stdin.write(img.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    return plik, koniec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dni", type=int, default=30, help="ile dni zostało do Dnia Babci (21 stycznia)")
    ap.add_argument("--tylko", default="", help="np. 1,3")
    ap.add_argument("--szybko", action="store_true")
    ap.add_argument("--plaskie", action="store_true", help="płaskie tła 2D zamiast scen 3D (bez przeglądarki)")
    ap.add_argument("--glos", choices=["darkman", "gosia", "mc_speech"], help="jeden lektor do wszystkich filmów")
    a = ap.parse_args()
    sc = scenariusze(a.dni)
    if a.tylko:
        wyb = {int(x) for x in a.tylko.split(",")}
        sc = [s for s in sc if s["id"] in wyb]
    if a.glos:
        for s in sc:
            s["glos"] = a.glos
    with Pool(min(4, len(sc))) as p:
        for plik, dl in p.imap_unordered(zrob_film, [(s, a.dni, a.szybko, a.plaskie) for s in sc]):
            print(f"{plik}  ({dl:.1f} s)")


if __name__ == "__main__":
    main()
