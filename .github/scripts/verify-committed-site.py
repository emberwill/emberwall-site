"""Check the committed artifact and its exact source inventory; no render."""
import hashlib,json,subprocess,sys
from pathlib import Path

def git(site,*args):
    p=subprocess.run(['git','-C',str(site),*args],capture_output=True,check=True)
    return p.stdout
def sha(b):return hashlib.sha256(b).hexdigest()
def inventory(site):
    tracked=git(site,'ls-files','-z').decode('utf-8').split('\0')
    sources={p:sha((site/p).read_bytes()) for p in tracked if p and not p.startswith('_site/') and p!='_site-manifest.json'}
    outputs={p.relative_to(site/'_site').as_posix():sha(p.read_bytes()) for p in sorted((site/'_site').rglob('*')) if p.is_file()}
    if not outputs or not (site/'_site/index.html').is_file():raise ValueError('Committed build is absent')
    if any(p.is_symlink() for p in (site/'_site').rglob('*')):raise ValueError('Build contains a symlink')
    return {'schema':'emberwall/exact-committed-build/1','source_files':sources,'outputs':outputs}
def write_manifest(site):
    m=inventory(site)
    (site/'_site-manifest.json').write_text(json.dumps(m,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8',newline='\n')
    return m
def verify_build(site):
    m=json.loads((site/'_site-manifest.json').read_text(encoding='utf-8'))
    if m!=inventory(site):raise ValueError('Source or output bytes differ from build manifest')
    tracked=set(git(site,'ls-files','-z').decode('utf-8').split('\0'))
    if any('_site/'+p not in tracked for p in m['outputs']):raise ValueError('An output is not committed/staged')
    for p,h in {**m['source_files'],**{'_site/'+k:v for k,v in m['outputs'].items()}}.items():
        if sha(git(site,'show',':'+p))!=h:raise ValueError('Git index bytes differ from reviewed bytes: '+p)
    return m
if __name__=='__main__':
    verify_build(Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve())
    print('Exact committed build and source inventory verified; no rendering performed.')
