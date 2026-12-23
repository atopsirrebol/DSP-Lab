"""Refresh the self-contained public examples in place."""
from pathlib import Path
import sys,json,re
import numpy as np
db={}
for name in ('linear','drive'):
    for delay in ('0','16','48'):
        a=np.fromfile(Path(sys.argv[1])/(name+'.'+delay+'.pkt'),'<f4').reshape(375,304)
        db[name+delay]=[[float(f'{v:.5g}') for v in row] for row in a[:,:48]]
p=Path('index.html')
p.write_text(re.sub(r'(?<=type="application/json">).*?(?=</script>)',
                    json.dumps(db,separators=(',',':'),allow_nan=False),p.read_text('utf8')),encoding='utf8')