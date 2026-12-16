# Návrhy a postřehy

## Architektura a kód

## UI, UX a frontend

- [ ] **Zvýrazňovač syntaxe vypisuje do ukázek kódu surové HTML**
  - **Kde:** `docs/app.js` (`highlightCode`, přibližně ř. 472)
  - **Kontext:** Funkce zvýrazňuje kód několika postupnými `replace()`. Pozdější průchody (např. řetězce) zachytí atribut `class="tok-..."` vložený předchozím průchodem, takže se na webu v ukázkách kódu zobrazuje text jako `class="tok-string">`. Chyba je i v commitnuté verzi (ověřeno 16. 12. 2026).
  - **Návrh řešení:** Přepsat na jednoprůchodový tokenizér: jeden kombinovaný regex s pojmenovanými skupinami, který kód projde jednou a každý token obalí jen jednou.

## Bugy a potenciální rizika

## Výkon a optimalizace

## Dokumentace a procesy
