"""Read raw QR bytes. Never execute decoded code."""
import argparse
import hashlib
from pathlib import Path
import zxingcpp
from PIL import Image

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--extract', type=Path, help='write verified files to a new directory')
args = parser.parse_args()
if args.extract:
    args.extract.mkdir(exist_ok=False)
for name in ['agent-linux-x86_64', 'agent', 'digit-linux-x86_64']:
    original = (root/'bin'/name).read_bytes()
    image = Image.open(root/'qr'/(name+'.png')).convert('RGBA').convert('RGB')
    qr = zxingcpp.read_barcode(image)
    if not qr or qr.bytes != original:
        raise SystemExit('Round trip failed: '+name)
    if args.extract:
        with (args.extract/name).open('xb') as output:
            output.write(qr.bytes)
    print(name, len(original), hashlib.sha256(qr.bytes).hexdigest())
