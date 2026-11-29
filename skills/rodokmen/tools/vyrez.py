#!/usr/bin/env python3
"""Výřez zápisu ze staženého snímku stránky (z jakéhokoli portálu).

Použití:
  vyrez.py <snimek.jpg> <klic> [x0,y0,x1,y1] [--hlavicka y0,y1] [--ramecek x0,y0,x1,y1] [--nahled <soubor.jpg>] [--kontrast]
      x0..y1 = oblast zápisu jako zlomky šířky a výšky stránky (0..1); bez nich se bere celá stránka.
      Uloží zdroje/<klic>.jpg (plné rozlišení) a vyrezy/<klic>.jpg (zmenšeno na max. 1800 px pro web).
      --hlavicka y0,y1 = pás hlavičky sloupců (zlomky výšky stránky, šířka jako u zápisu); připojí se nad zápis.
      --ramecek = čtené místo jako zlomky 0..1 ZÁPISU (bez hlavičky); vypíše příkaz ramecek.py se souřadnicemi
                  přepočtenými na celý výřez. Bez --ramecek vypíše rámeček přes celý zápis.
      --nahled <soubor> = jen kontrolní obrázek (max. 1800 px, s rámečkem) do zadaného souboru;
                  zdroje/ ani vyrezy/ nemění (pro pomocníka, který píše jen do pracovni/).
      --kontrast = vybledlý zápis: šedá škála, papír vybělit a písmo ztmavit (obojí ve zdroje/ i vyrezy/).

Výřez zápisu = jen řádek zápisu i s okrajovými poznámkami a podpisy; hlavičku sloupců, je-li na stránce jinde,
připoj přes --hlavicka. Potřebuje ImageMagick (příkaz `magick`).
"""
import glob, os, shutil, subprocess, sys
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Vybledlé snímky: nejsvětlejších 35 % pixelů (papír) do bílé, nejtmavší 2 % do černé. Řídí se rozložením jasu,
# takže funguje i vedle tmavých předtištěných linek (pevné -level by tam písmo skoro nezměnilo).
KONTRAST = ["-colorspace", "Gray", "-contrast-stretch", "2%x35%"]


def magick():
    """Cesta k ImageMagicku; když chybí, skončí hned (před stahováním) srozumitelnou hláškou."""
    m = (shutil.which("magick") or next(iter(sorted(glob.glob(r"C:\Program Files\ImageMagick*\magick.exe"))), None)
         or (os.name != "nt" and shutil.which("convert")))   # ImageMagick 6 bez magick; na Windows je convert.exe jiný program
    if not m:
        sys.exit("Chybí ImageMagick (příkaz magick). Nainstaluj ho (macOS: brew install imagemagick, "
                 "Windows: winget install ImageMagick.ImageMagick a restart Claude Code / Codexu / OMP) a spusť nástroj znovu.")
    return m


