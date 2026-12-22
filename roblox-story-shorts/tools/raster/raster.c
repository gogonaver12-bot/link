// 소프트웨어 3D 렌더러: z버퍼 래스터 + 태양 그림자맵(PCF 소프트 섀도) + 하늘 앰비언트 + SSAO + 플라스틱 스페큘러 + 점광원 + 안개
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <float.h>

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 nrm(v3 a) { float l = sqrtf(dot(a, a)) + 1e-12f; return mul(a, 1.0f / l); }
static inline v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }

// ---------- 그림자맵 ----------
static float *SM = 0; static int SMN = 0;
static v3 Sc, Sr, Su, Sd; static float Sext;

static void smap_tri(v3 a, v3 b, v3 c) {
    float ax = (dot(sub(a, Sc), Sr) / Sext * 0.5f + 0.5f) * SMN, ay = (dot(sub(a, Sc), Su) / Sext * 0.5f + 0.5f) * SMN, ad = dot(sub(a, Sc), Sd);
    float bx = (dot(sub(b, Sc), Sr) / Sext * 0.5f + 0.5f) * SMN, by = (dot(sub(b, Sc), Su) / Sext * 0.5f + 0.5f) * SMN, bd = dot(sub(b, Sc), Sd);
    float cx = (dot(sub(c, Sc), Sr) / Sext * 0.5f + 0.5f) * SMN, cy = (dot(sub(c, Sc), Su) / Sext * 0.5f + 0.5f) * SMN, cd = dot(sub(c, Sc), Sd);
    int x0 = (int)floorf(fminf(ax, fminf(bx, cx))), x1 = (int)ceilf(fmaxf(ax, fmaxf(bx, cx)));
    int y0 = (int)floorf(fminf(ay, fminf(by, cy))), y1 = (int)ceilf(fmaxf(ay, fmaxf(by, cy)));
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > SMN - 1) x1 = SMN - 1; if (y1 > SMN - 1) y1 = SMN - 1;
    float area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
    if (fabsf(area) < 1e-8f) return;
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        float px = x + 0.5f, py = y + 0.5f;
        float w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / area;
        float w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / area;
        float w2 = 1 - w0 - w1;
        if (w0 < 0 || w1 < 0 || w2 < 0) continue;
        float d = w0 * ad + w1 * bd + w2 * cd;
        float *s = &SM[y * SMN + x];
        if (d > *s) *s = d;
    }
}

static float shadow_at(v3 p, v3 n) {
    v3 q = add(p, mul(n, 0.14f));
    float u = (dot(sub(q, Sc), Sr) / Sext * 0.5f + 0.5f) * SMN, v = (dot(sub(q, Sc), Su) / Sext * 0.5f + 0.5f) * SMN;
    float d = dot(sub(q, Sc), Sd);
    static const float pk[12][2] = {{-0.94f,-0.4f},{0.95f,-0.77f},{-0.09f,-0.93f},{0.34f,0.29f},{-0.92f,0.46f},{0.8f,0.6f},
                                    {-0.4f,0.9f},{0.1f,0.0f},{0.5f,-0.3f},{-0.5f,-0.2f},{0.2f,0.85f},{-0.2f,0.45f}};
    float lit = 0; float rad = 2.0f; float bias = 0.09f;
    for (int i = 0; i < 12; i++) {
        int x = (int)(u + pk[i][0] * rad), y = (int)(v + pk[i][1] * rad);
        if (x < 0 || y < 0 || x >= SMN || y >= SMN) { lit += 1; continue; }
        lit += (d >= SM[y * SMN + x] - bias) ? 1.0f : 0.0f;
    }
    return lit / 12.0f;
}

