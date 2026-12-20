import os,sys,subprocess,time,json,argparse
from pathlib import Path
from lab import Lab,ENTRY,ROOT,write_json
from workload import MANIFEST
parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--curl',default='/opt/comnet-lab/curl-h3');args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
with Lab(out,args.curl) as lab:
 lab.env['PLAYWRIGHT_BROWSERS_PATH']=os.environ.get('PLAYWRIGHT_BROWSERS_PATH','/root/.cache/ms-playwright')
 for mode in ['h2','h3']:
  folder=out/mode;folder.mkdir();key=lab.private/('hol-'+mode+'.keys')
  procs=[]; logs=[]
  for role,iface in [('client','client0'),('server','server0')]:
   log=(folder/(role+'.log')).open('w');logs.append(log)
   procs.append(subprocess.Popen(lab.command(role,'tcpdump','-i',iface,'-s','0','-U','--immediate-mode','-w',folder/(role+'.pcap'),'tcp port 8443 or udp port 8443'),stdout=log,stderr=log))
  time.sleep(1)
  try:
   with lab.impairment(50,3,folder):
    result=lab.run('client',sys.executable,ROOT/'collector.py','--run-id',mode,'--url',ENTRY,'--protocol',mode,'--manifest',MANIFEST,'--out-dir',folder/'page','--clients','1','--timeout-ms','30000',env={**lab.env,'SSLKEYLOGFILE':str(key)},check=False,timeout=90)
    (folder/'collector.log').write_text(result.stdout+result.stderr);print(mode,'exit',result.returncode,'key',key.exists(),flush=True)
  finally:
   for p in procs:p.send_signal(2)
   for p in procs:p.wait(timeout=10)
   for f in logs:f.close()
  fields=['frame.number','frame.time_epoch','ip.src','tcp.seq','tcp.len','udp.length','quic.packet_number','quic.stream.stream_id','quic.stream.offset','quic.stream.length','http2.streamid','http2.headers.path','http3.headers.path']
  for role in ['client','server']:
   cmd=['tshark','-r',str(folder/(role+'.pcap')),'-d','udp.port==8443,quic','-o',f'tls.keylog_file:{key}','-T','fields']
   for f in fields:cmd+=['-e',f]
   p=subprocess.run(cmd,text=True,capture_output=True);(folder/(role+'-decoded.tsv')).write_text(p.stdout);(folder/(role+'-decode.log')).write_text(p.stderr);print(mode,role,'decode',p.returncode,flush=True)
  key.unlink(missing_ok=True)
