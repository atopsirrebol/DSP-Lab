import json,unittest
import numpy as np
from metrics import fit,match,Path
class Tests(unittest.TestCase):
    def test_projection(self):
        rng=np.random.default_rng(17)
        s,e=rng.normal(size=(2,2000))
        e+=.3*s
        row=fit(s,e,.6*s-.1*e)
        self.assertEqual(row[-2:],[.6,-.1])
        self.assertAlmostEqual(sum(row[3:7]),100,places=2)
    def test_control(self):
        x=np.random.default_rng(17).normal(size=96000)
        self.assertEqual(match(x,-x)[0],-1)
    def test_archive(self):
        d=json.loads(Path('metrics.json').read_text())
        self.assertEqual(len(d['real']),6)
        for case in d['mix'].values():
            for row in case.values():self.assertAlmostEqual(sum(row[3:7]),100,places=2)
        for k,v in d['real']['double'].items():
            if k in ('nkf','aec3','xmos'):self.assertLess(abs(v['match'][0]),v['match'][1])
if __name__=='__main__':unittest.main()
