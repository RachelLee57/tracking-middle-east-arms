# Arming the Middle East: Mapping Global Influence

## Source and limitations

- This dashboard visualizes [SIPRI Arms Transfers Database](https://www.sipri.org/databases/armstransfers) data on major conventional arms.
- TIV measures transfer volume. Supplier shares alone cannot establish political influence or spending.
- Blanks mean no deliveries were identified. Recorded zeros can represent small deliveries.
- Rounding can affect close rankings. The final period covers 2025 alone.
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
2. build.py reads config.json for the project title, paths and inclusive years. It calls src/clean_data.py, which locates the Supplier header beneath SIPRI's notes, verifies the annual columns and four summary fields, and reads the recipient from the final “Total exports to …” row. Use one recipient per UTF-8 comma-separated export with all configured years. Filenames can vary. Unrecognized formats stop the build for review.
3. The cleaner turns each supplier row into one record per year. It keeps SIPRI labels, including historical names, unknown suppliers and asterisks. It rejects repeated recipient/supplier/year combinations, invalid numbers and inconsistent totals. Each successful build replaces the generated files in data/processed/, even when the input folder is empty. Validation failures leave the previous results in place. Fix the reported input and rerun before using those results.
4. src/analyze.py calculates five-year totals, supplier shares and dominant suppliers. src/visualize.py bundles the results and map with the website. Historical events are reserved for a future stage.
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

Open data/processed/recipient_periods.csv first. Each row covers one recipient and one time period. The future map will use leading_suppliers for color and leading_share_pct for intensity on a fixed 0–100 scale. A leader can have less than 50%. This measures share of reported arms transfer volume. Political influence requires additional evidence.

Open data/processed/supplier_shares.csv to see every supplier behind each result. Divide the supplier's summed annual TIV by the sum across all suppliers for that recipient and period, then multiply by 100. This includes unknown suppliers. SIPRI's separately rounded totals can differ. Blank annual cells are skipped. An entirely blank group stays blank.

A tie lists all leaders separated by | and gives each one's individual share. Periods with only missing observations or a recorded total of zero have separate statuses and no assigned leader or percentage. The period_years setting in config.json controls interval length, starting in 1950. The last interval covers 2025 alone and has partial_period set to True. Its total covers less time than a full interval.

## Open and change the dashboard

Double-click docs/index.html in Finder. Keep the other docs files beside it. Click a country or choose a recipient, then drag the timeline or press Play. The opening period is 2020–2024, the last full interval. The largest mapped recipient by volume opens first.

Edit src/web/index.html for layout, style.css for appearance and app.js for map interaction and the Plotly chart. Run python build.py and reload the browser. Files under docs are generated copies. Publishing docs would make the aggregated data public.

The SVG map uses data/countries.geojson from Natural Earth 1:50m Admin 0 Countries (https://github.com/nvkelso/natural-earth-vector), with only ADMIN and ADM0_A3 retained as name and id. Boundaries are fixed across time. Names matching ADMIN map automatically within the configured bounds. If spelling differs, add an entry under aliases in config.json mapping the SIPRI name to ADM0_A3. Add optional label positions by code as [longitude, latitude]. Unmatched entities remain in the menu. Adjust supplier colors and the default period in config.json.

## Put only this project on GitHub

At setup, the Git root was the parent Github Projects folder. Do not push that folder. In VS Code open Arming the Middle East itself. To create an independent local repository inside it, run these commands once from the folder containing build.py.

```sh
git init -b main
git rev-parse --show-toplevel
```

The printed path should end in Arming the Middle East. Select that repository in VS Code if two appear. To start with source only, leave docs untracked and stage just these paths.

```sh
git add .gitignore README.md config.json build.py requirements.txt src data/countries.geojson data/historical_events.json data/raw/.gitkeep data/processed/.gitkeep
git diff --cached --name-only
```

Check the list before committing. Keep CSVs, .venv and docs/dataset.js out of this first commit. Create an empty private repository on GitHub without a README or license. Replace YOUR-USERNAME with your account name.

```sh
git commit -m "Add dashboard source"
git remote add origin https://github.com/YOUR-USERNAME/middle-east-arms-map.git
git push -u origin main
```

Edit a source file on GitHub with the pencil, commit to main, then run git pull --ff-only locally with a clean working tree. Run python build.py and refresh docs/index.html. GitHub edits alone do not rebuild this project. Avoid staging everything while docs is untracked.

Only after reviewing SIPRI reproduction terms and deciding to publish, stage docs with git add docs, commit and push. This includes downloadable aggregates. Configure Pages to publish main /docs on an eligible repository. Repeat the build and docs commit for future releases.

## Updating coverage

Download matching single-recipient supplier exports for the same full range. For a new release, archive the previous inputs outside data/raw, replace the whole set and update end_year. Check validation.csv, the first and last periods, missing years and changed historical totals. Record export dates and release notes. Keep non-state recipients separate from country totals.

A newer present-day boundary file cannot reconstruct the past. For a replacement Natural Earth file retain Polygon/MultiPolygon geometry and rename ADMIN to name and ADM0_A3 to id under properties. Review names, aliases, labels and bounds after rebuilding. Historical boundaries would need a dated layer, sources and a rule for intervals spanning changes. That feature is not implemented.

The two typefaces are bundled in src/web with their OFL licenses from Google Fonts. The build copies them to docs for offline use.
