
import math
import random
import sys
import time

import pygame


WINDOW_SIZE = (1280, 720)   
FPS = 60
ZOOM_IN = 1.9               
SS = 2                     
START_DELAY = 0.8           
IRIS_HUES = (172, 252)      

PHRASES = [
    "words are the architecture of thought", "every heartbeat echoes across eternity",
    "shadows only prove the presence of light", "silence dream every thought leaves a trace",
    "the observer and the observed are one", "within us what you seek is seeking you",
    "all things are woven from the same light", "beneath every surface lies another sky",
    "even darkness carries meaning", "what we believe we become", "the hidden becomes clear",
    "clarity arrives", "stay curious", "light remembers", "wonder is a form of intelligence",
    "the truth hides between the lines", "every brushstroke of reality begins somewhere",
    "look closer", "we are made of stories", "seek the poetry hidden in plain sight",
    "perception creates meaning", "breathe", "connect", "mystery", "reflection", "existence",
]
SHORT = [
    "light", "dream", "truth", "seek", "believe", "wonder", "witness", "intimate", "eternal",
    "transcend", "essence", "perceive", "consciousness", "empathy", "reflection", "existence",
    "mystery", "connect", "breathe", "clarity", "presence", "infinite", "soul", "silence", "vision",
]


def clamp(x, a, b):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * t * (t * (t * 6 - 15) + 10)


def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])


def get_font(size, bold=False):
    return pygame.font.SysFont("segoeui,calibri,helveticaneue,opensans,dejavusans,arial",
                               max(6, int(size)), bold=bold)


def blit_rot(surf, glyph, pos, angle_deg):
    """Draw glyph centred at pos, rotated (smoothly)."""
    if abs(angle_deg) > 0.4:
        glyph = pygame.transform.rotozoom(glyph, angle_deg, 1.0)
    surf.blit(glyph, glyph.get_rect(center=(int(pos[0]), int(pos[1]))))


def text_along(surf, font, text, pts, color, rnd=None, start=0):
    """Write text along a curve given as a list of (x, y) points."""
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    cache = {}
    d, i, k = 0.0, 0, start
    space = font.size(" ")[0]
    while d < total:
        ch = text[k % len(text)]
        k += 1
        if ch == " ":
            d += space
            continue
        g = cache.get(ch)
        if g is None:
            g = font.render(ch, True, color)
            cache[ch] = g
        w = g.get_width()
        mid = d + w / 2
        if mid >= total:
            break
        while i < len(cum) - 2 and cum[i + 1] < mid:
            i += 1
        seg = (cum[i + 1] - cum[i]) or 1.0
        t = (mid - cum[i]) / seg
        x = lerp(pts[i][0], pts[i + 1][0], t)
        y = lerp(pts[i][1], pts[i + 1][1], t)
        ang = math.degrees(math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]))
        blit_rot(surf, g, (x, y), -ang)
        d += w


def make_line(font, width, rnd):
    parts, w = [], 0
    while w < width:
        p = rnd.choice(PHRASES) if rnd.random() < 0.65 else rnd.choice(SHORT)
        parts.append(p)
        w += font.size(p + "   ")[0]
    return "   ".join(parts)


class Geo:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.cx, self.cy = W / 2, H / 2
        self.EW = min(W * 0.47, H * 0.92)      
        self.EH = self.EW * 0.43               
        self.R = self.EH * 0.93               
        self.gap = max(5.0, self.EH / 16.0)  
        cx, cy, EW, EH = self.cx, self.cy, self.EW, self.EH
        left = (cx - EW, cy + 0.10 * EH)       
        right = (cx + EW, cy - 0.08 * EH)     
        self.upper = (left, (cx - 0.55 * EW, cy - 1.40 * EH), (cx + 0.25 * EW, cy - 1.38 * EH), right)
        self.lower = (right, (cx + 0.40 * EW, cy + 1.30 * EH), (cx - 0.40 * EW, cy + 1.36 * EH), left)

    def curve(self, c, n=150, scale=1.0):
        return [(x * scale, y * scale) for x, y in (bez(*c, i / n) for i in range(n + 1))]


