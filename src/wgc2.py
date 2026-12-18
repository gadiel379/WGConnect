#!/usr/bin/python3 -I
import os,sys,subprocess as sp,ipaddress as ip,json,configparser,base64,signal,time,re,secrets,fcntl,tempfile,contextlib
from pathlib import Path
D=Path('/etc/wgconnect2')
R=Path('/run/wgconnect2')
S=R/'status.json'
exe='/usr/local/bin/wgc2'
os.environ.update(PATH='/usr/sbin:/usr/bin:/sbin:/bin',WG_ENDPOINT_RESOLUTION_RETRIES='1')
def call(*args,timeout=12):
    return sp.run(args,check=True,capture_output=True,text=True,timeout=timeout).stdout.strip()
def write(path,data,mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data.encode()); f.flush(); os.fchmod(f.fileno(),mode)
    os.replace(f.name,path)
def check(cond,msg='Formato de perfil incompatible'):
    if not cond:raise ValueError(msg)
def name(s):
    check(re.fullmatch(r'[\w .-]{1,32}',s) and s.strip()==s and s.strip('.') and not s.startswith('-'),'Nombre inválido (1 a 32 caracteres)')
    return s
def parse(raw,routes=None):
    check(len(raw)<=32768)
    c=configparser.ConfigParser(interpolation=None,delimiters=('=',),inline_comment_prefixes=('#',';'))
    c.read_string(raw.lstrip('\ufeff'))
    check(set(c.sections())=={'Interface','Peer'} and not c.defaults())
    a,p=c['Interface'],c['Peer']
    check(not set(a)-{'privatekey','address','dns','mtu'} and not set(p)-{'publickey','presharedkey','endpoint','persistentkeepalive','allowedips'},'Solo perfiles de un par, sin scripts ni directivas adicionales')
    addr=ip.IPv4Interface(a['address']).ip
    check(addr.is_private and not (addr.is_loopback or addr.is_multicast or addr.is_unspecified or addr.is_link_local))
    endpoint=p['endpoint'].lower()
    m=re.fullmatch(r'([a-z0-9][a-z0-9.-]{0,251}):(\d{1,5})',endpoint)
    check(m and 1<=int(m[2])<=65535)
    nets=list(ip.collapse_addresses(ip.IPv4Network(x.strip(),strict=False) for x in (routes or p['allowedips']).split(',')))
    allowed=[ip.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']]
    check(0<len(nets)<=32 and all(any(n.subnet_of(t) for t in allowed) for n in nets),'Indica rutas IPv4 privadas específicas')
    check(any(addr in n for n in nets),'Incluye la red de la IP VPN en las rutas')
    def key(x):
        b=base64.b64decode(x,validate=True);check(len(b)==32 and any(b))
        return base64.b64encode(b).decode()
    mtu=int(a.get('mtu','1380'));check(1280<=mtu<=1500)
    pub=key(p['publickey'])
    conf=f"[Interface]\nPrivateKey = {key(a['privatekey'])}\nAddress = {addr}/32\nMTU = {mtu}\n[Peer]\nPublicKey = {pub}\n"
    if 'presharedkey' in p:conf+=f"PresharedKey = {key(p['presharedkey'])}\n"
    rs=', '.join(map(str,nets))
    conf+=f"Endpoint = {endpoint}\nAllowedIPs = {rs}\nPersistentKeepalive = 25\n"
    return dict(ip=str(addr),routes=rs,endpoint=endpoint,pub=pub,conf=conf)
def profiles():
    return json.loads((D/'profiles.json').read_text())
def save(db):write(D/'profiles.json',json.dumps(db))
@contextlib.contextmanager
def lock():
    with (D/'lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);yield
def add(db,n,raw,routes=None,boot=False):
    check(all(x['name'].casefold()!=n.casefold() for x in db.values()),'Nombre duplicado')
    item=parse(raw,routes)
    check(not any(x['conf']==item['conf'] for x in db.values()),'Perfil duplicado')
    k='wc'+secrets.token_hex(5)
    check(k not in db)
    db[k]=dict(item,name=name(n),boot=boot,auto=True)
    return k
def exists(k):return Path('/sys/class/net',k).exists()
def owned(k):
    try:return (R/(k+'.owner')).read_text()==Path('/sys/class/net',k,'ifindex').read_text()
    except OSError:return False
def down(k):
    if owned(k):call('ip','link','del','dev',k)
    (R/(k+'.owner')).unlink(missing_ok=True)
def conflict(p,rows):
    for route in rows:
        dst=route.get('dst','default')
        if dst=='default':continue
        net=ip.ip_network(dst,strict=False)
        for x in p['routes'].split(', '):
            n=ip.ip_network(x)
            if not n.overlaps(net):continue
            # Solo se permite una ruta de host sobre una LAN conectada.
            if n.prefixlen==32 and net.prefixlen<32 and route.get('scope')=='link' and route.get('dev','').startswith(('en','eth','wl')):continue
            return str(net)
    return ''
@contextlib.contextmanager
def standard(k,p):
    check(re.fullmatch('wc[0-9a-f]{10}',k),'ID inesperado')
    path=Path('/etc/wireguard')/(k+'.conf')
    with path.open('x') as f:
        try:
            os.fchmod(f.fileno(),0o600)
            f.write(p['conf']);f.flush()
            yield path
        finally:
            st=os.fstat(f.fileno())
            if path.exists() and os.path.samestat(st,path.lstat()):path.unlink()
def up(k,p):
    check(not exists(k),'Nombre de interfaz ocupado')
    hit=conflict(p,json.loads(call('ip','-j','-4','route','show','table','all')))
    check(not hit,'Conflicto de ruta '+hit)
    with standard(k,p) as path:
        call('wg-quick','up',str(path),timeout=35)
    write(R/(k+'.owner'),Path('/sys/class/net',k,'ifindex').read_text())
def change(cmd,k,args):
    with lock():
        db=profiles()
        if cmd=='import':
            add(db,args[0],sys.stdin.read(32769),args[1])
        else:
            check(k in db)
            p=db[k]
            if cmd in ('boot','auto'):p[cmd]=args[0]=='1'
            elif cmd=='rename':
                check(not any(j!=k and a['name'].casefold()==args[0].casefold() for j,a in db.items()),'Nombre duplicado')
                p['name']=name(args[0])
            elif cmd=='delete':
                check(not exists(k) and not (R/k).exists(),'Desconecta primero')
                (D/(k+'.conf')).unlink(missing_ok=True);del db[k]
            elif cmd=='on':
                if not owned(k):up(k,p)
                write(R/k,'1')
            elif cmd=='off':
                write(R/k,'0');down(k);(R/k).unlink()
            else:raise ValueError('Acción desconocida')
        save(db)
def daemon():
    stopping=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGTERM,stop)
    R.mkdir(exist_ok=True,mode=0o755)
    os.chmod(R,0o755)
    memo={}
    if not (R/'ready').exists():
        for k,p in profiles().items():
            if p['boot']:write(R/k,'1')
        write(R/'ready','1')
    while not stopping:
        rows=[]
        for k,p in profiles().items():
            now=int(time.time()); m=memo.setdefault(k,dict(next=0,start=0,error=''))
            row={x:p[x] for x in ('ip','name','boot','auto')}
            row.update(id=k,on=(R/k).exists(),rx=0,tx=0,start=0,stamp=0,msg='')
            try:
                if row['on'] and not owned(k) and not p['auto'] and m['start']:
                    (R/k).unlink(missing_ok=True);row['on']=False
                if row['on'] and not owned(k) and now>=m['next']:
                    with lock():
                        if (R/k).exists() and not owned(k):
                            m.update(next=now+35,error='')
                            up(k,p)
                if owned(k):
                    if not m['start']:m.update(start=now,error='',next=now+35)
                    stamp=int(call('wg','show',k,'latest-handshakes').split()[1])
                    rx,tx=map(int,call('wg','show',k,'transfer').split()[1:3])
                    row.update(stamp=stamp,start=m['start'],rx=rx,tx=tx)
                    if p['auto'] and now-stamp>=180 and now>=m['next']:
                        m['next']=now+35
                        call('wg','set',k,'peer',p['pub'],'endpoint',p['endpoint'])
                else:
                    m['start']=0
                    if not row['on']:m.update(next=0,error='')
                    elif not p['auto'] and m['next']:
                        with lock():
                            if not owned(k):(R/k).unlink(missing_ok=True)
            except Exception as e:
                m['error']=str(e) if isinstance(e,ValueError) else 'Comprueba DNS, red y rutas'
                m['next']=now+35
            if not p['auto'] and row['on'] and not owned(k) and m['error']:
                (R/k).unlink(missing_ok=True)
            if row['stamp'] and now-row['stamp']<180:m['error']=''
            row['msg']=m['error']
            rows.append(row)
        write(S,json.dumps(rows),0o644)
        time.sleep(2)
    for k in profiles():
        if owned(k):down(k)
    S.unlink(missing_ok=True)
def fields(p):
    return {'Servidor y puerto':p['endpoint'],'IP VPN':p['ip'],'Rutas privadas':p['routes'],
            'MTU':re.search(r'^MTU = (\d+)$',p['conf'],re.M)[1],
            'Reconexión automática':'Sí' if p['auto'] else 'No',
            'Iniciar con el equipo':'Sí' if p['boot'] else 'No'}
def updated(p,d):
    check(set(d)==set(fields(p)))
    for x in d.values():check(type(x)==str and 0<len(x)<=1024 and x.isprintable() and not set(x)&set('#;'))
    endpoint,addr,routes,mtu,auto,boot=[d[k] for k in fields(p)]
    check(auto in ('Sí','No') and boot in ('Sí','No') and re.fullmatch('[0-9]{4}',mtu))
    chain={'Address':str(ip.IPv4Address(addr))+'/32','Endpoint':endpoint,'MTU':mtu,'AllowedIPs':routes}
    data='\n'.join(key+' = '+chain[key] if (key:=line.partition(' = ')[0]) in chain else line for line in p['conf'].splitlines())
    parsed=parse(data,routes)
    return dict(p,**parsed) | {'auto':auto=='Sí','boot':boot=='Sí'}
def edit(k):
    signal.alarm(900)
    p=profiles()[k]
    print(json.dumps(fields(p)),flush=True)
    line=sys.stdin.readline(8193)
    if not line:return
    check(len(line)<8193)
    item=updated(p,json.loads(line))
    with lock():
        db=profiles()
        check(db.get(k)==p,'Perfil modificado, vuelve a abrirlo')
        check(not any(j!=k and v['conf']==item['conf'] for j,v in db.items()),'Perfil duplicado')
        db[k]=item
        save(db)
    print('OK',flush=True)
def ui(cmd):
    def z(*args):return call('/usr/bin/zenity','--title=WireGuard Connect',*args,timeout=900)
    def info(msg):z('--info','--no-markup','--text='+msg)
    def admin(*args):
        q=sp.run(['/usr/bin/pkexec',exe,*args],text=True,capture_output=True)
        if q.returncode:z('--error','--no-markup','--text='+(q.stdout[:180] or 'Operación cancelada o fallida'))
    if cmd=='choose':
        path=Path(z('--file-selection','--file-filter=*.conf'))
        if not path.is_file() or path.stat().st_size>32768:raise ValueError()
        raw=path.read_text(encoding='utf-8-sig')
        c=configparser.ConfigParser(interpolation=None);c.read_string(raw)
        addr=ip.IPv4Interface(c['Interface']['Address'])
        routes=c['Peer']['AllowedIPs']
        if '/0' in routes:routes=str(ip.ip_network(str(addr.ip)+'/24',strict=False))
        n=name(z('--entry','--text=Nombre del perfil','--entry-text='+path.stem))
        routes=z('--entry','--text=Rutas IPv4 privadas separadas por comas. Se conserva el DNS local.\nAgrega únicamente las rutas que necesites.','--entry-text='+routes)
        parse(raw,routes)
        q=sp.run(['/usr/bin/pkexec','/usr/local/bin/wgc2-import-only'],text=True,input=json.dumps([n,routes,raw]),capture_output=True)
        if q.returncode:info('No se importó. Revisa si el nombre o el perfil ya existen y que uses la sesión local autorizada.')
        else:info('Perfil importado. Queda desconectado y sin inicio automático.')
        return
    rows=json.loads(S.read_text())
    if not rows:info('Importa un perfil primero.');return
    k=z('--list','--width=420','--height=300','--text=Selecciona un perfil','--column=ID','--column=Perfil','--column=IP','--hide-column=1','--print-column=1',*[a for r in rows for a in (r['id'],r['name'],r['ip'])])
    a=z('--list','--width=420','--height=300','--column=Acción','Modificar configuración','Renombrar','Eliminar')
    if a=='Renombrar':admin('rename',k,name(z('--entry','--text=Nuevo nombre')))
    if a=='Eliminar':
        z('--question','--text=¿Eliminar este perfil local? No se podrá recuperar desde la aplicación.')
        admin('delete',k)
    if a!='Modificar configuración':return
    with sp.Popen(['/usr/bin/pkexec',exe,'edit',k],stdin=sp.PIPE,stdout=sp.PIPE,text=True,encoding='utf-8') as proc:
        try:
            first=proc.stdout.readline()
            if not first.startswith('{'):return
            vals=json.loads(first)
            while True:
                field=z('--list','--width=640','--height=385','--text=Modificar configuración · Selecciona una fila y pulsa Editar.\nSelecciona Guardar cambios para terminar.','--ok-label=Editar','--column=Ajuste','--column=Valor','--print-column=1',*[s for pair in vals.items() for s in pair],'Guardar cambios','Aplicar al perfil')
                if field=='Guardar cambios':break
                if field in ('Reconexión automática','Iniciar con el equipo'):
                    vals[field]='No' if vals[field]=='Sí' else 'Sí'
                elif field in vals:
                    vals[field]=z('--entry','--text='+field,'--entry-text='+vals[field])
            proc.stdin.write(json.dumps(vals)+'\n');proc.stdin.flush()
            result=proc.stdout.readline().strip()
        finally:
            proc.stdin.close()
        if result=='OK':info('Ajustes guardados. Si el túnel está activo, reconecta para aplicar los cambios de red.')
        else:info('No se guardó. Revisa servidor:puerto, IP, rutas y MTU (1280 a 1500).')
if __name__=='__main__':
    try:
        cmd=sys.argv[1]
        if cmd in ('choose','manage') and os.geteuid():
            try:ui(cmd)
            except sp.CalledProcessError:pass
            except Exception:sp.run(['zenity','--error','--text=Perfil incompatible. Usa un par IPv4, sin scripts y rutas privadas válidas.'])
        elif cmd=='lista':
            for r in json.loads(S.read_text()):print(r['id'],r['name'],r['ip'])
        elif cmd=='version':print('WGConnect 1.0 RC3')
        elif cmd=='status':
            for a in json.loads(S.read_text()):print(a['name'],a['ip'],'Desconectado' if not a['on'] else a['msg'] or ('Enlace reciente' if 0<time.time()-a['stamp']<180 else 'Sin enlace reciente'))
        elif os.geteuid():sys.exit('Se necesitan permisos de administrador')
        elif cmd=='daemon':daemon()
        elif cmd=='edit':edit(sys.argv[2])
        else:change(cmd,sys.argv[2],sys.argv[3:])
    except Exception as e:
        print(str(e) if type(e)==ValueError and str(e).startswith(('Conflicto','Nombre','Desconecta','Perfil duplicado')) else 'No se completó la operación. Comprueba el perfil y la red.')
        sys.exit(1)
