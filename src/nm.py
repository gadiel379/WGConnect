#!/usr/bin/python3 -I
import json,os,re,subprocess,tempfile
from pathlib import Path
os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
db=Path('/etc/wgconnect2/profiles.json')
rule=Path('/etc/NetworkManager/conf.d/96-wgconnect2.conf')
header='# WGConnect 0.2.2\n'
def make(items):
    if not isinstance(items,dict) or any(not re.fullmatch('wc[0-9a-f]{10}',k) for k in items):
        raise ValueError('Lista de interfaces no válida')
    return header+''.join(f'[device-wgconnect-{k}]\nmatch-device=interface-name:{k}\nmanaged=0\n\n' for k in sorted(items))
def write(path,data,mode):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data.encode());f.flush();os.fchmod(f.fileno(),mode)
    os.replace(f.name,path)
def reloadnm():
    subprocess.run(['nmcli','general','reload','conf'],check=True,timeout=20)
def sync():
    data=make(json.loads(db.read_text()))
    prev=rule.read_text() if rule.exists() else ''
    if prev and not prev.startswith(header):raise RuntimeError('Archivo ajeno')
    if data==prev:return
    write(rule,data,0o644)
    try:reloadnm()
    except Exception:
        if prev:write(rule,prev,0o644)
        else:rule.unlink(missing_ok=True)
        raise
if __name__=='__main__':sync()
