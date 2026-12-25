// Small two-layer grid router ("PathFinder" style): nets may overlap at first, overlaps get
// more expensive every round, until every net has found its own way. Units: 0.1 mm cells.
// g++ -O2 -std=c++17 router.cpp -o router ; ./router in.txt out.txt
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <queue>
#include <cmath>
#include <algorithm>
#include <cstring>
using namespace std;
int NX, NY, N; double ox, oy; const double S = .1, CLR = .205, VR = .3;
struct Rect { int net, layers; double a, b, c, d; };            // layers: 1 top, 2 bottom, 3 both
struct Pin { vector<Rect> r; };
struct Net { int id, cls; double w; vector<Pin> pins; vector<int> path; vector<vector<int>> segs; vector<int> stamp[4][2]; bool ok = true; };
const double WID[3] = {.2, .25, .3};
vector<int> own[4][2]; vector<unsigned char> cnt[4][2]; vector<float> hist[2];   // class 3 = via
int id(int x, int y) { return y * NX + x; }
void block(int k, int l, const Rect& r, double rad) {
  int x0 = max(0, (int)floor((r.a - rad - ox) / S)), x1 = min(NX - 1, (int)ceil((r.c + rad - ox) / S)), y0 = max(0, (int)floor((r.b - rad - oy) / S)), y1 = min(NY - 1, (int)ceil((r.d + rad - oy) / S));
  for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
    double px = ox + x * S, py = oy + y * S, dx = max({r.a - px, 0., px - r.c}), dy = max({r.b - py, 0., py - r.d});
    if (hypot(dx, dy) < rad - 1e-6) { int& o = own[k][l][id(x, y)]; if (o == 0) o = r.net; else if (o != r.net) o = -1; }
  }
}
int main(int argc, char** argv) {
  const float BC = getenv("BC") ? atof(getenv("BC")) : 1.8f, VC = getenv("VC") ? atof(getenv("VC")) : 26.f;   // extra cost of the bottom layer and of a via
  FILE* f = fopen(argv[1], "r"); double W, H; int nr, nn;
  if (fscanf(f, "%lf %lf %d %d", &W, &H, &nr, &nn) != 4) return 1;
  ox = oy = .75; NX = (W - 1.5) / S + 1; NY = (H - 1.5) / S + 1; N = NX * NY;
  for (int k = 0; k < 4; k++) for (int l = 0; l < 2; l++) own[k][l].assign(N, 0), cnt[k][l].assign(N, 0);
  for (int l = 0; l < 2; l++) hist[l].assign(N, 0);
  for (int i = 0; i < nr; i++) {                                  // obstacles; net -1 = keepout (no extra clearance)
    Rect r; int hole; if (fscanf(f, "%d %d %lf %lf %lf %lf %d", &r.net, &r.layers, &r.a, &r.b, &r.c, &r.d, &hole) != 7) return 1;
    for (int l = 0; l < 2; l++) if (r.layers >> l & 1) {
      for (int k = 0; k < 3; k++) block(k, l, r, WID[k] / 2 + (r.net == -1 ? 0 : CLR));
      block(3, 0, r, VR + (r.net == -1 ? 0 : CLR));
    }
    if (hole != 0) { Rect q = r; q.net = -1; block(3, 0, q, hole == 2 ? .35 : .1 + VR); }   // no via in/too near a hole or pad
  }
  vector<Net> nets(nn);
  for (auto& n : nets) { int np; if (fscanf(f, "%d %d %d", &n.id, &n.cls, &np) != 3) return 1; n.w = WID[n.cls]; n.pins.resize(np);
    for (auto& p : n.pins) { int m; if (fscanf(f, "%d", &m) != 1) return 1; p.r.resize(m); for (auto& r : p.r) if (fscanf(f, "%d %lf %lf %lf %lf", &r.layers, &r.a, &r.b, &r.c, &r.d) != 5) return 1; } }
  fclose(f);
  const int L = 2 * N; vector<float> g(L); vector<int> from(L); vector<int> seen(L, 0), tgt(L, 0); int tick = 0;
  auto cells = [&](const Pin& p, vector<int>& out) { for (auto& r : p.r) for (int l = 0; l < 2; l++) if (r.layers >> l & 1)
      for (int y = max(0, (int)ceil((r.b - oy) / S - 1e-6)); y <= min(NY - 1, (int)floor((r.d - oy) / S + 1e-6)); y++) for (int x = max(0, (int)ceil((r.a - ox) / S - 1e-6)); x <= min(NX - 1, (int)floor((r.c - ox) / S + 1e-6)); x++) out.push_back(l * N + id(x, y)); };
  vector<int> mark(N, 0); int mk = 0;
  auto stampnet = [&](Net& n, int sign) {
    if (sign > 0) for (int k = 0; k < 4; k++) for (int l = 0; l < 2; l++) { auto& st = n.stamp[k][l]; st.clear(); mk++;
      auto disc = [&](int c, double rad) { int cx = c % NX, cy = c / NX, R = ceil(rad / S); for (int y = max(0, cy - R); y <= min(NY - 1, cy + R); y++) for (int x = max(0, cx - R); x <= min(NX - 1, cx + R); x++) if (hypot(x - cx, y - cy) * S < rad - 1e-6 && mark[id(x, y)] != mk) { mark[id(x, y)] = mk; st.push_back(id(x, y)); } };
      double half = k == 3 ? VR : WID[k] / 2;
      for (auto& s : n.segs) for (size_t i = 0; i < s.size(); i++) { int c = s[i] % N, la = s[i] / N; bool via = (i && s[i - 1] / N != la) || (i + 1 < s.size() && s[i + 1] / N != la);
        if (la == l || k == 3) disc(c, n.w / 2 + half + CLR); if (via) disc(c, VR + half + CLR + (k == 3 ? .0 : 0)); }
      if (k == 3 && l == 1) st.clear(); }
    for (int k = 0; k < 4; k++) for (int l = 0; l < 2; l++) for (int c : n.stamp[k][l]) cnt[k][l][c] += sign;
  };
  const int DX[8] = {1, -1, 0, 0, 1, 1, -1, -1}, DY[8] = {0, 0, 1, -1, 1, -1, 1, -1};
  double pres = .5; int bad = 0;
  for (int it = 1; it <= 70; it++) {
    for (auto& n : nets) {
      if (it > 1) { bool clash = !n.ok; for (auto& s : n.segs) for (size_t i = 0; i < s.size() && !clash; i++) { int c = s[i] % N, l = s[i] / N; if (cnt[n.cls][l][c] > 1) clash = true; if (i && s[i - 1] / N != l && cnt[3][0][c] > 1) clash = true; }
        if (!clash) continue; stampnet(n, -1); }
      n.segs.clear(); n.ok = true;
      vector<int> tree; vector<char> done(n.pins.size(), 0); cells(n.pins[0], tree); done[0] = 1;
      for (size_t left = n.pins.size() - 1; left; left--) {
        tick++; vector<vector<int>> pc(n.pins.size()); double tx0 = 1e9, tx1 = -1e9, ty0 = 1e9, ty1 = -1e9;
        for (size_t p = 0; p < n.pins.size(); p++) if (!done[p]) { cells(n.pins[p], pc[p]); for (int c : pc[p]) { tgt[c] = tick * 1000 + p; double x = c % N % NX, y = c % N / NX; tx0 = min(tx0, x); tx1 = max(tx1, x); ty0 = min(ty0, y); ty1 = max(ty1, y); } }
        auto h = [&](int c) { double x = c % N % NX, y = c % N / NX; return (float)hypot(max({tx0 - x, 0., x - tx1}), max({ty0 - y, 0., y - ty1})); };
        priority_queue<pair<float, int>, vector<pair<float, int>>, greater<>> q;
        for (int c : tree) if (seen[c] != tick) { seen[c] = tick; g[c] = 0; from[c] = -1; q.push({h(c), c}); }
        int end = -1;
        while (!q.empty()) {
          auto [fc, c] = q.top(); q.pop(); if (fc > g[c] + h(c) + 1e-3) continue; if (tgt[c] / 1000 == tick) { end = c; break; }
          int l = c / N, p = c % N, x = p % NX, y = p / NX;
          auto relax = [&](int d, float w) { if (seen[d] != tick || g[c] + w < g[d] - 1e-4) { seen[d] = tick; g[d] = g[c] + w; from[d] = c; q.push({g[d] + h(d), d}); } };
          for (int k = 0; k < 8; k++) { int X = x + DX[k], Y = y + DY[k]; if (X < 0 || Y < 0 || X >= NX || Y >= NY) continue; int e = id(X, Y), o = own[n.cls][l][e]; if (o && o != n.id) continue;
            relax(l * N + e, (k < 4 ? 1.f : 1.414f) * (l ? BC : 1.f) * (1 + hist[l][e]) * (1 + pres * cnt[n.cls][l][e])); }
          int o = own[3][0][p], o2 = own[n.cls][1 - l][p]; if ((!o || o == n.id) && (!o2 || o2 == n.id)) relax((1 - l) * N + p, VC * (1 + hist[0][p] + hist[1][p]) * (1 + pres * cnt[3][0][p]));
        }
        if (end < 0) { n.ok = false; break; }
        int hit = tgt[end] % 1000; vector<int> s; for (int c = end; c >= 0; c = from[c]) s.push_back(c);
        for (int c : s) tree.push_back(c); for (int c : pc[hit]) tree.push_back(c); done[hit] = 1; n.segs.push_back(s);
      }
      stampnet(n, 1);
    }
    bad = 0; int fail = 0;
    for (auto& n : nets) { fail += !n.ok; bool cl = false; for (auto& s : n.segs) for (size_t i = 0; i < s.size(); i++) { int c = s[i] % N, l = s[i] / N; if (cnt[n.cls][l][c] > 1) { cl = true; hist[l][c] += .3; } if (i && s[i - 1] / N != l && cnt[3][0][c] > 1) { cl = true; hist[0][c] += .3; } } bad += cl; }
    printf("round %d: %d nets overlap, %d impossible\n", it, bad, fail); fflush(stdout); if (it == 1) for (auto& n : nets) if (!n.ok) printf("  impossible net id %d\n", n.id);
    if (it % 25 == 0) for (auto& n : nets) { bool cl = false; for (auto& s : n.segs) for (int q : s) if (cnt[n.cls][q / N][q % N] > 1) { if (!cl) printf("  clash net id %d\n", n.id); cl = true; } }
    if (!bad) break; pres = min(pres * 1.3, 200.);
  }
  f = fopen(argv[2], "w");
  for (auto& n : nets) for (auto& s : n.segs) for (size_t i = 0; i + 1 < s.size();) {
    auto xy = [&](int c, double& x, double& y) { x = ox + (c % N % NX) * S; y = oy + (c % N / NX) * S; }; double x, y, X, Y; xy(s[i], x, y);
    if (s[i] / N != s[i + 1] / N) { fprintf(f, "V %d %.3f %.3f\n", n.id, x, y); i++; continue; }
    size_t j = i + 1; int d = s[j] - s[i]; while (j + 1 < s.size() && s[j + 1] - s[j] == d) j++;
    xy(s[j], X, Y); fprintf(f, "T %d %d %.2f %.3f %.3f %.3f %.3f\n", n.id, (int)(s[i] / N), n.w, x, y, X, Y); i = j; }
  fclose(f); return bad > 0;
}
