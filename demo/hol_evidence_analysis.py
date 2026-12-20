"""Verify the selected QUIC packet and request-stream relationships in the pilot."""
import csv,io,zipfile
from pathlib import Path
zpath=Path(__file__).parent/'evidence/hol-prototype-20261220/captures-and-traces.zip'
with zipfile.ZipFile(zpath) as z:
 def rows(name):
  data=z.read(name).decode('utf-8');return [r+['']*(13-len(r)) for r in csv.reader(io.StringIO(data),delimiter='\t')]
 server=rows('h3/server-decoded.tsv');client=rows('h3/client-decoded.tsv')
 s=next(r for r in server if r[0]=='47'); c=next(r for r in client if r[0]=='98');o=next(r for r in client if r[0]=='57')
 assert s[2]=='10.77.1.2' and (s[6],s[7],s[8])==('29','12','9650')
 assert not any(r[2]=='10.77.1.2' and '29' in r[6].split(',') for r in client)
 assert (c[6],c[7],c[8])==('55','12','9650') and (o[6],o[7],o[8])==('31','24','1311')
 assert float(o[1])<float(c[1])
 assert any('12' in r[7].split(',') and r[12]=='/assets/image-01.png' for r in server)
 assert any('24' in r[7].split(',') and r[12]=='/assets/image-04.png' for r in server)
 print('PASS: packet 29 absent downstream; packet 55 carries stream 12 offset 9650; stream 24 packet 31 arrived earlier')
 print('PASS: request headers map streams 12 and 24 to image-01.png and image-04.png')

with zipfile.ZipFile(zpath) as z:
 def rows2(name):
  data=z.read(name).decode('utf-8')
  return [r+['']*(13-len(r)) for r in csv.reader(io.StringIO(data),delimiter='\t')]
 server=rows2('h2/server-decoded.tsv');client=rows2('h2/client-decoded.tsv')
 original=next(r for r in server if r[0]=='699'); retransmit=next(r for r in server if r[0]=='712')
 later=next(r for r in client if r[0]=='687'); recovery=next(r for r in client if r[0]=='697')
 assert (original[3],original[4])==('621538','1448')
 assert (retransmit[3],retransmit[4])==(original[3],original[4])
 assert (recovery[3],recovery[4])==(original[3],original[4])
 assert int(later[3])==int(original[3])+int(original[4])
 for frame,seq in [('687','622986'),('689','624434'),('691','625882'),('693','627330')]:
  item=next(r for r in client if r[0]==frame)
  assert item[3]==seq and float(item[1])<float(recovery[1])
 assert float(later[1])<float(recovery[1])
 assert not any(r[2]=='10.77.1.2' and r[3]==original[3] and r[4]==original[4] and float(r[1])<float(recovery[1]) for r in client)
 assert set(original[10].split(','))=={'11','13','15'}
 for sid,path in [('11','/assets/image-03.png'),('13','/assets/image-04.png'),('15','/assets/image-05.png')]:
  assert any(sid in r[10].split(',') and r[11]==path for r in server)
 print('PASS: TCP seq 621538 first observed downstream after later seq 622986')
 print('PASS: server decoder associates original frame with HTTP/2 streams 11, 13, 15 and their request paths')
