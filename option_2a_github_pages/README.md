# Možnost 2A: Statické JSON API na GitHub Pages

Statická kopie distribučních dat, kterou servíruje GitHub Pages z&nbsp;tohoto repozitáře. Nepotřebuje žádný server.

## Generování

```bash
python option_2a_github_pages/export_static_api.py
```

Skript načte `data/ant_distribution.db` a&nbsp;přepíše složku `docs/api/v1/` (kompaktní JSON, stabilní pořadí):

| Soubor | Obsah |
| :-- | :-- |
| `species/Lasius_niger.json` | Distribuce druhu nebo poddruhu, stejný formát jako `GET /api/v1/distribution/{species_name}` |
| `genus/Formica.json` | Agregovaná distribuce rodu (stejná priorita statusů jako mapa rodu) |
| `index.json` | Všechny taxony a&nbsp;rody s&nbsp;počtem regionů |
| `bentities.json` | Názvy všech 546 regionů GABI |
| `citations.json` | Stejné citace jako `GET /api/v1/citations` |

Po každém přestavění databáze export spusťte znovu a&nbsp;změny commitněte.

## Adresy

```text
https://sidlocz.github.io/AntsMappedAPI/api/v1/species/Lasius_niger.json
https://sidlocz.github.io/AntsMappedAPI/api/v1/genus/Formica.json
```

Příklad odpovědi:

```json
{
  "species": "Formica picea formosae",
  "rank": "subspecies",
  "total_regions": 1,
  "regions": {"Taiwan": "native"},
  "citation_required": true,
  "sources": ["Kass et al. (2022) ...", "Wong et al. (2023) ...", "Guénard et al. (2017) ..."]
}
```

Při použití dat je nutné citovat zdroje uvedené v&nbsp;`citations.json`.
