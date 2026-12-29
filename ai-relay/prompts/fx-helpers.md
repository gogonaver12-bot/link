You are a senior technical animator who writes compact C++17. Write ONE header with small, generic, deterministic motion helpers for a tiny offline 3D renderer. Return only the header inside one ```cpp block, no text around it.

Already available (do not define them):
struct v3 { float x, y, z; };  // operators + - (v3,v3), * / (v3,float), unary -
struct m3;                     // 3x3 rotation, operator*(m3,m3), operator*(m3,v3)
m3 RX(float), RY(float), RZ(float); extern const m3 ID;
float len(v3); v3 norm(v3); v3 cross(v3,v3); float dot(v3,v3); v3 mix(v3,v3,float); float mix(float,float,float);
float S(float t, float a, float b);    // smoothstep 0..1 between times a and b
float seg(float t, float a, float b);  // linear 0..1 clamped
float hf(int i, int k, int seed = 0);  // stable random number 0..1
float noise2(float x, float y, int seed); // smooth noise 0..1
const float PI;
z is up, units are metres, t is seconds, gravity 9.8 m/s^2.

struct XP { v3 p; m3 r; float s; };  // position, rotation, scale: define this struct first

Write these functions, all `inline`, all pure functions of their arguments (no static state, no rand, no allocation, no I/O), all continuous in t (no jumps between neighbouring frames, except where a loop wraps while the piece is outside of the box):
1. XP xSnow(int i, float t, v3 lo, v3 hi, float fall, int seed): piece i of thin paper falling through the box lo..hi. Leaf flutter: it swings side to side, tilts into the swing, speeds up when edge-on, slows when flat; loops from bottom to top. fall = mean speed.
2. float xDomino(int i, float t, float t0, float gap): lean angle (0 upright .. PI/2 flat) of wall number i when a row of walls topples one after another. Real falling-rod acceleration (slow start, fast end), next wall starts when the previous one has leaned about 20 degrees, small bounce at the end.
3. XP xFloat(int i, float t, v3 c, v3 ext, float slow, int seed): object i hanging in the air after an explosion, seen in slow motion: spread inside an ellipsoid around c, drifting outwards, tumbling slowly around its own axis, speed multiplied by slow.
4. float xRipple(float d, float t, float speed, float height, float width): height of a ring wave travelling outwards over loose tiles; d = distance from the impact. One main crest, one small second one, fades with distance.
5. XP xBob(v3 p, float t, float size, float load, int seed): something floating on water at p. Big things move slowly, small ones fast; load 0..1 = someone just stood on it: sinks and tilts.
6. v3 xDrip(float t, float period, v3 top, float ground, int seed, float &stretch, float &splash): a heavy drop that swells at top, lets go, accelerates by gravity to z = ground; stretch 1..2.2 with speed; splash 0..1 for the first .25 s after it lands.
7. XP xKick(int i, float t, float t0, v3 o, v3 dir, float power, float ground, int seed): piece i of debris thrown from o around dir at time t0; ballistic, two bounces with energy loss, then lies still; before t0 it stays at o with scale 0.
Every function: at most 12 lines, a one-line comment with the meaning of the parameters. It must compile with clang++ -std=c++17. Use float literals with f.
