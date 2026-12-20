"""Capture curl timing, TLS handshake and outgoing request evidence in the lab."""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path
from lab import Lab,HOST,SERVER,PORT,ENTRY,write_json
p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--curl',required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False);out=a.output.resolve();rows=[]
with Lab(out,a.curl) as lab:
 for mode in ('--http2','--http3-only'):
  folder=out/mode[2:];folder.mkdir();key=lab.private/(mode[2:]+'.keys');body=folder/'body'; trace=folder/'curl-trace.txt'
  cmd=[a.curl,'-q',mode,'--noproxy','*','--no-sessionid','--max-time','30','--cacert',str(lab.ca),'--resolve',f'{HOST}:{PORT}:{SERVER}','--trace-time','--trace-ascii',str(trace),'-o',str(body),'-w','%{json}',ENTRY]
  with lab.impairment(50,0,folder):
   with lab.capture(folder): result=lab.run('client',*cmd,env={**lab.env,'SSLKEYLOGFILE':str(key)},check=False,timeout=35)
  metrics=json.loads(result.stdout); (folder/'curl.json').write_text(json.dumps(metrics,indent=2));(folder/'stderr.txt').write_text(result.stderr)
  fields=['frame.number','frame.time_epoch','ip.src','tcp.flags.syn','tls.handshake.type','quic.long.packet_type','http2.streamid','http2.headers.method','http3.headers.method','quic.stream.stream_id']
  t=subprocess.run(['tshark','-n','-r',str(folder/'traffic.pcap'),'-d',f'udp.port=={PORT},quic','-o',f'tls.keylog_file:{key}','-Y','ip.src == 10.77.0.2 && (tcp.flags.syn == 1 || tls.handshake.type || http2.headers.method || http3.headers.method || quic.stream.stream_id)', '-T','fields',*[x for f in fields for x in ('-e',f)]],capture_output=True,text=True)
  (folder/'decoded.tsv').write_text('\t'.join(fields)+'\n'+t.stdout);(folder/'tshark.stderr').write_text(t.stderr)
  expected=hashlib.sha256((lab.private/'site/index.html').read_bytes()).hexdigest();valid=body.exists() and hashlib.sha256(body.read_bytes()).hexdigest()==expected
  rows.append({'mode':mode,'exit':result.returncode,'version':metrics.get('http_version'),'verify':metrics.get('ssl_verify_result'),'status':metrics.get('response_code'),'hash_match':valid,'time_connect':metrics.get('time_connect'),'time_appconnect':metrics.get('time_appconnect'),'time_pretransfer':metrics.get('time_pretransfer'),'time_starttransfer':metrics.get('time_starttransfer'),'tshark_exit':t.returncode})
write_json(out/'summary.json',rows)
print(json.dumps(rows,indent=2))
