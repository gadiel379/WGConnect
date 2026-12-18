#!/usr/bin/python3 -I
# Creado y desarrollado por Ing. Gadiel A. Ortiz Gutiérrez
import os,sys,json,pwd,subprocess as sp,tempfile,shutil,time,hashlib,platform
from pathlib import Path
NAMES={'new25': 'wgc2.py', 'js24': 'gnome50.js', 'js46': 'gnome46.js', 'helper25': 'import.py', 'rule25': 'polkit.rules', 'service': 'wgconnect2.service', 'meta': 'metadata.json', 'nm': 'nm.py', 'sync': 'wgconnect2-nm.service', 'watch': 'wgconnect2-nm.path'}
src={k:(Path(__file__).resolve().parent/"src"/v).read_text() for k,v in NAMES.items()}
OLD='bce4b10d586393ae98aa20433c035694d8cf5a6f35eb424c630a8917f6978359'
os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
D=Path('/etc/wgconnect2')
B=Path('/usr/local/bin')
U=Path('/etc/systemd/system')
E=Path('/usr/share/gnome-shell/extensions/wgconnect@local')
N=Path('/etc/NetworkManager/conf.d/96-wgconnect2.conf')
P=Path('/etc/polkit-1/rules.d/00-wgconnect-025.rules')
A=B/'wgc2'
S=Path('/run/wgconnect2/status.json')
def run(*a):
    sp.run(a,check=True)
def verify():
    ok=True
    for p,key in [(A,'new25'),(E/'extension.js','js24')]:
        if key=='js24' and not E.exists():continue
        if key=='js24':key=menu()
        same=p.is_file() and p.read_bytes()==src[key].encode()
        ok &= same
        if key=='new25' and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()=='5322fd49eca2330a9eb6ac19a82f7daefa6b4618932e6ade4c83bc96b3e7ec60':print(p,'versión anterior 0.2.5 reconocida');continue
        print(p,'coincide' if same else 'diferente o ausente')
    for test in ('is-active','is-enabled'):
        yes=sp.call(['systemctl',test,'--quiet','wgconnect2.service'])==0
        print(('✓ ' if yes else '✗ ') + ('Servicio activo' if test=='is-active' else 'Inicio automático del servicio habilitado'));ok &= yes
    try:
        rows=json.loads(S.read_text())
        print('Perfiles detectados',len(rows))
        for r in rows:
            print(r['id'],'apagado' if not r['on'] else 'enlace reciente' if 0<time.time()-r['stamp']<180 else 'sin enlace reciente')
    except Exception:
        print('Estado inaccesible');ok=False
    return ok
def version():
    return sp.check_output(['gnome-shell','--version'],text=True).split()[-1].split('.')[0]
def menu():
    return 'js46' if shutil.which('gnome-shell') and version()=='46' else 'js24'
def files(desktop,nm,user,uid):
    f={A:src['new25'],U/'wgconnect2.service':src['service']}
    if desktop:
        f.update({E/'extension.js':src[menu()],E/'metadata.json':json.dumps(dict(json.loads(src['meta']),**{'shell-version':[version()]})),P:src['rule25'].replace('USERNAME',json.dumps(user)),B/'wgc2-import-only':src['helper25'].replace('AUTHORIZED_UID',str(uid))})
    if nm:
        f.update({B/'wgc2-nm-sync':src['nm'],U/'wgconnect2-nm.path':src['watch'],U/'wgconnect2-nm.service':src['sync']})
    return f
def put(p,s,mode):
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:
        t.write(s.encode());t.flush();os.fchmod(t.fileno(),mode)
    os.replace(t.name,p)
def installed(x):
    return sp.run(['dpkg-query','-W','-f=${db:Status-Status}',x],capture_output=True,text=True).stdout=='installed'
def plan():
    print('✓ GNOME',version(),'detectado',flush=True)
    if version() not in ('46','50'):sys.exit('Versión sin soporte')
    for p in [D,E,N,P,*files(True,True,'test',1000),S.parent,U/'wgconnect.service',B/'wgconnect']:
        if os.path.lexists(p):sys.exit('Ruta ocupada '+str(p))
    missing=[x for x in ['wireguard-tools','iproute2','zenity','pkexec','polkitd'] if not installed(x)]
    if missing:run('apt-get','-s','install','--no-upgrade','--no-remove','--no-install-recommends',*missing)
    else:print('✓ Dependencias instaladas')
