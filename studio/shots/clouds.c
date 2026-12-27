/* The clouds of an evening: marches through them, ray by ray, and works out how much sun and sky gets to every place inside.
 * cc -O3 -ffast-math -march=native -fopenmp clouds.c -lm -o clouds
 * clouds <clear.raw> <out.raw> <wide> <high> <sun to the right> <sun up> <seed> [day]
 * Both files are the whole sky as floats, three for every place: straight ahead is in the middle, and the top row is right above us. Everything in metres. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define N 128
typedef struct { float x, y, z; } V;
static float lumps[N][N][N], cells[N][N][N];
static float mixf(float a, float b, float t) { return a + (b - a) * t; }
static float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static float stepf(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static unsigned hash(int x, int y, int z, int s) { unsigned h = x * 374761393u + y * 668265263u + z * 2147483647u * 3u + s * 1274126177u; h = (h ^ (h >> 13)) * 1274126177u; return h ^ (h >> 16); }
static float rnd(int x, int y, int z, int s) { return (hash(x, y, z, s) & 0xffffff) / 16777215.0f; }
static int wrap(int a, int n) { return ((a % n) + n) % n; }

/* Noise that repeats after `per` cells, made of slopes at the corners. */
static float grad(int x, int y, int z, float fx, float fy, float fz, int s) { float a = rnd(x, y, z, s) * 6.2832f, h = rnd(x, y, z, s + 7) * 2 - 1, r = sqrtf(1 - h * h); return cosf(a) * r * fx + sinf(a) * r * fy + h * fz; }
static float perlin(float x, float y, float z, int per, int s) {
  int i = floorf(x), j = floorf(y), k = floorf(z); float f = x - i, g = y - j, h = z - k, u = f * f * f * (f * (f * 6 - 15) + 10), v = g * g * g * (g * (g * 6 - 15) + 10), w = h * h * h * (h * (h * 6 - 15) + 10), c[2][2][2];
  for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++) for (int d = 0; d < 2; d++) c[a][b][d] = grad(wrap(i + a, per), wrap(j + b, per), wrap(k + d, per), f - a, g - b, h - d, s);
  return mixf(mixf(mixf(c[0][0][0], c[1][0][0], u), mixf(c[0][1][0], c[1][1][0], u), v), mixf(mixf(c[0][0][1], c[1][0][1], u), mixf(c[0][1][1], c[1][1][1], u), v), w);
}
static float worley(float x, float y, float z, int per, int s) {
  int i = floorf(x), j = floorf(y), k = floorf(z); float best = 9;
  for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int d = -1; d < 2; d++) { int p = wrap(i + a, per), q = wrap(j + b, per), r = wrap(k + d, per); float dx = i + a + rnd(p, q, r, s) - x, dy = j + b + rnd(p, q, r, s + 1) - y, dz = k + d + rnd(p, q, r, s + 2) - z, e = dx * dx + dy * dy + dz * dz; if (e < best) best = e; }
  return 1 - clampf(sqrtf(best), 0, 1);
}
static int thick;  /* On a grey day there are clouds nearly everywhere. */
static void grow(int seed) {
#pragma omp parallel for
  for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) for (int k = 0; k < N; k++) {
    float x = (float)i / N, y = (float)j / N, z = (float)k / N, p = 0, a = 1, t = 0; int per = 4;
    for (int o = 0; o < 5; o++) { p += a * perlin(x * per, y * per, z * per, per, seed + o * 11); t += a; a *= .55f; per *= 2; }
    p = clampf(p / t * 1.9f * .5f + .5f, 0, 1);
    float w = worley(x * 4, y * 4, z * 4, 4, seed + 90) * .55f + worley(x * 9, y * 9, z * 9, 9, seed + 91) * .30f + worley(x * 18, y * 18, z * 18, 18, seed + 92) * .15f;
    lumps[i][j][k] = clampf(p * .55f + w * .62f - .08f, 0, 1);
    cells[i][j][k] = worley(x * 8, y * 8, z * 8, 8, seed + 95) * .5f + worley(x * 17, y * 17, z * 17, 17, seed + 96) * .3f + worley(x * 34, y * 34, z * 34, 34, seed + 97) * .2f;
  }
}
static float read3(float t[N][N][N], float x, float y, float z) {
  x = (x - floorf(x)) * N; y = (y - floorf(y)) * N; z = (z - floorf(z)) * N; int i = x, j = y, k = z; float f = x - i, g = y - j, h = z - k; i &= N - 1; j &= N - 1; k &= N - 1; int a = (i + 1) & (N - 1), b = (j + 1) & (N - 1), c = (k + 1) & (N - 1);
  return mixf(mixf(mixf(t[i][j][k], t[a][j][k], f), mixf(t[i][b][k], t[a][b][k], f), g), mixf(mixf(t[i][j][c], t[a][j][c], f), mixf(t[i][b][c], t[a][b][c], f), g), h);
}
#define LOW 1250.0f
#define TOP 2650.0f
/* How dense the heaps are at a place; `up` is its height. */
static float heap(V p, float up, int fine) {
  float h = (up - LOW) / (TOP - LOW); if (h <= 0 || h >= 1) return 0;
  /* Where there are any, and how high each of them has grown. */
  float where = read3(lumps, p.x / 23000 + .13f, p.y / 23000 + .41f, .37f) * .62f + read3(lumps, p.x / 7800 + .71f, p.y / 7800 + .23f, .62f) * .48f;
  float cover = thick ? stepf(.37f, .62f, where) : stepf(.485f, .74f, where); if (cover <= .01f) return 0;
  float shape = stepf(0, .055f, h) * (1 - stepf(.12f + .75f * cover, .30f + .80f * cover, h));
  float d = read3(lumps, p.x / 3400, p.y / 3400, up / 3400 + .2f) * .72f + read3(lumps, p.x / 1050 + .3f, p.y / 1050, up / 1050) * .34f;
  d = d * shape - (1 - cover * .82f) * .60f; if (d <= 0) return 0;
  if (fine) { float e = read3(cells, p.x / 620, p.y / 620, up / 620) * .6f + read3(cells, p.x / 210, p.y / 210, up / 210) * .4f; d -= (1 - e) * .17f * (1.15f - h * .5f); if (d <= 0) return 0; }
  return clampf(d * 4.2f, 0, 1);
}
/* Ice, very high up, drawn out into threads by the wind. */
static float threads(float x, float y) {
  float a = .5f, u = x * cosf(a) + y * sinf(a), v = -x * sinf(a) + y * cosf(a); float bend = read3(lumps, u / 60000, v / 60000, .8f) * 9000;
  float big = read3(lumps, u / 90000 + .2f, (v + bend) / 30000, .11f), fine = read3(lumps, u / 26000, (v + bend) / 4200, .55f) * .6f + read3(lumps, u / 9000, (v + bend) / 1300, .25f) * .4f;
  return stepf(.44f, .80f, big) * powf(stepf(.30f, .92f, fine), 1.5f);
}
static float lobe(float c, float g) { return (1 - g * g) / (4 * 3.14159f * powf(1 + g * g - 2 * g * c, 1.5f)); }