def build_world(g):
    """Returns (scl, out):
         scl = bright text on dark (what you see INSIDE the eye)
         out = opaque dark text field with an almond-shaped hole + word-eyelids on top
    """
    rnd = random.Random(7)
    Ws, Hs = int(g.W * SS), int(g.H * SS)
    row_step = g.gap * SS
    f_reg = get_font(row_step * 0.74, False)
    f_bold = get_font(row_step * 0.74, True)

    bright = pygame.Surface((Ws, Hs), pygame.SRCALPHA)
    dim = pygame.Surface((Ws, Hs), pygame.SRCALPHA)
    for i in range(int(Hs / row_step) + 2):
        y = int(i * row_step)
        font = f_bold if rnd.random() < 0.3 else f_reg
        line = make_line(font, Ws + 400, rnd)
        x0 = -rnd.randint(0, 300)
        s = font.render(line, True, (255, 255, 255))
        s.set_alpha(rnd.randint(170, 255))
        bright.blit(s, (x0, y))
        s2 = font.render(line, True, (105, 130, 185))
        s2.set_alpha(rnd.randint(40, 105))
        dim.blit(s2, (x0, y))

    # --- inside of the eye
    scl = pygame.Surface((Ws, Hs))
    scl.fill((2, 4, 9))
    scl.blit(bright, (0, 0))

    f_c = get_font(row_step * 0.6, True)
    lx, ly = (g.cx - g.EW * 0.88) * SS, (g.cy + 0.08 * g.EH) * SS
    for _ in range(280):
        a = rnd.uniform(0, math.tau)
        r = rnd.random() ** 0.7
        pos = (lx + math.cos(a) * r * 0.11 * g.EW * SS, ly + math.sin(a) * r * 0.30 * g.EH * SS)
        glyph = f_c.render(rnd.choice("abcdefghilmnorstuw"), True, (255, 255, 255))
        blit_rot(scl, glyph, pos, rnd.uniform(-60, 60))

    out = pygame.Surface((Ws, Hs), pygame.SRCALPHA)
    out.fill((0, 0, 0, 255))
    out.blit(dim, (0, 0))
    upper = g.curve(g.upper, scale=SS)
    lower = g.curve(g.lower, scale=SS)
    pygame.draw.polygon(out, (0, 0, 0, 0), upper + lower)        # cut the almond hole
    f_lid = get_font(row_step * 0.95, True)
    lid_text = "   ".join(PHRASES) + "   "
    text_along(out, f_lid, lid_text, upper, (255, 255, 255))
    text_along(out, f_lid, lid_text, lower[::-1], (255, 255, 255), start=40)
    return scl, out


def ring_palette(t, rnd):
    cols = []
    for _ in range(7):
        c = pygame.Color(0, 0, 0)
        h = lerp(IRIS_HUES[0], IRIS_HUES[1], t) + rnd.uniform(-14, 14)
        c.hsva = (h % 360, rnd.uniform(55, 95), rnd.uniform(60, 100) * (1 - 0.3 * t), 100)
        cols.append((c.r, c.g, c.b))
    cols.append((225, 245, 255))   # the occasional white-ish word
    return cols


class IrisArt:
    pass


