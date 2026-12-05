# Cambridge, MA City Council: votes on policy orders, Jan 2022 – Nov 2026

Built Dec 5, 2026 by scraping the City Clerk's official meeting portals. It covers every
policy order (POR) acted on at a City Council meeting from Jan 1, 2022 through the most
recent posted meeting (Nov 30, 2026).

| | |
|---|---|
| Policy orders | 975 (2 from 2021 that were acted on in 2022, 244 from 2022, 217 from 2023, 162 from 2024, 173 from 2025, 177 from 2026) |
| Actions (one row per time the Council acted on an order) | 1,201 |
| Individual recorded votes | 7,655 |
| Actions with a split vote (at least one "no" or "present") | 123 |

## Files

- `cambridge_council_votes.sqlite` holds everything below. Each table is also exported as a CSV.
- `policy_orders`: one row per order, with its title, sponsors, first and last action date, final result, and `ever_split`.
- `actions`: one row per Council action on an order, with the meeting date, result text, tally, `vote_method`, and a link to the source page.
- `votes`: one row per councillor per action. `vote` is yes / no / present / absent, or `not_listed` (see caveat 2).
- `sponsors`: one row per order and sponsor.
- `councillors`: each councillor's first and last recorded vote in this data.
- `vote_matrix` (view/CSV): one row per action that has named votes, with one column per councillor.
- `councillor_summary` (view/CSV): each councillor's totals for yes, no, present, absent, and not listed.
- `scripts/` contains the scraper and parsers (see "Weekly update" below). `scripts/legacy/` holds the one-time
  scrape of the old portal; its output is frozen in `data/raw/parsed_iqm2.json`.

Example query, all split votes:
```sql
SELECT * FROM vote_matrix WHERE action_id IN (SELECT action_id FROM actions WHERE split_vote=1);
```

## Sources

