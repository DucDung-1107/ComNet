import sys,json,time,argparse,subprocess,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import Lab, HOST, PORT, SERVER, ENTRY, write_json
from workload import MANIFEST
parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True);parser.add_argument('--curl',default='/opt/comnet-lab/curl-h3');parser.add_argument('--repeats',type=int,default=10);args=parser.parse_args()
out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
resources=json.loads(MANIFEST.read_text())
print(type(resources),flush=True)
with Lab(out,args.curl) as lab:
 expected=hashlib.sha256((lab.private/'site/index.html').read_bytes()).hexdigest(); rows=[]
 for blocked in (False,True):
  if blocked: lab.run('emulator','iptables','-I','FORWARD','-p','udp','--dport',str(PORT),'-j','DROP')
  for mode in ('--http3-only','--http3'):
   for repeat in range(1,args.repeats+1):
    folder=out/f'{int(blocked)}-{mode.strip("-")}-{repeat}';folder.mkdir();body=folder/'body.html'
    cmd=[args.curl,'-q',mode,'--noproxy','*','--no-sessionid','--max-time','8','--cacert',lab.ca,'--resolve',f'{HOST}:{PORT}:{SERVER}','-sS','-o',body,'-w','%{json}',ENTRY]
    before=lab.run('emulator','iptables','-L','FORWARD','-n','-v','-x').stdout
    with lab.capture(folder): p=lab.run('client',*cmd,check=False,timeout=12)
    after=lab.run('emulator','iptables','-L','FORWARD','-n','-v','-x').stdout
    (folder/'rules-before.txt').write_text(before);(folder/'rules-after.txt').write_text(after)
    d=json.loads(p.stdout) if p.stdout.strip() else {}
    ts=subprocess.run(['tshark','-n','-r',str(folder/'traffic.pcap'),'-Y',f'ip.src==10.77.0.2 && (udp.dstport=={PORT} || (tcp.dstport=={PORT} && tcp.flags.syn==1))','-T','fields','-e','frame.time_epoch','-e','udp.dstport','-e','tcp.flags.syn'],capture_output=True,text=True)
    (folder/'events.tsv').write_text(ts.stdout)
    rows.append(dict(blocked=blocked,mode=mode,repeat=repeat,exit=p.returncode,version=d.get('http_version'),status=d.get('response_code'),verify=d.get('ssl_verify_result'),total_s=d.get('time_total'),hash_match=body.exists() and hashlib.sha256(body.read_bytes()).hexdigest()==expected,error=p.stderr.strip()))
    print(rows[-1],flush=True)
 write_json(out/'results.json',rows)