int main(int n, char **v) {
  int W = atoi(v[3]), H = atoi(v[4]), seed = atoi(v[7]); thick = n > 9 && !strcmp(v[9], "grey"); float right = atof(v[5]) * .0174533f, up = atof(v[6]) * .0174533f; size_t many = (size_t)W * H * 3; float *sky = malloc(many * 4), *out = malloc(many * 4);
  FILE *f = fopen(v[1], "rb"); if (!f || fread(sky, 4, many, f) != many) return 1; fclose(f); grow(seed);
  V sun = { sinf(right) * cosf(up), cosf(right) * cosf(up), sinf(up) }; const float R = 6371000, K = .055f;
  /* The sun after its long way through the air: by the heaps, and high above them. It is as bright as this makes it. */
  int day = n > 8; const float gold[3] = { day ? 10.5f : 9.6f, day ? 9.7f : 4.75f, day ? 8.4f : 1.85f }, rose[3] = { day ? 9.0f : 8.2f, day ? 8.6f : 3.3f, day ? 7.9f : 2.1f };
  /* What comes from everywhere else. */
  float all[3] = { 0, 0, 0 }, sum = 0; for (int j = 0; j < H / 2; j += 8) { float c = sinf((j + .5f) / H * 3.14159f); for (int i = 0; i < W; i += 16) { sum += c; for (int k = 0; k < 3; k++) all[k] += c * sky[((size_t)j * W + i) * 3 + k]; } } for (int k = 0; k < 3; k++) all[k] /= sum;
  fprintf(stderr, "sky %f %f %f\n", all[0], all[1], all[2]);
#pragma omp parallel for schedule(dynamic, 8)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
    size_t at = ((size_t)j * W + i) * 3; float lat = 1.570796f - (j + .5f) / H * 3.14159265f, lon = ((i + .5f) / W - .5f) * 6.2831853f; memcpy(out + at, sky + at, 12); if (lat < .004f) continue;
    V d = { sinf(lon) * cosf(lat), cosf(lon) * cosf(lat), sinf(lat) }; float s = d.z, cosine = d.x * sun.x + d.y * sun.y + d.z * sun.z;
#define FAR(h) (-R * s + sqrtf(R * s * R * s + 2 * R * (h) + (h) * (h)))
    float light[3] = { 0, 0, 0 }, through = 1;
    float a = FAR(LOW), b = FAR(TOP); if (a < 95000) {
      if (b - a > 16000) b = a + 16000;
      float dt = clampf((b - a) / 130, 22, 130), t = a + dt * rnd(i, j, 1, 5), deep = 0;
      float ph[3]; for (int o = 0; o < 3; o++) { float g = powf(.6f, o); ph[o] = lobe(cosine, .78f * g) * .62f + lobe(cosine, -.22f * g) * .38f; }
      /* Long steps through clear air, and short ones from just before a cloud begins. */
      float small = clampf(dt * .22f, 7, 34); int empty = 9, count = 0; while (t < b && through > .012f) {
        V p = { d.x * t, d.y * t, 0 }; float h = d.z * t + (t * t * (1 - s * s)) / (2 * R), den = heap(p, h, 1);
        if (den <= 0) { empty++; t += empty > 8 ? dt : small; continue; }
        if (empty > 8) { empty = 0; t -= dt - small * rnd(i, j, 2, 6); continue; } empty = 0;
        float od = 0, q = 0, st = 16 + 18 * rnd(i, j, count++, 8); for (int k = 0; k < 8; k++) { q += st * .5f; V r = { p.x + sun.x * q, p.y + sun.y * q, 0 }; od += heap(r, h + sun.z * q, k < 3) * st; q += st * .5f; st *= 1.65f; }
        float e = K * den, step = 1 - expf(-e * small), get[3] = { 0, 0, 0 }, up_ = clampf((h - LOW) / (TOP - LOW), 0, 1);
        for (int o = 0; o < 3; o++) { float w = powf(.52f, o), x = expf(-od * K * powf(.36f, o)) * w * ph[o] * 3.14159f * 1.15f; for (int k = 0; k < 3; k++) get[k] += gold[k] * x; }
        float dark = .30f + .70f * stepf(0, .75f, up_); for (int k = 0; k < 3; k++) get[k] += all[k] * (k == 2 ? 1.08f : 1.f) * dark * 1.05f * (.45f + .55f * expf(-den * 1.4f)) + gold[k] * .012f;
        float seen = 1 - expf(-t / 42000); deep += step * through; for (int k = 0; k < 3; k++) light[k] += through * step * (get[k] * (1 - seen) + sky[at + k] * seen); through *= 1 - step; t += small;
      }
      float ends = stepf(70000, 95000, a); through = mixf(through, 1, ends); for (int k = 0; k < 3; k++) light[k] *= 1 - ends;
    }
    float far = FAR(8200), ice = threads(d.x * far, d.y * far) * stepf(320000, 90000, far) * .42f, solid = 1 - expf(-ice / clampf(s, .10f, 1) * .55f), ph = lobe(cosine, .72f) * .5f + lobe(cosine, -.1f) * .8f, seen = 1 - expf(-far / 210000);
    for (int k = 0; k < 3; k++) { float c = rose[k] * ph * 2.0f + all[k] * .75f; c = c * (1 - seen) + sky[at + k] * seen; float back = sky[at + k] * (1 - solid) + c * solid; out[at + k] = light[k] + through * back; }
  }
  f = fopen(v[2], "wb"); fwrite(out, 4, many, f); fclose(f); return 0;
}
