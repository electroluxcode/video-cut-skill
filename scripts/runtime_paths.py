from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BROWSER = ROOT / "web-ui/index.html"
ENGINE = BROWSER.with_name("technique_browser_engine.js")
WORKSPACE = Path.home() / ".video-cut-skill" / "workspace"
