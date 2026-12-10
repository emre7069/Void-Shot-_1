"""Cizim katmani (tasarim klasoru).

Tum sekiller kodla cizilir; gorsel dosyasi yoktur. Tek istisna fonts/ klasoru
(Fira Sans, OFL lisansli). Kenarlar yumusatilmistir (gfxdraw + supersample).
"""
import math
import os
import sys

import pygame
from pygame import gfxdraw

from config import (
    W, H, BALL_R, TAU, PER_CHAPTER, CHAPTERS, CLEAN_COLORS, FLAT_INK,
    BALL_TYPES, CUSTOM_REQ, PATTERNS, PAT_REQ, CUSTOM_COLORS, CUSTOM_HUES,
    CUSTOM_GOALS, LANG_NAMES, NEON, TEXT, VERSION,
)
from game import lerp_color

BG_TOP = (248, 246, 241)
BG_BOT = (233, 229, 220)
DOT = (216, 211, 200)
CARD = (255, 255, 255)
LINE = (224, 221, 213)
MUTED = (120, 117, 110)
LOCKED = (188, 185, 178)
WHITE = (255, 255, 255)
PAGE_SIZE = 2
FONT_NAMES = 'segoeui,arial,helveticaneue,dejavusans,freesans'
def _resource_dir():
    """Kaynak klasoru: normal calismada tasarim/, exe icinde PyInstaller'in gecici klasoru."""
    base = getattr(sys, '_MEIPASS', None)
    if base:
        return os.path.join(base, 'tasarim')
    return os.path.dirname(os.path.abspath(__file__))


_TDIR = _resource_dir()
FONT_FILE = os.path.join(_TDIR, 'fonts', 'FiraSans-Regular.ttf')
FONT_FILE_BOLD = os.path.join(_TDIR, 'fonts', 'FiraSans-Bold.ttf')
ICON_FILE = os.path.join(_TDIR, 'icon.png')


def _ci(c):
    return (int(c[0]), int(c[1]), int(c[2]))


def _ir(rect):
    return tuple(int(v) for v in rect)


def _locked(c):
    return lerp_color(c, BG_BOT, 0.65)


def aa_circle(surf, col, cx, cy, r):
    """Yumusatilmis dolu daire."""
    r = int(r)
    if r < 1:
        return
    cx, cy = int(cx), int(cy)
    gfxdraw.filled_circle(surf, cx, cy, r, _ci(col))
    gfxdraw.aacircle(surf, cx, cy, r, _ci(col))


def aa_poly(surf, col, pts):
    p = [(int(x), int(y)) for x, y in pts]
    if len(p) < 3:
        return
    gfxdraw.filled_polygon(surf, p, _ci(col))
    gfxdraw.aapolygon(surf, p, _ci(col))


def _make_bg():
    """Bir kez cizilen zemin: hafif dikey gradyan ve nokta izgarasi."""
    s = pygame.Surface((W, H))
    for y in range(H):
        t = y / (H - 1)
        pygame.draw.line(s, _ci(lerp_color(BG_TOP, BG_BOT, t)), (0, y), (W, y))
    for x in range(16, W, 32):
        for y in range(16, H, 32):
            pygame.draw.circle(s, _ci(DOT), (x, y), 1)
    return s


