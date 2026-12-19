"""Run all implemented stages from the project directory."""
import json
from pathlib import Path
from src.clean_data import clean
from src.analyze import analyze
from src.visualize import visualize, standalone

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    try:
        config = json.loads((root / "config.json").read_text())
        tables = analyze(clean(root, config), root, config)
        visualize(root, config, tables)
        standalone(root / "docs", root / config["processed"] / "Dashboard.html")
    except (ValueError, OSError, KeyError) as error:
        raise SystemExit(f"Build failed: {error}") from error