def zlomky(s, n=4):
    try:
        v = tuple(float(x) for x in s.split(","))
    except ValueError:
        v = ()
    if len(v) != n or not all(0 <= x <= 1 for x in v) or any(v[i] >= v[i + n // 2] for i in range(n // 2)):
        sys.exit(f"„{s}“ musí být {n} zlomky 0..1 (" + ("x0,y0,x1,y1, x0 < x1, y0 < y1" if n == 4 else "y0,y1, y0 < y1")
                 + "), ne pixely – např. 0.1,0.25,0.9,0.6 = od 10 % do 90 % šířky a od 25 % do 60 % výšky.")
    return v


def main():
    kontrast, opts, args, a = False, {}, [], sys.argv[1:]
    while a:
        x = a.pop(0)
        if x == "--kontrast":
            kontrast = True
        elif x in ("--hlavicka", "--ramecek", "--nahled"):
            if not a:
                sys.exit(f"{x} potřebuje hodnotu.\n\n{__doc__}")
            opts[x] = a.pop(0)
        else:
            args.append(x)
    if len(args) < 2:
        sys.exit(__doc__)
    src, key = args[0], args[1]
    MAGICK = magick()
    full = os.path.join(ROOT, "zdroje", key + ".jpg")
    small = os.path.join(ROOT, "vyrezy", key + ".jpg")
    if os.path.abspath(src) in (os.path.abspath(full), os.path.abspath(small)):   # jinak by se vstup přepsal výřezem
        sys.exit(f"Vstup {src} je zároveň výstup výřezu – nástroj by ho přepsal a další oprava by ořezávala už "
                 "oříznutý obrázek. Výřez dělej ze snímku celé stránky (pracovni/…, nebo cache.py najdi <adresa>); "
                 "když máš jen tento soubor, zkopíruj ho nejdřív do pracovni/ a výřez udělej z kopie.")
    x0, y0, x1, y1 = zlomky(args[2]) if len(args) > 2 else (0, 0, 1, 1)
    w, h = (int(v) for v in subprocess.run([MAGICK, src + "[0]", "-auto-orient", "-format", "%w %h", "info:"],
                                            capture_output=True, text=True, check=True).stdout.split())
    px, pw = round(x0 * w), round((x1 - x0) * w)
    zapis_h = round((y1 - y0) * h)
    crop = lambda a_, b_: ["-crop", f"{pw}x{round((b_ - a_) * h)}+{px}+{round(a_ * h)}", "+repage"]
    # fotky z mobilu: otočit podle EXIF (EXIF i s GPS pak smaže +profile, barevný profil ICC zůstane)
    cmd = [MAGICK, src, "-auto-orient"]
    hl_h = 0
    if "--hlavicka" in opts:
        hy0, hy1 = zlomky(opts["--hlavicka"], 2)
        hl_h = round((hy1 - hy0) * h)
        cmd += ["(", "-clone", "0", *crop(hy0, hy1), ")", "(", "-clone", "0", *crop(y0, y1), ")", "-delete", "0", "-append"]
    elif len(args) > 2:
        cmd += crop(y0, y1)
    if kontrast:
        cmd += KONTRAST
    # rámeček: zlomky zápisu → zlomky celého výřezu (hlavička nahoře, stejná šířka)
    rx0, ry0, rx1, ry1 = zlomky(opts["--ramecek"]) if "--ramecek" in opts else (0, 0, 1, 1)
    vys = hl_h + zapis_h
    ram = (rx0, (hl_h + ry0 * zapis_h) / vys, rx1, (hl_h + ry1 * zapis_h) / vys)
    ram_s = ",".join(f"{v:.3f}" for v in ram)
    if "--nahled" in opts:
        out = opts["--nahled"]
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        sw = max(3, pw // 400)
        draw = f"rectangle {ram[0] * pw:.0f},{ram[1] * vys:.0f},{ram[2] * pw:.0f},{ram[3] * vys:.0f}"
        subprocess.run(cmd + ["-fill", "none", "-stroke", "#d7302a", "-strokewidth", str(sw), "-draw", draw,
                              "-resize", "1800x1800>", "+profile", "!icc,*", "-quality", "85", out], check=True)
        print("náhled:", out, "(zdroje/ a vyrezy/ beze změny)")
        return
    os.makedirs(os.path.dirname(full), exist_ok=True)
    os.makedirs(os.path.dirname(small), exist_ok=True)
    subprocess.run(cmd + ["+profile", "!icc,*", "+set", "comment", "-quality", "90", full], check=True)
    subprocess.run([MAGICK, full, "-resize", "1800x1800>", "-quality", "85", small], check=True)
    print("uloženo:", full, "a", small, "(zvýšený kontrast – poznamenej to v přepisu)" if kontrast else "")
    print(f"rámeček: python3 -I tools/ramecek.py {key} {ram_s}")


if __name__ == "__main__":
    main()
