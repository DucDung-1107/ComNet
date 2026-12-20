import argparse, hashlib, json, subprocess, sys, time, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import Lab, HOST, PORT, SERVER, ORIGIN, write_json
parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); parser.add_argument('--curl',default='/opt/comnet-lab/curl-h3'); parser.add_argument('--pairs', type=int, default=5); args=parser.parse_args()
out=args.output.resolve(); out.mkdir(parents=True,exist_ok=False)
write_json(out/'environment.json',{'kernel':subprocess.run(['uname','-a'],capture_output=True,text=True).stdout.strip(),'curl':subprocess.run([args.curl,'-V'],capture_output=True,text=True).stdout,'caddy':subprocess.run(['caddy','version'],capture_output=True,text=True).stdout.strip(),'description':'curl user+system CPU via GNU time; Caddy process user+system ticks via /proc sampled around curl'})
with Lab(out,args.curl) as lab:
 body=(bytes(range(256))*4096)*16
 (lab.private/'site'/'cpu-test.bin').write_bytes(body)
 expected=hashlib.sha256(body).hexdigest();rows=[]
 for pair in range(1,args.pairs+1):
  for mode in (['--http2','--http3-only'] if pair%2 else ['--http3-only','--http2']):
   tmp=Path('/tmp')/('comnet-cpu-'+str(pair)+mode.replace('-','')+'.txt')
   output=Path('/tmp')/('comnet-body-'+str(pair)+mode.replace('-','')+'.bin')
   cmd=['/usr/bin/time','-f','%U %S','-o',tmp,args.curl,'-q',mode,'--noproxy','*','--no-sessionid','--max-time','30','--cacert',lab.ca,'--resolve',f'{HOST}:{PORT}:{SERVER}','-sS','-o',output,'-w','%{json}',ORIGIN+'/cpu-test.bin']
   ticks=os.sysconf('SC_CLK_TCK'); stat=lambda: sum(int(x) for x in Path(f'/proc/{lab.server.pid}/stat').read_text().split()[13:15]); before=stat(); p=lab.run('client',*cmd,check=False,timeout=35); server_cpu=(stat()-before)/ticks; d=json.loads(p.stdout) if p.stdout.strip() else {}; u,sy=map(float,tmp.read_text().split());h=hashlib.sha256(output.read_bytes()).hexdigest() if output.exists() else None
   row={'pair':pair,'mode':mode,'exit':p.returncode,'version':d.get('http_version'),'status':d.get('response_code'),'verify':d.get('ssl_verify_result'),'bytes':d.get('size_download'),'time_total_s':d.get('time_total'),'user_cpu_s':u,'system_cpu_s':sy,'cpu_s':round(u+sy,2),'server_cpu_s':server_cpu,'hash_match':h==expected,'error':p.stderr.strip()}; rows.append(row);print(row,flush=True);tmp.unlink(missing_ok=True);output.unlink(missing_ok=True)
 write_json(out/'results.json',{'body_bytes':len(body),'sha256':expected,'results':rows})
