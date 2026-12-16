# AntsMappedAPI: GBIF Integration Plan

**Status:** Deferred. Not scheduled; kept here for a later iteration.
**Written:** 16 Dec 2026. All GBIF numbers below were queried live on that date and will drift.

Goal: add curated GBIF occurrence records to the distribution database, mainly to cover newer species that GABI (Kass et al. 2022) does not include, without weakening the expert-reviewed GABI and Wong et al. (2023) data.

---

## 1. GBIF data for Formicidae (snapshot 16 Dec 2026)

GBIF backbone key for Formicidae: `4342`.

| Filter (`taxonKey=4342`) | Records |
|---|---|
| All records | 4 140 510 |
| `hasCoordinate=true&hasGeospatialIssue=false` (clean) | 3 821 175 |
| Clean + `basisOfRecord=PRESERVED_SPECIMEN` | 1 980 785 |
| Clean + iNaturalist Research-grade (`datasetKey=50c9509d-22c7-4a22-a47d-8c48425ef4a7`) | 708 314 |
| Clean + `coordinateUncertaintyInMeters=0,10000` | 1 269 021 |
| Clean + `establishmentMeans=NATIVE` or `INTRODUCED` | 0 |

Licences of clean records: CC BY 4.0 2 305 283, CC BY-NC 4.0 1 071 258, CC0 1.0 444 634.

### Coverage gap check

- `bolton_species.json` (FormiBot) lists 16 927 names; `data/ant_distribution.db` has 15 462 taxa; 2 051 Bolton names have no rows in the database.
- Random sample of 40 missing binomials:
  - 18 were fossil taxa (must be excluded, GABI covers extant species only).
  - Of the 22 extant taxa, 9 matched a GBIF backbone species exactly and all 9 had clean georeferenced records (1–116 each).
  - The other 13 extant taxa are not yet in the GBIF backbone (`matchType=HIGHERRANK`), mostly recently described species.
- Rough reading: GBIF could fill something like 40 % of the extant gap. Small sample, treat as an order of magnitude only.

---

## 2. What is easy

- **Pipeline fit:** `build_full_database.py` already reduces records to `(species, bentity, status, rank)`. GBIF points become another input after a point-in-polygon step against the 546 polygons in `data/bentities_geometry.json`.
- **Bulk data:** use the GBIF download API (free account, `SIMPLE_CSV`), not paged occurrence search. Each download gets a DOI, which fits the project citation rule.
- **Database size:** only aggregated `(taxon, bentity)` rows are stored, so growth is small.

## 3. What is hard

1. **No biogeographic status.** GBIF carries no native/introduced information for ants (0 records above). GBIF-only regions need their own status, colour and legend item, e.g. `gbif` / "GBIF record – status not assessed" ("Záznam GBIF – status neověřen"). Never merge them as `native`.
2. **Defining "verified".**
   - Preserved specimens: most reliable.
   - iNaturalist Research-grade means two agreeing identifications, which is weak for many ant genera from photos (*Temnothorax*, *Lasius*, *Tetramorium* and similar).
   - Proposed rule: specimens always; iNaturalist only for taxa on a curated allowlist of photo-identifiable species.
3. **Taxonomy matching.** GBIF backbone lags behind Bolton/AntCat for new species, and synonyms resolve to accepted names that may differ from GABI's. Fossil taxa must be filtered out.
4. **Conflicts with GABI.** A GBIF record outside the GABI range can be a misidentification, an introduction or a real range extension. Adding regions to taxa GABI already covers needs outlier detection and manual review.
5. **Licensing.** About 28 % of clean records are CC BY-NC. If AntsMappedAPI stays open for any use, filter them out (`license` filter in the download predicate).
6. **Simplified geometry.** Coastal and island points can fall just outside the simplified polygons; snap to the nearest bentity within a small tolerance.

---

## 4. Roadmap

### Phase 1: Narrow version (estimate 2–4 days)

Scope: GBIF data only for extant taxa with no GABI/Wong rows.

- [ ] **1.1 Download:** GBIF download for `taxonKey=4342`, clean coordinates, `basisOfRecord=PRESERVED_SPECIMEN` plus iNaturalist Research-grade, licences CC0 and CC BY only. Store the raw CSV outside Git (like `/AntMaps/`).
- [ ] **1.2 Name matching:** map GBIF `acceptedScientificName` / `species` to Bolton names; drop fossil taxa; log unmatched names.
- [ ] **1.3 Spatial join:** point-in-polygon against `bentities_geometry.json` with nearest-bentity fallback for near-coast points.
- [ ] **1.4 Build step:** in `build_full_database.py`, add GBIF rows only for taxa absent from Kass/Wong, with status `gbif`; aggregate subspecies into species as today.
- [ ] **1.5 Renderer:** add the `gbif` colour to both themes in `services/antmaps/renderer.py` and a legend entry in `en` and `cs`; check contrast in dark and light.
- [ ] **1.6 Citation:** add the GBIF download DOI to `/api/v1/citations`, README, docs site and the FormiBot `/mapa` footer.
- [ ] **1.7 Sync:** copy renderer, database code and DB to FormiBotV2 (covers the FormiBot TODO "data pro novější druhy získat na GBIFu").

### Phase 2: Full version (estimate 1–2 weeks plus ongoing review)

Scope: also add GBIF-only regions to taxa that GABI already covers.

- [ ] **2.1 iNaturalist allowlist:** curated list of photo-identifiable taxa.
- [ ] **2.2 Outlier detection:** flag GBIF regions far from the GABI range (distance from nearest GABI region, single-record regions).
- [ ] **2.3 Review queue:** export flagged taxon/region pairs for manual accept/reject; store decisions so rebuilds keep them.
- [ ] **2.4 Refresh cadence:** re-run the download and build yearly.

---

## 5. Open decisions

- Keep or drop CC BY-NC records (depends on the final licence model in `DEPLOYMENT_PLAN.md`).
- Exact label and colour for the `gbif` status.
- Whether the API exposes a parameter to hide GBIF-only regions.
- Whether to also try verbatim-name searches for species missing from the GBIF backbone.
