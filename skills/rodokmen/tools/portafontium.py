#!/usr/bin/env python3
"""Matriky a sčítání lidu SOA Plzeň na portálu Porta fontium (portafontium.eu) bez prohlížeče.

Použití (z kořene projektu `python3 -I tools/portafontium.py …`, na Windows `python -I -X utf8 tools/portafontium.py …`):
  portafontium.py fara <fara>                -> knihy fary: kniha | obce | roky a druhy (* N, oo O, + Z, i index) | popis
                                                <fara> = část adresy římskokatolické fary, např. „dolni-bela“
                                                (https://www.portafontium.eu/contents/register/soap-pn/cirkev-rimskokatolicka/dolni-bela);
                                                jiná skupina matrik se skupinou před lomítkem: „okresni-urad/domazlice“
                                                (okresní civilní matriky), „standesamt/okres-cheb/cheb“, „cirkev-evangelicka/as“
  portafontium.py obec <obec>                -> knihy s obcí v popisu, seskupené podle fary (i historické názvy obce;
                                                stejnojmenné obce jiných far vyřaď podle sloupce obcí)
  portafontium.py scitani                    -> sčítání lidu: soudní okresy | roky
  portafontium.py scitani <archiv>/<rok>/<okres>   -> obce okresu: id | obec | počet domů   (např. soap-do/1921/okres-domazlice)
  portafontium.py scitani "<obec>" [rok]     -> obec ve všech okresech daného roku (výchozí 1921; i německý název)
  portafontium.py domy <id>                  -> domy obce (číslo domu → id) a tentýž dům v jiných letech sčítání
  portafontium.py info <kniha>               -> popis knihy (signatura, druh, text desky…) a počet snímků
                                                <kniha> = část adresy knihy, např. „dolni-bela-17“ (i klíč svazku „pf_dolni-bela-17“), nebo id domu ze sčítání
  portafontium.py snimek <kniha> <snímek> <vystup.jpg> [nahled] [x0,y0,x1,y1]
                                             -> snímek v plném rozlišení (IIIF, jeden požadavek); „nahled“ = 1/4;
                                                x0,y0,x1,y1 = jen výřez (zlomky 0..1)
  portafontium.py link <kniha> <snímek>      -> trvalý odkaz na snímek (pole „odkaz“ v zaznamy.json)
  portafontium.py svazek <kniha>             -> zapíše svazek do data/svazky.json (klíč pf_<kniha>)
Snímek = pořadové číslo náhledu v prohlížeči portálu (1, 2, 3…). Stránky se ukládají do pracovni/.cache_pf/.
Ber ohled na server: stahuj jen snímky, které čteš.
"""
import html, http.client, json, os, re, ssl, sys, textwrap, time, unicodedata, urllib.error, urllib.parse, urllib.request
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):   # nápověda místo pádu
    sys.exit(__doc__.strip())
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
import cache  # noqa: E402 – sdílená mezipaměť obrázků (tools/cache.py): výřez a náhled z uloženého snímku
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

BASE = "https://www.portafontium.eu"
ARCHIV = "soap-pn"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "pracovni", ".cache_pf")
UA = {"User-Agent": "Mozilla/5.0 (rodokmen)"}   # bez prohlížečového User-Agentu portál vrací 403
PAUZA = 0.5   # s před každým požadavkem – ohled na server i při volání ve smyčce

