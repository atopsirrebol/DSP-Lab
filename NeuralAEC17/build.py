from pathlib import Path
import json
p=Path(__file__).resolve().parent
data=json.loads((p/'metrics.json').read_text())
page=(p/'page.tpl').read_text(encoding='utf-8-sig').replace('__DATA__',json.dumps(data,allow_nan=False))
(p/'index.html').write_text(page,encoding='utf8')
