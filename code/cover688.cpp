// cover688.cpp — exact branch-and-bound search for Erdős #688 coverings.
//
// Question decided: given n (<= 256), a set P of primes (default: all primes
// q <= p <= n, optionally minus --exclude primes) and a target set T ⊆ [1,n]
// (default T = [1,n]), do there exist residues a_p (mod p), p in P, such that
// every x in T satisfies x ≡ a_p (mod p) for some p in P ?
//
// Output (one line):  RESULT n=.. q=.. ... status=COVER witness=p:a,...
//                 or  RESULT ... status=NOCOVER      (exhaustive refutation)
//                 or  RESULT ... status=UNKNOWN      (node limit reached)
//
// WHICH RULES CERTIFY THE PUBLISHED TABLE.  Every NOCOVER in the table comes
// from runs with --prefix 99, i.e. every prime is in the prefix: the search is
// a DFS over the primes in increasing order, each over all its residues, with
// (B) capacity bound, (F) slack filter and (S) reflection on the prefix.  Rules
// (X) point branching and (D) sibling dominance are never reached in those
// runs; they are used only by the randomised probes that search for covers
// (whose COVER answers are checked independently) and by the variant controls.
// (Comment added after refereeing; the code is unchanged.)
//
// SEARCH AND THE SOUNDNESS OF EVERY PRUNE
// ---------------------------------------
// State: a partial assignment (some primes "used", each with one residue), the
// set U ⊆ T of points not covered by used primes, and for every unused prime p
// a set F_p of "forbidden" residues (see rule D).  A completion = residues for
// all unused primes; it is admissible if no unused p takes a residue in F_p.
// Invariant (I): if a cover of T extends the original problem, and it agrees
// with the partial assignment, then ... (we only ever discard completions for
// which a reason below shows that no cover lies among them).
//
// For an unused prime p and residue r let cnt_p(r) = |U ∩ {x ≡ r mod p}| and
// g_p = max over admissible r of cnt_p(r).
//
// (B) Capacity bound.  In any admissible completion the unused primes cover at
//     most Σ_p g_p points of U (union bound, overlaps only lower the count).
//     So if S := Σ_p g_p − |U| < 0, no completion covers U: prune.
//
// (F) Slack filter.  If unused prime p takes residue r, the remaining unused
//     primes must cover the other |U| − cnt_p(r) points of U, and they can
//     cover at most Σ_{p'≠p} g_{p'} of them (their g can only decrease as U
//     shrinks).  Hence the choice is viable only if
//         Σ_{p'≠p} g_{p'} ≥ |U| − cnt_p(r)  ⇔  g_p − cnt_p(r) ≤ S.
//     Choices violating this are skipped (they would be pruned by (B) one
//     level deeper; skipping them early is exactly equivalent).
//
// (X) Point branching.  Pick an uncovered x ∈ U.  Every cover assigns x to
//     some unused prime p with a_p = x mod p.  So branching over all unused p
//     (with residue x mod p), minus those excluded by (F) or by F_p, is
//     exhaustive.  We pick the x with the fewest remaining candidates; zero
//     candidates ⇒ prune.
//
// (D) Sibling dominance.  At a node, branches (p_1,r_1), (p_2,r_2), ... are
//     explored in order.  When branch i has been exhaustively refuted, every
//     admissible completion of the node with a_{p_i} = r_i has been examined
//     (branch i's admissible set at that moment contains it, because forbidden
//     sets only grow from branch i to later branches).  So in branches j > i we
//     may add r_i to F_{p_i}.  These additions are undone when the node
//     returns.  (In node-limited runs an UNKNOWN result is reported, never
//     NOCOVER.)
//
// (P) Prime prefix.  The first k levels (option --prefix k, default 1) branch
//     instead on the k smallest primes of P, each over ALL its residues
//     (filtered only by (F)).  Every prime has some residue in a cover, so this
//     is exhaustive.
//
// (S) Reflection symmetry.  Let σ(x) = n+1−x.  If σ(T) = T and {a_p} covers T,
//     then {σ_p(a_p)} with σ_p(r) = (n+1−r) mod p also covers T, because
//     x ≡ a_p ⇔ n+1−x ≡ n+1−a_p (mod p).  In the prime prefix, as long as all
//     residues chosen so far are fixed points of σ_p, the reflected cover has
//     the same earlier residues; hence we may restrict the current prime p to
//     residues r with r ≤ σ_p(r) (one representative per σ_p-orbit).  Used
//     only when σ(T) = T and only in the prefix.  Disabled by --nosym.
//
// Nothing else is pruned.  --nofilter disables (F), --noforbid disables (D),
// --nosym disables (S), --prefix 0 disables (P); the variants serve as
// internal cross-checks (they must give identical COVER/NOCOVER answers).
//
// --seed s randomises the order of branches and the tie-break among equally
// good points x; it never removes a branch, so it does not affect soundness.
//
// --root r restricts the first prefix prime to residue r (used by the driver
// for checkpointing: the root representatives are listed with --roots).

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <algorithm>
#include <chrono>
#include <random>