# Server portálu posílá jen svůj certifikát bez mezilehlého (prohlížeče a curl si ho dohledají, Python ne →
# CERTIFICATE_VERIFY_FAILED). Mezilehlý certifikát GEANT TLS RSA 1 (vydal HARICA TLS RSA Root CA 2021, platí do 2039,
# SHA-256 5B:67:8D:C4:…:A5:FB:8C:79, z http://crt.harica.gr/HARICA-GEANT-TLS-R1.cer) přidáme jen jako článek řetězce:
# bez PARTIAL_CHAIN se z něj kotva důvěry nestane, ověření pořád musí skončit u systémového kořenového certifikátu.
GEANT_TLS_RSA_1 = """
-----BEGIN CERTIFICATE-----
MIIGBTCCA+2gAwIBAgIQFNV782kiKCGaVWf6kWUbIjANBgkqhkiG9w0BAQsFADBs
MQswCQYDVQQGEwJHUjE3MDUGA1UECgwuSGVsbGVuaWMgQWNhZGVtaWMgYW5kIFJl
c2VhcmNoIEluc3RpdHV0aW9ucyBDQTEkMCIGA1UEAwwbSEFSSUNBIFRMUyBSU0Eg
Um9vdCBDQSAyMDIxMB4XDTI1MDEwMzExMTUwMFoXDTM5MTIzMTExMTQ1OVowYDEL
MAkGA1UEBhMCR1IxNzA1BgNVBAoMLkhlbGxlbmljIEFjYWRlbWljIGFuZCBSZXNl
YXJjaCBJbnN0aXR1dGlvbnMgQ0ExGDAWBgNVBAMMD0dFQU5UIFRMUyBSU0EgMTCC
AaIwDQYJKoZIhvcNAQEBBQADggGPADCCAYoCggGBAKEEaZSzEzznAPk8IEa17GSG
yJzPTj4cwRY7/vcq2BPT5+IRGxQtaCdgLXIEl2cdPdIkj2eyakFmgMjAtyeju8V8
dRayQCD/bWjJ7thDlowgLljQaXirxnYbT8bzRHAhCZqBakYgi5KWw9dANLyDHGpX
UdY259ab0lWEaFE5Uu6IzQSMJOAy4l/Twym8GUiy0qMDEBFSlm31C9BXpdHKKAlh
vIjMiKoDeTWl5vZaLB2MMRGY1yW2ftPgIP0/MkX1uFITlvHmmMTngxplH1nybEIJ
FiwHg1KiLk1TprcZgeO2gxE5Lz3wTFWrsUlAzrh5xWmscWkjNi/4BpeuiT5+NExF
czboLnXOfjuci/7bsnPi1/aZN/iKNbJRnngFoLaKVMmqCS7Xo34f+BITatryQZFE
u2oDKExQGlxDBCfYMLgLucX/onpLzUSgeQITNLx6i5tGGbUYH+9Dy3GI66L/5tPj
qzlOsydki8ZYGE5SBJeWCZ2IrhUe0WzZ2b6Zhk6JAQIDAQABo4IBLTCCASkwEgYD
VR0TAQH/BAgwBgEB/wIBADAfBgNVHSMEGDAWgBQKSCOmYKSSCjPqk1vFV+olTb0S
7jBNBggrBgEFBQcBAQRBMD8wPQYIKwYBBQUHMAKGMWh0dHA6Ly9jcnQuaGFyaWNh
LmdyL0hBUklDQS1UTFMtUm9vdC0yMDIxLVJTQS5jZXIwEQYDVR0gBAowCDAGBgRV
HSAAMB0GA1UdJQQWMBQGCCsGAQUFBwMCBggrBgEFBQcDATBCBgNVHR8EOzA5MDeg
NaAzhjFodHRwOi8vY3JsLmhhcmljYS5nci9IQVJJQ0EtVExTLVJvb3QtMjAyMS1S
U0EuY3JsMB0GA1UdDgQWBBSGAXI/jKlw4jEGUxbOAV9becg8OzAOBgNVHQ8BAf8E
BAMCAYYwDQYJKoZIhvcNAQELBQADggIBABkssjQzYrOo4GMsKegaChP16yNe6Sck
cWBymM455R2rMeuQ3zlxUNOEt+KUfgueOA2urp4j6TlPbs/XxpwuN3I1f09Luk5b
+ZgRXM7obE6ZLTerVQWKoTShyl34R2XlK8pEy7+67Ht4lcJzt+K6K5gEuoPSGQDP
ef+fUfmXrFcgBMcMbtfDb9dubFKNZZxo5nAXiqhFMOIyByag3H+tOTuH8zuId9pH
RDsUpAIHJ9/W2WBfLcKav7IKRlNBRD/sPBy903J9WHPKwl8kQSDA+aa7XCYk7bJt
Eyf+7GM9F5cZ7+YyknXqnv/rtQEkTKZdQo5Us18VFe9qqj94tXbLdk7PejJYNB4O
Zlli44Ld7rtqfFlUych7gIxFOmiyxMQQYrYmUi+74lEZvfoNhuref0CupuKpz6O3
dLv6kO9T10uNdDBoBQTkge3UzHafTIe3R2o3ujXKUGPwyc9m7/FETyKLUCwSU/5O
AVOeBCU8QtkKKjM8AmbpKpe3pHWcyq3R7B3LmIALkMPTydyDfxen65IDqREbVq8N
xjhkJThUz40JqOlN6uqKqeDISj/IoucYwsqW24AlO7ZzNmohQmMi8ep23H4hBSh0
GBTe2XvkuzaNf92syK8l2HzO+13GLCjzYLTPvXTO9UpK8DGyfGZOuamuwbAnbNpE
3RfjV9IaUQGJ
-----END CERTIFICATE-----
"""
SSL_CTX = ssl.create_default_context()
SSL_CTX.verify_flags &= ~getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0)
SSL_CTX.load_verify_locations(cadata=GEANT_TLS_RSA_1)


