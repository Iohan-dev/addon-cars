"""Read-only: info, handling and stock-table facts of a donor. Usage: facts.py MODEL..."""
import re,sys,zlib,struct,hashlib; from locations import CLONE, DONORS, GAME
from pathlib import Path
import startup_package as sp, startup_family as sf
from late_vehicle_package import hash32,directory,system,u,address,model
import mmh3
G=GAME; A=open(G/"packs.rpf","rb"); BASE=0x8ac6000
h64=lambda s:mmh3.hash64(s.encode(),signed=False)[0]
rows=[]
for l in open(DONORS/"packlist.txt"):
    m=re.match(r"row (\d+) off (0x\w+) stored (\d+) unpacked (\d+).*? c1=(\w+)",l)
    if m: rows.append((int(m[1]),BASE+int(m[2],16),int(m[3]),int(m[4]),int(m[5],16)))
def streams(at,n):
    A.seek(at); b=A.read(n); p=16; q=[]
    while p<n and b[p]==0x78:
        d=zlib.decompressobj(); body=d.decompress(b[p:]); end=n-len(d.unused_data); q.append((at+p,end-p,body)); p=(end+15)&~15
    return q
A.seek(sp.ENTRY); S=zlib.decompress(A.read(sp.STORED)); T=directory(S)
def pool(i): _,n,p=T[i-1]; return S[system(p):system(p)+n]
for c in sys.argv[1:]:
    print("==",c)
    for r in rows:
        for part in ("vehicleinfostr","handlinginfo"):
            if r[4] in (h64(c+"/"+part),):
                q=streams(r[1],r[2]); b=b"".join(x[2] for x in q)
                print(part,"row",r[0],"streams",[(x[0],x[1],len(x[2]),hashlib.sha256(x[2]).hexdigest()) for x in q],"all",hashlib.sha256(b).hexdigest())
    at,size=model(S,T,c); print("year",u("I",S,at+20),"name/make %08x %08x"%(u("I",S,at+176),u("I",S,at+180)),"name ok",u("I",S,at+176)==hash32(c),"handling id ok",u("I",S,at+172)==hash32(c),"plate",u("I",S,at+564),"class",S[at+568],"layout %08x"%u("I",S,at+256))
    sl=[]
    for f in (72,88,104,136):
        cap,count,ref=struct.unpack_from("<IIQ",S,at+f-8)
        if cap or count or ref: k,loc=address(ref,T,cap*4); sl.append((f,hex(k),loc,cap,count))
    lo=min(x[2] for x in sl); hi=max(x[2]+4*x[3] for x in sl); print("dependencies",sl,"bytes",hi-lo,"first is info",u("I",S,lo)==hash32(c+"/vehicleinfostr"))
    fam=[i for i in range(0,len(pool(75)),208) if u("Q",pool(75),i+24)==h64(c)]; par=u("I",pool(75),fam[0]+8)
    kids=[(i,j) for i in (56,57) for j in range(0,len(pool(i)),240) if u("I",pool(i),j+12)==par]; link=[j for j in range(0,len(pool(41)),144) if u("I",pool(41),j+16)==par]
    print("families",len(fam),"children",len(kids),"appearances",len(link),"children name ok",all(u("Q",pool(i),j+24)==h64(c) for i,j in kids))
    b=[r for r in rows if r[4]==h64(c+"/vehicleinfostr")]
    if b:
        body=b"".join(x[2] for x in streams(b[0][1],b[0][2])); t=directory(body); print("info pools",[(hex(k),n) for k,n,_ in t],"cap",u("H",body,78))
        i=next(i for i,x in enumerate(t) if x[0]==0xd25ffb01); print("root pool",i,struct.unpack_from("<IIQ",body,system(t[i][2])+40),"id rows",[(n,u("Q",body,system(p)+8)==h64(c)) for k,n,p in t if k==0xf14244fd])
