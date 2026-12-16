<p align="center">
  <img src="docs/logo.svg" alt="AntsMapped API Logo" width="128" height="128">
</p>

# AntsMapped API

> Free, community-driven ant distribution map generator and Flat-File JSON API for Discord bots, myrmecologists, and web developers.

<p align="center">
  <a href="https://sidlocz.github.io/AntsMappedAPI/"><img src="docs/media/antsmappedapi_promo.gif" alt="AntsMapped API demo: maps typed as URLs, projection morphs, themes, genus crop and self-hosting" width="800"></a>
</p>

[![GitHub Pages](https://img.shields.io/badge/docs-GitHub_Pages-blue.svg)](https://sidlocz.github.io/AntsMappedAPI/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Coverage](https://img.shields.io/badge/taxa-15%2C462-green.svg)](#features)
[![Bentities](https://img.shields.io/badge/regions-546_GABI-orange.svg)](#data-sources)

---

## Overview

**AntsMapped API** is an open-source replacement for the discontinued `antapi.org` service. It provides high-speed, on-demand ant distribution map rendering and biogeographical occurrence querying without relying on third-party bot-protected endpoints or complex GIS infrastructure.

* **Live Interactive Documentation & Explorer:** [https://sidlocz.github.io/AntsMappedAPI/](https://sidlocz.github.io/AntsMappedAPI/)
* **Repository:** [https://github.com/SidloCZ/AntsMappedAPI](https://github.com/SidloCZ/AntsMappedAPI)

---

## Features

* **15,462 Ant Taxa Covered:** Complete scientific coverage of 13,700 species and 1,762 subspecies, plus aggregate global distributions for all 338 genera.
* **Hierarchical Taxon Precision:**
  * Subspecies query (e.g. *Formica picea formosae*) returns strictly the specific subspecies distribution.
  * Parent species query (e.g. *Formica picea*) returns the global range encompassing all its subspecies.
  * Genus query (e.g. *Formica*) returns aggregated distribution of all taxa in the genus.
* **Three Cartographic Projections:**
  * `equal_earth` *(Default)*: Mathematically balanced equal-area pseudocylindrical projection (Šavrič et al., 2018).
  * `plate_carree`: Classic 2:1 rectangular cylindrical projection.
  * `mercator`: Standard conformal navigation projection.
* **Themes & Languages:**
  * Dark mode (optimized for Discord embeds `#1e1f22`) and publication Light mode.
  * Multilingual map legend (`en` English, `cs` Czech).
* **High Performance:** In-memory pre-projected geometry cache and LRU rendering buffer deliver response times under 5&nbsp;ms for hot queries.
* **Zero Heavy GIS Dependencies:** Projection formulas run purely in Python and Matplotlib Agg.

---

## Quick Start

### 1. Requirements

* Python 3.12 or newer
* Dependencies: `fastapi`, `uvicorn`, `matplotlib` (listed in `requirements.txt`)

```bash
git clone https://github.com/SidloCZ/AntsMappedAPI.git
cd AntsMappedAPI
pip install -r requirements.txt
```

### 2. Run API Server Locally

```bash
python -m uvicorn option_2b_image_api.api_server:app --reload --port 8000
```

The API will be available at `http://localhost:8000`. Test it in your browser:

* PNG map: `http://localhost:8000/map/Lasius_niger.png`
* Interactive OpenAPI Swagger: `http://localhost:8000/docs`

### 3. Run with Docker

The same image runs on Google Cloud Run (port 7860 locally, two workers by default):

```bash
docker build -t antsmappedapi .
docker run -p 7860:7860 antsmappedapi
```

Without Docker, `python app.py` starts the same server on port 7860 (or the port in the `PORT` environment variable).

### 4. Deploy to Google Cloud Run

The public API runs on Google Cloud Run at `https://antsmappedapi-214830694571.us-central1.run.app` (region `us-central1`, scales to zero when idle, so the first request after a pause takes a few seconds). After installing the Google Cloud CLI and signing in, redeploy from the repository root:

```bash
gcloud run deploy antsmappedapi --source . --region us-central1 --allow-unauthenticated --max-instances 2 --memory 1Gi --cpu 1 --set-env-vars WEB_CONCURRENCY=1
```

`.gcloudignore` limits the upload to the files the container needs. Cloud Build builds the `Dockerfile`; the image is stored in Artifact Registry (`cloud-run-source-deploy`, cleanup keeps the two newest images).

---

## API Endpoints

### 1. Species Distribution Map (PNG)

```http
GET /map/{species_name}.png
```


| Parameter      | Type         | Default       | Description                                           |
| :------------- | :----------- | :------------ | :---------------------------------------------------- |
| `species_name` | path string  | *(required)*  | Scientific name (e.g.`Lasius_niger`, `Formica_rufa`). |
| `proj`         | query string | `equal_earth` | Projection:`equal_earth`, `plate_carree`, `mercator`. |
| `theme`        | query string | `dark`        | Theme:`dark` (Discord default), `light`.              |
| `lang`         | query string | `en`          | Legend language:`en` (English), `cs` (Czech).         |
| `crop`         | query bool   | `false`       | Crop to the occurrence area plus a margin.            |
| `legend`       | query string | `lower_right` | Legend position:`lower_right`, `lower_left`, `upper_right`, `upper_left`, or `none` to hide it. |

**Example:**

```text
https://antsmappedapi-214830694571.us-central1.run.app/map/Lasius_niger.png?proj=equal_earth&theme=dark&lang=en
```

### 2. Genus Aggregate Map (PNG)

```http
GET /map/genus/{genus_name}.png
```

Aggregates all known records for every species within the specified genus. Accepts the same `proj`, `theme`, `lang`, `crop` and `legend` parameters.

**Example:**

```text
https://antsmappedapi-214830694571.us-central1.run.app/map/genus/Camponotus.png?proj=equal_earth&theme=dark
```

### 3. Distribution JSON

```http
GET /api/v1/distribution/{species_name}
```

Returns structured JSON with all sub-national biogeographical entities (GABI bentities) and their native or introduced status.

### 4. Search & Autocomplete

```http
GET /api/v1/search?q={query}&limit=20
```

Fulltext search across all 15,462 species and subspecies.

### 5. Scientific Citations Metadata

```http
GET /api/v1/citations
```

Returns required attribution metadata for academic research and bot embeds.

### 6. Static JSON API (GitHub Pages, no server)

The same distribution data is exported as static files and served by GitHub Pages:

```text
https://sidlocz.github.io/AntsMappedAPI/api/v1/species/Lasius_niger.json
https://sidlocz.github.io/AntsMappedAPI/api/v1/species/Formica_picea_formosae.json
https://sidlocz.github.io/AntsMappedAPI/api/v1/genus/Formica.json
https://sidlocz.github.io/AntsMappedAPI/api/v1/index.json        # all taxa and genera with region counts
https://sidlocz.github.io/AntsMappedAPI/api/v1/bentities.json    # all 546 region names
https://sidlocz.github.io/AntsMappedAPI/api/v1/citations.json
```

Species files have the same shape as `GET /api/v1/distribution/{species_name}`. Regenerate after rebuilding the database with `python option_2a_github_pages/export_static_api.py`.

---

## Discord Bot Integration

### discord.py (Python)

```python
import discord
from discord import app_commands

@bot.tree.command(name="antmap", description="Display ant distribution map")
@app_commands.describe(taxon="Scientific name of ant species or genus")
async def antmap(interaction: discord.Interaction, taxon: str):
    clean_taxon = taxon.replace(" ", "_")
    map_url = f"https://antsmappedapi-214830694571.us-central1.run.app/map/{clean_taxon}.png?proj=equal_earth&theme=dark&lang=en"

    embed = discord.Embed(
        title=f"Distribution: {taxon}",
        color=0x5865F2
    )
    embed.set_image(url=map_url)
    embed.set_footer(text="Data: Kass et al. 2022, Wong et al. 2023, GABI (Guénard et al. 2017) | AntsMappedAPI")

    await interaction.response.send_message(embed=embed)
```

### discord.js v14 (JavaScript)

```javascript
const { SlashCommandBuilder, EmbedBuilder } = require('discord.js');

module.exports = {
  data: new SlashCommandBuilder()
    .setName('antmap')
    .setDescription('Display ant species distribution map')
    .addStringOption(option =>
      option.setName('taxon')
        .setDescription('Scientific species or genus name')
        .setRequired(true)),

  async execute(interaction) {
    const taxon = interaction.options.getString('taxon');
    const safeTaxon = taxon.replace(/ /g, '_');
    const mapUrl = `https://antsmappedapi-214830694571.us-central1.run.app/map/${safeTaxon}.png?proj=equal_earth&theme=dark&lang=en`;

    const embed = new EmbedBuilder()
      .setTitle(`Distribution: ${taxon}`)
      .setImage(mapUrl)
      .setColor(0x5865F2)
      .setFooter({ text: 'Data: Kass et al. 2022, Wong et al. 2023, GABI (Guénard et al. 2017) | AntsMappedAPI' });

    await interaction.reply({ embeds: [embed] });
  },
};
```

---

## Biogeographical Status Color Legend

Maps use high-contrast color coding optimized for dark and light backgrounds:


| Status                               | Color Code               | Description                                                                       |
| :----------------------------------- | :----------------------- | :-------------------------------------------------------------------------------- |
| **Native**                           | `#8bc34a` (green)        | Endemic or indigenous occurrence.                                                 |
| **Established Outdoors**             | `#e53935` (red)          | Introduced alien species persisting in natural outdoor habitats.                  |
| **Established Indoors**              | `#ff9800` (warm orange)  | Introduced exotic species surviving only in heated greenhouses and buildings.     |
| **Need Verification / Interception** | `#ffee55` (lemon yellow) | Border interception or unverified regional records.                               |
| **Dubious / Erroneous**              | `#ba68c8` (lavender)     | Literature records considered erroneous or dubious by myrmecological authorities. |
| **Unrecorded Land**                  | `#4a4e57` (dark gray)    | Biogeographical entities without recorded occurrences.                            |

---

## Project Structure

```text
AntsMappedAPI/
├── data/
│   ├── ant_distribution.db            # Compiled SQLite database (12.7 MB, 89,458 records)
│   └── bentities_geometry.json        # 546 GABI polygons optimized with Ramer-Douglas-Peucker (1.15 MB)
├── docs/                              # Indexable GitHub Pages public web portal
│   ├── index.html                     # Interactive Explorer, API docs & SEO metadata
│   ├── styles.css                     # Vanilla CSS design system (Dark & Light mode)
│   ├── app.js                         # Autocomplete client & code generator
│   ├── data/taxa_index.json           # Compact index for browser-side autocomplete
│   ├── api/v1/                        # Static JSON API (generated by export_static_api.py)
│   ├── demo_maps/                     # Pre-rendered PNG map samples
│   └── media/                         # Promo video, poster and README GIF
├── services/
│   └── antmaps/
│       ├── citations.py               # Citations and data terms shared by the API and the static export
│       ├── database.py                # Normalized SQLite queries and hierarchy resolver
│       └── renderer.py                # Pure Python cartographic rendering engine (Equal Earth, Plate Carrée, Mercator)
├── option_2a_github_pages/            # Static JSON API exporter (writes docs/api/v1/)
│   └── export_static_api.py
├── option_2b_image_api/               # Standalone FastAPI microserver
│   └── api_server.py
├── tools/
│   ├── prepare_docs_assets.py         # Build pipeline for docs assets and demo maps
│   └── make_promo_video.py            # Promo video (wide and square) and README GIF
├── app.py                             # Hosting entry point (uvicorn app:app)
├── Dockerfile                         # Container for Google Cloud Run / any Docker host
├── requirements.txt                   # Python dependencies
├── LICENSE                            # MIT (source code only)
├── AGENTS.md                          # Mandatory project rules and development standards
├── DOKUMENTACE_DATABAZE_A_PUBLIKACE.md # Comprehensive database documentation (in Czech)
└── README.md
```

---

## Scientific Attribution & Mandatory Citation

All users, bots, and applications utilizing AntsMapped API are required to give proper credit to the primary scientific researchers who compiled the underlying biodiversity datasets:

1. **Global Ant Distribution (GABI occurrences):**
   Kass, J. M., Guénard, B., Dudley, K. L., Jenkins, C. N., Azuma, F., Fisher, B. L., Parr, C. L., Gibb, H., Longino, J. T., Ward, P. S., Chao, A., Lubertazzi, D., Weiser, M., Jetz, W., Guralnick, R., Blatrix, R., Des Lauriers, J., Donoso, D. A., Georgiadis, C., … Economo, E. P. (2022). The global distribution of known and undiscovered ant biodiversity. *Science Advances*, 8(31), eabp9908. [https://doi.org/10.1126/sciadv.abp9908](https://doi.org/10.1126/sciadv.abp9908)
2. **Alien Ant Species Dataset:**
   Wong, M. K. L., Economo, E. P., & Guénard, B. (2023). The global spread and invasion capacities of alien ants. *Current Biology*, 33(3), 566–571.e3. [https://doi.org/10.1016/j.cub.2022.12.020](https://doi.org/10.1016/j.cub.2022.12.020)
3. **GABI Database and Region Polygons:**
   Guénard, B., Weiser, M. D., Gómez, K., Narula, N., & Economo, E. P. (2017). The Global Ant Biodiversity Informatics (GABI) database: Synthesizing data on the geographic distribution of ant species (Hymenoptera: Formicidae). *Myrmecological News*, 24, 83–89. [https://doi.org/10.25849/myrmecol.news_024:083](https://doi.org/10.25849/myrmecol.news_024:083)
4. **Equal Earth Projection:**
   Šavrič, B., Patterson, T., & Jenny, B. (2018). The Equal Earth map projection. *International Journal of Geographical Information Science*, 33(3), 454–465. [https://doi.org/10.1080/13658816.2018.1504949](https://doi.org/10.1080/13658816.2018.1504949)

### Mandatory Discord Footer Attribution:

```text
Data: Kass et al. 2022, Wong et al. 2023, GABI (Guénard et al. 2017) | AntsMappedAPI
```

---

## Data Sources and Terms

The distribution data and region polygons are not covered by the MIT License. They are derived from the following published datasets, each used with full credit to its authors:

| Used for | Dataset | Terms |
| :-- | :-- | :-- |
| Occurrences of species and subspecies per region | Kass et al. (2022) data, Dryad, [doi:10.5061/dryad.wstqjq2pp](https://doi.org/10.5061/dryad.wstqjq2pp) | CC0 1.0 |
| Introduced, indoor and border-interception statuses | Wong et al. (2023) data, Figshare, [doi:10.6084/m9.figshare.21666191](https://doi.org/10.6084/m9.figshare.21666191) | No licence stated in the repository record; reused with attribution |
| Region polygons (bentity2), simplified | GABI Data Release 1.0 (January 2020), [antmaps.org](https://antmaps.org/about.html) | No licence stated; the release asks users to cite Guénard et al. (2017) |

The GABI data compile many original sources (papers, museum databases, private collections). Where you use the data for research, please also cite the original sources where possible; they can be browsed on [antmaps.org](https://antmaps.org).

---

## License

* **Source Code:** [MIT License](LICENSE)
* **Data:** see [Data Sources and Terms](#data-sources-and-terms) above.
