// phoenix_hill_climb_delta_report_parallel.cpp
// Ultrafast Phoenix hill climbing with flattened F, fast expm1, small-map dedup, xorshift RNG.
// Multi-OCS aware: swaps are restricted to servers that belong to the same OCS shard.
//
// Build:
//   g++ -O3 -march=native -flto -DNDEBUG -fopenmp -fno-exceptions -fno-rtti -fno-stack-protector -fomit-frame-pointer \
//       phoenix_hill_climb_delta_report_parallel.cpp -o phoenix_hc
#include <bits/stdc++.h>
#ifdef _OPENMP
#include <omp.h>
#endif
using namespace std;

// -------------------------- Params & types --------------------------
struct HCParams {
    int RACK_PER_POD     = 8;
    int SERVER_PER_RACK  = 64;
    int NUM_ROTOR        = RACK_PER_POD -1 ; //35; // RACK_PER_POD - 1
    int NUM_OCS          = 1;      // NEW: number of small OCS fabrics, can put as input
    double CAPACITY      = 0.0;    // set in main
    double EXP_BASE      = 2.0;
    int MAX_ITERS        = 200000;
    unsigned SEED        = 42u;
};

struct Graph {
    vector<vector<pair<int,long long>>> outAdj, inAdj;
};

struct PairDelta { int i, j; double delta; };

struct HCStats { int attempts=0, accepts=0, iterations_done=0; };

struct HCResult {
    vector<int>  config;
    vector<double> F;      // flattened R*R final inter-rack matrix
    double local_sum = 0;  // final localized traffic
    HCStats stats;
};

// -------------------------- Small fast helpers --------------------------
static inline double fast_expm1(double x) {
    if (fabs(x) <= 1e-3) return x + 0.5*x*x;
    return std::expm1(x);
}

struct XorShift {
    uint32_t s[4];
    XorShift(uint32_t seed=42u){
        s[0]=seed?seed:0x12345678u; s[1]=362436069u; s[2]=521288629u; s[3]=88675123u;
    }
    inline uint32_t next(){
        uint32_t t = s[1] << 9;
        uint32_t r = s[0] + s[3];
        s[2] ^= s[0]; s[3] ^= s[1];
        s[1] ^= s[2]; s[0] ^= s[3];
        s[2] ^= t; s[3] = (s[3] << 11) | (s[3] >> 21);
        return r;
    }
    inline int randN(int N){ return (int)((uint64_t)next() * (uint64_t)N >> 32); }
};

static inline int idx2(int i, int j, int R){ return i*R + j; }

// super small linear-probe map on stack for rack-pair deltas
struct SmallMap {
    static constexpr int CAP = 128;
    int    key[CAP];
    double val[CAP];
    SmallMap(){ std::fill_n(key, CAP, -1); std::fill_n(val, CAP, 0.0); }
    inline void add(int k, double v){
        int h = (k * 2654435761u) & (CAP-1);
        while (true) {
            int cur = key[h];
            if (cur == -1){ key[h]=k; val[h]=v; return; }
            if (cur == k ){ val[h]+=v; return; }
            h = (h+1) & (CAP-1);
        }
    }
};

// -------------------------- Build & cost on flattened F --------------------------
static void build_F_full_flat(int R, const vector<int>& cfg, const Graph& G,
                              vector<double>& F, double& local_sum)
{
    F.assign(R*R, 0.0);
    local_sum = 0.0;
    const int N = (int)cfg.size();
    for (int u = 0; u < N; ++u) {
        int ru = cfg[u];
        for (const auto& p : G.outAdj[u]) {
            int v = p.first; long long thr = p.second;
            int rv = cfg[v];
            if (ru == rv) local_sum += (double)thr;
            else          F[idx2(ru, rv, R)] += (double)thr;
        }
    }
}

static inline double cost_from_F_flat(const vector<double>& F, int R, double SCALE) {
    double c = 0.0;
    const int RR = R*R;
    for (int k=0;k<RR;++k){
        double v = F[k];
        if (v!=0.0) c += fast_expm1(SCALE * v);
    }
    return c;
}

static inline double jfi_from_F_flat(const vector<double>& F, int R, double CAPACITY) {
    double s = 0.0, s2 = 0.0;
    const int RR = R*R;
    int K = 0;
    for (int k=0;k<RR;++k){
        double x = F[k] / CAPACITY;
        s  += x;
        s2 += x*x;
        ++K;
    }
    if (K==0 || s2==0.0) return 1.0;
    double avg = s / (double)K;
    double second = s2 / (double)K;
    if (second == 0.0) return 1.0;
    return (avg*avg) / second;
}

