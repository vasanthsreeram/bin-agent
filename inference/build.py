"""Emit a syscall-only Linux x86-64 classifier. No compiler or assembler."""
from pathlib import Path
import struct
import json

root = Path(__file__).resolve().parents[1]
a, b = json.loads((root/'inference/weights.json').read_text())
assert [len(a),len(b)] == [16,10] and all(len(row)==16 for row in a+b)
code = bytearray()
labels = {}
patches = []
def emit(s):
    code.extend(bytes.fromhex(s))
def label(name):
    labels[name] = len(code)
def rel(op, name, width=1):
    emit(op)
    patches.append((len(code), name, width))
    code.extend(bytes(width))

# Require exactly one argument. Reserve two buffers of 16 int32 elements.
emit('48833c2402')
rel('0f85','error',4)
emit('488b742410 4881ec80000000 31c9')
label('parse')
emit('0fb6040e 83e830 83f801')     # input[i] - '0' must be 0 or 1
rel('0f87','error',4)
emit('89048c ffc1 83f90f')
rel('75','parse')
emit('807e0f00')
rel('0f85','error',4)
emit('c744243c01000000')            # final input coordinate is the bias
rel('488d15','weights',4)           # rdx = weights
emit('4889e6 488d7c2440 4531c0')     # source, destination, zero register
for layer, count in [('hidden',16),('out',10)]:
    if layer=='out':
        emit('488d742440 4889e7')   # swap buffers
    emit('41b9'+struct.pack('<I',count).hex())
    label(layer)
    emit('31c0 31c9')               # accumulator, column
    label(layer+'dot')
    emit('440fbe12 440faf148e 4401d0') # signed byte weight * i32 input
    emit('48ffc2 ffc1 83f910')
    rel('75',layer+'dot')
    if layer=='hidden':
        emit('85c0 410f48c0')       # ReLU with cmovs eax,r8d
    emit('ab 41ffc9')               # store result, decrement row count
    rel('75',layer)
emit('8b0424 31d2 b901000000')     # score[0], best class, index
label('argmax')
emit('8b348c 39c6 0f4fd1 0f4fc6') # update index and score
emit('ffc1 83f90a')
rel('75','argmax')
emit('80c230 881424 c64424010a')    # ASCII class, newline
emit('6a0158 89c7 4889e6 6a025a 0f05 31ff')
rel('eb','exit')
label('error')
emit('6a025f')
label('exit')
emit('6a3c58 0f05')
label('weights')
for row in a+b:
    code.extend(struct.pack('16b',*row))
for pos,k,n in patches:
    code[pos:pos+n]=(labels[k]-pos-n).to_bytes(n,'little',signed=True)
base=0x400000
size=176+len(code)
elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\2\1\1',2,62,1,base+176,64,0,0,64,56,2,0,0,0)
elf+=struct.pack('<II6Q',1,5,0,base,base,size,size,4096)
elf+=struct.pack('<II6Q',0x6474e551,6,0,0,0,0,0,16)
target=root/'bin/digit-linux-x86_64'
target.write_bytes(elf+code)
target.chmod(0o755)
print(size)
