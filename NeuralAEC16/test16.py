"""No SSH or hardware required."""
import unittest,json,tempfile
from unittest.mock import patch
from pathlib import Path
import server16 as app
import numpy as np
from bench import pilot,F

class Test16(unittest.TestCase):
    def test_marker(self):
        x=np.random.default_rng(16).normal(size=12*F)
        for t in [1,11]:
            self.assertEqual(pilot(np.roll(x,93),x,t),(93,1.0))

    def test_archive(self):
        d=json.loads(Path('fixed02.json').read_text())
        self.assertEqual([r['key'] for r in d['rows']],['ambient','echo0','echo3','echo6','near','double'])
        self.assertAlmostEqual(np.median(d['gains']),44.18)
        for r in d['rows']:
            self.assertFalse(r['flags'])
            self.assertEqual(len(r['series']['raw']),120)
            if 'trusted' in r:self.assertEqual(len(r['trusted']),4)
        for m in d['mix']:
            self.assertEqual(m['score']['raw'][:2],[0,0])

    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);f=p/'nkf_epoch70.pt';f.touch()
            cfg=dict(root=str(p/'old'),nkf=tmp,exe=str(f),source=str(f))
            got=[]
            def fake(c,mode,route,gain,emit):
                got.append((mode,gain))
                emit({'progress':[2.5]})
                folder=Path(c['root'])/str(len(got));folder.mkdir(parents=True)
                return folder
            app.stop.clear()
            with patch.object(app.stop,'wait',return_value=False),patch.object(app.rem02,'record',fake),patch.object(app,'run',return_value={'ok':1}):
                app.batch(cfg)
            self.assertEqual(got,app.PLAN)
            self.assertEqual(app.state['phase'],'done')
            self.assertEqual(len(list(p.glob('session_*/scores.json'))),1)
if __name__=='__main__':unittest.main()
