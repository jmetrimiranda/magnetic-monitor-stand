// Minimal z-buffer triangle rasterizer (flat color per triangle).
// tri: ntri*9 floats (x0,y0,z0,x1,y1,z1,x2,y2,z2) in pixel coords (z = depth, smaller = nearer)
// col: ntri*3 bytes. img: H*W*3 bytes. zbuf: H*W floats. idb: H*W ints.
#include <math.h>

static inline float minf(float a, float b) { return a < b ? a : b; }
static inline float maxf(float a, float b) { return a > b ? a : b; }

void raster(int W, int H, int ntri, const float *tri, const unsigned char *col,
            float *zbuf, unsigned char *img, int *idb, int id, float alpha) {
    for (int t = 0; t < ntri; t++) {
        const float *p = tri + 9 * t;
        float x0 = p[0], y0 = p[1], z0 = p[2];
        float x1 = p[3], y1 = p[4], z1 = p[5];
        float x2 = p[6], y2 = p[7], z2 = p[8];
        float den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2);
        if (fabsf(den) < 1e-12f) continue;
        int minx = (int)floorf(minf(x0, minf(x1, x2)));
        int maxx = (int)ceilf(maxf(x0, maxf(x1, x2)));
        int miny = (int)floorf(minf(y0, minf(y1, y2)));
        int maxy = (int)ceilf(maxf(y0, maxf(y1, y2)));
        if (minx < 0) minx = 0;
        if (miny < 0) miny = 0;
        if (maxx > W - 1) maxx = W - 1;
        if (maxy > H - 1) maxy = H - 1;
        if (minx > maxx || miny > maxy) continue;
        float inv = 1.0f / den;
        const unsigned char *c = col + 3 * t;
        for (int y = miny; y <= maxy; y++) {
            float py = y + 0.5f;
            for (int x = minx; x <= maxx; x++) {
                float px = x + 0.5f;
                float w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) * inv;
                float w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) * inv;
                float w2 = 1.0f - w0 - w1;
                if (w0 < -1e-6f || w1 < -1e-6f || w2 < -1e-6f) continue;
                float z = w0 * z0 + w1 * z1 + w2 * z2;
                int k = y * W + x;
                if (z >= zbuf[k]) continue;
                unsigned char *o = img + 3 * k;
                if (alpha >= 1.0f) {
                    o[0] = c[0]; o[1] = c[1]; o[2] = c[2];
                    zbuf[k] = z;
                    idb[k] = id;
                } else {
                    o[0] = (unsigned char)(o[0] * (1 - alpha) + c[0] * alpha);
                    o[1] = (unsigned char)(o[1] * (1 - alpha) + c[1] * alpha);
                    o[2] = (unsigned char)(o[2] * (1 - alpha) + c[2] * alpha);
                }
            }
        }
    }
}
