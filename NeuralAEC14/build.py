from pathlib import Path
import json

p = Path(__file__).parent
data = {
    k: json.loads((p / (k + ".json")).read_text()) for k in ("speech", "quiet", "gates")
}
(p / "index.html").write_text(
    (p / "page.tpl")
    .read_text(encoding="utf-8-sig")
    .replace("DATA14", json.dumps(data, separators=(",", ":"))),
    encoding="utf8",
)
