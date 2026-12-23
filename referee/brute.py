# brute force: try all residue tuples (with residues restricted to [0,p) ) for small n
import itertools, random, subprocess, sys
def primes(a,b): return [p for p in range(max(2,a),b+1) if all(p%d for d in range(2,int(p**.5)+1))]
def brute(n,P):
    for t in itertools.product(*[range(p) for p in P]):
        if all(any(x%p==r for p,r in zip(P,t)) for x in range(1,n+1)): return True
    return False
PEX=float(sys.argv[3]) if len(sys.argv)>3 else 0.25
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
mism=0; tot=0; stat={True:0,False:0}
for trial in range(int(sys.argv[2]) if len(sys.argv)>2 else 300):
    n=random.randint(4,26); q=random.choice([2,2,3,3,5])
    P=primes(q,n)
    ex=[p for p in P if random.random()<PEX]
    P2=[p for p in P if p not in ex]
    size=1
    for p in P2: size*=p
    if size>3e5 or not P2: continue
    b=brute(n,P2)
    for sym in (0,1):
        out=subprocess.run(['./mysearch',str(n),str(q),'1000000000',str(sym),','.join(map(str,ex)) or '0'],capture_output=True,text=True).stdout
        m='status=COVER' in out
        if m!=b: mism+=1; print('MISMATCH',n,q,ex,b,out)
    tot+=1; stat[b]+=1
print('tested',tot,'mismatches',mism,'cover/nocover',stat[True],stat[False])
