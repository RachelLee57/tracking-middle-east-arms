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


def standalone(out, target):
    """Make an offline copy without uploading its embedded data."""
    import base64
    import re

    page = (out / "index.html").read_text(encoding="utf-8")
    css = (out / "style.css").read_text(encoding="utf-8")
    for font in out.glob("*.ttf"):
        encoded = base64.b64encode(font.read_bytes()).decode("ascii")
        css = css.replace(f"url({font.name})", f"url(data:font/ttf;base64,{encoded})")
    for license_file in out.glob("*-OFL.txt"):
        css += "\n/*" + license_file.read_text(encoding="utf-8").replace("*/", "* /") + "*/"
    page = page.replace('<link rel="stylesheet" href="style.css">', f"<style>{css}</style>")

    def embed(match):
        js = (out / match[1]).read_text(encoding="utf-8")
        js = re.sub("</script", lambda _: r"<\/script", js, flags=re.I)
        return f"<script>{js}</script>"

    page = re.sub(r'<script src="([\w.-]+\.js)"></script>', embed, page)
    target.write_text(page, encoding="utf-8")
