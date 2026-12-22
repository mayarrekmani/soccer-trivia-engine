# Data sources

Coverage is verified in S2 before anything is built on it.

| Source | URL | License / terms | Used | Not used |
|---|---|---|---|---|
| dcaribou/transfermarkt-datasets | https://github.com/dcaribou/transfermarkt-datasets | CC0 (repository) | players, clubs, transfers, appearances (aggregated per season), national teams, caps, market values | per-match rows, images |
| Wikipedia / Wikimedia Commons | https://commons.wikimedia.org | per image; only CC BY, CC BY-SA, CC0, public domain | photo URL, author, license, page URL | image files, non-free images |
| Wikimedia pageviews API | https://wikimedia.org/api/rest_v1/ | CC0 data, rate limits apply | monthly pageviews for fame | |

Caveat: the dataset was originally collected from the Transfermarkt website by its author. This project does not
scrape Transfermarkt, does not hotlink its images, and stores only small derived tables.
No ratings or images from EA, FIFA, clubs, leagues or agencies.