// ---------- 재질 무늬 ----------
static inline float hsh(int x, int y, int z) { unsigned h = (unsigned)(x * 374761393 + y * 668265263 + z * 2147483647u); h = (h ^ (h >> 13)) * 1274126177u; return (float)((h ^ (h >> 16)) & 0xffff) / 65535.0f; }
static float vnoise(v3 p) {
    int ix = (int)floorf(p.x), iy = (int)floorf(p.y), iz = (int)floorf(p.z);
    float fx = p.x - ix, fy = p.y - iy, fz = p.z - iz;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
    float a = hsh(ix, iy, iz), b = hsh(ix + 1, iy, iz), c = hsh(ix, iy + 1, iz), d = hsh(ix + 1, iy + 1, iz);
    float e = hsh(ix, iy, iz + 1), f = hsh(ix + 1, iy, iz + 1), g = hsh(ix, iy + 1, iz + 1), h = hsh(ix + 1, iy + 1, iz + 1);
    float x1 = a + (b - a) * fx, x2 = c + (d - c) * fx, x3 = e + (f - e) * fx, x4 = g + (h - g) * fx;
    float y1 = x1 + (x2 - x1) * fy, y2 = x3 + (x4 - x3) * fy;
    return y1 + (y2 - y1) * fz;
}
static float fbm(v3 p) { return 0.5f * vnoise(p) + 0.3f * vnoise(mul(p, 2.03f)) + 0.2f * vnoise(mul(p, 4.1f)); }
static float pattern(int m, v3 p, v3 n) {
    if (m == 1) { // 콘크리트·돌
        return 0.92f + 0.14f * fbm(mul(p, 1.7f)) + 0.04f * vnoise(mul(p, 9.0f));
    } else if (m == 2) { // 나무결
        float g = sinf((p.x + p.z) * 0.4f * 0 + p.y * 9.0f + 6.0f * fbm(mul(V(p.x, p.y * 0.3f, p.z), 1.2f)));
        return 0.86f + 0.1f * g + 0.06f * vnoise(mul(p, 6.0f));
    } else if (m == 3) { // 벽돌
        float row = floorf(p.y / 0.55f);
        float u = (fabsf(n.x) > 0.5f ? p.z : p.x) + (((int)row) & 1) * 0.55f;
        float fu = u / 1.1f - floorf(u / 1.1f), fv = p.y / 0.55f - row;
        float mortar = (fu < 0.05f || fv < 0.09f) ? 1.0f : 0.0f;
        float tone = 0.9f + 0.16f * hsh((int)floorf(u / 1.1f), (int)row, 7);
        return mortar > 0 ? 1.18f : tone * (0.95f + 0.08f * vnoise(mul(p, 5.0f)));
    } else if (m == 4) { // 잔디·잎
        return 0.82f + 0.3f * fbm(mul(p, 2.6f));
    } else if (m == 5) { // 금속
        return 0.95f + 0.08f * vnoise(mul(V(p.x * 0.2f, p.y * 8.0f, p.z * 0.2f), 1.0f));
    }
    return 1.0f;
}