// -------------------------- Delta helpers (flattened) --------------------------
static vector<PairDelta>& compute_swap_effects_fast(
    int a, int b, const vector<int>& cfg, const Graph& G)
{
    static thread_local vector<PairDelta> acc;
    acc.clear();

    int ra = cfg[a], rb = cfg[b];
    if (ra == rb) return acc;

    auto push = [&](int rsi, int rdi, long long thr, int rsi_new, int rdi_new) {
        if (rsi != rdi)         acc.push_back({rsi,     rdi,     -(double)thr});
        if (rsi_new != rdi_new) acc.push_back({rsi_new, rdi_new, +(double)thr});
    };

    // out of a
    for (const auto& p : G.outAdj[a]) {
        int v = p.first; long long thr = p.second;
        int rsi_old = ra, rdi_old = cfg[v];
        int rsi_new = rb;
        int rdi_new = (v == a ? rb : (v == b ? ra : rdi_old));
        push(rsi_old, rdi_old, thr, rsi_new, rdi_new);
    }
    // out of b
    for (const auto& p : G.outAdj[b]) {
        int v = p.first; long long thr = p.second;
        int rsi_old = rb, rdi_old = cfg[v];
        int rsi_new = ra;
        int rdi_new = (v == b ? ra : (v == a ? rb : rdi_old));
        push(rsi_old, rdi_old, thr, rsi_new, rdi_new);
    }
    // into a
    for (const auto& p : G.inAdj[a]) {
        int u = p.first; if (u == a || u == b) continue;
        long long thr = p.second;
        int rsi_old = cfg[u], rdi_old = ra;
        int rsi_new = rsi_old,  rdi_new = rb;
        push(rsi_old, rdi_old, thr, rsi_new, rdi_new);
    }
    // into b
    for (const auto& p : G.inAdj[b]) {
        int u = p.first; if (u == a || u == b) continue;
        long long thr = p.second;
        int rsi_old = cfg[u], rdi_old = rb;
        int rsi_new = rsi_old,  rdi_new = ra;
        push(rsi_old, rdi_old, thr, rsi_new, rdi_new);
    }
    return acc;
}

static inline double delta_cost_for_acc_flat(const vector<PairDelta>& acc,
                                             const vector<double>& F, int R,
                                             double SCALE)
{
    SmallMap m;
    for (const auto& pd : acc) {
        if (pd.i == pd.j) continue;
        m.add(idx2(pd.i, pd.j, R), pd.delta);
    }
    double d = 0.0;
    for (int t=0; t<SmallMap::CAP; ++t) {
        int k = m.key[t]; if (k==-1) continue;
        double dv = m.val[t];
        double oldv = F[k];
        double newv = oldv + dv;
        if (oldv != 0.0) d -= fast_expm1(SCALE * oldv);
        if (newv != 0.0) d += fast_expm1(SCALE * newv);
    }
    return d;
}

static inline void apply_acc_flat(vector<double>& F, const vector<PairDelta>& acc, int R)
{
    SmallMap m;
    for (const auto& pd : acc) {
        if (pd.i == pd.j) continue;
        m.add(idx2(pd.i, pd.j, R), pd.delta);
    }
    for (int t=0; t<SmallMap::CAP; ++t) {
        int k = m.key[t]; if (k==-1) continue;
        F[k] += m.val[t];
    }
}

// -------------------------- Multi-OCS helpers --------------------------
// OCS membership is port-fixed by (server_in_rack) // (S / M).
static inline int server_ocs(int idx, int S, int M){
    const int in_rack = idx % S;
    const int per_ocs = S / M;   // pre-checked to divide evenly
    return in_rack / per_ocs;    // 0..M-1
}

