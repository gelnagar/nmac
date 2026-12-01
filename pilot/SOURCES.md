# Pilot: source inventory (scouted 2026-11-15; the three British volumes were later used)

Input for choosing the ~10 pilot attacks. Nothing here has been fetched or
read in full; availability is from catalogue listings. Downloading any of
these needs the user's OK (state file, source and size first).

## Open, citable, likely usable

| Source | Covers | Where | Rights (to confirm) |
| --- | --- | --- | --- |
| British official history, *Military Operations France and Belgium 1915*, vol. I (Edmonds & Wynne, 1927) | Second Ypres: 22 Apr 1915 first chlorine attack, the later April-May gas attacks; Neuve Chapelle (a non-gas control, March 1915) | archive.org `in.ernet.dli.2015.210675` (Digital Library of India scan) | UK Crown copyright on published works runs 50 years: expired |
| Same series, 1915 vol. II (1928/1936) | Loos, 25 Sep 1915: first British gas use, with sectors where the gas blew back (a within-attack failure); Aubers Ridge and Festubert as controls | archive.org `in.ernet.dli.2015.210676` | as above |
| Same series, 1916 vol. I (1932) | Hulluch gas attacks 27 and 29 Apr 1916; Wulverghem (Apr-Jun 1916) | archive.org `in.ernet.dli.2015.210679` | as above |
| Nicholson, *Canadian Expeditionary Force 1914-1919* (DND, 1962) | Canadian sector at Second Ypres, 22-24 Apr 1915, in detail: a second view of the same attack | canada.ca official-histories page; publications.gc.ca DA3-4462E-PDF | Government of Canada, free to read |
| Heller, *Chemical Warfare in World War I: The American Experience* (Leavenworth Paper 10, 1984) | AEF 1918: gas received and used once defenders had masks and doctrine; good for the late, low-novelty end of the curve | DTIC `ADA189331` PDF | US government work: public domain |

## Weak or restricted

| Source | Problem |
| --- | --- |
| Bolimów, 31 Jan 1915 (xylyl bromide shells; failed in the cold) | Only secondary accounts found; dates conflict (3 vs 31 Jan). A valuable failure case but source quality is low |
| Unit war diaries (UK National Archives WO 95), e.g. 8th Royal Dublin Fusiliers at Hulluch | Best sector-level detail; access terms and download cost not confirmed |
| Foulkes, *"Gas!" The Story of the Special Brigade* (1934) | Still in copyright; not openly available |

## Notes for case selection

- The DLI scans are OCR of varying quality; expect cleanup before passages
  can be quoted exactly (ingest checks quotes character for character).
- Official histories are written after the fact, so their "before" passages
  can leak hindsight; masking handles names and dates, not tone.
- Second Ypres has two independent official accounts (British, Canadian):
  useful for checking coder agreement on the same attack.

Source-id prefixes (no year, so ids can't date a battle): `boh-ii` = 1915 vol II; `boh-i` = 1915 vol I.
- `boh-iii` = BOH 1916 vol I (pilot/raw/boh-1916-1); non-year prefix so masked source_ids carry no date.
