from pathlib import Path
import json
data=json.loads(Path('fixed02.json').read_text())
assert len(data['rows'])==6 and all(not r['flags'] for r in data['rows'])
Path('index.html').write_text(Path('page.tpl').read_text(encoding='utf-8-sig').replace('__DATA__',json.dumps(data,allow_nan=False)),encoding='utf8')
