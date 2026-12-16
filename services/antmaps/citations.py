"""
Citations and data-source terms shared by the FastAPI server and the static JSON export.
Keep this the single source of truth: /api/v1/citations and api/v1/citations.json both return CITATIONS.
"""

CITATIONS = {
    "licensing": "Source code: MIT. Data and maps are derived from the datasets in data_sources and require citing the papers below.",
    "citations": [
        {
            "key": "kass2022",
            "used_for": "Species and subspecies occurrences per region (GABI)",
            "authors": "Kass, J. M., Guénard, B., Dudley, K. L., Jenkins, C. N., Azuma, F., Fisher, B. L., Parr, C. L., Gibb, H., Longino, J. T., Ward, P. S., Chao, A., Lubertazzi, D., Weiser, M., Jetz, W., Guralnick, R., Blatrix, R., Des Lauriers, J., Donoso, D. A., Georgiadis, C., … Economo, E. P.",
            "year": 2022,
            "title": "The global distribution of known and undiscovered ant biodiversity",
            "journal": "Science Advances",
            "volume": "8",
            "issue": "31",
            "pages": "eabp9908",
            "doi": "10.1126/sciadv.abp9908",
        },
        {
            "key": "wong2023",
            "used_for": "Introduced, indoor and border-interception statuses",
            "authors": "Wong, M. K. L., Economo, E. P., & Guénard, B.",
            "year": 2023,
            "title": "The global spread and invasion capacities of alien ants",
            "journal": "Current Biology",
            "volume": "33",
            "issue": "3",
            "pages": "566–571.e3",
            "doi": "10.1016/j.cub.2022.12.020",
        },
        {
            "key": "guenard2017",
            "used_for": "GABI database and bentity2 region polygons",
            "authors": "Guénard, B., Weiser, M. D., Gómez, K., Narula, N., & Economo, E. P.",
            "year": 2017,
            "title": "The Global Ant Biodiversity Informatics (GABI) database: Synthesizing data on the geographic distribution of ant species (Hymenoptera: Formicidae)",
            "journal": "Myrmecological News",
            "volume": "24",
            "pages": "83–89",
            "doi": "10.25849/myrmecol.news_024:083",
        },
        {
            "key": "savric2018",
            "used_for": "Equal Earth map projection",
            "authors": "Šavrič, B., Patterson, T., & Jenny, B.",
            "year": 2018,
            "title": "The Equal Earth map projection",
            "journal": "International Journal of Geographical Information Science",
            "volume": "33",
            "issue": "3",
            "pages": "454–465",
            "doi": "10.1080/13658816.2018.1504949",
        },
    ],
    "data_sources": [
        {
            "name": "Kass et al. (2022) data, Dryad",
            "doi": "10.5061/dryad.wstqjq2pp",
            "license": "CC0 1.0",
        },
        {
            "name": "Wong et al. (2023) data: Data supporting: The global spread and invasion capacities of alien ants, Figshare",
            "doi": "10.6084/m9.figshare.21666191",
            "license": "Not stated in the repository record; reused with attribution",
        },
        {
            "name": "GABI Data Release 1.0 (January 2020), antmaps.org",
            "url": "https://antmaps.org/about.html",
            "license": "Not stated; the release asks users to cite Guénard et al. (2017)",
        },
    ],
    "suggested_discord_footer": "Data: Kass et al. 2022, Wong et al. 2023, GABI (Guénard et al. 2017) | AntsMappedAPI",
}

# Short attribution list embedded in every distribution response.
SOURCES = [
    "Kass et al. (2022) Science Advances, doi:10.1126/sciadv.abp9908",
    "Wong et al. (2023) Current Biology, doi:10.1016/j.cub.2022.12.020",
    "Guénard et al. (2017) Myrmecological News (GABI), doi:10.25849/myrmecol.news_024:083",
]
