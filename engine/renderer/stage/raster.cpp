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
struct Spot { V origin, axis; float slope; };
struct Vertex {
    V p, n;
};
struct Face {
    int a, b, c, m, smooth;
};
struct Pixel {
    V normal;
    float z;
    int m;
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
            for (int x = x0; x <= x1; ++x) {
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
                    o.m = m;
                }
            }
        }
    }
};
struct Stage {
    Buffer screen, shade;
    vector<Mat> materials;
    vector<Lamp> lamps;
    vector<Spot> spots;
    vector<V> feet;
    vector<Triangle> triangles;
    V eye, right, up, forward, sun, horizontal, vertical, center;
    int rig = 0;
    float focus, haze, zoom, time;
    Vertex project(Vertex a) const {
        float iz = 1 / a.p.z;
        return {{screen.w * .5f + a.p.x * zoom * iz, screen.h * .5f - a.p.y * zoom * iz, iz}, a.n};
    }
    V shadow(V p) const {
        V v = p - center;
        return {shade.w * .5f + v.dot(horizontal), shade.h * .5f + v.dot(vertical), -v.dot(sun)};
    }
    void draw(const Triangle &t) {
        Vertex A = t.a, B = t.b, C = t.c;
        if (max({A.p.z, B.p.z, C.p.z}) > .06f)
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
                dst[count++] = project({lerp(a.p, b.p, f), lerp(a.n, b.n, f)});
            }
        }
        for (int i = 2; i < count; i++)
            screen.raster<true>(dst[0], dst[i - 1], dst[i], t.mat);
    }
    bool landscape() const { return rig == 1 || rig == 6; }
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
    V color(int x, int y) {
        Pixel q = screen.get(x, y);
        V ray = forward + right * ((x + .5f - screen.w * .5f) / zoom) +
                up * ((screen.h * .5f - y - .5f) / zoom);
        if (q.m < 0) {
            if (rig == 3) return {.002f, .005f, .016f};
            if (rig == 4) return water(ray, 100.f, lerp({.001f, .018f, .035f}, {.02f, .34f, .46f}, sat(.32f + ray.z)));
            float cloud = sin(ray.z * 96 + sin(ray.x * 7 + time * .04f) + sin(ray.x * 15) * .43f);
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
        if (rig == 5 && materials[q.m].grain == 1.24f) {
            // Continue the wind ripples across the distant ocean plane.
            float a = p.x*1.33f + p.y*1.27f - time*1.7f;
            float b = p.y*3.14f - p.x*.61f + time*.73f;
            float k = sat(1 - q.z / 170);
            float ripple = k*(.074f*sinf(a+sinf(b)) + .047f*sinf(b*2.9f + a*1.2f));
            V normal = (lerp({0,0,1}, n, sat(1-q.z/64)) + V{ripple,-ripple*.71f,0}).unit();
            V refl = r - normal * (2*normal.dot(r));
            float glint = sat(refl.dot(sun));
            V sea = lerp({.015f,.046f,.093f},{.21f,.19f,.24f},sat(.95f+4*r.z+ripple*5));
            return sea + V{1,.43f,.12f} * (.56f*powf(glint,32)+4.f*powf(glint,760));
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
            base = base * (1 + .074f * v);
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
    st.lamps.assign(l, l + lamps);
}
EXPORT void set_spots(int n, const Spot *v) { st.spots.assign(v, v + n); }
EXPORT void reset(int count, int n, const V *v) {
    st.triangles.resize(count);
    st.feet.assign(v, v + n);
}
EXPORT int append(int n, const Vertex *v, int nf, const Face *faces, const Matrix *matrix) {
    vector<Vertex> verts(n);
    for (int i = 0; i < n; i++)
        verts[i] = {matrix->apply(v[i].p, 1), matrix->apply(v[i].n).unit()};
    for (int i = 0; i < nf; i++) {
        Face f = faces[i];
        if (unsigned(f.a) >= verts.size() || unsigned(f.b) >= verts.size() ||
            unsigned(f.c) >= verts.size() || unsigned(f.m) >= st.materials.size())
            continue;
        Vertex a = verts[f.a], b = verts[f.b], c = verts[f.c];
        if (!f.smooth)
            a.n = b.n = c.n = (b.p - a.p).cross(c.p - a.p).unit();
        st.triangles.push_back({a, b, c, f.m});
    }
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
    if (st.rig == 5) st.sun = V{-.49f,1,.057f}.unit();
    if (st.rig == 6) st.sun = V{-.46f,1,.24f}.unit();
    float scale = 1024.f / (st.landscape() ? 132.f : 16.f);
    st.horizontal = st.sun.cross({0, 0, 1}).unit() * scale;
    st.vertical = st.horizontal.cross(st.sun);
    for (const auto &tri : st.triangles)
        st.draw(tri);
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
}
