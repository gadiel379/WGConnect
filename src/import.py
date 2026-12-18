#!/usr/bin/python3 -I
import runpy,os,sys,json,signal
def main():
    if len(sys.argv)!=1 or os.geteuid()!=0 or os.getenv('PKEXEC_UID')!='AUTHORIZED_UID':return 1
    os.umask(0o077)
    signal.alarm(15)
    raw=sys.stdin.buffer.read(65537)
    if len(raw)>65536:return 1
    obj=json.loads(raw)
    if type(obj)!=list or len(obj)!=3 or any(type(x)!=str for x in obj):return 1
    name,routes,data=obj
    if not 0<len(routes)<=1024:return 1
    mod=runpy.run_path('/usr/local/bin/wgc2',run_name='import_only')
    with mod['lock']():
        db=mod['profiles']()
        if len(db)>=64:return 1
        k=mod['add'](db,name,data,routes,False)
        if mod['exists'](k) or (mod['R']/k).exists() or (mod['R']/(k+'.owner')).exists():return 1
        mod['save'](db)
    return 0
if __name__=='__main__':
    try:rc=main()
    except Exception:rc=1
    sys.exit(rc)
