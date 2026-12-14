// Optional CPU preview for the evaluated Blender stage. C++17. No file I/O.
// Perspective-correct fragment attributes, clipped triangles, orthographic
// shadow map and screen-space contact shading. Coordinates are in metres.
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstdint>
#include <vector>
#include <thread>
using namespace std;
#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif
struct V {
    float x, y, z;
    V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
    V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
    V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
    V operator*(float a) const { return {x * a, y * a, z * a}; }
    float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
    V cross(V b) const { return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x}; }
    V unit() const { return *this * (1 / sqrtf(max(dot(*this), 1e-16f))); }
};
struct Matrix {
    float a[3][4];
    V apply(V p, float w = 0) const {

        return {a[0][0] * p.x + a[0][1] * p.y + a[0][2] * p.z + a[0][3] * w,
                a[1][0] * p.x + a[1][1] * p.y + a[1][2] * p.z + a[1][3] * w,
                a[2][0] * p.x + a[2][1] * p.y + a[2][2] * p.z + a[2][3] * w};
    }
};
float sat(float x) { return min(1.f, max(0.f, x)); }
float sq(float x) { return x * x; }
V lerp(V x, V y, float a) { return x + (y - x) * a; }
struct Mat {
    V color;
    float metal, rough, glow, grain;
};
struct Lamp {
    V pos, tint;
    float power;
};
struct Hull { V center, forward; float width, speed; };
struct Spot { V origin, axis; float slope; };
struct UV {
    float u = 0, v = 0;
    UV operator+(UV b) const { return {u + b.u, v + b.v}; }
    UV operator*(float f) const { return {u * f, v * f}; }
};
struct Texture {
    int kind = 0, w = 0, h = 0;
    vector<uint8_t> texels;
    V get(int x, int y) const {
        auto i = 4 * (y * w + x);
        return {sq(texels[i] / 255.f), sq(texels[i + 1] / 255.f), sq(texels[i + 2] / 255.f)};
    }
    V sample(UV uv) const {
        float x = sat(uv.u) * (w - 1), y = sat(uv.v) * (h - 1);
        int a = int(x), b = int(y), c = min(a + 1, w - 1), d = min(b + 1, h - 1);
        return lerp(lerp(get(a, b), get(c, b), x - a), lerp(get(a, d), get(c, d), x - a), y - b);
    }
};
struct Vertex {
    V p, n;
    UV uv;
};
struct Face {
    int a, b, c, m, smooth;
};
struct Pixel {
    V normal;
    float z;
    int m;
    UV uv;
};
struct Triangle {
    Vertex a, b, c;
    int mat;
};
struct Buffer {
    int w, h;
    vector<Pixel> pixels;
    void reset(int x, int y) {
        w = x;
        h = y;
        pixels.assign(w * h, {{}, 1e10f, -1});
    }
    Pixel &get(int x, int y) { return pixels[y * w + x]; }
    template <bool perspective> void raster(Vertex A, Vertex B, Vertex C, int m) {
        V a = A.p, b = B.p, c = C.p;
        float minx = min({a.x, b.x, c.x}), maxx = max({a.x, b.x, c.x});
        float miny = min({a.y, b.y, c.y}), maxy = max({a.y, b.y, c.y});
        if (minx >= w || maxx < 0 || miny >= h || maxy < 0)
            return;
        int x0 = int(max(0.f, minx)), x1 = int(min(w - 1.f, maxx));
        int y0 = int(max(0.f, miny)), y1 = int(min(h - 1.f, maxy));
        V u = b - a, v = c - a;
        float det = u.x * v.y - v.x * u.y;
        if (fabsf(det) < 1e-7f)
            return;
        float dx = v.y / det, dy = -v.x / det, ex = -u.y / det, ey = u.x / det;
        for (int y = y0; y <= y1; ++y) {
            float b0 = (y + .5f - a.y) * dy + (.5f - a.x) * dx;
            float c0 = (y + .5f - a.y) * ey + (.5f - a.x) * ex;
            // Trim long thin terrain triangles to the occupied scanline.
            int left = x0, right = x1;
            if (x1 - x0 > 80 && y1 - y0 > 10) {
                auto clip = [&](float a, float b) {
                    if (a > 0)
                        left = max(left, int(min(float(w), max(0.f, (-b - .000002f) / a - 2))));
                    if (a < 0)
                        right = min(right, int(min(float(w), max(-1.f, (-b - .000002f) / a + 2))));
                };
                clip(dx, b0);
                clip(ex, c0);
                clip(-dx - ex, 1 - b0 - c0);
            }
            for (int x = left; x <= right; ++x) {
                float k = b0 + x * dx, l = c0 + x * ex, i = 1 - k - l;
                if (i < -.000001f || k < -.000001f || l < -.000001f)
                    continue;
                float d = i * a.z + k * b.z + l * c.z;
                if (perspective)
                    d = 1 / d;
                auto &o = get(x, y);
                if (d >= o.z || !isfinite(d))
                    continue;
                o.z = d;
                if (perspective) {
                    o.normal = A.n * (i * a.z * d) + B.n * (k * b.z * d) + C.n * (l * c.z * d);
                    o.uv = A.uv * (i * a.z * d) + B.uv * (k * b.z * d) + C.uv * (l * c.z * d);
                    o.m = m;
                }
            }
        }
    }
};
struct Stage {
    Buffer screen, shade, reflection, district;
    struct Drop {
        V pos;
        float radius;
    };
    vector<Drop> spray;
    int staticCount = 0;
    V mapShadow(V p) const {
        V a = p - V{-1250, 2100, 0};
        return {1536 + a.dot(horizontal.unit()) * .33f, 1536 + a.dot(vertical.unit()) * .33f,
                -a.dot(sun)};
    }
    float cityLight(V p) {
        V s = mapShadow(p);
        int x = int(s.x), y = int(s.y);
        if (x < 1 || y < 1 || x >= district.w - 1 || y >= district.h - 1)
            return 1;
        float value = 0;
        for (int u = 0; u < 2; u++)
            for (int v = 0; v < 2; v++)
                value += district.get(x + u, y + v).z >= s.z - 5;
        return .19f + .2025f * value;
    }
    void scatter(int width, int height, int aa, uint8_t *out) {
        for (auto drop : spray) {
            V v = drop.pos - eye;
            float z = v.dot(forward);
            if (drop.pos.z < .01f || drop.radius < .002f || z < .5f)
                continue;
            float size = zoom / (z * aa), cx = width * .5f + size * v.dot(right),
                  cy = height * .5f - size * v.dot(up);
            float radius =
                clamp(size * drop.radius * (drop.radius < .095f ? 1.45f : 5.8f), 1.15f, 52.f);
            float opacity = drop.radius < .095f ? .78f : .24f;
            for (int y = max(0, int(cy - radius)); y <= min(height - 1, int(cy + radius)); y++)
                for (int x = max(0, int(cx - radius)); x <= min(width - 1, int(cx + radius)); x++) {
                    float v = 1 - (sq(x - cx) + sq(y - cy)) / sq(radius);
                    if (v <= 0 || screen.get(x * aa, y * aa).z < z)
                        continue;
                    auto dst = out + 3 * (y * width + x);
                    float f = sq(v) * opacity;
                    for (int c = 0; c < 3; c++)
                        dst[c] = uint8_t(dst[c] + f * ((227 + 5 * c) - dst[c]));
                }
        }
    }
    void shutter(int w, int h, int aa, uint8_t *out) {
        if (drift.dot(drift) < .00001f)
            return;
        vector<uint8_t> raw(out, out + 3 * w * h);
        float vx = -drift.dot(right) * zoom / aa, vy = drift.dot(up) * zoom / aa,
              vz = drift.dot(forward);
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) {
                float depth = screen.get(x * aa, y * aa).z;
                // A tracked foreground shares the camera translation.
                if (depth < 280)
                    continue;
                float rz = forward.z + (right.z * (x - w * .5f) - up.z * (y - h * .5f)) * aa / zoom;
                if (rz < -.001f)
                    depth = min(depth, -eye.z / rz);
                float dx = (vx + (x - w * .5f) * vz) / depth;
                float dy = (vy + (y - h * .5f) * vz) / depth;
                float span = max(fabsf(dx), fabsf(dy));
                if (span < 1.4f)
                    continue;
                int total = 0, sum[3] = {};
                int n = min(5, 1 + int(span * .5f));
                float scale = min(1.f, 12.f / span) * .5f / n;
                for (int k = -n; k <= n; k++) {
                    int a = clamp(int(x + .5f + k * dx * scale), 0, w - 1),
                        b = clamp(int(y + .5f + k * dy * scale), 0, h - 1);
                    if (screen.get(a * aa, b * aa).z < 280)
                        continue;
                    const auto *src = raw.data() + 3 * (b * w + a);
                    for (int c = 0; c < 3; c++)
                        sum[c] += src[c];
                    total++;
                }
                for (int c = 0; c < 3; c++)
                    out[3 * (y * w + x) + c] = uint8_t(sum[c] / max(1, total));
            }
    }
    vector<Texture> textures;
    const UV *coords = nullptr;
    V contactOrigin{}, travel{}, source{}, drift{};
    float onset = 1e6f, beam = 1;
    vector<Mat> materials;
    vector<Lamp> lamps;
    vector<Spot> spots;
    vector<Hull> hulls;
    float cover = 0, wind = 0;
    vector<V> feet;
    vector<Triangle> triangles;
    V eye, right, up, forward, sun, horizontal, vertical, center;
    int rig = 0;
    float focus, haze, zoom, time;
    Vertex project(Vertex a) const {
        float iz = 1 / a.p.z;
        return {{screen.w * .5f + a.p.x * zoom * iz, screen.h * .5f - a.p.y * zoom * iz, iz},
                a.n,
                a.uv};
    }
    V shadow(V p) const {
        V v = p - center;
        return {shade.w * .5f + v.dot(horizontal), shade.h * .5f + v.dot(vertical), -v.dot(sun)};
    }
    void draw(const Triangle &t, bool mirror = false) {
        Vertex A = t.a, B = t.b, C = t.c;
        if (mirror) {
            if (max({A.p.z, B.p.z, C.p.z}) < 0.02f)
                return;
            A.p.z = -A.p.z;
            B.p.z = -B.p.z;
            C.p.z = -C.p.z;
        // Low sun projects long shadows. Displaced water should receive hull
        // shadows without casting a moving square at the shadow atlas edge.
        } else if (materials[t.mat].grain != 1.24f && max({A.p.z, B.p.z, C.p.z}) > .06f)
            shade.raster<false>({shadow(A.p), {}}, {shadow(B.p), {}}, {shadow(C.p), {}}, 0);
        Vertex src[3] = {A, B, C}, dst[5];
        int count = 0;
        for (auto &v : src) {
            V delta = v.p - eye;
            v.p = {delta.dot(right), delta.dot(up), delta.dot(forward)};
        }
        for (int i = 0; i < 3; i++) {
            Vertex a = src[i], b = src[(i + 1) % 3];
            if (a.p.z >= .035f)
                dst[count++] = project(a);
            if ((a.p.z >= .035f) != (b.p.z >= .035f)) {
                float f = (.035f - a.p.z) / (b.p.z - a.p.z);
                dst[count++] =
                    project({lerp(a.p, b.p, f), lerp(a.n, b.n, f), a.uv * (1 - f) + b.uv * f});
            }
        }
        if (mirror) {
            float scale = float(reflection.w) / screen.w;
            for (int i = 0; i < count; i++) {
                dst[i].p.x *= scale;
                dst[i].p.y *= scale;
            }
        }
        for (int i = 2; i < count; i++)
            (mirror ? reflection : screen).raster<true>(dst[0], dst[i - 1], dst[i], t.mat);
    }
    bool landscape() const { return rig == 1 || rig == 6 || rig == 8; }
    float light_at(V p) {
        V s = shadow(p);
        int x = int(s.x), y = int(s.y);
        if (x < 2 || y < 2 || x >= shade.w - 2 || y >= shade.h - 2)
            return 1;
        float sum = 0;
        for (int j = -1; j <= 1; ++j)
            for (int i = -1; i <= 1; ++i)
                sum += shade.get(x + i, y + j).z >= s.z - (landscape() ? .46f : .069f);
        return sum / 9.f;
    }
    float contact(int x, int y, float d) {
        float result = 0;
        float radius = landscape() ? 2.8f : .22f;
        for (int r : {3, 8, 17}) {
            if (x < r || x + r >= screen.w || y < r || y + r >= screen.h)
                continue;
            for (int i : {-1, 1})
                for (int j : {-1, 1}) {
                    float delta = d - screen.get(x + i * r, y + j * r).z;
                    if (delta > .008f + d * r / zoom * .89f && delta < radius)
                        result += 1 - delta / radius;
                }
        }
        return 1 - .073f * result;
    }
    // Approximate scattering where a view ray passes closest to a spotlight axis.
    // Clamp the ray at the first opaque surface so the hull occludes the shaft.
    V water(V ray, float depth, V color) const {
        V r = ray.unit();
        for (auto &s : spots) {
            V b = s.origin - eye;
            float c = s.axis.dot(r);
            float t = (b.dot(r) - b.dot(s.axis)*c) / max(.0001f, 1-c*c);
            V delta = r * min(depth, max(t, 0.f)) - b;
            float z = delta.dot(s.axis);
            if (z <= 0 || z > 12) continue;
            float width = .095f + z*s.slope;
            float radial = sat(1 - (delta.dot(delta) - z*z) / sq(width));
            color = color + V{.55f,.92f,1.f} * (sq(radial) * 1.5f / (1 + z*z*.24f));
        }
        return color;
    }
    // Daylight over a mapped waterfront. Distances and wavelengths are metres.
    static float fract(float x) { return x - floorf(x); }
    static float hash2(int x, int y) {
        unsigned h = unsigned(x) * 0x9e3779b9u + unsigned(y) * 0x77777777u;
        h = (h ^ (h >> 16)) * 0x7feb352du;
        h = (h ^ (h >> 15)) * 0x846ca68bu;
        return (h ^ (h >> 16)) * 2.3283064e-10f;
    }
    static float noise(float x, float y) {
        int i = int(floorf(x)), j = int(floorf(y));
        float u = x - i, v = y - j;
        u = u * u * (3 - 2 * u);
        v = v * v * (3 - 2 * v);
        return ((1 - u) * hash2(i, j) + u * hash2(i + 1, j)) * (1 - v) +
               ((1 - u) * hash2(i, j + 1) + u * hash2(i + 1, j + 1)) * v;
    }
    V sky(V r) const {
        float a = sat(r.dot(sun));
        float h = sat(r.z * 2.1f);
        V c = lerp({.87f, 1.06f, 1.28f}, {.115f, .32f, .69f}, sqrtf(h));
        if (r.z > .012f) {
            float u = r.x / (r.z + .04f) * 2.23f + time * .009f, v = r.y / (r.z + .04f) * 2.23f;
            float field =
                noise(u, v) * .63f + noise(u * 2.9f, v * 2.9f) * .24f + noise(u * 9, v * 9) * .13f;
            c = lerp(c, {1.32f, 1.33f, 1.37f}, sat((field - .515f) * 3.3f) * sat(r.z * 8));
        }
        return c + V{1, .73f, .44f} *
                       (.49f * sq(sq(a)) + 2.2f * powf(a, 240) + 12 * sat((a - .99996f) * 72000));
    }
    V land(Pixel q, V p, V r, float dist, bool reflected = false) {
        auto &m = materials[q.m];
        auto &tex = textures[q.m];
        V base = tex.w ? tex.sample(q.uv) : m.color;
        V n = q.normal.unit();
        if (n.dot(r) > 0)
            n = n * (-1);
        float diff = sat(n.dot(sun)), fres = 1 - sat(-r.dot(n));
        V refl = r - n * (2 * r.dot(n));
        float shining = sat(refl.dot(sun));
        V light = V{.41f, .54f, .72f} * (.53f + .38f * n.z);
        if (dist < 250) {
            float visibility = light_at(p);
            light = light + V{1, .83f, .62f} * (diff * 1.63f * visibility);
            V indirect = lerp({.04f, .083f, .117f}, {.53f, .72f, 1.04f}, sat(refl.z * 2 + .55f));
            float gloss = .036f + m.metal * .36f + sq(sq(fres)) * .52f;
            V c =
                base * light + indirect * gloss +
                V{1, .89f, .69f} * (visibility * powf(shining, 22 + sq(1 - m.rough) * 420) * 1.77f);
            if (!reflected && p.z < 10)
                c = c + V{.02f, .055f, .06f} * sat(-n.z);
            return c + base * m.glow;
        }
        float shadow = cityLight(p);
        light = light * .76f + V{1, .80f, .61f} * (diff * 1.93f * shadow);
        if (tex.kind && tex.kind <= 2 && fabsf(n.z) < .5f) {
            float x = (n.x * p.y - n.y * p.x) / (tex.kind == 2 ? 2.0f : 3.f);
            float y = p.z / 3.29f;
            float window = hash2(int(floorf(x)), int(floorf(y)));
            float pane =
                sat((.34f - fabsf(fract(x) - .5f)) * 5) * sat((.353f - fabsf(fract(y) - .5f)) * 5);
            float fade = sat((dist - 2600) / 3900);
            pane = pane * (1 - fade) + .38f * fade;
            V glass = V{.17f, .26f, .38f} * (.24f + window * .65f + sq(fres)) +
                      V{1, .65f, .29f} * (sq(sq(shining)) * .18f + float(window > .987f) * .34f);
            base = lerp(base, glass, pane * (tex.kind == 1 ? .84f : 1.f));
            float sill = tex.kind == 1 ? .88f : .96f;
            float joints = fract(x) < .070f ? .79f : fract(y) > sill ? .63f : 1.f;
            float ambient = .41f + .59f * sat(p.z / 47);
            base = base * (ambient * joints);
            if (tex.kind == 2)
                base = base + V{.06f, .09f, .14f} * (window * .6f + .4f);
        }
        if (tex.kind == 3)
            base = base * (.72f + .39f * noise(p.x * .19f, p.y * .19f));
        V c = base * light;
        if (tex.kind == 0 && p.z < 15)
            c = c * (.66f + .36f * noise(.12f * p.x, .12f * p.y));
        float horizon = sat((dist - 3100) / 5600);
        float fog = 1 - expf(-dist * haze);
        return lerp(lerp(c, {.49f, .65f, .85f}, fog), {.87f, 1.06f, 1.28f},
                    horizon * horizon * (3 - 2 * horizon));
    }
    V shore(Pixel q, V ray, int x, int y) {
        V r = ray.unit();
        float d = ray.z < -.0001f ? -eye.z / ray.z : 1e10f;
        if (q.m >= 0 && q.z < d) {
            V p = eye + ray * q.z;
            V color = land(q, p, r, q.z);
            if (q.z < 200)
                color = color * (.72f + .28f * contact(x, y, q.z));
            return color;
        }
        if (d > 14000)
            return sky(r);
        V p = eye + ray * d;
        float u = p.x - .64f * time, v = p.y + .12f * time;
        float coarse = noise(u * .36f, v * .64f);
        float fine = noise(u * 2.5f - time * .6f, v * 4.1f);
        float micro = noise(u * 8 + time, v * 10);
        float ripples = (coarse - .5f) + (.12f + .94f * sat(1 - d / 935)) * (fine - .5f) +
                        sat(1 - d / 280) * .67f * (micro - .5f);
        float w = sinf(u * 2 + v * 3.51f + time * 1.7f + fine * 3.2f);
        float wave = (ripples + .18f * w) * (.042f + .055f * sat(1 - d / 520));
        float froth = 0;
        float age = time - onset;
        if (age >= 0) {
            V a = p - contactOrigin;
            float along = a.dot(travel), back = (source - p).dot(travel);
            float span = fabsf(a.y * travel.x - a.x * travel.y);
            float front = beam * (1.05f + sat(age) * .8f);
            float radius = (front + sat(back / 175) * 14 + age * .51f) * sat(age * 3);
            float edge = span - radius + 3 * ripples;
            float coverage = sat((back + front + 3 * ripples) / 5) *
                             sat((along + 9 + age * 1.35f) / 7) * sat(age * 7);
            float roll = sinf(edge * 2.15f + time * 1.7f) * sat(1 - fabsf(edge) / 8);
            wave += coverage * (roll * .19f + ripples * .12f);
            float decay = 1 / (1 + sq(age * .197f));
            froth = coverage * sat(1 - edge * .32f) * decay *
                    sat(.38f + 1.37f * ripples + .45f * micro) *
                    (.65f + .35f * noise(.24f * a.x, .49f * a.y));
            froth += coverage * sat(1 - fabsf(edge) / 3) * (.6f + .4f * fine) * sqrtf(decay);
        }
        V rr = V{r.x + wave * .3f, r.y - wave * .27f, -r.z + wave}.unit();
        float facing = sat(-r.z + wave), f = sq(sq(1 - facing)) * (1 - facing);
        V reflectionColor = lerp({.8f, .95f, 1.15f}, {.19f, .39f, .64f}, sat(rr.z * 1.8f));
        if (reflection.w) {
            int xx = int(x + wave * zoom * .095f), yy = int(y + wave * zoom * .26f);
            if (xx >= 0 && xx < screen.w && yy >= 0 && yy < screen.h) {
                Pixel b =
                    reflection.get(xx * reflection.w / screen.w, yy * reflection.h / screen.h);
                if (b.m >= 0) {
                    V a = eye + ray * b.z;
                    reflectionColor = land(b, {a.x, a.y, -a.z}, rr, b.z, true) * .82f;
                }
            }
        }
        float lobe = sat(rr.dot(sun));
        V c = lerp(V{.023f, .074f, .105f} * (.96f + .34f * ripples), reflectionColor,
                   .11f + .69f * f);
        c = c + V{1, .77f, .51f} * (powf(lobe, 440) * 2.1f + powf(lobe, 60) * .23f);
        c = c * (.91f + .11f * coarse + .04f * fine);
        if (d < 280)
            c = c * (.41f + .59f * light_at(p));
        if (froth > 0)
            c = lerp(c, {.89f, .99f, 1.04f}, sat(froth));
        return lerp(c, {.87f, 1.06f, 1.28f}, sat(1 - expf(-haze * d) + sat((d - 3600) / 7500)));
    }

    V color(int x, int y) {
        Pixel q = screen.get(x, y);
        V ray = forward + right * ((x + .5f - screen.w * .5f) / zoom) +
                up * ((screen.h * .5f - y - .5f) / zoom);
        if (rig == 7)
            return shore(q, ray, x, y);
        if (q.m < 0) {
            if (rig == 3) return {.002f, .005f, .016f};
            if (rig == 4) return water(ray, 100.f, lerp({.001f, .018f, .035f}, {.02f, .34f, .46f}, sat(.32f + ray.z)));
            float cloud = sin(ray.z * 96 + sin(ray.x * 7 + time * .04f) + sin(ray.x * 15) * .43f);
            if (rig == 8 || (cover > 0 && rig == 1)) {
                float depth = 1.f / max(.055f, ray.z+.065f);
                float u = ray.x * depth + wind * time / 120.f;
                float v = ray.y * depth;
                float stratus = .54f*noise(u,v)+.27f*noise(u*2.6f,v*2.6f)
                               +.13f*noise(u*6.9f,v*6.9f)+.06f*noise(u*15,v*15);
                V overcast = lerp({.11f,.175f,.24f},{1.28f,1.34f,1.38f},sat(stratus*1.6f-.22f));
                V horizon = {.91f,1.02f,1.11f};
                return lerp(horizon,lerp(sky(ray.unit()),overcast,cover),sat(ray.z*8));
            }
            if (rig == 6) {
                float a = sat(ray.unit().dot(sun));
                float disc = sat((a - .99977f) * 62000);
                V gradient = lerp({2.2f,.61f,.19f}, {.14f,.26f,.59f},
                                  sat((ray.z-.15f)*3.2f + .07f*cloud));
                return gradient + V{1,.61f,.24f} * (disc*16 + powf(a,75)*1.8f);
            }
            if (rig == 5) {
                float a = sat(ray.unit().dot(sun));
                float disc = sat((a - .99970f) * 70000);
                V gradient = lerp({2.1f,.45f,.12f}, {.087f,.18f,.39f}, sat(ray.z*4 + .04f*cloud));
                return gradient + V{1,.45f,.12f} * (disc*15 + powf(a,120)*.9f);
            }
            return lerp({2.18f, 1.32f, .89f}, {.14f, .34f, .72f},
                        sat(ray.z * 2.45f + .09f * cloud + .05f));
        }
        V p = eye + ray * q.z, n = q.normal.unit(), r = ray.unit();
        if ((rig == 5 || rig == 1) && materials[q.m].grain == 1.24f) {
            // Continue the wind ripples across the distant ocean plane.
            float a = p.x*1.33f + p.y*1.27f - time*1.7f;
            float b = p.y*3.14f - p.x*.61f + time*.73f;
            float k = sat(1 - q.z / 170);
            float ripple = k*(.074f*sinf(a+sinf(b)) + .047f*sinf(b*2.9f + a*1.2f));
            V normal = (lerp({0,0,1}, n, sat(1-q.z/64)) + V{ripple,-ripple*.71f,0}).unit();
            V refl = r - normal * (2*normal.dot(r));
            float glint = sat(refl.dot(sun));
            V sea = lerp({.015f,.046f,.093f},{.21f,.19f,.24f},sat(.95f+4*r.z+ripple*5));
            Mat surface = materials[q.m];
            V sky = rig == 5 ? V{1,.43f,.12f} : V{.69f,.81f,.94f};
            float fresnel = powf(1-sat(-normal.dot(r)), 4);
            float spec = .56f*powf(glint,32)+4.f*powf(glint,220.f/max(.1f,surface.rough));
            V atlas = shadow(p);
            float edgeFade = sat(min(.5f*shade.w-fabsf(atlas.x-.5f*shade.w),
                                     .5f*shade.h-fabsf(atlas.y-.5f*shade.h))/96.f);
            float light = 1.f - (1.f-light_at(p))*edgeFade;
            V body = lerp(sea, surface.color, .32f);
            V waterColor = lerp(body,sky*.52f,.6f*fresnel)*(.65f+.35f*light) + sky*(spec*light);
            if (cover>0) {
                float shade = noise(.024f*p.x+wind*time/120.f,.024f*p.y);
                waterColor = lerp(waterColor*(1.f-.38f*cover*shade),{.91f,1.02f,1.11f},sat(1-expf(-q.z*.0035f*cover)));
            }
            for(const Hull &h : hulls) {
                V local=(p-h.center)*(1.f/h.width);
                float aft=5.2f-local.dot(h.forward);
                float across=fabsf(local.x*h.forward.y-local.y*h.forward.x);
                if(aft<-.4f || aft>30 || across>12) continue;
                float speed = sat(h.speed/2.3f);
                float eddy = noise(p.x*1.6f-time*.3f,p.y*1.85f);
                float fleck = noise(p.x*8.4f+time*.4f,p.y*7.f);
                float width = 1.41f*sqrtf(sat(aft*.46f)) + .21f*max(0.f,aft-3.f);
                float edge = across-width + (eddy-.5f)*(.43f+.044f*aft);
                float shoulder = expf(-sq(edge/(.23f+.037f*aft))) * sat(1.f-aft/21.f);
                float wash = sat((aft-8.f)*.47f)*sat((30.f-aft)/17.f)
                             *expf(-sq(across/(.23f+.092f*aft)));
                float streak = .52f+.48f*cosf(edge*9.7f+5*eddy);
                float foam = (shoulder*(.49f+.51f*streak)+wash*.88f)*sat(aft*2+.7f);
                float coverage = sat(foam*(.82f+eddy)+fleck*.64f+eddy*.36f-.48f);
                waterColor=lerp(waterColor,{.78f,.98f,1.04f},speed*coverage*sat(foam*6));
            }
            return waterColor;
        }
        if (r.dot(n) > 0)
            n = n * (-1);
        V refl = r - n * (2 * n.dot(r));
        Mat m = materials[q.m];
        V base = m.color;
        float metal = m.metal;
        if (m.grain > 0) {
            float freq = m.grain;
            float v = sin((p.y * 13 + p.x + p.z) * freq + 1.6f * sin(p.x * freq * 2 + p.y * 4));
            if (rig == 8) {
                float detail=sat(1-q.z/115.f);
                float broad=noise(p.x*.13f+p.z*.42f,p.y*.27f+p.z*.11f);
                float fine=noise(p.x*3.91f+p.z*5.2f,p.y*4.73f);
                float aggregate=noise(p.x*19.2f,p.y*18.5f);
                base=base*(.84f+.32f*broad+detail*(.22f*(fine-.5f)+.31f*(aggregate-.5f)));
                m.rough=sat(m.rough+.16f*(fine-.5f));
            } else base = base * (1 + .074f * v);
        }
        float diffuse = max(0.f, n.dot(sun));
        float shadow = diffuse > .0f ? light_at(p) : 0;
        float ambient = .34f + .185f * n.z;
        V lighting = V{.63f, .82f, 1.06f} * ambient;
        V highlights = {};
        if (rig == 5) {
            lighting = lighting * .75f + V{1,.51f,.23f} * (diffuse * shadow * 2.1f);
        } else if (rig == 3) {
            lighting = V{.018f,.039f,.093f} + V{1.2f,.85f,.61f} * (2.f * diffuse * shadow);
        } else if (rig == 4) {
            float ripple = sinf(3*p.x+time + sinf(2*p.y-time*.7f)) + sinf(p.y*4+1.3f*time+p.x);
            lighting = V{.09f,.23f,.33f} + V{.54f,.96f,1.0f} * (diffuse * shadow * (.88f + .3f*sq(sq(ripple*.5f))));
            for (auto &s : spots) {
                V d = p - s.origin;
                float z = d.dot(s.axis);
                if (z <= 0) continue;
                float falloff = sat(1 - (d.dot(d)-z*z)/sq(.11f+z*s.slope));
                lighting = lighting + V{.74f,1,1} * (falloff * 115.f * sat(-n.dot(d.unit()))/(1+d.dot(d)));
            }
        } else if (rig == 6) {
            lighting = lighting * .83f + V{1,.45f,.14f} * (4.1f * diffuse * shadow);
        } else if (rig == 8) {
            float shade = noise(.009f*p.x+wind*time/120.f,.009f*p.y);
            float direct = (1.f-.68f*cover*shade)*diffuse*shadow;
            lighting = lighting * 1.16f + V{1,.919f,.816f}*(2.08f*direct)
                     + V{.13f,.114f,.084f}*sat(-n.z);
        } else if (rig == 1) {
            lighting = lighting + V{.23f, .214f, .218f} * sat(-n.y);
            lighting = lighting + V{1.0f, .686f, .428f} * (2.67f * diffuse * shadow);
            if (n.z < 0)
                lighting = lighting + V{.19f, .145f, .12f} * (-n.z);
        } else {
            lighting =
                lighting * (rig == 2 ? .34f : .27f) + V{1, .68f, .39f} * (diffuse * shadow * .75f);
        }
        for (auto &lamp : lamps) {
            V d = lamp.pos - p;
            float d2 = d.dot(d) + .036f;
            if (d2 > 47)
                continue;
            V l = d * (1 / sqrtf(d2));
            float intensity = lamp.power / (d2 + .06f);
            float ndl = max(0.f, n.dot(l));
            lighting = lighting + lamp.tint * (intensity * ndl);
            float spec = sat(refl.dot(l));
            highlights = highlights + lamp.tint * (intensity * sq(sq(sq(spec))) * (.25f + metal));
        }
        float rim = 1 - sat(-r.dot(n));
        float sheen = (.034f + metal * .85f + sq(sq(rim)) * .38f) * (1 - m.rough * .68f);
        float strip = 1 / (1 + sq((refl.z - .53f) * 13)) + .8f / (1 + sq((refl.z + .29f) * 14));
        V env = lerp({.04f, .067f, .099f}, {.47f, .62f, .9f}, sat(refl.z + .17f));
        if (rig == 2)
            env = env + V{.89f, 1.14f, 1.48f} * (strip * 1.55f);
        else
            env = env + V{1, .83f, .62f} * (.73f / (1 + sq(refl.z * 18)));
        if (rig == 5)
            env = env + V{1,.32f,.08f} * (1.8f*powf(sat(refl.dot(sun)),85));
        float spec = sq(sq(sq(sq(sat(refl.dot(sun))))));
        V color = base * (lighting * (1 - metal * .61f)) +
                  (env + highlights + V{1, .79f, .6f} * (spec * shadow * 2.25f)) *
                      lerp({1, 1, 1}, base, metal) * sheen;
        color = color * contact(x, y, q.z) + base * m.glow;
        if (rig == 3 && fabsf(m.grain - 11.21f) < .001f)
            color = color + V{.16f,.52f,1.0f} * (sq(sq(rim)) * 1.7f);
        if (p.z < .04f) {
            for (V v : feet) {
                float ellipse = sq((p.x - v.x) / .231f) + sq((p.y - v.y) / .104f);
                color = color * (1 - .79f / ((1 + ellipse) * (1 + max(0.f, v.z - .07f) * 16)));
            }
        }
        if (rig == 4) {
            float d = q.z * sqrtf(ray.dot(ray));
            V sea = lerp({.001f,.018f,.035f},{.02f,.34f,.46f},sat(.32f + ray.z));
            return water(ray, d, lerp(color, sea, 1-expf(-d*haze*2.05f)));
        }
        if (rig == 6 && haze > 0) {
            // Scattered light grows down the valley and peaks toward the sun.
            float forwardScatter = powf(sat(r.dot(sun)), 29);
            V mist = V{.66f,.32f,.19f} + V{2.7f,1.08f,.27f} * forwardScatter;
            return lerp(color, mist, 1 - expf(-q.z * haze * 1.45f));
        }
        if (haze > 0)
            color = lerp(color, {.76f, .797f, .86f}, 1 - expf(-q.z * haze));
        return color;
    }
};
static Stage st;
EXPORT void begin(int rig, int count, const Mat *m, int lamps, const Lamp *l) {
    st = Stage{};
    st.rig = rig;
    st.materials.assign(m, m + count);
    st.textures.resize(count);
    st.lamps.assign(l, l + lamps);
}
EXPORT void assign_surface(int index, int kind, int w, int h, const uint8_t *pixels) {
    auto &m = st.textures.at(index);
    m.kind = kind;
    m.w = w;
    m.h = h;
    if (pixels)
        m.texels.assign(pixels, pixels + 4 * w * h);
}
EXPORT void map_uv(const UV *uv) { st.coords = uv; }
EXPORT void water_state(const float *c, const V *drift) {
    st.contactOrigin = {c[0], c[1], 0};
    st.travel = {c[2], c[3], 0};
    st.onset = c[4];
    st.beam = c[5];
    st.source = {c[6], c[7], c[8]};
    st.drift = *drift;
}
EXPORT void droplets(int n, const float *data) {
    st.spray.clear();
    for (int i = 0; i < n; i++, data += 4)
        st.spray.push_back({{data[0], data[1], data[2]}, data[3]});
}
EXPORT void set_swell(int n, const Hull *v, float wind, float cover) {
    st.hulls.assign(v,v+n);
    st.wind = wind;
    st.cover = cover;
}
EXPORT void set_spots(int n, const Spot *v) { st.spots.assign(v, v + n); }
EXPORT void reset(int count, int n, const V *v) {
    st.staticCount = count;
    st.triangles.resize(count);
    st.feet.assign(v, v + n);
}
EXPORT int append(int n, const float *v, int nf, const Face *faces, const Matrix *matrix) {
    vector<Vertex> verts(n);
    for (int i = 0; i < n; i++)
        verts[i] = {matrix->apply({v[6 * i], v[6 * i + 1], v[6 * i + 2]}, 1),
                    matrix->apply({v[6 * i + 3], v[6 * i + 4], v[6 * i + 5]}).unit()};
    for (int i = 0; i < nf; i++) {
        Face f = faces[i];
        if (unsigned(f.a) >= verts.size() || unsigned(f.b) >= verts.size() ||
            unsigned(f.c) >= verts.size() || unsigned(f.m) >= st.materials.size())
            continue;
        Vertex a = verts[f.a], b = verts[f.b], c = verts[f.c];
        if (st.coords) {
            a.uv = st.coords[i * 3];
            b.uv = st.coords[i * 3 + 1];
            c.uv = st.coords[i * 3 + 2];
        }
        if (!f.smooth)
            a.n = b.n = c.n = (b.p - a.p).cross(c.p - a.p).unit();
        st.triangles.push_back({a, b, c, f.m});
    }
    st.coords = nullptr; // Per-loop UVs belong to the caller for this append only.
    return int(st.triangles.size());
}
EXPORT void render(int w, int h, int aa, const Matrix *camera, float factor, float focus,
                   float haze, float time, float exposure, uint8_t *out) {
    st.screen.reset(w * aa, h * aa);
    st.shade.reset(1024, 1024);
    st.haze = haze;
    st.time = time;
    st.eye = camera->apply({}, 1);
    st.forward = camera->apply({0, 0, -1});
    st.right = camera->apply({1, 0, 0});
    st.up = camera->apply({0, 1, 0});
    st.center = st.eye + st.forward * focus;
    st.zoom = factor * w * aa;
    st.sun = (st.rig == 1 ? V{-5, 4, 2.4f} : V{-3, -6, 3.4f}).unit();
    if (st.rig == 8) st.sun = V{4,-5,5}.unit();
    if (st.rig == 5) st.sun = V{-.49f,1,.057f}.unit();
    if (st.rig == 6) st.sun = V{-.46f,1,.24f}.unit();
    float scale = 1024.f / (st.landscape() ? 132.f : 16.f);
    if (st.rig == 7) {
        st.sun = V{.77f, -.64f, .287f}.unit();
        st.center = st.source;
        scale = 1024.f / 72.f;
        if (st.eye.z < 95)
            st.reflection.reset(w, h);
        else
            st.reflection.w = 0;
    }
    st.horizontal = st.sun.cross({0, 0, 1}).unit() * scale;
    st.vertical = st.horizontal.cross(st.sun);
    if (st.rig == 7 && !st.district.w) {
        st.district.reset(3072, 3072);
        for (int i = 0; i < st.staticCount; i++) {
            auto &t = st.triangles[i];
            st.district.raster<false>({st.mapShadow(t.a.p), {}}, {st.mapShadow(t.b.p), {}},
                                      {st.mapShadow(t.c.p), {}}, 0);
        }
    }
    for (const auto &tri : st.triangles)
        st.draw(tri);
    if (st.rig == 7 && st.reflection.w)
        for (const auto &tri : st.triangles)
            st.draw(tri, true);
    auto transfer = [](float c) {
        c = max(0.f, c);
        float mapped = (c * (1.64f * c + .17f)) / (c * (1.58f * c + .73f) + .137f);
        return uint8_t(255 * sqrtf(sat(mapped)));
    };
    auto scan = [&](int first, int end) {
        auto dst = out + first*w*3;
        for (int y = first; y < end; y++)
            for (int x = 0; x < w; x++) {
                V sum{};
                int sx = x * aa, sy = y * aa;
                Pixel p = st.screen.get(sx, sy);
                bool edge = false;
                for (int j = 0; j < aa; j++)
                    for (int i = 0; i < aa; i++) {
                        Pixel q = st.screen.get(sx + i, sy + j);
                        edge |= p.m != q.m || (p.m >= 0 && p.normal.dot(q.normal) < .998f);
                    }
                if (edge) {
                    for (int j = 0; j < aa; j++)
                        for (int i = 0; i < aa; i++)
                            sum = sum + st.color(sx + i, sy + j);
                } else
                    sum = st.color(sx, sy) * (aa * aa);
                V c = sum * (exposure / (aa * aa));
                *dst++ = transfer(c.x);
                *dst++ = transfer(c.y);
                *dst++ = transfer(c.z);
            }
    };
    int threads = min(6u, max(1u, thread::hardware_concurrency()));
    if (const char *limit = getenv("CINEFORGE_THREADS"))
        threads = clamp(atoi(limit), 1, min(32, int(max(1u, thread::hardware_concurrency()))));
    vector<thread> workers;
    for (int i = 1; i < threads; ++i)
        workers.emplace_back(scan, h*i/threads, h*(i+1)/threads);
    scan(0, h/threads);
    for (auto &worker : workers) worker.join();
    if (st.rig == 7) {
        st.shutter(w, h, aa, out);
        st.scatter(w, h, aa, out);
    }
}