def get(url, binary=False):
    url = url if url.startswith("http") else BASE + url
    err = None
    wait = 0
    for attempt in range(4):
        time.sleep(wait or PAUZA)
        wait = 2 * (attempt + 1)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120, context=SSL_CTX) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                sys.exit(f"Porta fontium: stránka nenalezena (404): {url}")
            if e.code == 429:   # moc požadavků – počkat (podle Retry-After) a zkusit znovu
                ra = e.headers.get("Retry-After", "")
                wait = min(int(ra), 120) if ra.isdigit() else 30 * (attempt + 1)
                err = e
                continue
            if e.code < 500:   # 4xx se opakováním nespraví
                sys.exit(f"Porta fontium odmítl požadavek ({e.code}): {url}")
            err = e
        except (OSError, http.client.HTTPException) as e:   # i useknutý přenos (IncompleteRead)
            err = e
    sys.exit(f"Porta fontium neodpovídá ({err}): {url}")


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")).strip()


def kniha_page(kniha):
    kniha = kniha.strip("/").split("/")[-1]
    if kniha.startswith("pf_"):   # klíč svazku z data/svazky.json (pf_<kniha>) – kniha je za předponou
        kniha = kniha[3:]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, kniha + ".html")
    if os.path.exists(path):
        return kniha, open(path, encoding="utf-8").read()
    # číslo = stránka prohlížeče (dům ze sčítání, id vypíše „scitani“ / „domy“), jinak adresa knihy matriky
    page = get(f"/iipimage/{kniha}" if kniha.isdigit() else f"/register/{ARCHIV}/{kniha}")
    if "data-iip-path" in page:   # kešuj jen opravdovou stránku knihy se snímky
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
    return kniha, page


def navi(page):
    """Navigace na stránce domu ze sčítání: [(číslo domu, id)], [(rok, id)]; zobrazený dům a rok mají id None."""
    m = re.search(r'field-name-field-navi.*?<div class="field-item[^"]*">(.*?)</div>', page, re.S)
    if not m:
        return [], []
    items = [(text(a or b), id_ or None) for id_, a, b in
             re.findall(r'<a href="/iipimage/(\d+)">(.*?)</a>|<big>(.*?)</big>', m.group(1), re.S)]
    domy = [(x[4:] if x.startswith("Nr. ") else x, i) for x, i in items if not re.fullmatch(r"1[89]\d\d", x)]
    roky = [(x, i) for x, i in items if re.fullmatch(r"1[89]\d\d", x)]
    return domy, roky


def info(kniha):
    kniha, page = kniha_page(kniha)
    fields, popis = {}, page
    if kniha.isdigit():   # dům ze sčítání: archiv, fond a karton jsou až na stránce popisu domu
        m = re.search(r'<h1 class="title"[^>]*>(.*?)</h1>', page, re.S)
        if m:
            fields["Název"] = re.sub(r",\s*Nr\.\s*\S+$", "", text(m.group(1))).replace("Census", "Sčítání lidu", 1)
        dum = [x for x, i in navi(page)[0] if i is None]
        if dum:
            fields["Číslo domu"] = dum[0]
        m = re.search(r'<article about="(/census/[^"]+)"', page)   # popis domu (u prvního domu stránka obce)
        popis = cached(m.group(1), f"census_dum_{kniha}.html") if m else ""
    for m in re.finditer(r'<div class="field-label">(.*?)</div>\s*<div class="field-items">(.*?)</div>\s*</div>', popis, re.S):
        lab, val = text(m.group(1)).rstrip(":"), text(m.group(2))
        if val and lab not in fields:
            fields[lab] = val
    scans = re.findall(r'data-iip-path="([^"]+)"', page)
    # odkaz patří ke snímku, jehož náhled obaluje (<a href="/iipimage/…"><img data-iip-path="…">) – ne podle pořadí,
    # jinak by jiný odkaz na stránce posunul párování a citace by vedla na vedlejší snímek
    pary = dict((s, a) for a, s in re.findall(
        r'<a\s[^>]*?href="(/iipimage/\d+/[^"]+)"[^>]*>\s*<img\s[^>]*?data-iip-path="([^"]+)"', page))
    links = [pary.get(s, "") for s in scans]
    return kniha, fields, scans, links