static const int W = 4;  // 4*64 = 256 bits
struct BS {
    uint64_t w[W];
};
static inline void bs_clear(BS &b) { memset(b.w, 0, sizeof b.w); }
static inline void bs_set(BS &b, int i) { b.w[i >> 6] |= (uint64_t)1 << (i & 63); }
static inline bool bs_get(const BS &b, int i) { return (b.w[i >> 6] >> (i & 63)) & 1; }
static inline int bs_and_count(const BS &a, const BS &b) {
    int c = 0;
    for (int k = 0; k < W; k++) c += __builtin_popcountll(a.w[k] & b.w[k]);
    return c;
}
static inline int bs_count(const BS &a) {
    int c = 0;
    for (int k = 0; k < W; k++) c += __builtin_popcountll(a.w[k]);
    return c;
}
static inline BS bs_andnot(const BS &a, const BS &b) {
    BS r;
    for (int k = 0; k < W; k++) r.w[k] = a.w[k] & ~b.w[k];
    return r;
}

static int n;
static std::vector<int> P;                 // primes, increasing
static std::vector<std::vector<BS>> C;     // C[i][r] = {x in [1,n]: x ≡ r mod P[i]} as bits x-1
static std::vector<int> assignv;           // residue or -1
static std::vector<std::vector<char>> forb; // F_p
static bool opt_filter = true, opt_forbid = true, opt_sym = true;
static int opt_prefix = 1, opt_root = -1;
static long long nodes = 0, node_limit = -1;
static bool aborted = false;
static bool Tsym = false;
static unsigned opt_seed = 0;  // --seed s: random tie-breaking (affects order only, never soundness)
static std::mt19937 rng;

static bool is_prime(int p) {
    if (p < 2) return false;
    for (int d = 2; d * d <= p; d++)
        if (p % d == 0) return false;
    return true;
}

// per-depth scratch
struct Scratch {
    std::vector<std::vector<int>> cnt;  // cnt[i][r], -1 if forbidden
    std::vector<int> g;
};
static std::vector<Scratch> scr;

