// Independent exact search (arbiter). Decide: do residues a_p, one per prime q<=p<=n,
// cover [1,n]?  DFS over primes in increasing order; at prime p branch over every residue
// class r (0..p-1) that contains >=1 uncovered element (a class with no uncovered element
// is dominated by any class, since covering more never hurts; if all classes are empty
// of uncovered elements the prime is skipped).  Prune when
//   sum_{remaining primes p} max_r |U cap (r mod p)| < |U|     (union bound).
// No symmetry breaking.  Elements stored as plain arrays (no bitset tricks) for clarity.
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <algorithm>
using namespace std;
int n,q; vector<int> P; long long nodes=0; long long LIMIT;
vector<vector<int>> cnt; // cnt[i][r] = #uncovered x in [1,n] with x%P[i]==r
vector<int> covered;     // covered[x] = number of chosen classes containing x
int Usize; vector<int> sol;
bool aborted=false; int USE_SYM=0;
void cover_class(int i,int r,int d){ // d=+1 add class, -1 remove
  int p=P[i]; int x0 = r==0? p : r;
  for(int x=x0;x<=n;x+=p){
    if(d>0){ if(covered[x]++==0){ Usize--; for(size_t j=0;j<P.size();j++) cnt[j][x%P[j]]--; } }
    else   { if(--covered[x]==0){ Usize++; for(size_t j=0;j<P.size();j++) cnt[j][x%P[j]]++; } }
  }
}
bool dfs(int i){
  if(++nodes>LIMIT){aborted=true;return false;}
  if(Usize==0) return true;
  if(i==(int)P.size()) return false;
  long long cap=0;
  for(size_t j=i;j<P.size();j++){ int m=0; for(int r=0;r<P[j];r++) m=max(m,cnt[j][r]); cap+=m; }
  if(cap<Usize) return false;
  int p=P[i];
  vector<pair<int,int>> br;
  for(int r=0;r<p;r++) if(cnt[i][r]>0){
    // reflection x->n+1-x maps the class r mod p to (n+1-r) mod p and keeps [1,n].
    // At the root prime only, keep one class from each orbit {r, refl(r)} (USE_SYM).
    if(USE_SYM && i==0){ int rr=((n+1-r)%p+p)%p; if(rr<r) continue; }
    br.push_back({-cnt[i][r],r}); }
  sort(br.begin(),br.end());
  if(br.empty()){ sol[i]=-1; return dfs(i+1); }
  for(auto &b:br){ int r=b.second; sol[i]=r; cover_class(i,r,+1); bool ok=dfs(i+1); cover_class(i,r,-1); if(ok) return true; if(aborted) return false; }
  return false;
}
int main(int argc,char**argv){
  n=atoi(argv[1]); q=atoi(argv[2]); LIMIT = argc>3? atoll(argv[3]) : 400000000000LL; USE_SYM = argc>4? atoi(argv[4]) : 0;
  std::vector<int> EX; if(argc>5){ char*t=argv[5]; while(*t){ EX.push_back(strtol(t,&t,10)); if(*t==',') t++; } }
  for(int p=q;p<=n;p++){ bool pr=p>=2; for(int e:EX) if(e==p) pr=false; for(int d=2;d*d<=p;d++) if(p%d==0){pr=false;break;} if(pr) P.push_back(p);} 
  cnt.assign(P.size(),{}); for(size_t j=0;j<P.size();j++){ cnt[j].assign(P[j],0); for(int x=1;x<=n;x++) cnt[j][x%P[j]]++; }
  covered.assign(n+1,0); Usize=n; sol.assign(P.size(),-1);
  bool ok=dfs(0);
  printf("n=%d q=%d sym=%d nprimes=%zu nodes=%lld status=%s",n,q,USE_SYM,P.size(),nodes, aborted?"ABORT":(ok?"COVER":"NOCOVER"));
  if(ok){ printf(" witness="); for(size_t j=0;j<P.size();j++) printf("%d:%d%s",P[j],sol[j]<0?0:sol[j],j+1<P.size()?",":""); }
  printf("\n"); return 0;
}