def scan(kniha, n):
    kniha, fields, scans, links = info(kniha)
    if not str(n).isdigit():
        sys.exit(f"číslo snímku musí být celé číslo od 1 (zadáno „{n}“)")
    n = int(n)
    if not 1 <= n <= len(scans):
        sys.exit(f"{kniha}: snímek {n} neexistuje (kniha má {len(scans)} snímků)")
    path, link = scans[n - 1], links[n - 1]
    stem = os.path.splitext(os.path.basename(path))[0]
    if not link or link.rsplit("/", 1)[-1] != stem:   # odkaz musí nést stejné jméno souboru jako snímek
        sys.exit(f"{kniha}: k snímku {n} ({stem}) se nepodařilo najít jeho odkaz – portál asi změnil stránku. "
                 "Odkaz neuváděj, nahlas to (poznamky_pro_skill.md).")
    return kniha, fields, path, link


def snimek(kniha, n, out, nahled=False, crop=None):
    kniha, _, path, link = scan(kniha, n)
    if crop:
        x0, y0, x1, y1 = crop
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            sys.exit("výřez x0,y0,x1,y1 musí být zlomky 0–1 a x0 < x1, y0 < y1")
    iiif = f"/fcgi-bin/iipsrv.fcgi?IIIF={urllib.parse.quote(path)}"
    # celý snímek je po prvním stažení ve sdílené mezipaměti (brzda slusne.py, tools/cache.py) – výřez a náhled z něj
    ulozeny = cache.najdi_url(BASE + iiif + "/full/full/0/default.jpg") if (crop or nahled) else None
    if ulozeny and cache.odvod(ulozeny, out, crop, 4 if nahled else 1):
        print("z mezipaměti, bez stahování:", ulozeny)
    else:
        region = "full" if not crop else "pct:" + ",".join(
            f"{v * 100:.3f}" for v in (crop[0], crop[1], crop[2] - crop[0], crop[3] - crop[1]))
        data = get(f"{iiif}/{region}/{'pct:25' if nahled else 'full'}/0/default.jpg", binary=True)
        if not data.startswith(b"\xff\xd8"):
            sys.exit("Porta fontium nevrátil obrázek JPEG (zkus to později)")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "wb") as f:
            f.write(data)
    print(out, f"{os.path.getsize(out) // 1024} kB", "odkaz:", BASE + link)


def ascii_slug(s):
    """„Dolní Bělá“ → „dolni-bela“ (adresy na portálu jsou bez diakritiky)."""
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace(" ", "-")


def fara(slug):
    slug = slug.strip("/").split(f"/contents/register/{ARCHIV}/")[-1]
    skupina, _, slug = slug.rpartition("/")   # „okresni-urad/domazlice“, „standesamt/okres-cheb/cheb“
    skupina, slug = skupina or "cirkev-rimskokatolicka", ascii_slug(slug)
    if skupina != "cirkev-rimskokatolicka":   # adresy mají příponu skupiny („domazlice-okresni-urad“, „as-evangelicka“)
        mozne = list(dict.fromkeys(re.findall(rf'href="/contents/register/{ARCHIV}/{skupina}/([^"?/]+)"',
                                              get(f"/contents/register/{ARCHIV}/{skupina}"))))
        shoda = [s for s in mozne if s == slug] or [s for s in mozne if s.startswith(slug + "-")]
        if len(shoda) != 1:
            sys.exit(f"„{slug}“ ve skupině {skupina} " + ("není jednoznačné" if shoda else "nenalezeno")
                     + ": " + ", ".join(shoda or mozne))
        slug = shoda[0]
    url = f"/contents/register/{ARCHIV}/{skupina}/{slug}"
    out, n = [], 0
    while True:   # seznam knih je po 40 na stránku
        page = get(url + (f"?page={n}" if n else ""))
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
            m = re.search(r'href="/register/[^/]+/([^"]+)"[^>]*>([^<]+)</a>', row)
            if not m:
                continue
            cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            out.append((m.group(1), [c for c in cells if c and c != ">"]))
        n += 1
        if f'{slug}?page={n}"' not in page:
            return out