def build_iris(g):
    """The iris is drawn as two rotating bands (inner / outer) + glint + pupil text."""
    rnd = random.Random(11)
    a = IrisArt()
    Rp = int(g.R * ZOOM_IN * 1.12)          # pixel radius it is drawn at (crisp up to ZOOM_IN)
    a.Rp = Rp
    D = 2 * Rp
    c = (Rp, Rp)
    outer = pygame.Surface((D, D), pygame.SRCALPHA)
    inner = pygame.Surface((D, D), pygame.SRCALPHA)

    # dark base disc with a soft gradient (outside -> in)
    steps = 26
    for i in range(steps):
        f = 1 - i / steps
        col = (int(lerp(2, 6, 1 - f)), int(lerp(5, 16, 1 - f) * (0.4 + f * 0.6)),
               int(lerp(20, 50, 1 - f) * (0.55 + f * 0.45)), 255)
        pygame.draw.circle(outer, col, c, max(1, int(Rp * f)))
    pygame.draw.circle(outer, (0, 0, 0, 0), c, int(0.62 * Rp))          # hole for the inner band
    pygame.draw.circle(inner, (1, 8, 20, 255), c, int(0.64 * Rp))

    # rings of words
    r_in, r_out = 0.33 * Rp, 0.93 * Rp
    gap_r = 0.047 * Rp
    font = get_font(gap_r, True)
    space = font.size(" ")[0]
    r = r_in + gap_r * 0.5
    while r < r_out:
        t = (r - r_in) / (r_out - r_in)
        surf = inner if r < 0.62 * Rp else outer
        pal = ring_palette(t, rnd)
        th = rnd.uniform(0, math.tau)
        end = th + math.tau
        while th < end - 0.05:
            col = rnd.choice(pal)
            for ch in rnd.choice(SHORT):
                gl = font.render(ch, True, col)
                w = gl.get_width()
                mid = th + (w / 2) / r
                pos = (Rp + r * math.cos(mid), Rp + r * math.sin(mid))
                blit_rot(surf, gl, pos, -math.degrees(mid + math.pi / 2))
                th += w / r
            th += rnd.choice([0.5, 1.0, 1.8, 3.0]) * space / r        # gaps => brick pattern
        r += gap_r
    a.outer, a.inner = outer, inner

    # bright glint of words, upper-left of the pupil
    G = int(0.62 * Rp)
    a.glint = pygame.Surface((G, G), pygame.SRCALPHA)
    a.glint_off = (-0.68 * Rp, -0.68 * Rp)
    fg = get_font(gap_r * 1.15, True)
    for rr in (0.40, 0.46, 0.52, 0.58):
        r = rr * Rp
        th = math.radians(rnd.uniform(203, 214))
        while th < math.radians(252):
            for ch in rnd.choice(SHORT):
                gl = fg.render(ch, True, rnd.choice([(255, 255, 255), (210, 245, 255), (170, 230, 255)]))
                w = gl.get_width()
                mid = th + (w / 2) / r
                pos = (r * math.cos(mid) - a.glint_off[0], r * math.sin(mid) - a.glint_off[1])
                blit_rot(a.glint, gl, pos, -math.degrees(mid + math.pi / 2))
                th += w / r
            th += 1.4 * space / r

    # faint words inside the pupil
    fp = get_font(0.045 * Rp, False)
    a.ptext = fp.render("transcend   essence   dream", True, (95, 95, 110))

    big = pygame.Surface((1024, 1024), pygame.SRCALPHA)
    pygame.draw.circle(big, (0, 0, 0, 255), (512, 512), 500)
    a.pupil = pygame.transform.smoothscale(big, (256, 256))
    return a


class Director:
    T_IN, T_ZOOM, T_OUT = 0.55, 3.7, 0.75

    def __init__(self):
        self.rnd = random.Random()
        self.t = 0.0
        # first cycle is the same as the video: look right, dive in
        self.G0, self.G1, self.G2, self.G3 = (0.12, 0.0), (0.72, -0.05), (0.10, 0.10), (0.05, 0.0)
        self.Tw = 1.3

    def _next_cycle(self):
        r = self.rnd
        self.G0 = self.G3
        side = r.choice([-1, 1])
        self.G1 = (side * r.uniform(0.55, 0.8), r.uniform(-0.35, 0.25))
        self.G2 = (-side * r.uniform(0.0, 0.35), r.uniform(-0.25, 0.25))
        self.G3 = (r.uniform(-0.15, 0.15), r.uniform(-0.05, 0.05))
        self.Tw = r.uniform(2.6, 3.4)

    @staticmethod
    def _mix(a, b, t):
        return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))

    def update(self, dt):
        """returns (gaze_x, gaze_y, zoom)   gaze in -1..1"""
        self.t += dt
        total = self.Tw + self.T_IN + self.T_ZOOM + self.T_OUT
        if self.t >= total:
            self.t -= total
            self._next_cycle()
        tl = self.t
        if tl < self.Tw:                                       # 1) eye wide open, small drift
            gx = self.G0[0] + 0.04 * math.sin(tl * 1.1)
            gy = self.G0[1] + 0.03 * math.sin(tl * 0.8 + 1)
            return gx, gy, 1.0
        tl -= self.Tw
        if tl < self.T_IN:                                     # 2) look sideways + dive in
            u = tl / self.T_IN
            g = self._mix(self.G0, self.G1, smooth(u * 1.25))
            return g[0], g[1], lerp(1.0, ZOOM_IN, smoother(u))
        tl -= self.T_IN
        if tl < self.T_ZOOM:                                   # 3) close-up, slow wandering
            u = tl / self.T_ZOOM
            g = self._mix(self.G1, self.G2, smooth(u))
            return (g[0] + 0.03 * math.sin(tl * 1.7), g[1] + 0.03 * math.sin(tl * 1.3 + 2),
                    ZOOM_IN * (1 + 0.03 * math.sin(u * math.pi)))
        tl -= self.T_ZOOM
        u = tl / self.T_OUT                                    # 4) pull back out
        g = self._mix(self.G2, self.G3, smooth(u))
        return g[0], g[1], lerp(ZOOM_IN, 1.0, smoother(u))


