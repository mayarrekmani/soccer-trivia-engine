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

## Coverage (checked 2026-12-22, dataset current to 2026-07-06)

10,587 players with at least one top-five league game since 2012/13; 38,538 season rows; 52,046 transfers.
No MLS appearances exist, so MLS is not offered. No 2026/27 squads. Database about 31 MB.

## Wikimedia steps (need your contact)

Wikimedia requires contact details in the User-Agent. From `backend/`, after `python -m ingest`, in PowerShell:

    $env:WIKIMEDIA_CONTACT = "<a URL or e-mail you are happy to send>"
    python -m photos
    python -m fame
    python -m ingest --offline

Then commit `backend/photos/photos.csv`, `backend/fame/fame.csv` and `docs/fame-tiers.md`.
These two steps have not yet run against the live services.
