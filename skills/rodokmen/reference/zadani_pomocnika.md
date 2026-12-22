# Zadání pro pomocníka (subagenta)

Pomocník nemá kontext projektu – zná jen svou roli a zadání. Stálá pravidla role jsou v `reference/pomocnici/<role>.md`
(`hledac`, `pripravovac`, `ctenar`, `rozhodce`, `analytik`); zadání nese jen to, co se mění. Šablona vznikla z kol,
kde obecné zadání (12 osob, obecná pravidla) končilo po 1–2 nálezech a pomocníka bylo nutné posílat „pokračuj“.

## Role místo skillu
Každé zadání začni řádkem:
`Přečti <SKILL_DIR>/reference/pomocnici/<role>.md a řiď se jím. Skill rodokmen nenačítej.`
Role má 1–3 tisíce znaků, celý skill desetkrát víc – a pomocník, který ho načte, ho nese v každém svém kroku.
Kde aplikace umí uložené definice pomocníků (OMP `.omp/agents/<role>.md`, Claude Code `.claude/agents/<role>.md`),
nabídni uživateli jejich založení: tělo = soubor role, název podle role (`hledac`, ne podle modelu), model podle
tabulky v `SKILL.md`, „Pomocníci“. Úvodní řádek zadání pak odpadá. Definici pojmenovanou podle modelu nabídni přejmenovat.

## Než zadání napíšeš (dělá hlavní model)
- **Malá dávka:** 4–6 osob na hledače, jedna fara / jedna kniha / jeden archiv; nejvýš 5 zápisů na připravovače,
  30 klíčů na čtenáře. Víc pomocníků nad jedním portálem ho přetíží – rozlož je mezi archivy.
- **Rozpočet obrázků:** role dovolují nejvýš 40 otevřených obrázků za běh – počítá se každý otevřený soubor, tedy
  i každá polovina dvoustrany, náhled a zvětšenina. Dvoustrana čtená po polovinách = 2–3 obrázky, takže na jednoho
  hledače nejvýš ~12 dvoustran (~25 jednostran). V měřených sezeních otevřel pomocník běžně 40 obrázků, každý desátý
  přes 110 a rekordman 433; každý obrázek se přitom posílá znovu v každém dalším kroku a starší pomocník přestane
  vidět („media removed“). Delší úsek rozděl mezi víc pomocníků nebo do dalších zadání.
- **Orientaci v knize udělej sám:** najdi knihu, rejstřík a přepočet snímek ↔ folio (pagina), ověř ho na jednom
  snímku a hledači dej **uzavřený seznam snímků**. Výchozí bod je karta knihy (`knihy.py ukaz <klíč>`, u starších
  projektů i pole `orientace` svazku); co ověříš nově, doplň do karty (`reference/data.md`). Hledač, který hledá,
  kde kniha začíná, spotřebuje většinu běhu na orientaci. Pozor: „fol.“ v rejstříku bývá pagina.
- **Kontrolní zápis:** vyber jeden zápis ze stejné knihy, který už máš doložený (osoba, datum, snímek). Hledač ho
  musí najít jako první – tím ověříš, že čte správnou knihu a že mu snímky jdou.
- **Snímky, které už máš, předej cestou k souboru** (`pracovni/<svazek>/…`), ať je pomocník nestahuje znovu.
- **Model:** podle tabulky v `SKILL.md`, „Pomocníci“. Nejlevnější model na listování knihou nestačí (v rejstříku řádky
  najde, v knize se ztratí v číslování listů); použij ho nejvýš na rejstřík. Kurent 18. a 1. poloviny 19. století
  a vybledlé snímky čte levnější model nespolehlivě – takovou knihu dej silnějšímu modelu, nebo hledači dej přesný
  snímek. ARON a Porta fontium zvládá dobře. Ovládání prohlížeče (FamilySearch) zvládne levnější model s nízkým
  úsilím, když dostane postup z `reference/portaly.md`.

## Šablona pro hledače (zkopíruj a vyplň všechny části v `<…>`)

