"""v13 (P12, the user: "after the door opens, could the last scene be rendered like a moving masterpiece oil painting?").

What is outside the shed - a wheat field, a path, crows, a big sky - is very nearly Van Gogh's "Wheatfield with Crows"
(1890, public domain). So the surface becomes a living oil painting in his manner. It is built of separate strokes,
each a loaded dab of one colour (sampled from the picture, a touch lighter or darker, warmer or cooler than its
neighbours - broken colour), laid along the forms: upright in the wheat, round the edges of the clouds, in slow swirls
where the sky is open; shorter where there is detail to keep. Thick paint catches a raking light (each stroke a ridge,
a shadow line where one stroke overlaps another), a bristle grain runs along each stroke, the strongest edges get a dark
blue contour, and the canvas weave shows through.

It moves: every stroke is carried by the picture's own motion (optical flow; Litwinowicz 1997), a few strokes are
repainted every frame, like hand-painted animation, and the sky's swirls turn slowly. The Painter is stateful - call it
on consecutive frames; on a frame that does not follow the last one it starts afresh, so stills work too.
"""
import math
import cv2
import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
KB = float(2 ** 20)                     # key = priority * KB + stroke index (exact in float64)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Painter:
    def __init__(self, H, W, seed=1890, scale=0.5, repaint=0.015):
        self.H, self.W = H, W
        self.h, self.w = int(round(H * scale)), int(round(W * scale))
        self.u = self.h / 540.0                                   # 1 at 1080p, 2 at 4K: all sizes scale with it
        self.repaint = repaint
        self.rng = np.random.default_rng(seed)
        ys, xs = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.X, self.Y = xs, ys
        self.cell = max(3, int(round(4.5 * self.u)))              # one stroke per cell (they overlap: the canvas is covered)
        rw = max(2, int(round(2.6 * self.u)))                     # stroke half-width
        self.brush = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rw + 1, 2 * rw + 1))
        self.prev, self.prev_f, self.pts = None, None, None
        self.off = np.zeros(2, np.float32)                        # how far the scene has drifted (the sky's swirls go with it)
        self.waves = []                                           # the sky: a stream function of a few long, slowly turning waves
        for _ in range(4):
            ang = self.rng.uniform(0, 2 * math.pi)
            lam = self.rng.uniform(0.9, 1.7) * self.h
            k = 2 * math.pi / lam
            self.waves.append((k * math.cos(ang), k * math.sin(ang), self.rng.uniform(0, 2 * math.pi), self.rng.uniform(-0.25, 0.25), self.rng.uniform(0.6, 1.0)))
        # bristle grain (fixed): fine streaks, smeared along the strokes each frame
        self.bristle = self.rng.standard_normal((self.h, self.w)).astype(np.float32)
        # the canvas: a fine weave and some irregularity in the threads, fixed to the frame (it is the canvas)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        p = 3.4 * H / 1080
        weave = np.sin(2 * np.pi * xx / p) * np.sin(2 * np.pi * yy / p)
        fib = cv2.resize(self.rng.standard_normal((H // 6 + 1, W // 6 + 1)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        self.canvas = (0.55 * weave + 0.45 * fib).astype(np.float32)[..., None]
        lx, ly, lz = -0.45, -0.6, 0.66
        n = math.sqrt(lx * lx + ly * ly + lz * lz)
        self.light = (lx / n, ly / n, lz / n)

    # -------------------------------------------------------------------------------------------------- the strokes
    def _new_pts(self, xs, ys):
        n = len(xs)
        v = self.rng.uniform(-1, 1, n)                            # a little lighter or darker than the picture under it
        t = self.rng.uniform(-1, 1, n)                            # ... a little warmer or cooler
        pr = self.rng.integers(1, 2 ** 30, n).astype(np.float64)  # the order it was laid on (later on top)
        return np.stack([xs, ys, v, t, pr], 1)

    def _refill(self):
        c = self.cell
        gw, gh = self.w // c + 1, self.h // c + 1
        if self.pts is None or len(self.pts) == 0:
            gy, gx = np.mgrid[0:gh, 0:gw]
            xs = (gx.ravel() + self.rng.random(gx.size)) * c
            ys = (gy.ravel() + self.rng.random(gy.size)) * c
            keep = (xs < self.w - 1) & (ys < self.h - 1)
            self.pts = self._new_pts(xs[keep], ys[keep])
            return
        ci = (self.pts[:, 1] // c).astype(np.int64) * gw + (self.pts[:, 0] // c).astype(np.int64)
        _, first = np.unique(ci, return_index=True)               # at most one stroke per cell: no pile-ups where the flow converges
        first = np.sort(first)
        self.pts = self.pts[first]
        occ = np.zeros(gh * gw, bool)
        occ[ci[first]] = True
        empty = np.flatnonzero(~occ)
        xs = (empty % gw + self.rng.random(empty.size)) * c
        ys = (empty // gw + self.rng.random(empty.size)) * c
        keep = (xs < self.w - 1) & (ys < self.h - 1)
        self.pts = np.concatenate([self.pts, self._new_pts(xs[keep], ys[keep])])

    # -------------------------------------------------------------------------------------------------- one frame
    def __call__(self, img, f, b):
        h, w, u = self.h, self.w, self.u
        sm = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
        grey = sm @ LUMA
        g8 = np.clip(grey * 255, 0, 255).astype(np.uint8)
        # 1. carry the strokes with the picture; repaint a few
        if self.prev is not None and self.prev_f == f - 1 and self.pts is not None:
            flow = cv2.calcOpticalFlowFarneback(self.prev, g8, None, 0.5, 4, int(21 * u) | 1, 3, 5, 1.1, 0)
            xi = np.clip(self.pts[:, 0].astype(np.int64), 0, w - 1)
            yi = np.clip(self.pts[:, 1].astype(np.int64), 0, h - 1)
            self.pts[:, 0] += flow[yi, xi, 0]
            self.pts[:, 1] += flow[yi, xi, 1]
            self.off += np.median(flow.reshape(-1, 2), 0)
            inside = (self.pts[:, 0] >= 0) & (self.pts[:, 0] < w - 1) & (self.pts[:, 1] >= 0) & (self.pts[:, 1] < h - 1)
            alive = self.rng.random(len(self.pts)) > self.repaint
            self.pts = self.pts[inside & alive]
        else:
            self.pts = None
        self._refill()
        self.prev, self.prev_f = g8, f
        # 2. which way the strokes run
        gs = cv2.GaussianBlur(grey, (0, 0), 1.0 * u)
        gx = cv2.Sobel(gs, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gs, cv2.CV_32F, 0, 1, ksize=3)
        rho = 3.5 * u
        Jxx = cv2.GaussianBlur(gx * gx, (0, 0), rho)
        Jyy = cv2.GaussianBlur(gy * gy, (0, 0), rho)
        Jxy = cv2.GaussianBlur(gx * gy, (0, 0), rho)
        disc = np.sqrt(((Jxx - Jyy) * 0.5) ** 2 + Jxy * Jxy)
        l1 = (Jxx + Jyy) * 0.5 + disc
        l2 = (Jxx + Jyy) * 0.5 - disc
        A = (l1 - l2) / (l1 + l2 + 1e-7)
        phi = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy)
        tx, ty = -np.sin(phi), np.cos(phi)                        # along the forms
        # where the forms say nothing: the sky swirls (curl of the stream function), the wheat stands upright with a sway
        px, py = self.X - self.off[0], self.Y - self.off[1]
        dpx = np.zeros_like(px)
        dpy = np.zeros_like(py)
        for kx, ky, ph, om, a in self.waves:
            c = a * np.cos(kx * px + ky * py + ph + om * b)
            dpx += c * kx
            dpy += c * ky
        sx, sy = dpy, -dpx
        sn = np.sqrt(sx * sx + sy * sy) + 1e-9
        sx, sy = sx / sn, sy / sn
        gnd = smoothstep(0.03, 0.14, cv2.GaussianBlur(sm[..., 0] - sm[..., 2], (0, 0), 5 * u))      # warm = wheat, shed, ground
        wx = 0.3 * np.sin(px * (0.02 / u) + 0.4 * b)
        wy = np.ones_like(wx)
        fl = np.where(wx * sx + wy * sy < 0, -1.0, 1.0).astype(np.float32)
        stx, sty = gnd * wx * fl + (1 - gnd) * sx, gnd * wy * fl + (1 - gnd) * sy
        fl = np.where(tx * stx + ty * sty < 0, -1.0, 1.0).astype(np.float32)
        tx, ty = tx * fl, ty * fl
        form = smoothstep(0.15, 0.5, A) * smoothstep(3e-5, 8e-4, l1)
        vx, vy = form * tx + (1 - form) * stx, form * ty + (1 - form) * sty
        vn = np.sqrt(vx * vx + vy * vy) + 1e-9
        V2 = np.dstack([vx / vn, vy / vn]).astype(np.float32)
        # fine detail (letters, the cube's edges): shorter strokes there, and the picture shows through more
        gm = np.sqrt(gx * gx + gy * gy)
        det = smoothstep(0.08, 0.35, cv2.GaussianBlur(gm, (0, 0), 1.2 * u))
        # 3. the colours to load the brush with: the picture flattened (Kuwahara: the mean of the least varied quadrant)
        r = max(2, int(round(3 * u)))
        kk = (r + 1, r + 1)
        best_v, sk = None, None
        for an in ((r, r), (0, r), (r, 0), (0, 0)):
            m = cv2.boxFilter(sm, -1, kk, anchor=an, borderType=cv2.BORDER_REFLECT)
            mL = cv2.boxFilter(grey, -1, kk, anchor=an, borderType=cv2.BORDER_REFLECT)
            mL2 = cv2.boxFilter(grey * grey, -1, kk, anchor=an, borderType=cv2.BORDER_REFLECT)
            v = mL2 - mL * mL
            if best_v is None:
                best_v, sk = v, m
            else:
                sel = v < best_v
                best_v = np.where(sel, v, best_v)
                sk = np.where(sel[..., None], m, sk)
        n = len(self.pts)
        xi = self.pts[:, 0].astype(np.int64)
        yi = self.pts[:, 1].astype(np.int64)
        base = sk[yi, xi]
        bl = (base @ LUMA)[:, None]
        g_ = gnd[yi, xi][:, None]
        scol = base * (1 + (0.075 + 0.05 * g_) * self.pts[:, 2:3]) + self.pts[:, 3:4] * np.array([0.028, 0.010, -0.030], np.float32) * (0.4 + bl) * (1 + 0.6 * g_)
        olive = ((self.pts[:, 4] % 9) == 0)[:, None] * g_         # in the wheat, now and then a stroke of olive green ...
        red = ((self.pts[:, 4] % 13) == 0)[:, None] * g_          # ... or of a deeper orange-red
        scol = scol + olive * np.array([-0.05, 0.0, -0.03], np.float32) * (0.5 + bl) + red * np.array([0.03, -0.035, -0.04], np.float32)
        scol = np.clip(scol, 0, 1).astype(np.float32)
        # 4. lay the strokes: each pixel belongs to the latest-laid stroke whose body reaches it along the flow
        K = np.zeros((h, w), np.float64)
        K[yi, xi] = self.pts[:, 4] * KB + np.arange(n)
        K = cv2.dilate(K, self.brush)
        best = K.copy()
        dbest = np.zeros((h, w), np.float32)
        ell = (11.0 - 6.0 * det - 2.0 * form) * u                # stroke half-length
        steps = int(math.ceil(11.0))
        lic = self.bristle.copy()
        wsum = np.ones((h, w), np.float32)
        for sgn in (1.0, -1.0):
            qx, qy = self.X.copy(), self.Y.copy()
            dx, dy = V2[..., 0] * sgn, V2[..., 1] * sgn
            for i in range(1, steps + 1):
                qx = qx + dx * u
                qy = qy + dy * u
                tt = cv2.remap(V2, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                fl = np.where(tt[..., 0] * dx + tt[..., 1] * dy < 0, -1.0, 1.0).astype(np.float32)
                dx, dy = tt[..., 0] * fl, tt[..., 1] * fl
                kq = cv2.remap(K, qx, qy, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                ok = (i * u <= ell) & (kq > best)
                best = np.where(ok, kq, best)
                dbest = np.where(ok, np.float32(i * u * sgn), dbest)
                if i <= 5:                                        # the bristle grain: short smear along the stroke
                    lic += cv2.remap(self.bristle, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                    wsum += 1
        has = best > 0
        idx = np.where(has, np.mod(best, KB), 0).astype(np.int64)
        col = np.where(has[..., None], scol[idx], sk)
        col = col * (1 - 0.45 * det[..., None]) + sk * (0.45 * det[..., None])
        # 5. paint relief: each stroke a ridge, highest along its middle, with a bristle grain along it
        along = np.clip(np.abs(dbest) / np.maximum(ell, 1e-3), 0, 1)
        lic = lic / wsum
        lic = lic / (float(lic.std()) + 1e-6)
        lum = np.clip(col @ LUMA, 0, 1)
        hgt = (0.65 + 0.35 * (1 - along * along)) * (0.4 + 0.6 * lum) * has + 0.09 * lic
        hx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) * (0.5 / u)
        hy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) * (0.5 / u)
        nz = 1.0 / np.sqrt(hx * hx + hy * hy + 1.0)
        lx, ly, lz = self.light
        rel = ((-hx * lx - hy * ly) * nz + nz * lz) / lz
        col = col * (1 + 0.2 * np.clip(rel - 1, -0.6, 0.4))[..., None] + (np.clip((rel - 1.05) * 2.5, 0, 1) * 0.045)[..., None]
        col = col * (1 + 0.035 * lic)[..., None]
        # 6. the palette: fuller colour, the blue of the sky toward cobalt, the darks coloured rather than black
        l3 = (col @ LUMA)[..., None]
        col = l3 + (col - l3) * 1.18
        cool = smoothstep(0.0, 0.1, col[..., 2] - col[..., 0])[..., None]
        col = col + cool * np.array([-0.03, -0.004, 0.035], np.float32)
        col = col + (1 - np.clip(l3, 0, 1)) ** 3 * np.array([0.004, 0.014, 0.04], np.float32)
        # 7. contours: dark blue on the strongest edges only
        Lk = sk @ LUMA
        dog = cv2.GaussianBlur(Lk, (0, 0), 0.9 * u) - cv2.GaussianBlur(Lk, (0, 0), 1.8 * u)
        line = smoothstep(0.02, 0.06, -dog)[..., None] * 0.4
        col = col * (1 - line) + line * np.array([0.07, 0.11, 0.25], np.float32)
        col = np.clip(col, 0, 1).astype(np.float32)
        # 8. back to full size, re-sharpened; the canvas shows through
        up = cv2.resize(col, (self.W, self.H), interpolation=cv2.INTER_CUBIC)
        up = up + 0.5 * (up - cv2.GaussianBlur(up, (0, 0), 1.2 * self.H / 1080))
        up = up * (1 + 0.03 * self.canvas)
        return np.clip(up, 0, 1).astype(np.float32)
