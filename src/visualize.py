"""Bundle static files so the site also works directly from Finder."""
from html import escape
import json
import shutil
from plotly.offline import get_plotlyjs


def visualize(root, config, tables):
    out = root / "docs"
    out.mkdir(exist_ok=True)
    world = json.loads((root / "data/countries.geojson").read_text())
    west, south, east, north = config["bounds"]
    countries = []
    for f in world["features"]:
        g = f["geometry"]
        polygons = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        rings = [ring for polygon in polygons for ring in polygon
                 if any(west-2 <= x <= east+2 and south-2 <= y <= north+2 for x,y in ring)]
        if rings:
            countries.append(dict(**f["properties"], rings=rings))
    events = json.loads((root / "data/historical_events.json").read_text(encoding="utf-8"))
    for event in events:
        if not (isinstance(event.get("year"), int) and event.get("title")
                and event.get("source", "").startswith("https://")):
            raise ValueError(f"Invalid historical event: {event}")
    timelines = {}
    for mode, (shares, summary) in tables.items():
        visible = shares.loc[shares.tiv_millions.notna(),
                             ["recipient", "supplier", "period_start", "share_pct", "tiv_millions"]]
        timelines[mode] = dict(periods=json.loads(summary.to_json(orient="records")),
                               shares=json.loads(visible.to_json(orient="records")))
    data = dict(config=config, events=events, countries=countries, timelines=timelines)
    for file in (root / "src/web").iterdir():
        if file.name == "index.html":
            template = file.read_text(encoding="utf-8")
            (out / file.name).write_text(template.replace("{{title}}", escape(config["title"])), encoding="utf-8")
        elif file.suffix in { ".css", ".js", ".ttf", ".txt"}:
            shutil.copyfile(file, out / file.name)
    (out / "dataset.js").write_text("const DATA = " + json.dumps(data) + ";")
    (out / "plotly.min.js").write_text(get_plotlyjs(), encoding="utf-8")
    print("Dashboard ready in docs/index.html")