```
Přečti <SKILL_DIR>/reference/pomocnici/hledac.md a řiď se jím. Skill rodokmen nenačítej.

PROJEKT: <absolutní cesta ke kořeni projektu>
VÝSTUP:  <absolutní cesta>/pracovni/pom_<větev>/vysledek.md   (piš jen do této složky)
NÁSTROJ: <např. python3 -I tools/portafontium.py snimek <kniha> <snímek> <soubor>>
         <technické pasti z reference/matriky.md pro tento systém>
         <kniha bez rejstříku: procházej ji přes python3 -I tools/mapa_knihy.py <aron|pf|ahmp> <kniha> <od> <do> 1
          --vedle --ostre --vyrez <výřez sloupců>>
         <síto Jev (reference/sito_jev.md): seznam označených pásů s cestami; každý pás přečti, kandidáta ověř
          na výřezu ze snímku>
         <FamilySearch: přečti si nejdřív <SKILL_DIR>/reference/portaly.md, oddíl „FamilySearch v Chromu uživatele“,
          a postupuj podle něj; stažené JPG přesouvej z pracovni/familysearch/ do pracovni/pom_<větev>/>

KNIHA: <archiv, signatura, druh (N/O/Z), roky, odkaz>
SNÍMKY: <uzavřený seznam nebo rozsah, např. 28–41>; přepočet: <snímek ≈ (folio + 1)/2 − 5>
        orientace: <oddíly, rejstřík, co je v kterém sloupci – z karty knihy>
        už stažené: <cesty k souborům, nebo „nic“>

KONTROLNÍ ZÁPIS (najdi nejdřív): <jméno, datum, dům> na snímku <n>.
  Když ho nenajdeš, zastav se a napiš proč – bez něj tvé „nenalezeno“ u ostatních osob neplatí.

HLEDEJ (projdi VŠECHNY):
1. <jméno, druh zápisu, očekávaný rok ± rozpětí, dům, rodiče/manžel – co víme>
2. …
```

## Zadání pro ostatní role
Úvodní řádek s rolí, `PROJEKT:` a pak jen seznam:
- **připravovač:** u každého zápisu navržený klíč (`<obec>_<druh>_<jméno>_<rok>`), svazek, snímek (cesta k souboru
  nebo nástroj ke stažení), místo na stránce, číslo hledané osoby a **vše, co o ní už víš** (datum, dům, rodiče) –
  rozpor s tím jinak nepozná, kontext sezení nemá.
- **čtenář:** klíče zápisů. **rozhodce:** klíč, pole, otázka – bez dosavadního čtení. **analytik:** větev nebo
  otázka a čísla osob, kterých se týká.

## Po návratu pomocníka
- Kontrolní zápis nenalezen nebo chybí stav snímků → výsledek ber jako neúplný, „nenalezeno“ neplatí.
- Výsledek je v odpovědi pomocníka; jeho pracovní obrázky neotvírej. Každý nález ověř na jednom obrázku: u hledače
  `tools/overit.py` (viz `SKILL.md`, „Pomocníci“), u připravovače `nahled.jpg`. Teprve pak ho zapiš jako `doc`.
- Po připravovači: sporná místa (`sporne.md`) dej rozhodci, pak `python3 -I tools/vyrez.py <obsah vyrez.txt>` (bez
  `--nahled`) a příkaz `ramecek.py`, který vypíše; prohlédni `pracovni/ramecek_<klíč>.jpg`, zapiš `z.json` a `p.json`
  přes `tools/zapis.py`, osoby podle `navrh.md`, řádek deníku a `tools/kontrola.py`.
- Rozliš „zápis doložen“ a „vazba na rodinu doložena“: shoda jména z rejstříku je kandidát, ne doklad.
- Prošlý rozsah (i bez nálezu) zapiš do deníku, ať se stejné snímky neprocházejí znovu; „neprošlo se“ zadej znovu.
- Co stav snímků prozradil o rozvržení knihy (kde začíná rok, obec, rejstřík), ověř a doplň do karty knihy (`knihy.py zapis`).