static bool dfs(const BS &U, int depth, int nprefix_done, bool symchain) {
    nodes++;
    if (node_limit >= 0 && nodes > node_limit) { aborted = true; return false; }
    int u = bs_count(U);
    if (u == 0) return true;
    Scratch &S_ = scr[depth];
    long long sumg = 0;
    int m = P.size();
    for (int i = 0; i < m; i++) {
        if (assignv[i] >= 0) { S_.g[i] = 0; continue; }
        int p = P[i], best = 0;
        for (int r = 0; r < p; r++) {
            int c = forb[i][r] ? -1 : bs_and_count(U, C[i][r]);
            S_.cnt[i][r] = c;
            if (c > best) best = c;
        }
        S_.g[i] = best;
        sumg += best;
    }
    long long slack = sumg - u;
    if (slack < 0) return false;  // (B)
    auto viable = [&](int i, int r) -> bool {
        int c = S_.cnt[i][r];
        if (c < 0) return false;  // forbidden (D)
        if (opt_filter && S_.g[i] - c > slack) return false;  // (F)
        return true;
    };
    std::vector<std::pair<int, int>> br;  // (i, r)
    if (nprefix_done < opt_prefix && nprefix_done < m) {
        // (P) prime prefix: prime index nprefix_done (primes sorted ascending)
        int i = nprefix_done, p = P[i];
        bool symhere = opt_sym && Tsym && symchain;
        for (int r = 0; r < p; r++) {
            if (depth == 0 && opt_root >= 0 && r != opt_root) continue;
            if (symhere) {
                int sr = ((n + 1 - r) % p + p) % p;
                if (sr < r) continue;  // (S)
            }
            int c = S_.cnt[i][r];
            if (c < 0) continue;
            if (opt_filter && S_.g[i] - c > slack) continue;  // (F)
            br.push_back({i, r});
        }
        // (residues with cnt 0 are kept: redundant for covering U, never unsound)
        if (opt_seed) std::shuffle(br.begin(), br.end(), rng);
        std::stable_sort(br.begin(), br.end(), [&](auto a, auto b) {
            return S_.cnt[a.first][a.second] > S_.cnt[b.first][b.second];
        });
        for (auto [ii, r] : br) {
            assignv[ii] = r;
            BS U2 = bs_andnot(U, C[ii][r]);
            int sr = ((n + 1 - r) % p + p) % p;
            bool ok = dfs(U2, depth + 1, nprefix_done + 1, symchain && (sr == r));
            if (ok) return true;
            assignv[ii] = -1;
            if (aborted) return false;
        }
        return false;
    }
    // (X) point branching
    int bestx = -1, bestc = 1 << 30, nties = 0;
    for (int x = 1; x <= n; x++) {
        if (!bs_get(U, x - 1)) continue;
        int c = 0;
        for (int i = 0; i < m; i++) {
            if (assignv[i] >= 0) continue;
            if (viable(i, x % P[i])) c++;
        }
        if (c < bestc) { bestc = c; bestx = x; nties = 1; if (c == 0) break; }
        else if (opt_seed && c == bestc && (rng() % ++nties) == 0) bestx = x;  // random tie-break (heuristic only)
    }
    if (bestc == 0) return false;
    for (int i = 0; i < m; i++) {
        if (assignv[i] >= 0) continue;
        if (viable(i, bestx % P[i])) br.push_back({i, bestx % P[i]});
    }
    if (opt_seed) std::shuffle(br.begin(), br.end(), rng);
    std::stable_sort(br.begin(), br.end(), [&](auto a, auto b) {
        return S_.cnt[a.first][a.second] > S_.cnt[b.first][b.second];
    });
    std::vector<std::pair<int, int>> undo;
    bool found = false;
    for (auto [i, r] : br) {
        assignv[i] = r;
        BS U2 = bs_andnot(U, C[i][r]);
        bool ok = dfs(U2, depth + 1, nprefix_done, symchain);
        if (ok) { found = true; break; }
        assignv[i] = -1;
        if (aborted) break;
        if (opt_forbid) {  // (D)
            forb[i][r] = 1;
            undo.push_back({i, r});
        }
    }
    for (auto [i, r] : undo) forb[i][r] = 0;
    return found;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: cover688 n q [--exclude p]... [--target 0101..] [--prefix k] [--root r] [--roots]\n"
                        "       [--nofilter] [--noforbid] [--nosym] [--nodelimit N]\n");
        return 2;
    }
    n = atoi(argv[1]);
    int q = atoi(argv[2]);
    if (n < 1 || n > 256) { fprintf(stderr, "n must be in [1,256]\n"); return 2; }
    std::vector<int> excl;
    std::string target;
    bool list_roots = false;
    for (int a = 3; a < argc; a++) {
        std::string s = argv[a];
        if (s == "--exclude") excl.push_back(atoi(argv[++a]));
        else if (s == "--target") target = argv[++a];
        else if (s == "--prefix") opt_prefix = atoi(argv[++a]);
        else if (s == "--root") opt_root = atoi(argv[++a]);
        else if (s == "--roots") list_roots = true;
        else if (s == "--nofilter") opt_filter = false;
        else if (s == "--noforbid") opt_forbid = false;
        else if (s == "--nosym") opt_sym = false;
        else if (s == "--nodelimit") node_limit = atoll(argv[++a]);
        else if (s == "--seed") { opt_seed = (unsigned)atoll(argv[++a]); rng.seed(opt_seed); }
        else { fprintf(stderr, "unknown option %s\n", s.c_str()); return 2; }
    }
    for (int p = q; p <= n; p++)
        if (is_prime(p) && std::find(excl.begin(), excl.end(), p) == excl.end()) P.push_back(p);
    BS T; bs_clear(T);
    if (target.empty()) for (int x = 1; x <= n; x++) bs_set(T, x - 1);
    else {
        if ((int)target.size() != n) { fprintf(stderr, "target length must be n\n"); return 2; }
        for (int x = 1; x <= n; x++) if (target[x - 1] == '1') bs_set(T, x - 1);
    }
    Tsym = true;
    for (int x = 1; x <= n; x++) if (bs_get(T, x - 1) != bs_get(T, n - x)) Tsym = false;
    int m = P.size();
    C.assign(m, {});
    for (int i = 0; i < m; i++) {
        C[i].assign(P[i], BS{});
        for (int r = 0; r < P[i]; r++) bs_clear(C[i][r]);
        for (int x = 1; x <= n; x++) bs_set(C[i][x % P[i]], x - 1);
    }
    if (list_roots) {
        if (m == 0) { printf("ROOTS\n"); return 0; }
        int p = P[0];
        printf("ROOTS");
        for (int r = 0; r < p; r++) {
            int sr = ((n + 1 - r) % p + p) % p;
            if (opt_sym && Tsym && opt_prefix > 0 && sr < r) continue;
            printf(" %d", r);
        }
        printf("\n");
        return 0;
    }
    assignv.assign(m, -1);
    forb.assign(m, {});
    for (int i = 0; i < m; i++) forb[i].assign(P[i], 0);
    scr.assign(m + 2, Scratch{});
    for (auto &s : scr) {
        s.cnt.assign(m, {});
        for (int i = 0; i < m; i++) s.cnt[i].assign(P[i], 0);
        s.g.assign(m, 0);
    }
    auto t0 = std::chrono::steady_clock::now();
    bool ok = (m > 0 || bs_count(T) == 0) ? dfs(T, 0, 0, true) : (bs_count(T) == 0);
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    printf("RESULT n=%d q=%d nprimes=%d", n, q, m);
    if (!excl.empty()) { printf(" exclude="); for (size_t k = 0; k < excl.size(); k++) printf("%s%d", k ? "," : "", excl[k]); }
    if (!target.empty()) printf(" target=custom");
    if (opt_root >= 0) printf(" root=%d", opt_root);
    printf(" opts=%s%s%s,prefix%d", opt_filter ? "F" : "-", opt_forbid ? "D" : "-", opt_sym ? "S" : "-", opt_prefix);
    if (opt_seed) printf(" seed=%u", opt_seed);
    printf(" nodes=%lld time=%.3f", nodes, secs);
    if (ok) {
        printf(" status=COVER witness=");
        for (int i = 0; i < m; i++) printf("%s%d:%d", i ? "," : "", P[i], assignv[i] >= 0 ? assignv[i] : 0);
        printf("\n");
    } else if (aborted) printf(" status=UNKNOWN\n");
    else printf(" status=NOCOVER\n");
    return 0;
}
