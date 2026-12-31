"""Direct ELF64 byte writer. The parent selects chat vs tool turns and bounds retries.
Bash helpers perform line I/O, JSON, transport and explicitly approved commands."""
import struct,pathlib
base=0x400000
code=bytearray()
labels={};rel=[]
def emit(hexbytes):code.extend(bytes.fromhex(hexbytes))
def mark(k):labels[k]=len(code)
def addr(op,k):
 emit(op);rel.append((len(code),k));emit('00000000')
def jump(op,k):
 emit(op);rel.append((len(code),k,1));emit('00')
# initial envp, argv for /bin/bash -c helper MODE, wait status space
emit('58 4c 8d 64 c4 08 6a00 6a00')
for key in ('init','helper','flag','bash'):addr('68',key)
emit('49 89 e5')
mark('spawn')
emit('6a39 58 0f05 85c0')
jump('75','wait')
emit('49 8b 7d 00 4c89ee 4c89e2 6a3b 58 0f05 6a7f 5f')
jump('eb','exit')
mark('wait')
emit('89c7 498d7528 31d2 4531d2 6a3d 58 0f05 85c0')
jump('78','bad')
emit('418b7d28 85ff')
jump('74','next')
emit('81ff00010000')
jump('75','done')
emit('41ffce')
jump('74','clean')
addr('b8','again')
jump('eb','store')
mark('next')
emit('41be09000000')
addr('b8','user')
mark('store')
emit('49894518')
jump('eb','spawn')
mark('clean')
addr('b8','quit')
jump('eb','store')
mark('done')
emit('c1ef08 83ff02')
jump('75','bad')
emit('31ff')
jump('eb','exit')
mark('bad');emit('6a01 5f')
mark('exit');emit('6a3c 58 0f05')
def string(k,s):
 mark(k);code.extend(s.encode()+b'\0')
for k,s in [('bash','/bin/bash'),('flag','-c'),('init','i'),('again','a'),('user','u'),('quit','q')]:string(k,s)
string('helper',r'''set -eo pipefail
trap 'exit 3' ERR
d=/tmp/g2.$PPID
umask 077
case $0 in
i)mkdir $d
jq -n '{model:env.MODEL,messages:[],tools:[{type:"function",function:{name:"bash",parameters:{type:"object",properties:{command:{type:"string"}},required:["command"]}}}]}' >$d/h
exit 0;;
esac
cd $d
end(){ rm -rf $d;exit "$1"; }
trap 'end 3' ERR
safe(){ tr -d '\000-\010\013-\037\177'; }
case $0 in
u)printf 'you> '
IFS= read -r p||end 2
[[ $p != /quit ]]||end 2
jq --arg p "$p" '.messages+=[{role:"user",content:$p}]' h >t;mv t h;;
q)echo Limit;end 3;;
esac
curl -qfsS -m180 --json @h "$URL"|jq -ec '.choices[0].message|objects' >r
jq -s '.[0].messages+=[.[1]]|.[0]' h r >t;mv t h
if jq -e '.tool_calls[0]' r >/dev/null;then
c=$(jq -er '.tool_calls|select(length==1)[0].function|select(.name=="bash").arguments|fromjson.command|strings' r)
f=s
LC_ALL=C
[[ $c != *[![:print:]]* ]]||f=q
printf "bash: %$f\nApprove [y/N]? " "$c"
o=Denied
if IFS= read -r a && [[ $a = y ]];then
o=$(cd "$OLDPWD"&&unset URL OPENAI_API_KEY&&timeout 10 bash -c "$c" </dev/null 2>&1|head -c4096||:)
safe<<<"$o"
fi
jq --arg o "$o" '.messages+=[{role:"tool",tool_call_id:.messages[-1].tool_calls[0].id,content:$o}]' h >t;mv t h
exit 1
fi
jq -er '.content|strings' r|safe
exit 0''')
start=64+2*56
for pos,k,*short in rel:
 if short:struct.pack_into('b',code,pos,labels[k]-pos-1)
 else:struct.pack_into('<I',code,pos,base+start+labels[k])
n=start+len(code)
elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\2\1\1',2,62,1,base+start,64,0,0,64,56,2,0,0,0)
elf+=struct.pack('<II6Q',1,5,0,base,base,n,n,4096)+struct.pack('<II6Q',0x6474e551,6,0,0,0,0,0,16)
p=pathlib.Path(__file__).resolve().parents[1]/'bin/agent-linux-x86_64';p.write_bytes(elf+code);p.chmod(0o755);print(n)
