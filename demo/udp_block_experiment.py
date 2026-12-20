import sys,json,time,argparse,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import Lab, HOST, PORT, SERVER, ENTRY, write_json
parser=argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--curl', default='/opt/comnet-lab/curl-h3')
args=parser.parse_args()
out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
curl=args.curl
write_json(out/'environment.json', {'kernel': subprocess.run(['uname','-a'],capture_output=True,text=True).stdout.strip(), 'curl': subprocess.run([curl,'-V'],capture_output=True,text=True).stdout, 'caddy': subprocess.run(['caddy','version'],capture_output=True,text=True).stdout.strip(), 'rule': 'emulator FORWARD: DROP UDP destination port 8443', 'deadline_seconds': 8})
with Lab(out,curl) as lab:
 rows=[]
 for blocked in (False,True):
  if blocked: lab.run('emulator','iptables','-I','FORWARD','-p','udp','--dport',str(PORT),'-j','DROP')
  for mode in ('--http3-only','--http3'):
   for repeat in range(1,4):
    cmd=[curl,'-q',mode,'--noproxy','*','--no-sessionid','--max-time','8','--cacert',lab.ca,'--resolve',f'{HOST}:{PORT}:{SERVER}','-sS','-o','/dev/null','-w','%{json}',ENTRY]
    before=time.monotonic(); p=lab.run('client',*cmd,check=False,timeout=12); elapsed=time.monotonic()-before
    try: d=json.loads(p.stdout)
    except ValueError: d={}
    rows.append({'blocked':blocked,'mode':mode,'repeat':repeat,'exit':p.returncode,'http_version':d.get('http_version'),'response_code':d.get('response_code'),'time_total':d.get('time_total'),'elapsed_s':elapsed,'error':p.stderr.strip(),'verify':d.get('ssl_verify_result'),'command':list(map(str,cmd))})
    print(rows[-1],flush=True)
 write_json(out/'results.json',rows)

