import argparse,json,os,subprocess,time,sys
from pathlib import Path
from lab import Lab,ENTRY,ROOT,write_json
from workload import MANIFEST,verify
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--curl',required=True);p.add_argument('--pairs',type=int,default=5);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False);out=a.output.resolve();verify(); hz=os.sysconf('SC_CLK_TCK')
def snap():
 out={}
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:
   s=(p/'stat').read_text(); j=s.rfind(')'); fields=s[j+2:].split(); name=s[s.index('(')+1:j];out[int(p.name)]=(int(fields[1]),int(fields[11])+int(fields[12]),name)
  except (OSError,ValueError,IndexError):pass
 return out
write_json(out/'environment.json',{'kernel':subprocess.run(['uname','-a'],capture_output=True,text=True).stdout.strip(),'ticks_per_second':hz,'method':'process CPU ticks, sampled Chromium descendants at 2ms; Caddy delta around collector','sample_seconds':0.002})
rows=[]
with Lab(out,a.curl) as lab:
 lab.env['PLAYWRIGHT_BROWSERS_PATH']=os.environ.get('PLAYWRIGHT_BROWSERS_PATH','/root/.cache/ms-playwright')
 for pair in range(1,a.pairs+1):
  for proto in (['h2','h3'] if pair%2 else ['h3','h2']):
   dest=out/f'{pair}-{proto}'; cmd=[sys.executable,str(ROOT/'collector.py'),'--run-id',f'{pair}-{proto}','--url',ENTRY,'--protocol',proto,'--manifest',str(MANIFEST),'--out-dir',str(dest),'--clients','1','--timeout-ms','30000']
   before=snap()[lab.server.pid][1];proc=subprocess.Popen(lab.command('client',*cmd),env=lab.env,stdout=open(out/f'{pair}-{proto}.stdout','w'),stderr=open(out/f'{pair}-{proto}.stderr','w'));seen={}
   while proc.poll() is None:
    state=snap();desc={proc.pid};changed=True
    while changed:
     old=len(desc);desc.update(pid for pid,(ppid,t,name) in state.items() if ppid in desc);changed=len(desc)>old
    for pid in desc:
     if pid in state:
      ppid,t,name=state[pid]
      if 'chrome' in name.lower() or 'headless' in name.lower():seen[pid]=max(seen.get(pid,0),t)
    time.sleep(.002)
   after=snap()[lab.server.pid][1]; data=json.loads((dest/'resources.json').read_text()) if (dest/'resources.json').exists() else []
   rows.append({'pair':pair,'protocol':proto,'exit':proc.returncode,'browser_cpu_s':sum(seen.values())/hz,'caddy_cpu_s':(after-before)/hz,'sampled_browser_processes':len(seen),'complete':bool(data and data[0]['complete']),'duration_ms':data[0].get('duration_ms') if data else None});print(rows[-1],flush=True)
write_json(out/'results.json',rows)