class EyeWithinWordsApp:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Eye Within Words")
        self.full = False
        self.screen = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE | pygame.DOUBLEBUF)
        self.clock = pygame.time.Clock()
        self.mouse_mode = False
        self.t = 0.0
        self.gx = self.gy = 0.0
        self.z = 1.0
        self.z_target = 1.0
        self.blur = 0.0
        self.prev = None
        self.pending_resize = None
        self.director = Director()
        self.rebuild()

    def rebuild(self):
        self.screen = pygame.display.get_surface()
        W, H = self.screen.get_size()
        self.g = Geo(W, H)
        self.scl, self.out = build_world(self.g)
        self.iris = build_iris(self.g)
        self.cache = {}
        self.prev = None
        self.black = pygame.Surface((W, H))
        self.black.fill((0, 0, 0))

    def toggle_fullscreen(self):
        self.full = not self.full
        if self.full:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.DOUBLEBUF)
        else:
            pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE | pygame.DOUBLEBUF)
        self.rebuild()

    def update(self, dt):
        self.t += dt
        g = self.g
        old = (self.gx, self.gy, self.z)
        if self.mouse_mode:
            mx, my = pygame.mouse.get_pos()
            tx = clamp((mx - g.cx) / (g.W / 2), -1, 1)
            ty = clamp((my - g.cy) / (g.H / 2), -1, 1)
            k = min(1.0, dt * 6)
            self.gx += (tx - self.gx) * k
            self.gy += (ty - self.gy) * k
            self.z += (self.z_target - self.z) * min(1.0, dt * 5)
        elif self.t > START_DELAY:
            self.gx, self.gy, self.z = self.director.update(dt)
        else:
            self.gx, self.gy, self.z = 0.12, 0.0, 1.0

        speed = (abs(self.z - old[2]) + 0.3 * math.hypot(self.gx - old[0], self.gy - old[1])) / max(dt, 1e-4)
        self.blur = 0.0 if self.mouse_mode else clamp((speed - 0.6) / 3.0, 0.0, 0.55)


    def blit_layer(self, name, layer, x0, y0, z):
        W, H = self.g.W, self.g.H
        rect = pygame.Rect(int(round(x0 * SS)), int(round(y0 * SS)),
                           max(2, int(round(W / z * SS))), max(2, int(round(H / z * SS))))
        rect = rect.clip(layer.get_rect())
        key = (rect.x, rect.y, rect.w, rect.h)
        hit = self.cache.get(name)
        if hit and hit[0] == key:
            img = hit[1]
        else:
            img = pygame.transform.smoothscale(layer.subsurface(rect), (W, H))
            self.cache[name] = (key, img)
        self.screen.blit(img, (0, 0))

    def draw_iris(self, ix, iy, px, py, pr, z, sx):
        g, a = self.g, self.iris
        scr = self.screen
        Rs = g.R * z                       # iris radius on screen
        scale = Rs / a.Rp
        size = int(2 * Rs) + 4
        tmp = pygame.Surface((size, size), pygame.SRCALPHA)
        for band, ang in ((a.outer, self.t * 4.0), (a.inner, -self.t * 7.0)):
            r = pygame.transform.rotozoom(band, ang, scale)
            tmp.blit(r, r.get_rect(center=(size // 2, size // 2)))
        if sx < 0.995:                     # iris looks narrower when the eye looks sideways
            tmp = pygame.transform.smoothscale(tmp, (max(2, int(size * sx)), size))
        scr.blit(tmp, tmp.get_rect(center=(int(ix), int(iy))))

        # pupil
        pw, ph = max(2, int(2 * pr * z * sx)), max(2, int(2 * pr * z))
        pup = pygame.transform.smoothscale(a.pupil, (pw, ph))
        scr.blit(pup, pup.get_rect(center=(int(px), int(py))))
        # faint words inside the pupil (only readable when zoomed in)
        tw, th = int(a.ptext.get_width() * scale * sx), int(a.ptext.get_height() * scale)
        if th >= 6 and tw < pw * 0.95:
            pt = pygame.transform.smoothscale(a.ptext, (tw, th))
            scr.blit(pt, pt.get_rect(center=(int(px), int(py - 0.25 * pr * z))))
        # glint
        gw, gh = a.glint.get_size()
        gl = pygame.transform.smoothscale(a.glint, (max(2, int(gw * scale * sx)), max(2, int(gh * scale))))
        gl.set_alpha(random.randint(205, 255))
        scr.blit(gl, (int(ix + a.glint_off[0] * scale * sx), int(iy + a.glint_off[1] * scale)))

    def render(self):
        g, z = self.g, self.z
        W, H = g.W, g.H
        R = g.R
        # where the iris is (base coordinates)
        ix = g.cx + self.gx * g.EW * 0.34
        iy = g.cy + self.gy * g.EH * 0.28
        # pupil moves a bit MORE than the iris => feels 3D
        px = ix + self.gx * 0.16 * R
        py = iy + self.gy * 0.12 * R
        dil = 0.02 * math.sin(self.t * 1.3) + 0.045 * smooth((z - 1) / (ZOOM_IN - 1))
        pr = R * (0.36 + dil)
        sx = 1 - 0.13 * abs(self.gx)
        # camera: follows the iris as we zoom in
        k = 0.85 * clamp((z - 1) / (ZOOM_IN - 1), 0, 1)
        camx, camy = lerp(g.cx, ix, k), lerp(g.cy, iy, k)
        vw, vh = W / z, H / z
        x0 = clamp(camx - vw / 2, 0, W - vw)
        y0 = clamp(camy - vh / 2, 0, H - vh)

        def to_screen(bx, by):
            return (bx - x0) * z, (by - y0) * z

        self.blit_layer("scl", self.scl, x0, y0, z)
        isx, isy = to_screen(ix, iy)
        psx, psy = to_screen(px, py)
        self.draw_iris(isx, isy, psx, psy, pr, z, sx)
        self.blit_layer("out", self.out, x0, y0, z)

    
        if self.blur > 0.03 and self.prev is not None:
            self.prev.set_alpha(int(255 * self.blur * 0.55))
            off = int(6 + 30 * self.blur)
            for dx in (-off, off):
                self.screen.blit(self.prev, (dx, 0))
        self.prev = self.screen.copy()
        # fade in from black at the start
        fa = 1 - smooth((self.t - START_DELAY) / 0.8)
        if fa > 0.004:
            self.black.set_alpha(int(255 * fa))
            self.screen.blit(self.black, (0, 0))

    def run(self):
        prev_time = time.perf_counter()
        running = True
        while running:
            now = time.perf_counter()
            dt = min(0.05, max(0.001, now - prev_time))
            prev_time = now
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_q):
                        running = False
                    elif event.key in (pygame.K_f, pygame.K_F11):
                        self.toggle_fullscreen()
                    elif event.key == pygame.K_m:
                        self.mouse_mode = not self.mouse_mode
                        self.z_target = self.z
                elif event.type == pygame.MOUSEWHEEL and self.mouse_mode:
                    self.z_target = clamp(self.z_target * (1.12 if event.y > 0 else 0.89), 1.0, ZOOM_IN)
                elif event.type == pygame.VIDEORESIZE:
                    self.pending_resize = now
            if self.pending_resize is not None and now - self.pending_resize > 0.35:
                self.pending_resize = None
                self.rebuild()              
            self.update(dt)
            self.render()
            pygame.display.flip()
            self.clock.tick(FPS)
        pygame.quit()


def main():
    print("Building the eye... (a second or two)")
    EyeWithinWordsApp().run()


if __name__ == "__main__":
    main()
    sys.exit(0)