// ---------- 메인 ----------
// tris: n*9 위치, nrms: n*9 정점 법선, cols: n*3 (0..1 선형), mats: n*4 (emissive, spec, bias, unused)
// cam: eye(3) f(3) r(3) u(3) focal, W, H
// env: sunDir(3) sunCol(3) sky(3) ground(3) fogCol(3) fogStart fogDensity aoStrength aoRadius exposure shadowCenter(3) shadowExt
// lights: nl*7 (pos3 col3 strength)
// out: W*H*3 float (선형), outE: W*H 발광량, outD: W*H 깊이(카메라 z, 없으면 0)
void render(int n, const float *tris, const float *nrms, const float *cols, const float *mats,
            const float *cam, const float *env, int nl, const float *lights,
            int W, int H, float *out, float *outE, float *outD, int smn) {
    v3 eye = V(cam[0], cam[1], cam[2]), F = V(cam[3], cam[4], cam[5]), R = V(cam[6], cam[7], cam[8]), U = V(cam[9], cam[10], cam[11]);
    float focal = cam[12];
    v3 sunDir = nrm(V(env[0], env[1], env[2])), sunCol = V(env[3], env[4], env[5]);
    v3 sky = V(env[6], env[7], env[8]), gnd = V(env[9], env[10], env[11]), fogC = V(env[12], env[13], env[14]);
    float fogStart = env[15], fogDen = env[16], aoStr = env[17], aoRad = env[18], expo = env[19];
    // 그림자맵
    SMN = smn; SM = (float *)realloc(SM, sizeof(float) * SMN * SMN);
    for (int i = 0; i < SMN * SMN; i++) SM[i] = -FLT_MAX;
    Sc = V(env[20], env[21], env[22]); Sext = env[23]; Sd = sunDir;
    v3 up = fabsf(Sd.y) > 0.95f ? V(1, 0, 0) : V(0, 1, 0);
    Sr = nrm(cross(up, Sd)); Su = cross(Sd, Sr);
    for (int t = 0; t < n; t++) {
        const float *p = tris + t * 9;
        if (mats[t * 4 + 0] > 0.5f || mats[t * 4 + 2] > 0) continue; // 발광체·데칼은 그림자 안 만듦
        smap_tri(V(p[0], p[1], p[2]), V(p[3], p[4], p[5]), V(p[6], p[7], p[8]));
    }
    // G버퍼
    int NP = W * H;
    float *zb = (float *)malloc(sizeof(float) * NP);
    int *tid = (int *)malloc(sizeof(int) * NP);
    float *bw = (float *)malloc(sizeof(float) * NP * 2);
    for (int i = 0; i < NP; i++) { zb[i] = FLT_MAX; tid[i] = -1; }
    float cxh = W * 0.5f, cyh = H * 0.5f, NEAR = 0.05f;
    for (int t = 0; t < n; t++) {
        const float *p = tris + t * 9;
        float bias = mats[t * 4 + 2];
        // 카메라 공간
        float cs[3][3];
        for (int k = 0; k < 3; k++) {
            v3 d = sub(V(p[k * 3], p[k * 3 + 1], p[k * 3 + 2]), eye);
            cs[k][0] = dot(d, R); cs[k][1] = dot(d, U); cs[k][2] = dot(d, F);
        }
        // 근평면 클리핑 (바리센트릭 원본 좌표 보존)
        float poly[6][3], bary[6][3]; int m = 0;
        for (int k = 0; k < 3; k++) {
            int k2 = (k + 1) % 3;
            float za = cs[k][2], zb2 = cs[k2][2];
            float ba[3] = {0, 0, 0}, bb[3] = {0, 0, 0}; ba[k] = 1; bb[k2] = 1;
            if (za >= NEAR) { memcpy(poly[m], cs[k], 12); memcpy(bary[m], ba, 12); m++; }
            if ((za >= NEAR) != (zb2 >= NEAR)) {
                float s = (NEAR - za) / (zb2 - za);
                for (int j = 0; j < 3; j++) { poly[m][j] = cs[k][j] + (cs[k2][j] - cs[k][j]) * s; bary[m][j] = ba[j] + (bb[j] - ba[j]) * s; }
                m++;
            }
        }
        if (m < 3) continue;
        float sx[6], sy[6], iz[6];
        for (int k = 0; k < m; k++) { iz[k] = 1.0f / poly[k][2]; sx[k] = cxh + poly[k][0] * iz[k] * focal; sy[k] = cyh - poly[k][1] * iz[k] * focal; }
        for (int f = 1; f + 1 < m; f++) {
            int A = 0, B = f, C = f + 1;
            float area = (sx[B] - sx[A]) * (sy[C] - sy[A]) - (sy[B] - sy[A]) * (sx[C] - sx[A]);
            if (fabsf(area) < 1e-9f) continue;
            int x0 = (int)floorf(fminf(sx[A], fminf(sx[B], sx[C]))), x1 = (int)ceilf(fmaxf(sx[A], fmaxf(sx[B], sx[C])));
            int y0 = (int)floorf(fminf(sy[A], fminf(sy[B], sy[C]))), y1 = (int)ceilf(fmaxf(sy[A], fmaxf(sy[B], sy[C])));
            if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > W - 1) x1 = W - 1; if (y1 > H - 1) y1 = H - 1;
            if (x0 > x1 || y0 > y1) continue;
            for (int y = y0; y <= y1; y++) {
                float py = y + 0.5f;
                for (int x = x0; x <= x1; x++) {
                    float px = x + 0.5f;
                    float w0 = ((sx[B] - px) * (sy[C] - py) - (sy[B] - py) * (sx[C] - px)) / area;
                    float w1 = ((sx[C] - px) * (sy[A] - py) - (sy[C] - py) * (sx[A] - px)) / area;
                    float w2 = 1 - w0 - w1;
                    if (w0 < -1e-6f || w1 < -1e-6f || w2 < -1e-6f) continue;
                    float izp = w0 * iz[A] + w1 * iz[B] + w2 * iz[C];
                    float z = 1.0f / izp - bias;
                    int idx = y * W + x;
                    if (z < zb[idx]) {
                        zb[idx] = z; tid[idx] = t;
                        // 원본 삼각형 바리센트릭 (원근 보정)
                        float q0 = (w0 * iz[A] * bary[A][0] + w1 * iz[B] * bary[B][0] + w2 * iz[C] * bary[C][0]) / izp;
                        float q1 = (w0 * iz[A] * bary[A][1] + w1 * iz[B] * bary[B][1] + w2 * iz[C] * bary[C][1]) / izp;
                        bw[idx * 2] = q0; bw[idx * 2 + 1] = q1;
                    }
                }
            }
        }
    }
    // 위치·법선 재구성
    float *P = (float *)malloc(sizeof(float) * NP * 3), *N = (float *)malloc(sizeof(float) * NP * 3);
    for (int i = 0; i < NP; i++) {
        int t = tid[i];
        if (t < 0) { outD[i] = 0; continue; }
        float q0 = bw[i * 2], q1 = bw[i * 2 + 1], q2 = 1 - q0 - q1;
        const float *p = tris + t * 9, *nn = nrms + t * 9;
        v3 pos = V(p[0] * q0 + p[3] * q1 + p[6] * q2, p[1] * q0 + p[4] * q1 + p[7] * q2, p[2] * q0 + p[5] * q1 + p[8] * q2);
        v3 nv = nrm(V(nn[0] * q0 + nn[3] * q1 + nn[6] * q2, nn[1] * q0 + nn[4] * q1 + nn[7] * q2, nn[2] * q0 + nn[5] * q1 + nn[8] * q2));
        if (dot(nv, sub(eye, pos)) < 0) nv = mul(nv, -1);
        P[i * 3] = pos.x; P[i * 3 + 1] = pos.y; P[i * 3 + 2] = pos.z;
        N[i * 3] = nv.x; N[i * 3 + 1] = nv.y; N[i * 3 + 2] = nv.z;
        outD[i] = dot(sub(pos, eye), F);
    }
    // 셰이딩
    static const float hs[10][3] = {{0.53f,0.18f,0.3f},{-0.4f,0.3f,0.6f},{0.1f,-0.6f,0.5f},{-0.7f,-0.2f,0.25f},{0.3f,0.7f,0.4f},
                                    {-0.15f,0.15f,0.9f},{0.75f,-0.35f,0.35f},{-0.3f,-0.75f,0.45f},{0.05f,0.4f,0.2f},{-0.5f,0.55f,0.15f}};
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        int i = y * W + x, t = tid[i];
        float *o = out + i * 3;
        if (t < 0) { o[0] = o[1] = o[2] = -1; outE[i] = 0; continue; }
        v3 pos = V(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]), nv = V(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]);
        v3 alb = V(cols[t * 3], cols[t * 3 + 1], cols[t * 3 + 2]);
        float em = mats[t * 4], spec = mats[t * 4 + 1];
        int mid = (int)(mats[t * 4 + 3] + 0.5f);
        if (mid > 0) alb = mul(alb, pattern(mid, pos, nv));
        if (em > 0) {
            o[0] = alb.x * (1 + em); o[1] = alb.y * (1 + em); o[2] = alb.z * (1 + em); outE[i] = em; continue;
        }
        outE[i] = 0;
        // SSAO (화면 공간)
        float ao = 1;
        if (aoStr > 0) {
            v3 tg = nrm(cross(fabsf(nv.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0), nv)), bt = cross(nv, tg);
            float occ = 0; int cnt = 0;
            float rot = (float)((x * 7 + y * 13) % 16) * 0.3927f, cr = cosf(rot), sr = sinf(rot);
            for (int k = 0; k < 10; k++) {
                float a = hs[k][0] * cr - hs[k][1] * sr, b = hs[k][0] * sr + hs[k][1] * cr;
                v3 sp = add(pos, mul(add(add(mul(tg, a), mul(bt, b)), mul(nv, hs[k][2] + 0.1f)), aoRad));
                v3 d = sub(sp, eye);
                float cz = dot(d, F);
                if (cz < NEAR) continue;
                int sxp = (int)(cxh + dot(d, R) / cz * focal), syp = (int)(cyh - dot(d, U) / cz * focal);
                if (sxp < 0 || syp < 0 || sxp >= W || syp >= H) continue;
                float sz = outD[syp * W + sxp];
                cnt++;
                if (sz > 0 && sz < cz - 0.02f && cz - sz < aoRad * 2.5f) occ += 1;
            }
            if (cnt) ao = 1 - aoStr * occ / cnt;
        }
        float sh = shadow_at(pos, nv);
        float ndl = dot(nv, sunDir); if (ndl < 0) ndl = 0;
        float hem = 0.5f + 0.5f * nv.y;
        v3 amb = add(mul(sky, hem), mul(gnd, 1 - hem));
        v3 lin = add(mul(amb, ao), mul(sunCol, ndl * sh));
        v3 vdir = nrm(sub(eye, pos));
        v3 hv = nrm(add(vdir, sunDir));
        float sp = powf(fmaxf(0, dot(nv, hv)), 48.0f) * spec * sh;
        v3 specc = mul(sunCol, sp);
        for (int l = 0; l < nl; l++) {
            const float *L = lights + l * 7;
            v3 d = sub(V(L[0], L[1], L[2]), pos);
            float d2 = dot(d, d); v3 ld = mul(d, 1.0f / sqrtf(d2 + 1e-6f));
            float f = fmaxf(0, dot(nv, ld)) * L[6] / (1 + d2 / 14.0f);
            lin = add(lin, mul(V(L[3], L[4], L[5]), f));
            v3 h2 = nrm(add(vdir, ld));
            specc = add(specc, mul(V(L[3], L[4], L[5]), powf(fmaxf(0, dot(nv, h2)), 48.0f) * spec * L[6] / (1 + d2 / 14.0f)));
        }
        v3 c = add(V(alb.x * lin.x, alb.y * lin.y, alb.z * lin.z), specc);
        // 프레넬 림 (플라스틱 느낌)
        float fr = powf(1 - fmaxf(0, dot(nv, vdir)), 5.0f) * 0.08f;
        c = add(c, mul(amb, fr));
        c = mul(c, expo);
        float dist = sqrtf(dot(sub(pos, eye), sub(pos, eye)));
        float fg = dist > fogStart ? 1 - expf(-(dist - fogStart) * fogDen) : 0;
        c = add(mul(c, 1 - fg), mul(fogC, fg));
        o[0] = c.x; o[1] = c.y; o[2] = c.z;
    }
    free(zb); free(tid); free(bw); free(P); free(N);
}