// -------------------------- Single-thread hill-climber --------------------------
static HCResult hill_climb_ultrafast(const HCParams& P, const Graph& G,
                                     const vector<int>& init_cfg,
                                     double SCALE, double eps=1e-15)
{
    const int R = P.RACK_PER_POD, S = P.SERVER_PER_RACK, N = (int)init_cfg.size(), M = P.NUM_OCS;
    HCResult res;
    res.config = init_cfg;

    // Build initial F & local
    build_F_full_flat(R, res.config, G, res.F, res.local_sum);

    // RNG + ring buffer of pairs (but now OCS-scoped)
    XorShift rng(P.SEED);
    static const int RP = 8192;
    static int pairA[RP], pairB[RP];

    // Precompute server lists per OCS (membership never changes across swaps)
    vector<vector<int>> servers_by_ocs(M);
    servers_by_ocs.assign(M, {});
    for (int i=0;i<N;++i){
        int o = server_ocs(i, S, M);
        servers_by_ocs[o].push_back(i);
    }
    // Guard: each OCS must have >=2 servers globally
    for (int o=0; o<M; ++o){
        if ((int)servers_by_ocs[o].size() < 2){
            fprintf(stderr, "ERROR: OCS %d has <2 servers; check NUM_OCS vs SERVER_PER_RACK\n", o);
            exit(2);
        }
    }

    auto refill = [&](int /*N_unused*/){
        for (int i=0;i<RP;i++){
            // Choose an OCS shard uniformly
            int o = rng.randN(M);
            const auto& vec = servers_by_ocs[o];
            // Pick two distinct servers from this OCS
            int ia = rng.randN((int)vec.size());
            int ib;
            do { ib = rng.randN((int)vec.size()); } while (ib == ia);
            pairA[i] = vec[ia];
            pairB[i] = vec[ib];
        }
    };
    int rp = RP; // force refill first

    HCStats st{};
    int no_change = 0, it = 0;

    for (; it < P.MAX_ITERS; ++it) {
        if (rp >= RP) { refill(N); rp = 0; }
        int a = pairA[rp], b = pairB[rp]; ++rp;

        // Both a and b are guaranteed to be in the same OCS by construction

        ++st.attempts;
        auto& acc = compute_swap_effects_fast(a, b, res.config, G);
        if (acc.empty()) { // same rack or zero effect; try again
            if (++no_change >= 1000) break;
            continue;
        }

        double dcost = delta_cost_for_acc_flat(acc, res.F, R, SCALE);
        if (dcost < -eps) {
            swap(res.config[a], res.config[b]);
            apply_acc_flat(res.F, acc, R);
            ++st.accepts;
            no_change = 0;
        } else {
            if (++no_change >= 1000) break;
        }
    }
    st.iterations_done = it;
    res.stats = st;
    return res;
}

// -------------------------- Graph builder & metrics --------------------------
static Graph build_graph_from_triples(int N, const vector<tuple<int,int,long long>>& edges)
{
    Graph G; G.outAdj.assign(N, {}); G.inAdj.assign(N, {});
    for (auto &t : edges) {
        int u, v; long long thr; tie(u,v,thr) = t;
        if (u < 0 || v < 0 || u >= N || v >= N) continue;
        G.outAdj[u].push_back({v, thr});
        G.inAdj[v].push_back({u, thr});
    }
    return G;
}

static inline double localized_only_from_cfg(const vector<int>& cfg, const Graph& G){
    double local=0.0;
    const int N = (int)cfg.size();
    for (int u=0; u<N; ++u){
        int ru = cfg[u];
        for (auto &p : G.outAdj[u]){
            int v = p.first; long long thr = p.second;
            if (ru == cfg[v]) local += (double)thr;
        }
    }
    return local;
}

