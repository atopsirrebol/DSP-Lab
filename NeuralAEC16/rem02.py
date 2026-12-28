"""Private workstation configuration, never put keys, captures or host metadata in git."""
from pathlib import Path
import subprocess,json,secrets,time,sys,re
def connection(cfg):
    host=cfg['host'];user=cfg['user'];directory=cfg['dir']
    if not re.fullmatch(r'[a-zA-Z0-9.:%_-]+',host) or host.startswith('-') or not re.fullmatch(r'[a-zA-Z0-9_]+',user) or not re.fullmatch('/[a-zA-Z0-9_./-]+',directory):raise ValueError('bad connection parameters')
    args=['-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7']
    if cfg.get('identity'):args+=['-i',str(Path(cfg['identity']).expanduser())]
    if cfg.get('alias'):args+=['-o','HostKeyAlias='+cfg['alias']]
    return ['ssh',*args,user+'@'+host],['scp',*args],user+'@'+('['+host+']' if ':' in host else host)+':'+directory
def cancel(cfg,key):
    if not re.fullmatch('[a-z0-9_]+',key):raise ValueError()
    subprocess.run(connection(cfg)[0]+['touch '+cfg['dir']+'/'+key+'/STOP'],timeout=10,check=True)
def get(cfg,key):
    if not re.fullmatch('[a-z0-9_]+',key):raise ValueError()
    ssh,scp,dest=connection(cfg)
    folder=Path(cfg['root'])/key
    folder.mkdir(parents=True,exist_ok=True)
    for retry in range(2):
        try:
            subprocess.run(scp+[dest+'/'+key+'/'+v for v in ['meta.json','six.wav','play.wav']]+[str(folder)],check=True,timeout=45)
            break
        except subprocess.SubprocessError:
            if retry:raise
    return folder
def record(cfg,mode,route,gain,emit=print):
    if mode not in ('echo','ambient','near','double') or route not in ('L','R','LR') or gain not in [-12,-6,0,3,6]:raise ValueError()
    key='take_'+secrets.token_hex(5)
    ssh=connection(cfg)[0]
    prefix='sudo -n setpriv --reuid='+cfg['user']+' --regid=audio --clear-groups ' if cfg.get('audio_group') else ''
    command=f"cd {cfg['dir']} && timeout 21 {prefix}python3 -I cap02.py --record {key} {mode} {route} {gain}"
    emit(dict(id=key,mode=mode,route=route,gain=gain))
    with subprocess.Popen(ssh+[command],stdout=subprocess.PIPE,text=True) as proc:
        for line in proc.stdout:
            if line.startswith('['):
                try:emit(dict(progress=json.loads(line)))
                except InterruptedError:
                    proc.kill()
                    cancel(cfg,key)
                    raise
        if proc.wait():raise RuntimeError('capture failed '+key)
    return get(cfg,key)