1. **Meetings from Jan 2022 through Jan 12, 2026**: the legacy Open Meeting Portal (Granicus iQM2,
   https://cambridgema.iqm2.com). Each policy order has a "Meeting History" page listing every action
   with its RESULT and named YEAS / NAYS / ABSENT. Those pages are the main source.
2. **Meetings from Jan 26, 2026 on**: the city's current portal (PrimeGov, https://cambridgema.primegov.com).
   The clerk moved to it in January 2026. Each meeting's "Final Actions" document lists
   RESULT / YEAS / NAYS / PRESENT / ABSENT per item. The Oct 19, 2026 meeting had only a PDF version, which was parsed.

The scrape covered every City Council meeting type in the calendar (regular, special, roundtable, public
hearing, inaugural). Committee meetings were not included because they don't adopt orders.
The figures were spot-checked against news reports: the Apr 2024 bike-lane delay (5–4), the
Oct 28, 2026 divestment order (5–4) and its failed companion (4–5), and the Oct 5, 2026 sex-work order
(8–0, Flaherty present). All match.

## Caveats

1. **Not every order has an individual vote.** `vote_method` says what the record contains:
   - `roll_call` (400): named yeas and nays, from a tally like `[5 TO 4]` or `[9-0-0]`.
   - `unanimous_names_listed` (456, old portal only): result is `[UNANIMOUS]` with every present member
     listed as a yea. The old portal doesn't say whether this was a recorded roll call or a unanimous voice vote,
     so treat it as "voted yes" rather than as a deliberate roll call.
   - `voice_vote` (40, PrimeGov only): tally like `[VV8]`. Only the absent or "present" members are named;
     there are no individual yeas.
   - `no_vote_recorded` (304): mostly procedural actions (charter right, no action taken, tabled), plus 103
     adoptions the clerk logged without any tally. Nobody's vote can be known for these.
   - `tally_only_no_names` (1): POR 2026-71 shows `[9-0-0]` but no names.
2. **The old portal often leaves out absent members.** A `[7 TO 0]` vote lists 7 names and doesn't mention
   the other 2. For roll calls, members serving at the time but not listed are added as
   `vote='not_listed', recorded=0`. These are inferred, not recorded: the member was probably absent, but could
   have recused or stepped out. "Serving" is estimated from each councillor's first and last recorded vote
   (for example Pickett until Aug 2024, Zusy from Sep 2024).
3. **PrimeGov tallies use two formats.** `[8-0-1]` means yes–no–absent, while `[8-0-1-0]` means
   yes–no–present–absent. Use the named lists in `votes`, not the bracketed numbers.
4. **Order of actions within a meeting is uncertain.** When an order has several actions at one meeting
   (e.g. an amendment vote, then adoption), the old portal lists them in its history order, but PrimeGov's
   order may not match the order they happened in. POR 2026-196 on Oct 28, 2026 shows "Adoption Failed [4-5-0]"
   and "Tabled [8-0-1]" with no reliable sequence.
5. **Amendment and procedural votes aren't separated.** Votes on amendments, substitutions, motions to table
   and reconsideration are stored as their own actions when the clerk recorded them, but the record rarely says
   what an amendment changed. `result_category` gives a rough grouping.
6. **Oct 19–20, 2026 is stored as one meeting.** The clerk published identical Final Actions for the Oct 19
   meeting and its Oct 20 continuation, so it isn't possible to tell which night each vote happened. Those votes
   are stored once, under Oct 19.
7. **Gaps in numbering.** 2022 jumps from #188 to #262 at the Oct 3, 2022 meeting. The internal IDs are
   consecutive, so this is a numbering skip, not missing data. POR 2023-114 and POR 2024-156 never appear on
   any meeting page. They may have been withdrawn before a meeting or filed under another heading.
8. **Name cleanup.** Spelling errors in the source (e.g. "Concillor Zusy", "Sibrinho-Wheeler", "Al-Azubi")
   were matched to the right councillor by surname. Mayor and Vice Mayor titles were dropped, since the people
   in those roles change.
9. **Titles and sponsors.** Annotations like "CHARTER RIGHT EXERCISED BY … IN COUNCIL …" were moved out of
   titles into `history_notes`. The old portal's sponsor field sometimes lists only some co-sponsors.
10. **Policy orders only.** City Manager agenda items, resolutions, applications, ordinances and committee
    reports were not collected, so ordinance and budget votes, which are often contested, aren't here yet.

## Update (Dec 5, 2026): wider scope, imputed votes, dashboard

- **All item types.** `items` replaces `policy_orders`, which is now a view. For 2026, every agenda item type
  from PrimeGov is included: City Manager items, ordinances, applications, resolutions and committee reports.
  For 2022–2025, non-policy-order items are included only when the vote was split, since unanimous ones carry
  no comparative information. Some 2026 items show no ID in the source; their ID was recovered from attachment
  names where possible, otherwise they are stored as `UNK 2026-n`.
- **Imputed yes votes.** `votes.basis` records how each vote is known: `recorded`, `recorded_unanimous_list`,
  `imputed_voice_vote` (yes for each sitting member not named absent or present), `imputed_unanimous_tally`,
  `imputed_untallied_adoption` (a clerk-logged adoption with no tally: yes for each sitting member, attendance
  unknown) or `inferred_not_listed`. `recorded=0` marks the imputed and inferred rows. Filter on `recorded=1`
  for the strict record.
- **Dashboard.** `dashboard/index.html` and `dashboard/data.json` are built by `scripts/make_dashboard_data.py`
  from the database and `categories.py`. That file holds the hand-assigned issue category and the side a yes
  vote supported for each split vote. These are editorial judgments, so review them before publishing.

## Weekly update and hosting (GitHub Pages)

`.github/workflows/update.yml` runs every Wednesday (and on every push to `main`, or by hand from the Actions tab):

1. `scripts/fetch_pg.py` downloads the PrimeGov meeting list and every City Council "HTML Final Actions" page.
2. `scripts/parse_pg.py` and `scripts/build.py` rebuild the database from scratch (old-portal data comes from
   `data/raw/parsed_iqm2.json`; that portal is retired, so it never changes).
3. `scripts/categorize.py` sends each **new** split vote to Claude (`claude-opus-5-5`), which drafts an issue,
   topic, side and neutral headline. Drafts go to `data/categories_auto.json` and appear on the site with an
   "Auto" tag. It needs the repository secret `ANTHROPIC_API_KEY`; without it the step is skipped and new votes
   show as "Other". It sends at most 40 votes per run.
4. `scripts/make_dashboard_data.py` writes `dashboard/data.json` and `dashboard/orders.json`.
5. Changed data is committed back to the repo, and the site (the `dashboard/` folder plus the SQLite and CSV
   downloads under `/data/`) is deployed to GitHub Pages.

**Reviewing auto drafts.** Each entry in `data/categories_auto.json` includes the model's reason. To accept one, copy
it into `V` in `categories.py` as `(cat, side, headline)`, add the key to a topic in `TOPICS`, and delete it from the
JSON file. To reject one as procedural, add its key to `REVIEWED_OTHER` instead. Hand-reviewed entries always override drafts.

**Known limits.** A meeting with only a PDF Final Actions (no HTML version) is skipped; Oct 19, 2026 was handled by
hand (`data/raw/pg/fa22590.txt`). If the clerk changes the page layout, `parse_pg.py` may need updating; the
workflow will then fail and GitHub emails the repository owner.

Run locally: `python3 scripts/fetch_pg.py && python3 scripts/parse_pg.py && python3 scripts/build.py && python3 scripts/categorize.py --dry-run && python3 scripts/make_dashboard_data.py`