// -------------------------- Main --------------------------
int main(int argc, char** argv)
{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    HCParams P;
     auto get = [&](const string& k)->const char*{
        for (int i=1; i<argc-1; ++i) if (string(argv[i])==k) return argv[i+1];
        return nullptr;
    };
    if (const char* it = get("--iters")) P.MAX_ITERS = max(1, atoi(it));
    if (const char* sd = get("--seed"))  P.SEED = (unsigned)strtoul(sd, nullptr, 10);
    if (const char* oc = get("--ocs"))  P.NUM_OCS = max(1, atoi(oc));
    if (const char* oc = get("--server"))  P.SERVER_PER_RACK = max(1, atoi(oc));
    if (const char* oc = get("--rack"))  P.RACK_PER_POD = max(1, atoi(oc));

    P.CAPACITY = 50.0 * (double)P.SERVER_PER_RACK * 1e9 / (double)P.NUM_ROTOR;

    // simple CLI flags: --iters M --seed S --ocs K

    const int R = P.RACK_PER_POD, S = P.SERVER_PER_RACK, N = R*S, M = P.NUM_OCS;

    // ---- Multi-OCS sanity
    if (S % M != 0){
        fprintf(stderr, "ERROR: SERVER_PER_RACK (%d) must be divisible by NUM_OCS (%d)\n", S, M);
        return 2;
    }

    const double SCALE = P.EXP_BASE / P.CAPACITY;

    vector<int> init_cfg(N);
    for (int i = 0; i < N; ++i) init_cfg[i] = i / S;

    // ---- Example traffic pattern (keep your dataset / parser here) ----
    // format: {src server, dst server, flowsize}  
    /*
    vector<tuple<int,int,long long>> conn = {
      {0,16,8000},{0,32,7000},{0,48,6500},{0,64,6000},{0,80,5500},{0,96,5200},
      {0,112,5000},{0,128,4800},{0,144,4600},{0,160,4400},{0,176,4200},{0,192,4000},
      {16,0,3000},{16,64,7800},{16,80,7200},{16,96,6800},{16,112,6400},{16,128,6000},
      {16,160,5200},{16,176,5000},{16,192,4800},{16,208,4600},{16,224,4400},{16,240,4200},
      {128,0,7600},{128,16,7100},{128,32,6600},{128,48,6100},{128,96,5600},{128,144,5200},
      {128,192,4800},{128,208,4600},{128,224,4400},{128,256,4200},{128,272,4000},
      {256,128,7800},{256,144,7400},{256,160,7000},{256,176,6600},{256,192,6200},{256,208,6000},
      {256,224,5600},{256,240,5200},{256,272,4800},{256,288,4600},{256,304,4400},{256,320,4200},
      {0,96,6000},{96,192,6000},{192,288,6000},{288,384,6000},{384,480,6000},{480,0,6000},
      {96,0,1500},{192,96,1500},{288,192,1500},{384,288,1500},{480,384,1500},{0,480,1500},
      {0,128,5000},{16,256,5000},{128,256,4500},{256,0,4500},{16,0,3000},
      {1,2,600},{17,18,600},{129,130,600},{257,258,600},{400,401,600},
      {33,160,2800},{33,176,2600},{49,208,2400},{65,224,2200},{81,240,2000},
      {97,256,2200},{113,272,2400},{145,288,2600},{161,304,2800},{177,320,3000},
      {193,336,2800},{209,352,2600},{225,368,2400},{241,384,2200},{257,400,2000}
    };*/
    vector<tuple<int,int,long long>> conn;
    for (int i=0; i < N; i++){
        for (int j=0; j < N; j++){
            conn.push_back(tuple<int,int,long long>(i,j,rand()% 1000000));
        }
    }

    printf("start Phoenix HC (ultrafast, multi-OCS)\n");
    printf("R=%d, S=%d, N=%d, NUM_ROTOR=%d, NUM_OCS=%d, CAPACITY=%.3f\n",
           R, S, N, P.NUM_ROTOR, P.NUM_OCS, P.CAPACITY);
    printf("iters=%d, seed=%u, connections=%zu\n", P.MAX_ITERS, P.SEED, conn.size());

    Graph G = build_graph_from_triples(N, conn);

    // -------- Initial metrics (from initial cfg) --------
    vector<double> F0; double local0=0.0;
    build_F_full_flat(R, init_cfg, G, F0, local0);
    double cost0 = cost_from_F_flat(F0, R, SCALE);
    double jfi0  = jfi_from_F_flat(F0, R, P.CAPACITY);

    auto t0 = chrono::high_resolution_clock::now();

    // -------- Hill climbing (single-thread, ultrafast, OCS-scoped swaps) --------
    HCResult res;
    for(int ind=0; ind < 1; ind++){
        res = hill_climb_ultrafast(P, G, init_cfg, SCALE);
    }
    auto t1 = chrono::high_resolution_clock::now();
    double secs = chrono::duration<double>(t1 - t0).count();

    // -------- Final metrics computed from result's F --------
    double cost1 = cost_from_F_flat(res.F, R, SCALE);
    double jfi1  = jfi_from_F_flat(res.F, R, P.CAPACITY);
    double local1 = localized_only_from_cfg(res.config, G);

    // -------- Report --------
    printf("initial_localized_traffic: %.0f\n", local0);
    printf("final_localized_traffic:   %.0f\n", local1);
    printf("initial_cost:              %.9f\n", cost0);
    printf("final_cost:                %.9f\n", cost1);
    printf("initial_JFI:               %.9f\n", jfi0);
    printf("final_JFI:                 %.9f\n", jfi1);
    printf("iterations_attempted:      %d\n", res.stats.attempts);
    printf("moves_accepted:            %d\n", res.stats.accepts);
    printf("iterations_done:           %d\n", res.stats.iterations_done);
    if (res.stats.iterations_done < P.MAX_ITERS)
        printf("early_stop_reason:         no_cost_change_for_1000_trials\n");
    printf("elapsed_seconds:           %.6f\n", secs);

    // final config dump
    printf("final_config: [");
    for (int i=0;i<N;++i){ if (i) printf(", "); printf("%d", res.config[i]); }
    printf("]\n");

    return 0;
}
