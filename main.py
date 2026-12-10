"""Void Shot - pygame giris noktasi.

Calistirmak icin:  python main.py   (exe icin build_exe.bat ya da GitHub Actions)
Gerekenler:        pip install pygame numpy

Klasor yapisi:
  main.py, game.py, config.py, audio.py  -> oyunun calismasini saglayan kodlar
  tasarim/                               -> tum gorsel katman (ui.py, font, OFL.txt)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pygame  # noqa: E402

from config import W, H, load_save, write_save  # noqa: E402
from audio import Sfx  # noqa: E402
from game import Game  # noqa: E402
from tasarim.ui import UI, ICON_FILE  # noqa: E402

FPS = 120  # hedef kare hizi; oyun hizi kare hizina bagli degil (dt ile hesaplanir)


def open_window(full):
    """Tam ekran ya da yeniden boyutlandirilabilir pencere."""
    if full:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    return pygame.display.set_mode((W, H), pygame.RESIZABLE)


def window_map(win_w, win_h):
    """Pencere icinde 960x540 alanin olcegi ve kenar bosluklari (letterbox)."""
    scale = min(win_w / W, win_h / H)
    dw, dh = int(W * scale), int(H * scale)
    ox, oy = (win_w - dw) // 2, (win_h - dh) // 2
    return scale, ox, oy, dw, dh


def to_logical(pos, win_w, win_h):
    scale, ox, oy, _, _ = window_map(win_w, win_h)
    return ((pos[0] - ox) / scale, (pos[1] - oy) / scale)


def main():
    pygame.init()
    save = load_save()
    sfx = Sfx(save['snd'])
    game = Game(save, sfx)
    win = open_window(False)
    fullscreen = False
    pygame.display.set_caption('Void Shot')
    try:
        pygame.display.set_icon(pygame.image.load(ICON_FILE))
    except Exception:
        pass  # logo yuklenemezse oyun yine acilir
    ui = UI(game)
    clock = pygame.time.Clock()
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 1 / 30)
        ww, wh = win.get_size()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.MOUSEMOTION:
                game.set_ptr(to_logical(ev.pos, ww, wh))
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                game.pointer_down(to_logical(ev.pos, ww, wh))
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                game.pointer_up(to_logical(ev.pos, ww, wh))
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    win = open_window(fullscreen)
                elif ev.key == pygame.K_ESCAPE:
                    game.key_escape()
                elif ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
                    game.key_menu_start()

        keys = pygame.key.get_pressed()
        dx = (1 if keys[pygame.K_RIGHT] else 0) - (1 if keys[pygame.K_LEFT] else 0)
        dy = (1 if keys[pygame.K_DOWN] else 0) - (1 if keys[pygame.K_UP] else 0)
        if dx or dy:
            game.key_move(dx * dt * 60, dy * dt * 60)

        game.update(dt)
        game.hits = []  # her karede yeniden kaydedilir
        surf = ui.draw_frame()

        scale, ox, oy, dw, dh = window_map(ww, wh)
        win.fill((0, 0, 0))
        if (dw, dh) == (W, H):
            win.blit(surf, (ox, oy))
        else:
            # Yumusak olcekleme: en yakin komsu yontemi pikselli gorunume yol aciyordu
            win.blit(pygame.transform.smoothscale(surf, (dw, dh)), (ox, oy))
        pygame.display.flip()

    write_save(game.save)
    pygame.quit()


if __name__ == '__main__':
    main()
