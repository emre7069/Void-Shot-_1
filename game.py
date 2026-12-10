"""Oyun mantigi: ekran durumlari, engeller, carpisma, ilerleme, kilitler, kendi bolum.

JS surumundeki update()/fire()/startChapter() vb. fonksiyonlarin birebir karsiligi.
"""
import math
import random

from config import (
    W, H, BALL_R, X0, BASE_SPEED, TAU, LEVELS, PER_CHAPTER, CHAPTERS, FADE_T,
    CFG, BALL_REQ, CUSTOM_HUES,
    CUSTOM_GOALS, CUSTOM_STYLE_MODES, CUSTOM_MAX, DEFAULT_CLEVEL,
    write_save, TEXT, WHITE,
    CLEAN_COLORS, FLAT_BG, FLAT_INK, FLAT_ACCENT, hsl,
)


def clamp(v, a, b):
    return max(a, min(b, v))


def lerp_color(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = clamp(((px - ax) * dx + (py - ay) * dy) / ((dx * dx + dy * dy) or 1.0), 0.0, 1.0)
    qx, qy = ax + dx * t - px, ay + dy * t - py
    return math.hypot(qx, qy)


def circle_hits_poly(cx, cy, r, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > cy) != (yj > cy) and cx < (xj - xi) * (cy - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    if inside:
        return True
    j = n - 1
    for i in range(n):
        if seg_dist(cx, cy, poly[j][0], poly[j][1], poly[i][0], poly[i][1]) < r:
            return True
        j = i
    return False


def edge_profile(shape):
    if shape == 'teeth':
        return [(0, 0), (0.125, 16), (0.25, 0), (0.375, 16), (0.5, 0),
                (0.625, 16), (0.75, 0), (0.875, 16), (1, 0)]
    if shape == 'chevron':
        return [(0, 0), (0.5, 26), (1, 0)]
    return [(0, 0), (1, 0)]


def build_solids(x, w, gy, gh, shape, front, t):
    """Engel parcalarinin cokgenleri (JS buildSolids)."""
    polys = []
    gt, gb = gy - gh / 2, gy + gh / 2
    pr = edge_profile(shape)
    top = [(x, -40), (x + w, -40)]
    for tx_, dy in reversed(pr):
        top.append((x + tx_ * w, gt + dy))
    bot = [(x + w, H + 40), (x, H + 40)]
    for tx_, dy in pr:
        bot.append((x + tx_ * w, gb - dy))
    polys.append(top)
    polys.append(bot)
    if front:
        fx, fw = x - front['dx'], front['fw']
        fy = gy + front['sw'] * math.sin(t * 1.7 + front['ph'])
        fgt, fgb = fy - front['gh'] / 2, fy + front['gh'] / 2
        polys.append([(fx, -40), (fx + fw, -40), (fx + fw, fgt - 16), (fx + fw / 2, fgt), (fx, fgt - 16)])
        polys.append([(fx, H + 40), (fx + fw, H + 40), (fx + fw, fgb + 16), (fx + fw / 2, fgb), (fx, fgb + 16)])
    return polys


def wall_state(w):
    t = w['t']
    gy, gh = w['base'], w['gh']
    m = w['motion']
    if m == 0:
        gy = w['base'] + w['amp'] * math.sin(t)
    elif m == 1:
        gy = w['base'] + w['amp'] * (2 / math.pi) * math.asin(math.sin(t))
    elif m == 2:
        gh = w['gh'] * (1 + 0.22 * math.sin(t * 1.5))
    elif m == 3:
        gy = w['base'] + w['amp'] * (0.7 * math.sin(2 * t) + 0.3 * math.sin(0.5 * t))
    elif m == 5:
        gy = w['base'] + w['amp'] * math.sin(t)
        gh = w['gh'] * (1 + 0.15 * math.sin(2 * t))
    return gy, gh


class Game:
    def __init__(self, save, sfx):
        self.save = save
        self.sfx = sfx
        self.lang = save['lang']
        self.sel_ball = save['ball']
        self.progress = int(save['progress'])
        self.best = int(save['best'])
        self.neon = bool(save['neon'])
        self.snd = bool(save['snd'])
        self.custom = dict(save['custom'])
        self.clevel = dict(DEFAULT_CLEVEL)
        self.clevel.update(save.get('clevel', {}))
        sfx.enabled = self.snd

        self.screen = 'menu'
        self.fade = {'on': False, 't': 0.0, 'did': False, 'target': 'menu', 'act': None}
        self.ball = {'x': X0, 'y': H / 2, 'vx': 0.0, 'vy': 0.0, 'fly': False}
        self.trail = []
        self.wall = None
        self.prev_base = None
        self.pool = []
        self.fading = []
        self.score = 0
        self.combo = 0
        self.msg, self.msg_t, self.msg_big = '', 0.0, False
        self.chap_toast, self.chap_toast_t = '', 0.0
        self.toast_b, self.toast_bt = '', 0.0
        self.flash = 0.0
        self.rings, self.confetti, self.sparks = [], [], []
        self.shake_t = 0.0
        self.demo_t = 0.0
        self.anim_t = 0.0
        self.paused = False
        self.tut_on = False
        self.custom_mode = False
        self.completed_chapter = 1
        self.ptr = [W / 2, H / 2]
        self.hits = []
        self.ptr_down = False
        self.bg_mode = 1
        self.cur = self.pal_target()
        self.new_wall()

    # ---------- yardimcilar ----------
    def tt(self, key):
        return TEXT[self.lang][key]

    def persist(self, **kw):
        self.save.update(kw)
        write_save(self.save)

    def level_of(self, s):
        return min(LEVELS, s // 3 + 1)

    def is_unlocked(self, k):
        return k == 1 or (self.progress - 1) >= (k - 1) * PER_CHAPTER

    def done_of(self, k):
        return clamp((self.progress - 1) - (k - 1) * PER_CHAPTER, 0, PER_CHAPTER)

    def chapters_done(self):
        return clamp((self.progress - 1) // PER_CHAPTER, 0, CHAPTERS)

    def ball_locked(self, typ):
        return self.chapters_done() < BALL_REQ[typ]

    def colors_unlocked(self):
        return 8 + self.chapters_done() * 3

    def lock_toast(self, text):
        self.toast_b, self.toast_bt = text, 2.2

    def custom_goal(self):
        return CUSTOM_GOALS[self.clevel['goal']]

    def custom_cfg(self):
        L = self.clevel
        return {
            'gh': [210, 160, 115][L['gap']],
            'amp': 70,
            'spd': [0.02, 0.035, 0.05][L['speed']],
            'w': 40, 'r': 6,
            'motion': L['motion'],
            'style': CUSTOM_STYLE_MODES[L['style']],
            'shape': ['bar', 'teeth', 'chevron'][L['shape']],
            'front': {'dx': 96, 'fw': 26, 'sw': 40, 'ph': 0} if L['front'] else None,
            'drift': [0, 1.2, 2.4][L['speed']],
        }

    def cur_cfg(self):
        return self.custom_cfg() if self.custom_mode else CFG[self.level_of(self.score) - 1]

    def pal_target(self):
        """Sade tasarim: zemin sabit, vurgu rengi kisma gore degisir."""
        if self.screen == 'game':
            if self.custom_mode:
                ac = hsl(CUSTOM_HUES[self.clevel['hue']], 70, 52)
            else:
                lv = self.level_of(self.score)
                ac = CLEAN_COLORS[((lv - 1) // PER_CHAPTER) % len(CLEAN_COLORS)]
        else:
            ac = FLAT_ACCENT
        return {'bg0': FLAT_BG, 'bg1': FLAT_BG, 'ob0': FLAT_INK, 'ob1': FLAT_INK, 'ac': ac}

    def aim_angle(self):
        return ((self.ptr[0] / W) * 2 - 1) * (math.pi / 3)

    def fade_alpha(self):
        if not self.fade['on']:
            return 0.0
        h = FADE_T / 2
        if self.fade['t'] < h:
            return self.fade['t'] / h
        return max(0.0, 1 - (self.fade['t'] - h) / h)

    def go(self, target, act=None):
        if self.fade['on']:
            return
        self.fade = {'on': True, 't': 0.0, 'did': False, 'target': target, 'act': act}

    def update_fade(self, dt):
        f = self.fade
        if not f['on']:
            return
        f['t'] += dt
        if not f['did'] and f['t'] >= FADE_T / 2:
            f['did'] = True
            self.screen = f['target']
            if f['act']:
                f['act']()
        if f['t'] >= FADE_T:
            f['on'] = False

    def say(self, text, big=False):
        self.msg, self.msg_t, self.msg_big = text, 1.8, big

    def reset(self, text=None):
        self.ball['fly'] = False
        self.ball['vx'] = self.ball['vy'] = 0.0
        self.trail = []
        if text:
            self.say(text)

    def burst(self, x, y, colors, n, speed):
        for i in range(n):
            a = random.random() * TAU
            sp = speed * (0.4 + random.random() * 0.8)
            self.sparks.append({
                'x': x, 'y': y, 'vx': math.cos(a) * sp, 'vy': math.sin(a) * sp,
                'life': 0.5 + random.random() * 0.5, 's': 2 + random.random() * 3,
                'c': colors[i % len(colors)]})

    def celebrate(self, n):
        self.sfx.play('level')
        self.say(self.tt('levelUp')(n), True)
        self.flash = 0.5
        self.rings.append({'x': W / 2, 'y': H / 2, 'r': 20.0, 'life': 0.9})
        self.rings.append({'x': W / 2, 'y': H / 2, 'r': 40.0, 'life': 1.2})
        ac = tuple(int(v) for v in self.cur['ac'])
        colors = [WHITE, ac, (255, 61, 90), (61, 255, 122), (61, 165, 255)]
        for i in range(110):
            self.confetti.append({
                'x': W / 2 + (random.random() - 0.5) * 400, 'y': H / 2 - 100,
                'vx': (random.random() - 0.5) * 700, 'vy': -300 - random.random() * 500,
                'w': 6 + random.random() * 6, 'h': 4 + random.random() * 4,
                'rot': random.random() * 6, 'vr': (random.random() - 0.5) * 12,
                'c': colors[i % len(colors)], 'life': 1.6 + random.random() * 0.8})

    # ---------- engeller ----------
    def new_wall(self):
        cfg = self.cur_cfg()
        gh_max = cfg['gh'] * 1.25
        lo = gh_max / 2 + 12 + cfg['amp']
        hi = H - gh_max / 2 - 12 - cfg['amp']
        tries = 0
        base = lo
        while True:
            base = lo + random.random() * (hi - lo)
            tries += 1
            if not (self.prev_base is not None and abs(base - self.prev_base) < 140 and tries < 50):
                break
        self.prev_base = base
        tpl = random.choice(self.pool) if (self.pool and random.random() < 0.5) else None
        shape = tpl['shape'] if tpl else cfg['shape']
        front = None
        if cfg['front'] and (tpl is None or tpl['front']):
            front = dict(cfg['front'])
            front['gh'] = cfg['gh'] * 0.9
        self.wall = {
            'x': W + 60.0, 'tx': 520 + random.random() * 120,
            'w': cfg['w'], 'r': cfg['r'], 'gh': cfg['gh'], 'amp': cfg['amp'], 'spd': cfg['spd'],
            'motion': cfg['motion'], 'drift': cfg['drift'], 'shape': shape, 'front': front,
            'base': base, 't': random.random() * 6, 'gy': base, 'curGh': cfg['gh'], 'passed': False,
        }
        w = self.wall
        w['polys'] = build_solids(w['x'], w['w'], w['gy'], w['curGh'], shape, front, w['t'])

    def recycle(self, w):
        self.pool.append({'shape': w['shape'], 'front': bool(w['front'])})
        if len(self.pool) > 12:
            self.pool.pop(0)

    # ---------- atis ve durumlar ----------
    def fire(self):
        if self.ball['fly'] or self.paused:
            return
        if self.tut_on:
            self.tut_on = False
            self.persist(tut=True)
        self.sfx.play('shoot')
        a = self.aim_angle()
        sp = BASE_SPEED + min(8, self.score // 3)
        self.ball['vx'] = math.cos(a) * sp
        self.ball['vy'] = math.sin(a) * sp
        self.ball['fly'] = True
        self.trail = []

    def start_level(self, lv):
        """Bolum lv'den (1 tabanli, tum kisimlar boyunca) basla."""
        def act():
            self.score = (lv - 1) * 3
            self.combo = 0
            self.msg, self.msg_t = '', 0.0
            self.paused = False
            self.custom_mode = False
            self.tut_on = (lv == 1 and not self.save['tut'])
            self.ball['fly'] = False
            self.ball['vx'] = self.ball['vy'] = 0.0
            self.trail = []
            self.new_wall()
        self.go('game', act)

    def start_chapter(self, k):
        self.start_level((k - 1) * PER_CHAPTER + 1)

    def start_custom(self):
        self.persist(clevel=dict(self.clevel))

        def act():
            self.custom_mode = True
            self.score = 0
            self.combo = 0
            self.msg, self.msg_t = '', 0.0
            self.paused = False
            self.tut_on = False
            self.ball['fly'] = False
            self.ball['vx'] = self.ball['vy'] = 0.0
            self.trail = []
            self.new_wall()
        self.go('game', act)

    def leave_game(self, target):
        self.paused = False

        def act():
            self.ball['fly'] = False
            self.ball['vx'] = self.ball['vy'] = 0.0
            self.trail = []
            self.custom_mode = False
        self.go(target, act)

    def go_menu(self):
        self.leave_game('menu')

    def custom_win(self):
        self.lock_toast(self.tt('bld')['won'])
        self.sfx.play('level')
        self.leave_game('custom')

    def complete_chapter(self, k):
        self.completed_chapter = k
        self.screen = 'done'
        self.ball['fly'] = False
        self.ball['vx'] = self.ball['vy'] = 0.0
        self.trail = []
        self.msg, self.msg_t = '', 0.0
        self.celebrate(0)

    # ---------- secimler ----------
    def set_lang(self, code):
        self.lang = code
        self.persist(lang=code)

    def set_ball(self, typ):
        if typ != 'custom' and self.ball_locked(typ):
            self.lock_toast(self.tt('lk')(BALL_REQ[typ]))
            return
        self.sel_ball = typ
        self.persist(ball=typ)

    def set_custom(self, **kw):
        self.custom.update(kw)
        self.sel_ball = 'custom'
        self.persist(custom=dict(self.custom), ball='custom')

    def set_snd(self, on):
        self.snd = on
        self.sfx.enabled = on
        self.persist(snd=on)

    def cycle_opt(self, key):
        self.clevel[key] = (self.clevel[key] + 1) % CUSTOM_MAX[key]
        self.persist(clevel=dict(self.clevel))

    # ---------- giris ----------
    def add_hit(self, x, y, w, h, fn):
        self.hits.append(((x, y, w, h), fn))

    def set_ptr(self, pos):
        self.ptr[0] = clamp(pos[0], 0, W)
        self.ptr[1] = clamp(pos[1], 0, H)

    def pointer_down(self, pos):
        self.set_ptr(pos)
        self.ptr_down = True

    def pointer_up(self, pos):
        self.ptr_down = False
        if self.fade['on']:
            return
        for rect, fn in reversed(self.hits):
            x, y, w, h = rect
            if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
                self.sfx.play('click')
                fn()
                return
        if self.screen == 'game':
            self.fire()

    def key_escape(self):
        if self.fade['on']:
            return
        s = self.screen
        if s == 'game':
            self.paused = not self.paused
        elif s in ('chapters', 'settings'):
            self.go('menu')
        elif s == 'done':
            self.go('chapters')
        elif s == 'levels':
            self.go('chapters')
        elif s == 'ballCustom':
            self.go('ball')
        elif s in ('lang', 'ball'):
            self.go('settings')
        elif s == 'builder':
            self.go('custom')
        elif s == 'custom':
            self.go('chapters')

    def key_menu_start(self):
        if self.fade['on']:
            return
        if self.screen == 'menu':
            self.go('chapters')
        elif self.screen == 'game':
            self.fire()

    def key_move(self, dx, dy):
        if self.screen != 'game':
            return
        self.ptr[0] = clamp(self.ptr[0] + dx * 12, 0, W)
        self.ptr[1] = clamp(self.ptr[1] + dy * 12, 0, H)

    # ---------- dongu ----------
    def update(self, dt):
        k = dt * 60
        self.update_fade(dt)
        self.demo_t += dt
        self.anim_t += dt

        tg = self.pal_target()
        f = min(1.0, dt * 2.5)
        for key in self.cur:
            self.cur[key] = lerp_color(self.cur[key], tg[key], f)

        for r in self.rings:
            r['r'] += 260 * dt
            r['life'] -= dt
        self.rings = [r for r in self.rings if r['life'] > 0]
        for p in self.confetti:
            p['vy'] += 900 * dt
            p['x'] += p['vx'] * dt
            p['y'] += p['vy'] * dt
            p['rot'] += p['vr'] * dt
            p['life'] -= dt
        self.confetti = [p for p in self.confetti if p['life'] > 0]
        for s in self.sparks:
            s['vy'] += 500 * dt
            s['x'] += s['vx'] * dt
            s['y'] += s['vy'] * dt
            s['life'] -= dt
        self.sparks = [s for s in self.sparks if s['life'] > 0]
        for f_ in self.fading:
            f_['life'] -= dt
        self.fading = [f_ for f_ in self.fading if f_['life'] > 0]
        if self.chap_toast_t > 0:
            self.chap_toast_t -= dt
        if self.toast_bt > 0:
            self.toast_bt -= dt
        if self.shake_t > 0:
            self.shake_t -= dt

        if self.screen != 'game' or self.paused:
            return

        if self.msg_t > 0:
            self.msg_t -= dt
        if self.flash > 0:
            self.flash -= dt

        w = self.wall
        w['t'] += w['spd'] * k
        w['gy'], w['curGh'] = wall_state(w)
        if w['x'] > w['tx']:
            w['x'] = max(w['tx'], w['x'] - 4.5 * k)
        elif w['drift'] > 0:
            w['x'] -= w['drift'] * k
            if w['x'] < X0 + 40 and not w['passed']:
                self.new_wall()
                w = self.wall
        w['polys'] = build_solids(w['x'], w['w'], w['gy'], w['curGh'], w['shape'], w['front'], w['t'])

        b = self.ball
        if not b['fly']:
            b['y'] = clamp(self.ptr[1], BALL_R + 10, H - BALL_R - 10)
            b['x'] = X0
            return

        self.trail.append((b['x'], b['y']))
        if len(self.trail) > 26:
            self.trail.pop(0)

        b['x'] += b['vx'] * k
        b['y'] += b['vy'] * k
        if b['y'] < BALL_R:
            b['y'] = BALL_R
            b['vy'] = -b['vy']
        if b['y'] > H - BALL_R:
            b['y'] = H - BALL_R
            b['vy'] = -b['vy']
        if b['x'] < BALL_R:
            b['x'] = BALL_R
            b['vx'] = -b['vx']

        hit_wall = any(circle_hits_poly(b['x'], b['y'], BALL_R, p) for p in w['polys'])
        if hit_wall:
            self.combo = 0
            self.burst(b['x'], b['y'], [WHITE, tuple(int(v) for v in self.cur['ac']), (255, 61, 90)], 40, 380)
            self.shake_t = 0.35
            self.sfx.play('hit')
            if self.custom_mode:
                self.score = 0
            self.reset(self.tt('hit'))
            self.new_wall()  # engeller sifirlanir, yenisi sagdan (geriden) gelir
            return

        if not w['passed'] and b['x'] - BALL_R > w['x'] + w['w']:
            w['passed'] = True
            self.sfx.play('pass')
            self.recycle(w)
            self.fading.append({'polys': w['polys'], 'life': 0.6})
            before = self.level_of(self.score)
            self.score += 1
            self.combo += 1
            if not self.custom_mode and self.score > self.best:
                self.best = self.score
                self.persist(best=self.best)
            reached = self.score // 3 + 1
            if not self.custom_mode and reached > self.progress:
                self.progress = reached
                self.persist(progress=self.progress)
            if self.custom_mode and self.score >= self.custom_goal():
                self.custom_win()
                return
            if self.score % (PER_CHAPTER * 3) == 0:
                self.complete_chapter(self.score // (PER_CHAPTER * 3))
                return
            after = self.level_of(self.score)
            self.burst(w['x'] + w['w'] / 2, w['gy'], [WHITE, tuple(int(v) for v in self.cur['ac']), (255, 224, 61)], 18, 260)
            if after > before:
                self.celebrate(after)
            else:
                self.flash = 0.3
                self.rings.append({'x': w['x'] + w['w'] / 2, 'y': b['y'], 'r': 10.0, 'life': 0.6})
                self.say(self.tt('praise')[self.score % 4])
            self.new_wall()
            self.reset(None)
            return

        if b['x'] > W + BALL_R:
            self.combo = 0
            self.reset(self.tt('miss'))