def cached(url, name):
    """Stránka sčítání z keše (přehledy okresů se nemění; při potížích smaž pracovni/.cache_pf/census*)."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    page = get(url)
    if "/census/" in page:   # kešuj jen opravdovou stránku sčítání
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
    return page


def okresy():
    """[(soudní okres, {rok: „archiv/rok/okres“})] z přehledu sčítání lidu."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", cached("/contents/census", "census.html"), re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        cesty = re.findall(r'href="/census/([^/"]+/(\d{4})/[^/"]+)"', row)
        if cells and cesty:
            out.append((text(cells[0]), {rok: c for c, rok in cesty}))
    return out


def obce(cesta):
    """[(id prvního domu, obec, počet domů)] soudního okresu; cesta = archiv/rok/okres."""
    page = cached(f"/census/{cesta}", "census_" + cesta.replace("/", "_") + ".html")
    return [(i, text(t), int(n)) for i, t, n in
            re.findall(r'<a href="/iipimage/(\d+)" title="([^"]+)">[^<]*</a>\s*\((\d+)\s+d', page)]


def scitani(a):
    if not a:
        for nazev, roky in okresy():
            vzory = sorted({re.sub(r"/\d{4}/", "/<rok>/", c) for c in roky.values()})
            print(nazev, "|", " ".join(sorted(roky)), "|", ", ".join(vzory))
        return
    if re.fullmatch(r"[\w-]+/\d{4}/[\w-]+", a[0]):
        seznam = obce(a[0])
        if not seznam:
            sys.exit(f"Okres „{a[0]}“ nemá ve sčítání žádné obce – cestu vezmi z výpisu „scitani“.")
        for i, obec, n in seznam:
            print(i, "|", obec, "|", n, "domů")
        return
    rok = a[1] if len(a) > 1 else "1921"
    hledam, nalez = ascii_slug(a[0]), 0
    for _, roky in okresy():
        if rok in roky:
            for i, obec, n in obce(roky[rok]):
                if hledam in ascii_slug(obec):
                    print(i, "|", obec, "|", n, "domů |", roky[rok])
                    nalez += 1
    if not nalez:
        sys.exit(f"Obec „{a[0]}“ ve sčítání {rok} nenalezena. Zkus jiný rok, německý název, sousední obec "
                 "nebo seznam okresů („scitani“) – sčítání je online jen pro okresy v seznamu.")


def domy(id_):
    if not id_.isdigit():
        sys.exit("domy: zadej číselné id domu (z výpisu „scitani“)")
    kniha, page = kniha_page(id_)
    d, r = navi(page)
    if not d:
        sys.exit(f"{id_} není dům ze sčítání lidu (id vypíše „scitani“)")
    print(info(id_)[1].get("Název", ""))
    print("domy (číslo:id):")
    print(textwrap.fill("  ".join(f"{x}:{i or kniha}" for x, i in d), 110, initial_indent="  ", subsequent_indent="  "))
    print("tentýž dům v jiných letech (rok:id):", "  ".join(f"{x}:{i or kniha}" for x, i in r))


def obec(nazev):
    """Knihy, v jejichž popisu je obec (i historické a podobné názvy) – vyhledávání matrik portálu podle místa."""
    url = "/searching/register?search_api_views_fulltext_1=" + urllib.parse.quote(nazev.strip())
    out, n = [], 0
    while True:   # výsledky po 40 na stránku
        page = get(url + (f"&page={n}" if n else ""))
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
            m = re.search(r'href="/register/[^/]+/([^"]+)"', row)
            if not m:
                continue
            cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            out.append((m.group(1), [c for c in cells if c and c != ">"]))
        n += 1
        if not re.search(rf"[?&](?:amp;)?page={n}\b", page) or n > 50:
            return out


def _rok(s):
    m = re.search(r"\d{4}", s)
    return int(m.group()) if m else 9999


