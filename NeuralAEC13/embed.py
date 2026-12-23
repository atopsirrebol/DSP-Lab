"""Only pass a directory of public synthetic traces here."""
import json,sys,re
from pathlib import Path
db={}
for name in ['linear','tanh']:
    rows=json.loads((Path(sys.argv[1])/(name+'.json')).read_text())
    assert len(rows)==400 and all('target' in r and 'board' not in r for r in rows)
    for r in rows:
        if not (13<=r['t']<17 or 18<=r['t']<29):r['target']=None
    db[name]=rows
p=Path('index.html')
p.write_text(re.sub('(?<=type="application/json">).*?(?=</script>)',json.dumps(db,separators=(',',':')),p.read_text('utf8')),encoding='utf8')