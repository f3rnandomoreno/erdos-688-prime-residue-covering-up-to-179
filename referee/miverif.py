import sys
def isprime(m):
    if m<2: return False
    i=2
    while i*i<=m:
        if m%i==0: return False
        i+=1
    return True
def expectedL(n):
    if n in (43,44,47,48,49) or 61<=n<=65 or n>=67: return 3
    return 2
bad=0; cnt=0; seen=set()
for line in open(sys.argv[1]):
    line=line.strip()
    if not line or line.startswith('#'): continue
    t=line.split(); n=int(t[0]); L=int(t[1])
    res={}
    for tok in t[2:]:
        p,a=tok.split(':'); p=int(p); a=int(a)
        if p in res: print('dup',n,p); bad+=1
        res[p]=a
    want=[p for p in range(L,n+1) if isprime(p)]
    ok = isprime(L) and sorted(res)==want and all(0<=res[p]<p for p in res)
    unc=[x for x in range(1,n+1) if not any(x%p==res[p]%p for p in res)]
    if not ok or unc or L!=expectedL(n): print('FAIL',n,L,ok,unc[:10]); bad+=1
    cnt+=1; seen.add(n)
print('checked',cnt,'bad',bad,'range',min(seen),max(seen), 'missing',[n for n in range(min(seen),max(seen)+1) if n not in seen])
