# Návrhy a postřehy

## Architektura a kód

## UI, UX a frontend

- [ ] **Hlavička webu přetéká na mobilu**
  - **Kde:** `docs/index.html` (`<header>`, `.nav-actions`), `docs/styles.css`
  - **Kontext:** Při šířce 375&nbsp;px se odkazy navigace a&nbsp;tlačítka (EN, motiv, nahlášení chyby, GitHub) nevejdou a&nbsp;jsou useknuté za pravým okrajem.
  - **Návrh řešení:** Na úzkých displejích skrýt textové odkazy navigace (nebo je dát do menu) a&nbsp;ponechat jen ikonová tlačítka.

- [ ] **Zvýrazňovač syntaxe vypisuje do ukázek kódu surové HTML**
  - **Kde:** `docs/app.js` (`highlightCode`, přibližně ř. 472)
  - **Kontext:** Funkce zvýrazňuje kód několika postupnými `replace()`. Pozdější průchody (např. řetězce) zachytí atribut `class="tok-..."` vložený předchozím průchodem, takže se na webu v ukázkách kódu zobrazuje text jako `class="tok-string">`. Chyba je i v commitnuté verzi (ověřeno 16. 12. 2026).
  - **Návrh řešení:** Přepsat na jednoprůchodový tokenizér: jeden kombinovaný regex s pojmenovanými skupinami, který kód projde jednou a každý token obalí jen jednou.

## Bugy a potenciální rizika

- [x] **Kopie rendereru ve FormiBotu není bezpečná pro souběh**
  - **Kde:** FormiBotV2, kopie `services/antmaps/renderer.py` (příkaz `/mapa`)
  - **Kontext:** Kopie používá globální stav `matplotlib.pyplot`. Pokud bot vykresluje mapy souběžně ve vláknech (např. `run_in_executor`), mohou se obrázky navzájem přepsat; v&nbsp;AntsMappedAPI to bylo opraveno přechodem na `matplotlib.figure.Figure`.
  - **Návrh řešení:** Při příští synchronizaci zkopírovat opravený `renderer.py` z&nbsp;AntsMappedAPI do FormiBotu.

## Výkon a optimalizace

## Dokumentace a procesy
