import json, random, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'inference'))
from train import GLYPHS
a,b=json.loads((root/'inference/weights.json').read_text())
exe=root/'bin/digit-linux-x86_64'
def classify(g):
    return int(subprocess.check_output([exe,g]))
def reference(g):
    def layer(x,weights):
        return [sum(v*w for v,w in zip(x,row)) for row in weights]
    h=layer(list(map(int,g))+[1],a)
    scores=layer([max(0,v) for v in h],b)
    return max(range(10),key=scores.__getitem__)
for i,g in enumerate(GLYPHS):
    assert classify(g)==i
rng=random.Random(321)
for _ in range(256):
    g=format(rng.randrange(32768),'015b')
    assert classify(g)==reference(g)
for g in ['', '1'*14, '1'*16, '2'*15]:
    assert subprocess.run([exe,g]).returncode==2
print('PASS: 10 training glyphs, 256 reference comparisons, 4 malformed inputs')