def vypis_obec(knihy):
    """Knihy seskupené podle fary (nebo úřadu), fary i knihy podle začátku let – přechod obce mezi farami je vidět."""
    skupiny = {}
    for k, c in knihy:   # c = archiv | název knihy | obce | roky a druhy | popis
        nazev = re.sub(r"\s+\S*\d+\w*$", "", c[1]) if len(c) > 1 else k
        skupiny.setdefault((nazev, re.sub(r"-\d+\w*$", "", k)), []).append((k, c[2:]))
    for (nazev, slug), kn in sorted(skupiny.items(), key=lambda g: min(_rok(" ".join(c)) for _, c in g[1])):
        print(f"{nazev} (fara {slug})")
        for k, c in sorted(kn, key=lambda x: _rok(x[1][1] if len(x[1]) > 1 else "")):
            print(" ", k, "|", " | ".join(zkrat(x, 160) for x in c))
        print()
    print("Pozor: portál hledá i historické a podobné názvy – podle sloupce obcí vyřaď stejnojmenné obce jiných far.\n"
          "Obec mohla v různých letech patřit k různým farám (viz roky); knihy okresních úřadů jsou civilní matriky.")


def zkrat(s, n=300):
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


def svazek(kniha):
    kniha, fields, scans, _ = info(kniha)
    path = os.path.join(ROOT, "data", "svazky.json")
    d = json.load(open(path, encoding="utf-8-sig")) if os.path.exists(path) else {}
    if kniha.isdigit():   # dům ze sčítání lidu
        fond = ", ".join(x for x in (fields.get("Značka fondu"), fields.get("Karton") and "karton " + fields["Karton"]) if x)
        zaznam = {"archiv": fields.get("Archiv", "SOA Plzeň"), "portal": "Porta fontium",
                  "svazek": f"{fields.get('Název', 'Sčítání lidu')}, čp. {fields.get('Číslo domu', '?')}"
                            + (f" – {fond}" if fond else ""),
                  "popis": fields.get("Místo", ""), "snimku": len(scans), "url": f"{BASE}/iipimage/{kniha}"}
    else:
        sig = fields.get("Signatura", kniha)
        popis = "; ".join(x for x in (fields.get("Místo", ""), fields.get("Text desky", "")) if x)
        zaznam = {"archiv": "SOA Plzeň – Sbírka matrik západních Čech", "portal": "Porta fontium",
                  "svazek": f"{sig}, {fields.get('Typ', '')}".strip(", "), "popis": popis[:300],
                  "snimku": len(scans), "url": f"{BASE}/register/{ARCHIV}/{kniha}"}
    d[f"pf_{kniha}"] = {**d.get(f"pf_{kniha}", {}), **zaznam}   # ruční pole (orientace) zůstanou
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print(f"pf_{kniha} ->", d[f"pf_{kniha}"]["svazek"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "fara" and len(a) > 1:
        knihy = fara(a[1])
        if not knihy:
            sys.exit(f"Fara „{a[1]}“ nenalezena nebo nemá knihy – zkontroluj část adresy "
                     f"(např. dolni-bela, okresni-urad/domazlice). Stejnojmenné fary mají příponu okresu "
                     f"(plana-ps, radnice-ro): správnou adresu ukáže portafontium.py obec \"{a[1]}\".")
        for k, c in knihy:
            print(k, "|", " | ".join(zkrat(x) for x in c[1:]))
    elif a[0] == "obec" and len(a) > 1:
        knihy = obec(" ".join(a[1:]))
        if not knihy:
            sys.exit(f"Obec „{' '.join(a[1:])}“ v popisu knih nenalezena – zkus jiný tvar názvu (Stajanovice × "
                     "Stojanovice, německý název) nebo sousední obec.")
        vypis_obec(knihy)
    elif a[0] == "info" and len(a) > 1:
        k, f, s, _ = info(a[1])
        for lab, val in f.items():
            print(f"{lab}: {val}")
        print("snímků:", len(s))
    elif a[0] == "snimek" and len(a) > 3:
        rest = a[4:]
        crop = None
        for x in rest:
            if "," in x:
                try:
                    crop = tuple(float(v) for v in x.split(","))
                except ValueError:
                    crop = ()
                if len(crop) != 4:   # špatný výřez nesmí potichu stáhnout celou stránku
                    sys.exit(f"výřez „{x}“ zadej jako čtyři čísla x0,y0,x1,y1 (zlomky 0–1)")
        snimek(a[1], a[2], a[3], "nahled" in rest, crop)
    elif a[0] == "link" and len(a) > 2:
        print(BASE + scan(a[1], a[2])[3])
    elif a[0] == "svazek" and len(a) > 1:
        svazek(a[1])
    elif a[0] == "scitani":
        scitani(a[1:])
    elif a[0] == "domy" and len(a) > 1:
        domy(a[1])
    else:
        sys.exit(__doc__)
