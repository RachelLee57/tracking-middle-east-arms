# Arms Imports in the Middle East and North Africa Region

[RachelLee57/tracking-middle-east-arms](https://github.com/RachelLee57/tracking-middle-east-arms)

## Source and limitations

- This dashboard visualizes [SIPRI Arms Transfers Database](https://www.sipri.org/databases/armstransfers) data on major conventional arms.
- TIV measures transfer volume. Supplier shares alone cannot establish political influence or spending.
- Blanks mean no deliveries were identified. Recorded zeros can represent small deliveries.
- Rounding can affect close rankings. The final fixed period covers 2025 alone.
- Present-day borders can misrepresent historical geography. Non-state recipients appear separately.

## Getting started

The build cleans, validates, analyzes and generates the dashboard. Open **Arming the Middle East** in VS Code with File → Open Folder. Choose Terminal → New Terminal. On macOS with Python 3.10+ installed, run these commands one at a time.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build.py
```

The first command creates a private Python environment. In a new terminal repeat the activation command, then run **python build.py** whenever the data changes.

## How the files work together

1. Keep original exports in data/raw/. The adjacent project's older Data folder is separate. The build reads only the files directly inside data/raw/ with a .csv extension. Add an export by copying it there, update by replacing its old copy, or remove it by moving it out. Keep backups outside this directory.
2. build.py reads config.json for the project title, paths and inclusive years. It calls src/clean_data.py, which locates the Supplier header beneath SIPRI's notes, verifies the annual columns and four summary fields, and reads the recipient from the final “Total exports to …” row. Use single or combined UTF-8 exports with all configured years and repeated SIPRI notes for each table. Filenames can vary. Unrecognized formats stop the build for review.
3. The cleaner turns each supplier row into one record per year. It keeps SIPRI labels, including historical names, unknown suppliers and asterisks. It collapses identical recipient tables and rejects conflicting copies, invalid numbers and inconsistent totals. Each successful build replaces the generated files in data/processed/, even when the input folder is empty. Validation failures leave the previous results in place. Fix the reported input and rerun before using those results.
4. src/analyze.py calculates five-year totals, supplier shares and dominant suppliers. src/visualize.py bundles the results and map with the website. The timeline reads linked events from data/historical_events.json.
5. requirements.txt lists the current dependencies, pandas and Plotly. .gitignore keeps the environment, caches, raw exports and generated tables out of Git by default. Empty .gitkeep files preserve folders in Git.

## Review the results

Open data/processed/transfers.csv. The first three fields together identify one observation.

| Field | Meaning |
|---|---|
| recipient | SIPRI recipient name |
| supplier | SIPRI supplier name |
| year | Calendar year |
| tiv_millions | Whole millions of SIPRI trend-indicator value, a volume measure. Blank when missing. |
| status | missing means no deliveries identified. zero means a reported 0, which can represent up to 0.5 million TIV. positive means above 0 as displayed. |
| source_file | Filename linking the observation to sources.json |

sources.json preserves each file's original notes, generation date, column names, summary fields and SHA-256 fingerprint. Each summary contains the row label followed by the last four source columns in order. Percentages are retained without validation.

In validation.csv, filter result to rounding_possible. Compare calculated with reported. The difference is calculated minus reported in millions. Checks cover supplier totals, annual totals and the whole period from three directions. Only populated cells count toward observations. All-blank groups stay missing. An exact match is marked exact.

SIPRI rounds displayed figures independently. The check allows half a unit per populated value plus half for the reported total. When the calculated sum is higher, displayed zeros cannot contribute to that excess. Larger discrepancies stop the build. Passing this check means rounding could explain a difference. It cannot rule out small errors. For example, the PKK (Turkiye)* export has three displayed zeros but reports a period total of 1. The cleaner keeps both facts.

## Read the five-year results

Open data/processed/recipient_periods.csv first. Each row covers one recipient and one time period. The map uses leading_suppliers for color and leading_share_pct for intensity on a fixed 0–100 scale. A leader can have less than 50%. This measures share of reported arms transfer volume. Political influence requires additional evidence.

Open data/processed/supplier_shares.csv to see every supplier behind each result. Divide the supplier's summed annual TIV by the sum across all suppliers for that recipient and period, then multiply by 100. This includes unknown suppliers. SIPRI's separately rounded totals can differ. Blank annual cells are skipped. An entirely blank group stays blank.

A tie lists all leaders separated by | and gives each one's individual share. Periods with only missing observations or a recorded total of zero have separate statuses and no assigned leader or percentage. The period_years setting in config.json controls interval length, starting in 1950. The last fixed interval covers 2025 alone and has partial_period set to True. Its total covers less time than a full interval.

## Open and change the dashboard

Double-click docs/index.html in Finder. Keep the other docs files beside it. Click a country or choose a recipient, then drag the timeline or press Play. The opening period is 2020–2024, the last full interval. The largest mapped recipient by volume opens first.

Edit src/web/index.html for layout, style.css for appearance and app.js for map interaction and the Plotly chart. Run python build.py and reload the browser. Files under docs are generated copies. Publishing docs would make the aggregated data public.

The SVG map uses data/countries.geojson from Natural Earth 1:50m Admin 0 Countries (https://github.com/nvkelso/natural-earth-vector), with only ADMIN and ADM0_A3 retained as name and id. Boundaries are fixed across time. Names matching ADMIN map automatically within the configured bounds. If spelling differs, add an entry under aliases in config.json mapping the SIPRI name to ADM0_A3. Unmatched entities remain in the menu. Adjust supplier colors and the default period in config.json.

## Find or add a dataset

Open data/processed/dataset_index.csv in Numbers or Excel. Filter by recipient or source_file. Section numbers start at 1 within each file. The index stays on your Mac and is replaced on every successful build.

1. Copy a single or combined SIPRI annual supplier CSV for the configured years directly into data/raw. Leave the file contents unchanged.
2. In the VS Code terminal in the folder containing build.py, run `.venv/bin/python build.py` on your Mac. This reads all exports and updates the index, tables and dashboard.
3. Check the index for included, duplicate or empty sections. Refresh docs/index.html. Assign new names under regions in config.json if needed and rebuild.

Hover over a country for its name. Select a Major events entry to jump to its period. The arrow opens the source. The selected events are regional context across all recipients.

## Combined downloads and timeline options

Copy an entire SIPRI export into data/raw, then run `python build.py`. The file can contain many tables. Each table is validated separately. Check data/processed/sources.json for section numbers and dispositions.

- **included** means the table contributes once.
- **duplicate** means every supplier, year, value (including missing values) and reported total matched an earlier table. The earlier filename is retained in transfers.csv. Both sections remain documented.
- **empty** means a valid header had no data rows. The recipient cannot be inferred. Check your SIPRI selection to identify missing exports.

If two versions disagree, the build stops before replacing the cleaned data. Keep one verified release for the affected recipient. Removing one copy leaves that recipient visible until all copies are removed.

| Timeline | First and last windows | Output suffix |
|---|---|---|
| Fixed five-year (default) | 1950–1954 through 2025 alone | none |
| Annual | 1950 through 2025 | _annual |
| Rolling five-year | 1950–1954 through 2021–2025 | _rolling |

The suffix precedes .csv in supplier_shares and recipient_periods. Rolling windows advance yearly. The chart labels each by its end year. Shares use summed volumes, so a low-volume year carries less weight. Never sum overlapping periods. Switching modes uses the current end year as the reference.

The Region menu filters both profiles and map shading. Edit regions in config.json to reassign recipients. New unmapped names default to Other. The non_state_recipients list groups recipients separately from sovereign states, without implying opposition status or territorial control. src/web/timeline.js manages these controls.

## Explore the dashboard

Use Map view to compare the leading supplier, a single supplier’s share, transfer volume or concentration. The volume scale stays fixed across time. The profile menu can show only states or only non-state actors. Choosing a country on the map returns to a state profile.

The supplier_hhi column is the sum of squared supplier fractions. A single supplier gives 1, two equal suppliers give 0.5. Zero and missing totals have no concentration score. Grouping unknown suppliers together may increase this score.

Edit non_state_recipients in config.json using exact export labels for new groups. Add timeline entries to data/historical_events.json with a numeric year, title and HTTPS source. These links provide context and do not imply causation. The map views and historical notes live in src/web/views.js.

Run python -m unittest discover -s tests to check ties, zero and missing values, concentration, partial periods and empty inputs. A fresh GitHub checkout needs local CSVs before the dashboard can show data.

## Working with GitHub

In VS Code open the folder containing build.py. The repository is already initialized. Run these commands to check which folder Git tracks, where it uploads and which files have changed.

```sh
git rev-parse --show-toplevel
git remote -v
git status
```

The remote named origin should point to https://github.com/RachelLee57/tracking-middle-east-arms.git. To upload the committed source and connect the local main branch to GitHub, run the following command and sign in if prompted.

```sh
git push -u origin main
```

For later changes, use git add with the specific files you edited, then git commit to save a version and git push to upload it. The original CSVs and generated tables stay local.

Edit a source file on GitHub with the pencil, commit to main, then run git pull --ff-only locally with a clean working tree. Run python build.py and refresh docs/index.html. GitHub edits alone do not rebuild this project. Avoid staging everything while docs is untracked.

Only after reviewing SIPRI reproduction terms and deciding to publish, stage docs with git add docs, commit and push. This includes downloadable aggregates. Configure Pages to publish main /docs on an eligible repository. Repeat the build and docs commit for future releases.

## Updating coverage

Download matching individual or combined supplier exports for the same full range. For a new release, archive the previous inputs outside data/raw, replace the whole set and update end_year. Check validation.csv, the first and last periods, missing years and changed historical totals. Record export dates and release notes. Keep non-state recipients separate from country totals.

A newer present-day boundary file cannot reconstruct the past. For a replacement Natural Earth file retain Polygon/MultiPolygon geometry and rename ADMIN to name and ADM0_A3 to id under properties. Review names, aliases and bounds after rebuilding. Historical boundaries would need a dated layer, sources and a rule for intervals spanning changes. That feature is not implemented.

The two typefaces are bundled in src/web with their OFL licenses from Google Fonts. The build copies them to docs for offline use.

Each build also creates data/processed/Dashboard.html. Double-click it to open a standalone copy. It embeds the data, fonts, map and JavaScript. External source links need internet access. Keep this file private unless cleared for distribution.
