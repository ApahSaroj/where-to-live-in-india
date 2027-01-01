# Getting to the publishers, and what stops you

Written 1 January 2027 while adding source files to `src/manifest.json`. Two of the
six missing inputs could be reached and were committed (climate, and the Census
work is still open). This file records exactly how far each route got, so the next
run does not rediscover it.

## Census: housing (HL-3, HL-6), work (C-2, C-8), migration (D-series), population

### Access
- `censusindia.gov.in` refuses TCP connections from the task sandbox: port 80 and
  443, IPv4 and IPv6, refused in about 260 ms. Other Indian government hosts are
  fine from the same sandbox (`imdpune.gov.in`, `jalshakti-dowr.gov.in`,
  `mospi.gov.in`, `www.mohfw.gov.in` all return 200), so it is that host, not the
  sandbox.
- Cloud browser, one config: acquire fails with `net::ERR_TUNNEL_CONNECTION_FAILED`.
  The provider's proxy will not open a connection to it.
- Cloud browser, another config: works. `https://censusindia.gov.in/census.website/data/HL2011`
  and `/data/census-tables` both load.

### Navigation
- `/data/census-tables` is a JavaScript form: checkboxes named `year_2011`,
  `year_2001`, `year_1991` and `series_1` to `series_10`, plus a language select
  (English, Hindi). Ticking 2011 reveals the series, and each series lists its
  tables. The tables are published per state, not nationally.
- `/data/HL2011` lists NADA catalogue entries, which are the survey schedule
  documents in each language, not the tables.
- The NADA catalogue at `/nada/index.php/catalog/<id>` is the per-file route to the
  actual tables.

### Bytes
- Navigating the tab straight at a download URL aborts (`net::ERR_ABORTED`) and
  nothing lands anywhere an agent can read.
- A same-origin fetch inside the page does return the publisher's real bytes:
  `fetch('/nada/index.php/catalog/40448/download/44082/Houselist_Assamese.pdf', {credentials:'include'})`
  returned 200, `application/octet-stream`, 5,017,691 bytes. That is the one
  working route to the bytes.
- The cloud browser has no download action, only `upload-file`. Bytes therefore
  leave only as base64 inside a tool result, at about 1.33 times the file size, in
  chunks.

### Volume
- Per-state publication: HL-3 and HL-6 for 36 states, C-2 and C-8 for 36, the
  D-series for 36, and population for 36. Roughly 200 files at 1 to 5 MB each, so
  200 to 1000 MB, or 270 to 1300 MB of base64.

### What to do first next time
1. Check whether Census publishes any national consolidated table for these before
   fetching 36 state files for each. One national workbook collapses the problem.
2. If only state files exist, parse inside the browser and return the cells needed,
   not the file. An xlsx opened in-page can be reduced to a few hundred numbers per
   state: a few KB per tool result instead of megabytes. That is the difference
   between 200 calls and 2000.
3. Skip the config that fails with a tunnel error on this site; keep the one that
   works.
4. `data.gov.in` returns 403 to direct file downloads without a session, so it is
   not a shortcut for census tables either.

## Health: NFHS-5 district factsheets

### What is dead
- `rchiips.org`, the URL the page cites for the NFHS-5 district factsheets, returns
  404 on every path, including the site root, from the sandbox and from the cloud
  browser. The server answers; the `/nfhs/` tree is gone.
- `main.mohfw.gov.in` has no DNS record any more. The Ministry's site is now
  `www.mohfw.gov.in`, which is a JavaScript application: about 7.6 KB of shell, no
  static links, content loaded by script, and no NFHS links in the DOM on load.

### What is not enough
- `data.gov.in` has "India Districts Factsheets of NFHS-5 (Provisional)", 740 KB.
  Its own field list is district name, state, households surveyed, women 15-49
  interviewed, men 15-54 interviewed. It is a survey-size table, not the
  indicators: no stunting, underweight, anaemia or institutional births. The file
  link also returns 403 without a session, in the browser as well as from the
  sandbox.
- `dhsprogram.com` publication OF43 carries the national and state compendia
  (6.2 MB), not the district factsheets.
- The Ministry's compendium of factsheets, wherever it now lives, is national and
  state level. It cannot feed a district dimension.

### What would work, and why it was not done today
- The DHS Program's own publication server does carry per-district factsheets, one
  PDF per district (for example `/pubs/pdf/OF43/PB_Bathinda.pdf`), and it is
  reachable from the sandbox. That is a live co-publisher, not a mirror.
- But it is one file per district: 685 districts in this build's terms. That is the
  multi-hundred-file crawl that was ruled out for today, and it needs the same plan
  as census: enumerate the filenames, fetch, extract the four indicators from each,
  and record the join to the district frame.
- The join is the risk. NFHS-5's district list is a 2019-21 vintage and this frame
  is the 2011-2019 district set, so a name join across vintages is where a wrong
  number enters silently. Any future run must report the join rate and name every
  district that fails to match, and must check that the four indicators use the
  definitions the page uses: stunting and underweight in children under five,
  anaemia in women 15 to 49, births in an institution.

## Climate: done

`data/raw/imd/Climatological_Tables_1991-2020.pdf` from `imdpune.gov.in`, 29,722,760
bytes, sha256 `09d721ef424f4ad2bb8bc54822d4b802a82b76c911cb4886ba3615e91a544204`,
fetched 1 January 2027. Parsed into `src/wmo.json`: 405 observatories. 666 of the
668 districts that carry a climate record resolve to a station and agree exactly on
the hottest month's mean daily maximum, the coldest month's mean daily minimum and
annual rainfall. Sukma and Bhadradri Kothagudem remain unverified: their station,
BHADRACHALAM (KOTHAGUDAM), prints without a readable index number in this edition.
