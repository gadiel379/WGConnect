import runpy,tempfile,types,os,json,hashlib
from pathlib import Path
from unittest.mock import patch
base=Path(__file__).resolve().parent
for desktop,nm,v in [(True,True,'46'),(True,True,'50'),(False,False,None)]:
 with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,SUDO_UID='1000'):
    m=runpy.run_path(str(base/'wgconnect.py'))['install'].__globals__
    for k in 'DBUENPAS':
        m[k]=Path(tmp)/str(m[k]).lstrip('/')
    m['D'].parent.mkdir()
    def version():
        assert v
        return v
    def mock(*args):
        if args[0]=='systemctl' and args[1] in ['enable','restart'] and args[-1]=='wgconnect2.service':
            m['S'].parent.mkdir(exist_ok=True,parents=True)
            m['S'].write_text('[]')
    m.update(run=mock,version=version,installed=lambda x:True,sp=types.SimpleNamespace(call=lambda *a:0),
      shutil=types.SimpleNamespace(which=lambda x:desktop),pwd=types.SimpleNamespace(getpwuid=lambda x:types.SimpleNamespace(pw_name='tester')),
      os=types.SimpleNamespace(geteuid=lambda:0,getenv=os.getenv,path=os.path,umask=lambda x:None,fchmod=os.fchmod,replace=os.replace),
      Path=lambda p,*a:Path(tmp)/str(p).lstrip('/')/Path(*a))
    m['install'](desktop)
    db=m['D']/'profiles.json'
    key='wcabcdef0001'
    db.write_text(json.dumps({key:{'name':'Test'}}))
    flag=m['S'].parent/key
    flag.touch()
    try:m['maintain'](True)
    except SystemExit as e:assert 'Desconecta' in str(e)
    else:raise AssertionError
    flag.unlink()
    a=m['A']
    old=a.read_text().replace("        elif cmd=='version':print('WGConnect 1.0 RC3')\n",'').replace("'Desconectado' if not a['on'] else ",'')
    assert hashlib.sha256(old.encode()).hexdigest()==m['OLD']
    a.write_text(old)
    unit=m['U']/'wgconnect2.service'
    unit.write_text(unit.read_text().replace('RC3','RC2'))
    m['maintain'](False)
    assert a.read_text()==m['src']['new25']
    m['maintain'](True)
    assert not a.exists() and key in json.loads(db.read_text())
print('OK')
