# Projekt rodokmenu

Tohle je projekt rodokmenu vedený skillem **rodokmen**. Jsi-li pomocník (subagent) se zadáním, řiď se jen zadáním
a rolí v něm; skill nenačítej a body 1–3 přeskoč. Jinak na začátku každé konverzace:
1. Načti skill `rodokmen` (pokud ještě není načtený).
2. Přečti `data/STAV.md` – stav, pravidla a co je rozpracované – a konec deníku (`tail -c 4000 data/research_log.md`).
   `STAV.md` drž do 10 000 znaků; hotové věci přesuň do `data/STAV_archiv.md` (ten na začátku nečti).
3. Pokračuj tam, kde se skončilo. Komunikuj česky, stručně a srozumitelně pro člověka bez zkušeností s genealogií a programováním.
4. Síť na weby archivů jen přes brzdu `tools/slusne.py` (vlastní skripty, curl), i v zadání pomocníků – viz skill, „Šetrně k archivům“.
5. Co by šlo ve skillu zlepšit (chyby nástrojů, nové archivy, nápady), zapisuj do `poznamky_pro_skill.md` – viz skill, sekce „Poznámky pro správce skillu“.

## Rady rádců (OMP)
Když po závěrečné zprávě přijde rada rádce a výsledek se mění, napiš celé výsledky znovu – kompletní opravenou verzi,
ne „oprava k předchozímu“ ani jen změněné body. Uživatel čte jen poslední zprávu. Mění-li rada jen formulaci nebo
nic podstatného, nevypisuj nic znovu.