class UI:
    def __init__(self, game):
        self.g = game
        self.canvas = pygame.Surface((W, H))
        self.world = pygame.Surface((W, H), pygame.SRCALPHA)
        self._fonts = {}
        self._cache = {}
        self._bg = _make_bg()
        self.sel_chapter = 1
        self.page = 0
        self.show_license = False
        self._dim_bg = pygame.Surface((W, H))
        self._dim_bg.fill(_ci(BG_TOP))
        self._dim_ink = pygame.Surface((W, H))
        self._dim_ink.fill(_ci(FLAT_INK))
        self._dim_ink.set_alpha(110)

    # ---------- yazi ----------
    def font(self, size, bold=True):
        key = (size, bold)
        if key not in self._fonts:
            path = FONT_FILE_BOLD if bold else FONT_FILE
            if os.path.exists(path):
                f = pygame.font.Font(path, size)
            else:
                f = pygame.font.SysFont(FONT_NAMES, size, bold=bold)
            self._fonts[key] = f
        return self._fonts[key]

    def _remember(self, key, img):
        if len(self._cache) > 500:
            self._cache.clear()
        self._cache[key] = img

    def _text_img(self, s, size, bold, color):
        key = ('t', s, size, bold, tuple(color))
        img = self._cache.get(key)
        if img is None:
            img = self.font(size, bold).render(s, True, _ci(color))
            self._remember(key, img)
        return img

    def text(self, s, x, y, size, color=FLAT_INK, align='center', bold=True):
        img = self._text_img(str(s), size, bold, color)
        rect = img.get_rect()
        if align == 'center':
            rect.centerx = x
        elif align == 'left':
            rect.left = x
        else:
            rect.right = x
        rect.centery = y
        self.canvas.blit(img, rect)

    def tt(self, key):
        return TEXT[self.g.lang][key]

    def ac(self):
        return _ci(self.g.cur['ac'])

    def hit(self, x, y, w, h, fn):
        self.g.add_hit(x, y, w, h, fn)

    # ---------- parcalar ----------
    def _rr(self, w, h, r, col, width):
        key = ('rr', w, h, r, col, width)
        s = self._cache.get(key)
        if s is None:
            big = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
            pygame.draw.rect(big, (*col, 255), (0, 0, w * 2, h * 2), width=width * 2, border_radius=r * 2)
            s = pygame.transform.smoothscale(big, (w, h))
            self._remember(key, s)
        return s

    def rrect(self, rect, col, r=16, width=0):
        x, y, w, h = _ir(rect)
        w, h = max(2, w), max(2, h)
        r = max(0, min(r, w // 2, h // 2))
        self.canvas.blit(self._rr(w, h, r, _ci(col), width), (x, y))

    def card(self, rect, sel=False, r=18):
        self.rrect(rect, CARD, r)
        self.rrect(rect, self.ac() if sel else LINE, r, width=3 if sel else 2)

    def button(self, rect, label, fn=None, primary=False, size=22, r=16):
        if fn:
            self.hit(*rect, fn)
        x, y, w, h = _ir(rect)
        if primary:
            self.rrect((x, y, w, h), self.ac(), r)
            color = WHITE
        else:
            self.card((x, y, w, h), r=r)
            color = FLAT_INK
        self.text(label, x + w / 2, y + h / 2, size, color)

    def pill(self, s, cx, cy, size=18):
        f = self.font(size)
        w = f.size(s)[0] + 36
        h = f.get_height() + 14
        self.card((cx - w / 2, cy - h / 2, w, h), r=h // 2)
        self.text(s, cx, cy, size, FLAT_INK)

    def title(self, s, y, size=44):
        self.text(s, W / 2, y, size, FLAT_INK)

    def toast(self, y):
        g = self.g
        if g.toast_bt > 0:
            self.pill(g.toast_b, W / 2, y)

    def lock_icon(self, cx, cy, s=1.0, col=LOCKED):
        cx, cy = int(cx), int(cy)
        pygame.draw.arc(self.canvas, _ci(col), (cx - int(6 * s), cy - int(13 * s), int(12 * s), int(12 * s)),
                        0, math.pi, max(2, int(3 * s)))
        self.rrect((cx - int(9 * s), cy - int(2 * s), int(18 * s), int(15 * s)), col, r=4)

    def back_button(self, y):
        g = self.g

        def fn():
            s = g.screen
            if s == 'ballCustom':
                g.go('ball')
            elif s == 'builder':
                g.go('custom')
            elif s == 'custom':
                g.go('chapters')
            elif s in ('lang', 'ball'):
                g.go('settings')
            elif s == 'chapters':
                g.go('menu')
            else:
                g.go('menu')
        self.button((W / 2 - 90, y, 180, 48), self.tt('back'), fn, size=20)

    # ---------- arka plan ve toplar ----------
    def draw_bg(self):
        g = self.g
        self.canvas.blit(self._bg, (0, 0))
        t = g.anim_t
        col = lerp_color(BG_BOT, self.ac(), 0.4)
        for i in range(14):
            x = (i * 151 + t * (8 + (i % 4) * 5)) % W
            y = (i * 83 + math.sin(t * 0.6 + i) * 12) % H
            aa_circle(self.canvas, col, x, y, 2 + i % 3)

    def draw_solids(self, surf, polys, col):
        for p in polys:
            aa_poly(surf, col, p)

    def ball_color(self, typ):
        if typ == 'custom':
            return tuple(self.g.custom['c'])
        if typ in NEON:
            return NEON[typ]
        return FLAT_INK

    def ball_at(self, surf, x, y, R, col, shadow=False):
        """Hafif gölgeli, parlak lekeli top."""
        if shadow:
            gfxdraw.filled_ellipse(surf, int(x), int(y + R + R * 0.4), int(R * 0.9), max(2, int(R * 0.2)),
                                   _ci(lerp_color(BG_BOT, FLAT_INK, 0.14)))
        aa_circle(surf, lerp_color(col, FLAT_INK, 0.25), x, y, R)
        aa_circle(surf, col, x - R * 0.06, y - R * 0.07, R * 0.9)
        aa_circle(surf, lerp_color(col, WHITE, 0.6), x - R * 0.34, y - R * 0.36, R * 0.2)

    def draw_custom_ball(self, surf, x, y, R, pat, col, locked=False, shadow=False):
        if locked:
            col = _locked(col)
        dark = lerp_color(col, FLAT_INK, 0.35)
        self.ball_at(surf, x, y, R, col, shadow=shadow)
        if pat == 'stripes':
            for i in (-1, 0, 1):
                cy2 = y + i * R * 0.5
                dy = cy2 - y
                if abs(dy) < R * 0.92:
                    hw = math.sqrt(R * R - dy * dy) * 0.92
                    pygame.draw.rect(surf, _ci(dark), (int(x - hw), int(cy2 - R * 0.12), int(hw * 2), max(1, int(R * 0.24))))
        elif pat == 'dots':
            aa_circle(surf, dark, x, y, R * 0.16)
            for i in range(6):
                a = i * TAU / 6
                aa_circle(surf, dark, x + math.cos(a) * R * 0.55, y + math.sin(a) * R * 0.55, R * 0.16)
        elif pat == 'ring':
            aa_circle(surf, WHITE, x, y, R * 0.55)
            aa_circle(surf, col, x, y, R * 0.33)
        elif pat == 'split':
            pts = [(x - R, y)] + [(x + R * math.cos(a), y + R * math.sin(a))
                                  for a in [math.pi + i * math.pi / 16 for i in range(17)]]
            aa_poly(surf, dark, pts)
        elif pat == 'star':
            pts = []
            for i in range(10):
                r = R * 0.22 if i % 2 else R * 0.6
                a = -math.pi / 2 + i * math.pi / 5
                pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
            aa_poly(surf, WHITE, pts)

    def draw_ball(self, surf, x, y, R, typ, locked=False, shadow=False):
        g = self.g
        if typ == 'custom':
            self.draw_custom_ball(surf, x, y, R, g.custom['p'], tuple(g.custom['c']), locked, shadow)
            return
        if locked:
            self.ball_at(surf, x, y, R, _locked(FLAT_INK), shadow=shadow)
            return
        if typ == 'watermelon':
            aa_circle(surf, (46, 160, 67), x, y, R)
            aa_circle(surf, (255, 77, 94), x, y, R * 0.8)
            for i in range(6):
                a = i * TAU / 6 + 0.3
                aa_circle(surf, FLAT_INK, x + math.cos(a) * R * 0.45, y + math.sin(a) * R * 0.45, R * 0.07)
        elif typ == 'basketball':
            self.ball_at(surf, x, y, R, (232, 122, 40), shadow=shadow)
            lw = max(1, int(R * 0.12))
            pygame.draw.line(surf, _ci(FLAT_INK), (x, y - R), (x, y + R), lw)
            pygame.draw.line(surf, _ci(FLAT_INK), (x - R, y), (x + R, y), lw)
        else:
            self.ball_at(surf, x, y, R, self.ball_color(typ), shadow=shadow)

    # ---------- ekranlar ----------
    def draw_menu(self):
        g = self.g
        self.title('Void Shot', 170, 84)
        self.text(self.tt('tagline'), W / 2, 236, 20, MUTED)
        self.text(f"{self.tt('best')}: {g.best}", W / 2, 270, 16, MUTED)
        y = H - 210
        left = (W / 2 - 260, y, 130, 130)
        self.card(left, r=28)
        self.hit(*left, lambda: g.go('ball'))
        self.draw_ball(self.canvas, left[0] + 65, left[1] + 58, 26, g.sel_ball, shadow=True)
        self.button((W / 2 - 100, y, 200, 130), self.tt('play'), lambda: g.go('chapters'), primary=True, size=26, r=28)
        right = (W / 2 + 130, y, 130, 130)
        self.card(right, r=28)
        self.hit(*right, lambda: g.go('settings'))
        self.gear(right[0] + 65, right[1] + 65, 26)

    def gear(self, cx, cy, R):
        ink = FLAT_INK
        aa_circle(self.canvas, ink, cx, cy, R)
        for i in range(8):
            a = i * TAU / 8
            aa_circle(self.canvas, ink, cx + math.cos(a) * R, cy + math.sin(a) * R, R * 0.28)
        aa_circle(self.canvas, CARD, cx, cy, R * 0.42)

    def draw_chapters(self):
        g = self.g
        pages = (CHAPTERS + PAGE_SIZE - 1) // PAGE_SIZE
        self.page = max(0, min(self.page, pages - 1))
        self.title(self.tt('chapters'), 64)
        if g.chap_toast_t > 0:
            self.pill(g.chap_toast, W / 2, 104, 16)
        cw, chh, y = 280, 250, 130
        xs = [W / 2 - 304, W / 2 + 24]
        for slot in range(PAGE_SIZE):
            k = self.page * PAGE_SIZE + slot + 1
            if k <= CHAPTERS:
                self.bolum_card(k, xs[slot], y, cw, chh)
        if self.page > 0:
            self.button((30, 200, 52, 110), '‹', lambda: setattr(self, 'page', self.page - 1), size=30, r=16)
        if self.page < pages - 1:
            self.button((W - 82, 200, 52, 110), '›', lambda: setattr(self, 'page', self.page + 1), size=30, r=16)
        self.text(f"{self.page + 1} / {pages}", W / 2, 420, 16, MUTED, bold=False)
        self.button((40, H - 112, 230, 56), self.tt('bld')['pick'], lambda: g.go('custom'), size=18, r=16)
        self.back_button(H - 70)

    def bolum_card(self, k, x, y, w, h):
        g = self.g
        unlocked = g.is_unlocked(k)
        done = g.done_of(k)
        pct = int(round(done / PER_CHAPTER * 100))
        accent = _ci(CLEAN_COLORS[k - 1])
        rect = (x, y, w, h)
        self.card(rect, r=22)
        self.hit(*rect, self._chapter_click(k))
        if unlocked:
            self.rrect((x + 24, y + 24, 56, 8), accent, r=4)
        self.text(str(k), x + w / 2, y + 102, 64, FLAT_INK if unlocked else LOCKED)
        self.text(self.tt('partName')(k), x + w / 2, y + 152, 22, FLAT_INK if unlocked else LOCKED)
        bar = (x + 32, y + 190, w - 64, 10)
        self.rrect(bar, LINE, r=5)
        if unlocked and done > 0:
            self.rrect((bar[0], bar[1], max(10, int(bar[2] * done / PER_CHAPTER)), bar[3]), accent, r=5)
        self.text(f"%{pct}", x + w / 2, y + 222, 16, MUTED if unlocked else LOCKED, bold=False)
        if not unlocked:
            self.lock_icon(x + w - 36, y + 36, 1.0)

    def _chapter_click(self, k):
        g = self.g

        def fn():
            if g.is_unlocked(k):
                g.start_chapter(k)
            else:
                g.chap_toast = self.tt('lockMsg')(k - 1)
                g.chap_toast_t = 2.4
        return fn

    def setting_row(self, y, label, value, on_tap):
        r = (W / 2 - 230, y, 460, 64)
        self.hit(*r, on_tap)
        self.card(r, r=16)
        self.text(label, r[0] + 24, r[1] + 32, 20, FLAT_INK, align='left')
        self.text(value, r[0] + r[2] - 24, r[1] + 32, 18, MUTED, align='right', bold=False)

    def draw_settings(self):
        g = self.g
        self.title(self.tt('settings'), 70, 48)
        self.setting_row(120, self.tt('language'), LANG_NAMES[g.lang], lambda: g.go('lang'))
        ball_name = self.tt('cb')['title'] if g.sel_ball == 'custom' else self.tt('ballNames')[g.sel_ball]
        self.setting_row(200, self.tt('ball'), ball_name, lambda: g.go('ball'))
        self.setting_row(280, self.tt('sound'), self.tt('on') if g.snd else self.tt('off'),
                         lambda: (g.set_snd(not g.snd), g.sfx.play('click')))
        self.back_button(400)

    def draw_lang(self):
        g = self.g
        self.title(self.tt('langTitle'), 90, 48)
        for i, code in enumerate(['tr', 'en']):
            r = (W / 2 - 200, 140 + i * 62, 400, 52)
            self.hit(*r, (lambda c=code: g.set_lang(c)))
            self.card(r, sel=(g.lang == code), r=14)
            self.text(LANG_NAMES[code], W / 2, r[1] + 26, 22, FLAT_INK)
        self.back_button(470)

    def draw_ball_pick(self):
        g = self.g
        self.title(self.tt('ballTitle'), 60, 44)
        self.toast(440)
        cw, ch, gap = 136, 150, 14
        x0 = (W - (6 * cw + 5 * gap)) / 2
        for i, typ in enumerate(BALL_TYPES):
            col, row = i % 6, i // 6
            x = x0 + col * (cw + gap)
            y = 110 + row * (ch + 16)
            rect = (x, y, cw, ch)
            locked = g.ball_locked(typ)
            self.hit(*rect, (lambda t=typ: g.set_ball(t)))
            self.card(rect, sel=(g.sel_ball == typ), r=22)
            self.draw_ball(self.canvas, x + cw / 2, y + 60, 28, typ, locked=locked, shadow=True)
            if locked:
                self.lock_icon(x + cw / 2, y + 60, 1.0)
            self.text(self.tt('ballNames')[typ], x + cw / 2, y + 124, 15, FLAT_INK if not locked else LOCKED)
        i = len(BALL_TYPES)
        col, row = i % 6, i // 6
        x = x0 + col * (cw + gap)
        y = 110 + row * (ch + 16)
        rect = (x, y, cw, ch)
        self.hit(*rect, self._custom_tile_click)
        self.card(rect, sel=(g.sel_ball == 'custom'), r=22)
        if g.chapters_done() < CUSTOM_REQ:
            self.lock_icon(x + cw / 2, y + 60, 1.0)
        else:
            self.draw_custom_ball(self.canvas, x + cw / 2, y + 60, 28, g.custom['p'], tuple(g.custom['c']), shadow=True)
        self.text(self.tt('cb')['title'], x + cw / 2, y + 124, 15,
                  FLAT_INK if g.chapters_done() >= CUSTOM_REQ else LOCKED)
        self.back_button(470)

    def _custom_tile_click(self):
        g = self.g
        if g.chapters_done() < CUSTOM_REQ:
            g.lock_toast(self.tt('lk')(CUSTOM_REQ))
        else:
            g.go('ballCustom')

    def draw_ball_custom(self):
        g = self.g
        t = self.tt('cb')
        self.title(t['title'], 50, 40)
        self.draw_custom_ball(self.canvas, W / 2, 124, 30, g.custom['p'], tuple(g.custom['c']), shadow=True)
        self.text(t['color'], W / 2, 176, 17, MUTED)
        self.toast(86)
        unlocked = g.colors_unlocked()
        for i, c in enumerate(CUSTOM_COLORS):
            cx = 200 + (i % 10) * 60
            cy = 214 + (i // 10) * 54
            ok = i < unlocked
            self.hit(cx - 22, cy - 22, 44, 44, self._color_click(i, c, ok))
            aa_circle(self.canvas, c if ok else (232, 230, 225), cx, cy, 20)
            if tuple(g.custom['c']) == tuple(c):
                aa_circle(self.canvas, FLAT_INK, cx, cy, 26)
                aa_circle(self.canvas, BG_TOP, cx, cy, 23)
                aa_circle(self.canvas, c, cx, cy, 20)
            if not ok:
                self.lock_icon(cx, cy, 0.7)
        px0 = (W - (6 * 84 + 5 * 14)) / 2
        for i, p in enumerate(PATTERNS):
            x = px0 + i * 98
            y = 372
            rect = (x, y, 84, 84)
            locked = g.chapters_done() < PAT_REQ[p]
            self.hit(*rect, self._pattern_click(p))
            self.card(rect, sel=(g.custom['p'] == p), r=18)
            self.draw_custom_ball(self.canvas, x + 42, y + 36, 22, p, tuple(g.custom['c']), locked=locked)
            if locked:
                self.lock_icon(x + 42, y + 36, 0.8)
            self.text(t['pats'][i], x + 42, y + 70, 12, FLAT_INK if not locked else LOCKED)
        self.back_button(470)

    def _color_click(self, i, c, ok):
        g = self.g

        def fn():
            if ok:
                g.set_custom(c=list(c))
            else:
                g.lock_toast(self.tt('lk')(math.floor((i - 8) / 3) + 1))
        return fn

    def _pattern_click(self, p):
        g = self.g

        def fn():
            if g.chapters_done() >= PAT_REQ[p]:
                g.set_custom(p=p)
            else:
                g.lock_toast(self.tt('lk')(PAT_REQ[p]))
        return fn

    def draw_custom_entry(self):
        g = self.g
        self.title(self.tt('bld')['pick'], 60, 44)
        self.toast(104)
        p = (W / 2 - 120, 150, 240, 240)
        self.hit(*p, lambda: g.go('builder'))
        self.card(p, sel=True, r=36)
        self.text('+', W / 2, p[1] + p[3] / 2 - 6, 110, self.ac())
        self.text(self.tt('bld')['plus'], W / 2, 430, 18, MUTED)
        self.back_button(470)

    def builder_value(self, key, v, t):
        """Yalnizca secilen ayarin degerini dondurur (liste disi indeks hatasi olmaz)."""
        if key in ('style', 'motion'):
            return str(v + 1)
        if key == 'shape':
            return t['shapes'][v]
        if key == 'front':
            return self.tt('on') if v else self.tt('off')
        if key == 'gap':
            return t['gaps'][v]
        if key == 'speed':
            return t['speeds'][v]
        if key == 'goal':
            return str(CUSTOM_GOALS[v])
        return ''

    def draw_builder(self):
        g = self.g
        t = self.tt('bld')
        self.title(t['title'], 46, 40)
        rows = [('hue', t['theme']), ('style', t['bg']), ('shape', t['shape']), ('motion', t['motion']),
                ('front', t['front']), ('gap', t['gap']), ('speed', t['speed']), ('goal', t['goal'])]
        for i, (key, name) in enumerate(rows):
            col, row = i % 2, i // 2
            x = 110 if col == 0 else 490
            y = 90 + row * 66
            rect = (x, y, 360, 54)
            self.hit(*rect, (lambda k=key: g.cycle_opt(k)))
            self.card(rect, r=16)
            self.text(name, x + 20, y + 27, 17, FLAT_INK, align='left')
            v = g.clevel[key]
            if key == 'hue':
                aa_circle(self.canvas, hsl_safe(CUSTOM_HUES[v]), x + 330, y + 27, 12)
            else:
                self.text(self.builder_value(key, v, t), x + 340, y + 27, 17, MUTED, align='right', bold=False)
        self.button((W / 2 - 120, 370, 240, 60), t['play'], g.start_custom, primary=True, size=22, r=18)
        self.back_button(470)

    def draw_done(self):
        g = self.g
        self.title(self.tt('doneTitle')(g.completed_chapter), 220, 40)
        self.button((W / 2 - 130, 300, 260, 64), self.tt('doneBtn'), lambda: g.go('chapters'), primary=True, size=22)

    # ---------- oyun ----------
    def draw_game(self):
        g = self.g
        world = self.world
        world.fill((0, 0, 0, 0))
        ox = oy = 0
        if g.shake_t > 0:
            a = g.shake_t * 24
            ox = int(math.sin(g.anim_t * 91.0) * a * 0.5)
            oy = int(math.cos(g.anim_t * 77.0) * a * 0.5)
        ac = self.ac()
        ink = _ci(g.cur['ob0'])
        bg = _ci(BG_BOT)
        bcol = self.ball_color(g.sel_ball)
        for f in g.fading:
            k = max(0.0, min(1.0, f['life'] / 0.6))
            self.draw_solids(world, f['polys'], lerp_color(bg, ink, k))
        self.draw_solids(world, g.wall['polys'], ink)
        n = len(g.trail)
        for i, (tx, ty) in enumerate(g.trail):
            f = (i + 1) / n
            aa_circle(world, lerp_color(bg, bcol, f * 0.4), tx, ty, max(1, BALL_R * 0.7 * f))
        if not g.ball['fly']:
            a = g.aim_angle()
            for i in range(1, 13):
                d = 24 + i * 22
                aa_circle(world, ac, g.ball['x'] + math.cos(a) * d, g.ball['y'] + math.sin(a) * d, 3)
        self.draw_ball(world, g.ball['x'], g.ball['y'], BALL_R, g.sel_ball)
        for s in g.sparks:
            k = max(0.0, min(1.0, s['life'] / 0.8))
            aa_circle(world, s['c'], s['x'], s['y'], max(1, s['s'] * (0.5 + k * 0.5)))
        for r in g.rings:
            k = max(0.0, min(1.0, r['life'] / 1.2))
            pygame.draw.circle(world, _ci(lerp_color(bg, ac, k)), (int(r['x']), int(r['y'])), max(1, int(r['r'])), 3)
        for p in g.confetti:
            k = max(0.0, min(1.0, p['life']))
            c, s_ = math.cos(p['rot']), math.sin(p['rot'])
            hw, hh = p['w'] / 2, p['h'] / 2
            pts = [(p['x'] + a * c - b * s_, p['y'] + a * s_ + b * c) for a, b in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
            aa_poly(world, lerp_color(bg, p['c'], k), pts)
        self.canvas.blit(world, (ox, oy))

        # HUD
        chapter = (g.level_of(g.score) - 1) // PER_CHAPTER + 1
        hud_h = 104 if g.combo > 1 else 84
        self.card((16, 14, 210, hud_h), r=18)
        self.text(self.tt('partName')(chapter), 32, 36, 20, FLAT_INK, align='left')
        self.text(f"{self.tt('score')}: {g.score}", 32, 64, 15, MUTED, align='left', bold=False)
        if g.combo > 1:
            self.text(f"{self.tt('streak')}: {g.combo}", 32, 88, 15, MUTED, align='left', bold=False)
        self.card((W - 186, 14, 170, 44), r=18)
        self.text(f"{self.tt('best')}: {g.best}", W - 101, 36, 16, MUTED)
        self.button((16, H - 60, 56, 44), 'II', lambda: setattr(g, 'paused', True), size=18, r=14)
        self.button((W - 136, H - 60, 120, 44), self.tt('exit'), g.go_menu, size=17, r=14)

        if g.msg_t > 0:
            size = 36 if g.msg_big else 28
            fade = min(1.0, g.msg_t / 0.4)
            f = self.font(size)
            w = f.size(g.msg)[0] + 48
            h = f.get_height() + 22
            layer = pygame.Surface((w, h), pygame.SRCALPHA)
            self.canvas_card_on(layer, w, h)
            label = f.render(g.msg, True, _ci(FLAT_INK))
            layer.blit(label, label.get_rect(center=(w // 2, h // 2)))
            layer.set_alpha(int(fade * 255))
            self.canvas.blit(layer, (W / 2 - w / 2, H / 2 - 140 - h / 2))

        if g.tut_on and not g.paused:
            self.pill(self.tt('tut'), W / 2, H - 100, 17)

        if g.paused:
            self.overlay(self.tt('paused'), [
                (self.tt('resume'), lambda: setattr(g, 'paused', False)),
                (self.tt('exitBtn'), lambda: g.leave_game('chapters')),
            ])

    def canvas_card_on(self, layer, w, h):
        """Mesaj kutusu: beyaz zemin ve ince cerceve (layer uzerine)."""
        big = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
        pygame.draw.rect(big, (*CARD, 255), (0, 0, w * 2, h * 2), border_radius=h)
        pygame.draw.rect(big, (*LINE, 255), (0, 0, w * 2, h * 2), width=4, border_radius=h)
        layer.blit(pygame.transform.smoothscale(big, (w, h)), (0, 0))

    def overlay(self, title, buttons):
        self.g.hits = []
        self.canvas.blit(self._dim_ink, (0, 0))
        self.title(title, 190, 40)
        for i, (label, fn) in enumerate(buttons):
            self.button((W / 2 - 150, 262 + i * 84, 300, 64), label, fn, primary=(i == 0), size=22)

    # ---------- lisans ve surum ----------
    def paper_icon(self, cx, cy):
        x, y = int(cx - 9), int(cy - 11)
        self.rrect((x, y, 18, 22), FLAT_INK, r=2)
        self.rrect((x + 2, y + 2, 14, 18), CARD, r=1)
        for i in range(3):
            pygame.draw.line(self.canvas, _ci(FLAT_INK), (x + 4, y + 7 + i * 4), (x + 14, y + 7 + i * 4), 1)

    def license_button(self):
        rect = (14, H - 50, 40, 38)
        self.hit(*rect, lambda: setattr(self, 'show_license', True))
        self.card(rect, r=10)
        self.paper_icon(rect[0] + 20, rect[1] + 19)

    def version_label(self):
        self.text(VERSION, W - 18, H - 16, 14, MUTED, align='right', bold=False)

    def _wrap(self, s, size, maxw):
        """Metni maxw genisliginde satirlara boler (bosluktan ya da harften)."""
        key = ('wrap', s, size, maxw)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        f = self.font(size, False)
        out, cur = [], ''
        for ch in s:
            if cur and f.size(cur + ch)[0] > maxw:
                cut = cur.rfind(' ')
                if cut > 0:
                    out.append(cur[:cut])
                    cur = cur[cut + 1:]
                else:
                    out.append(cur)
                    cur = ''
            cur += ch
        if cur:
            out.append(cur)
        self._remember(key, out)
        return out

    def draw_license(self):
        """Lisans penceresi: paragraflar sarilarak gosterilir. Disina tiklamak ya da Kapat ile kapanir."""
        g = self.g
        g.hits = []
        self.canvas.blit(self._dim_ink, (0, 0))
        self.hit(0, 0, W, H, lambda: setattr(self, 'show_license', False))
        pw = 740
        maxw = pw - 80
        paras = self.tt('lic')
        for size, lh in ((17, 25), (15, 21), (13, 18)):
            lines = []
            for p in paras:
                lines += self._wrap(p, size, maxw) + ['']
            lines = lines[:-1]
            ph = 84 + len(lines) * lh + 100
            if ph <= H - 24:
                break
        px, py = (W - pw) / 2, (H - ph) / 2
        panel = (px, py, pw, ph)
        self.hit(*panel, lambda: None)
        self.card(panel, r=24)
        self.title(self.tt('licTitle'), py + 40, 30)
        y = py + 84
        for line in lines:
            if line:
                self.text(line, px + 40, y + lh / 2, size, FLAT_INK, align='left', bold=False)
            y += lh
        self.button((W / 2 - 100, py + ph - 70, 200, 46), self.tt('licClose'),
                    lambda: setattr(self, 'show_license', False), primary=True, size=20)

    # ---------- ana cizim ----------
    def draw_frame(self):
        g = self.g
        self.draw_bg()
        s = g.screen
        if s == 'menu':
            self.draw_menu()
        elif s == 'chapters':
            self.draw_chapters()
        elif s == 'settings':
            self.draw_settings()
        elif s == 'lang':
            self.draw_lang()
        elif s == 'ball':
            self.draw_ball_pick()
        elif s == 'ballCustom':
            self.draw_ball_custom()
        elif s == 'custom':
            self.draw_custom_entry()
        elif s == 'builder':
            self.draw_builder()
        elif s == 'done':
            self.draw_done()
        else:
            self.draw_game()
        if g.screen != 'game':
            self.license_button()
        self.version_label()
        if self.show_license:
            self.draw_license()
        fa = g.fade_alpha()
        if fa > 0:
            self._dim_bg.set_alpha(int(fa * 255))
            self.canvas.blit(self._dim_bg, (0, 0))
        return self.canvas


def hsl_safe(h):
    """Ozel renk tekerleginden duz bir ton (builder'daki onizleme icin)."""
    import colorsys
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, 0.58, 0.8)
    return (round(r * 255), round(g * 255), round(b * 255))
