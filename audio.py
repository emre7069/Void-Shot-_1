"""Ses efektleri: JS surumundeki beep()/sfx() karsiligi. Sesler numpy ile uretilir."""
import math

import numpy as np
import pygame

RATE = 22050


def _tone(f, dur, kind='sine', vol=0.12, slide=None):
    n = max(1, int(RATE * dur))
    t = np.arange(n) / RATE
    if slide:
        freq = f * (slide / f) ** (t / dur)
    else:
        freq = np.full(n, float(f))
    phase = 2.0 * math.pi * np.cumsum(freq) / RATE
    if kind == 'square':
        wave = np.sign(np.sin(phase))
    elif kind == 'triangle':
        wave = 2.0 / math.pi * np.arcsin(np.sin(phase))
    elif kind == 'sawtooth':
        wave = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
    else:
        wave = np.sin(phase)
    env = vol * (0.001 / vol) ** (t / dur)     # JS'deki exponentialRamp karsiligi
    return wave * env


SOUNDS = {
    'shoot': lambda: _tone(520, 0.12, 'triangle', 0.12, 260),
    'pass': lambda: _tone(880, 0.10, 'sine', 0.10),
    'hit': lambda: _tone(160, 0.35, 'sawtooth', 0.15, 50),
    'level': lambda: np.concatenate([
        _tone(660, 0.12, 'square', 0.08),
        np.zeros(int(RATE * 0.11)),
        _tone(990, 0.20, 'square', 0.08)]),
    'click': lambda: _tone(440, 0.06, 'square', 0.05),
    'over': lambda: _tone(220, 0.6, 'sawtooth', 0.12, 60),
}


class Sfx:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.ok = False
        self.cache = {}
        try:
            pygame.mixer.pre_init(RATE, -16, 1, 512)
            pygame.mixer.init()
            self.ok = True
        except pygame.error:
            self.ok = False

    def play(self, name):
        if not (self.ok and self.enabled):
            return
        try:
            snd = self.cache.get(name)
            if snd is None:
                samples = SOUNDS[name]()
                data = (np.clip(samples, -1.0, 1.0) * 32000).astype(np.int16)
                snd = pygame.sndarray.make_sound(data)
                self.cache[name] = snd
            snd.play()
        except (pygame.error, KeyError, ValueError):
            pass
