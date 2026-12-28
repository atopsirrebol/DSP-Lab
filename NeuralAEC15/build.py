from pathlib import Path
import json

base = Path(__file__).parent
d = {
    k: json.loads((base / (k + ".json")).read_text())
    for k in ["voice", "noise", "mix", "live"]
    if (base / (k + ".json")).exists()
}
(base / "index.html").write_text(
    (base / "page.tpl")
    .read_text(encoding="utf-8-sig")
    .replace("DATA15", json.dumps(d, separators=(",", ":"))),
    encoding="utf8",
)