def install(desktop, launcher=False):
    if os.geteuid():sys.exit('Ejecuta con sudo.')
    uid=int(os.getenv('SUDO_UID','0'));user=pwd.getpwuid(uid).pw_name
    if desktop and (not uid or not shutil.which('gnome-shell') or version() not in ('46','50')):
        sys.exit('Usa sudo desde tu usuario de GNOME 46 o 50 o elige consola.')
    nm=bool(shutil.which('nmcli'))
    f=files(desktop,nm,user,uid)
    for p in [D,E,N,P,*files(desktop,True,user,uid),B/'wgc2-import-only',S.parent,U/'wgconnect.service',B/'wgconnect',Path('/etc/systemd/system/multi-user.target.wants/wgconnect2.service')]:
        if os.path.lexists(p):sys.exit('Instalación existente o ruta ocupada. Sin cambios. '+str(p))
    deps=['wireguard-tools','iproute2']+(['zenity','pkexec','polkitd'] if desktop else [])
    deps=[x for x in deps if not installed(x)]
    if deps:run('apt-get','-s','install','--no-upgrade','--no-remove','--no-install-recommends',*deps)
    if deps:run('apt-get','install','--no-upgrade','--no-remove','--no-install-recommends',*deps)
    os.umask(0o022)
    units=['wgconnect2.service']
    if nm:units.insert(0,'wgconnect2-nm.path')
    written=[];enabled=[]
    Path('/etc/wireguard').mkdir(mode=0o700,exist_ok=True)
    D.mkdir(mode=0o700)
    try:
        put(D/'profiles.json','{}',0o600)
        for p,s in f.items():
            p.parent.mkdir(parents=True,exist_ok=True)
            if os.path.lexists(p):raise FileExistsError(p)
            put(p,s,0o755 if p.parent==B else 0o644);written.append(p)
        run('systemctl','daemon-reload')
        for unit in units:
            enabled.append(unit);run('systemctl','enable','--now',unit)
        for _ in range(30):
            if S.is_file():break
            time.sleep(.5)
        if not verify():raise RuntimeError('Servicio sin estado válido')
    except BaseException:
        for unit in reversed(enabled):run('systemctl','disable','--now',unit)
        for p in reversed(written):p.unlink(missing_ok=True)
        run('systemctl','daemon-reload')
        if (D/'profiles.json').read_text()=='{}':
            (D/'profiles.json').unlink();(D/'lock').unlink(missing_ok=True)
            if not any(D.iterdir()):D.rmdir()
        if desktop and E.exists() and not any(E.iterdir()):E.rmdir()
        for n in ('ready','status.json'):(S.parent/n).unlink(missing_ok=True)
        if S.parent.exists() and not any(S.parent.iterdir()):S.parent.rmdir()
        raise
    if launcher:return
    print('Instalación completada correctamente.')
    if desktop:print('Cierra sesión, vuelve a entrar y ejecuta gnome-extensions enable wgconnect@local')
def maintain(remove):
    if os.geteuid():sys.exit('Usa sudo.')
    uid=int(os.getenv('SUDO_UID','0'))
    desktop=E.is_dir()
    nm=(B/'wgc2-nm-sync').exists()
    f=files(desktop,nm,pwd.getpwuid(uid).pw_name,uid)
    unit=U/'wgconnect2.service'
    old=hashlib.sha256(A.read_bytes()).hexdigest()==OLD
    for p,data in f.items():
        if old and p==unit:data=data.replace('RC3','RC2')
        if p.is_symlink() or not p.is_file() or (p.read_text()!=data and not (old and p==A)):
            sys.exit('Archivo diferente o ausente: '+str(p))
    ids=json.loads((D/'profiles.json').read_text())
    import re
    for k in ids:
        if not re.fullmatch('wc[0-9a-f]{10}',k):sys.exit('Perfil desconocido')
        if (S.parent/k).exists() or Path('/sys/class/net',k).exists():
            sys.exit('Desconecta los perfiles antes del mantenimiento desde una conexión independiente.')
    if any(x['on'] for x in json.loads(S.read_text())):sys.exit('Perfil activo')
    if remove:
        if N.exists():
            mod={'__name__':'nm'}
            exec(src['nm'],mod)
            if not nm or N.is_symlink() or N.read_text()!=mod['make'](ids):sys.exit('Regla de red diferente')
        if nm:
            run('systemctl','disable','--now','wgconnect2-nm.path')
            run('systemctl','stop','wgconnect2-nm.service')
        run('systemctl','disable','--now',unit.name)
        if nm and N.exists():
            N.unlink()
            run('nmcli','general','reload','conf')
        for p in f:p.unlink()
        if desktop and not any(E.iterdir()):E.rmdir()
        for p in [S,S.parent/'ready']:p.unlink(missing_ok=True)
        if S.parent.exists() and not any(S.parent.iterdir()):S.parent.rmdir()
        run('systemctl','daemon-reload')
        print('Desinstalado. Perfiles conservados en',D)
        return
    if not old:
        print('RC3 ya instalada');return
    backup={p:p.read_text() for p in (A,unit)}
    def apply(values):
        for p,data in values.items():put(p,data,0o755 if p==A else 0o644)
        run('systemctl','daemon-reload')
        run('systemctl','restart',unit.name)
        for _ in range(30):
            if S.exists():return
            time.sleep(.5)
        raise RuntimeError('Sin estado del servicio')
    try:
        apply({p:f[p] for p in backup})
        if not verify():raise RuntimeError('Verificación fallida')
    except BaseException:
        apply(backup)
        raise
    print('Actualización completada')
if __name__=='__main__':
    args=sys.argv[1:]
    launcher=args in (['ubuntu','--lanzador'],['consola','--lanzador'],['plan','--lanzador'])
    if launcher:args=args[:1]
    else:
        print('WGConnect V1.0 RC3')
        print('Creado y desarrollado por Ing. Gadiel A. Ortiz Gutiérrez',flush=True)
    for key in ('new25','nm','helper25'):compile(src[key],key,'exec')
    if args==['plan']:plan()
    elif args==['verificar']:sys.exit(0 if verify() else 1)
    elif args in (['ubuntu'],['consola']):install(args==['ubuntu'],launcher)
    elif args==['actualizar']:maintain(False)
    elif args==['desinstalar']:maintain(True)
    elif args==['prueba']:print('Sintaxis Python correcta')
    else:sys.exit('Opciones: plan | ubuntu | consola | verificar | actualizar | desinstalar | prueba')
