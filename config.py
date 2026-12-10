"""Void Shot - sabitler, metinler, renkler ve kayit dosyasi."""
import colorsys
import json
import os

W, H = 960, 540
BALL_R = 14
X0 = 110
BASE_SPEED = 14
TAU = 6.283185307179586
LEVELS = 100
PER_CHAPTER = 10
CHAPTERS = 10
FADE_T = 0.5

# Sade (duz renkli) tasarim paleti
FLAT_BG = (246, 244, 239)
FLAT_INK = (28, 28, 30)
FLAT_ACCENT = (255, 107, 61)
CLEAN_COLORS = [(232, 93, 74), (240, 140, 60), (222, 178, 40), (76, 175, 110), (40, 165, 160),
                (60, 130, 220), (120, 100, 210), (200, 90, 170), (220, 70, 110), (60, 60, 66)]
WHITE = (255, 255, 255)

NEON = {
    'green': (61, 255, 122), 'red': (255, 61, 90), 'blue': (61, 165, 255), 'purple': (181, 123, 255),
    'yellow': (255, 224, 61), 'pink': (255, 95, 210), 'cyan': (61, 255, 242),
}
BALL_TYPES = ['classic', 'watermelon', 'basketball', 'green', 'red', 'blue', 'purple', 'yellow', 'pink', 'cyan']
BALL_REQ = {'classic': 0, 'watermelon': 1, 'basketball': 2, 'green': 3, 'red': 4, 'blue': 5,
            'purple': 6, 'yellow': 7, 'pink': 8, 'cyan': 9}
CUSTOM_REQ = 2
PATTERNS = ['solid', 'stripes', 'dots', 'ring', 'split', 'star']
PAT_REQ = {'solid': 0, 'stripes': 0, 'dots': 1, 'ring': 2, 'split': 3, 'star': 4}


def hsl(h, s, l):
    """Derece, doygunluk ve parlaklik (0-100) -> RGB demeti."""
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, l / 100.0, s / 100.0)
    return (round(r * 255), round(g * 255), round(b * 255))


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


CUSTOM_COLORS = [hsl(i * 15, 95, 58) for i in range(24)] + [
    (255, 255, 255), (192, 196, 208), (42, 42, 54), (255, 215, 0), (255, 20, 147), (139, 90, 43)]


def pal_hue(h):
    return {
        'bg0': hsl(h, 78, 12), 'bg1': hsl(h + 40, 85, 4),
        'ob0': hsl(h, 45, 11), 'ob1': hsl(h, 45, 6),
        'ac': hsl(h + 90, 100, 62),
    }


def pal_for(idx):
    return pal_hue((idx * 97) % 360)


MENU_PAL = {'bg0': hexc('#2a0d00'), 'bg1': hexc('#0a0200'), 'ob0': hexc('#1a0c08'),
            'ob1': hexc('#0d0604'), 'ac': hexc('#ff8022')}

RADII = [0, 0, 3, 0, 6, 0, 3, 0, 9, 0]


def level_cfg(i):
    """Bolum i (0 tabanli) icin engel ayarlari."""
    front = None
    if i >= 6 and i % 3 != 2:
        front = {'dx': 92 + min(30, (i - 6) * 2), 'fw': 26, 'sw': min(70, 26 + i * 0.6), 'ph': i * 0.9}
    shape = (['bar', 'teeth', 'chevron'][i % 3] if i < 6 else ['teeth', 'chevron', 'bar'][i % 3])
    return {
        'gh': max(70, 200 - i * 1.35),
        'amp': min(150, i * 1.5),
        'spd': min(0.08, 0.02 + i * 0.0006),
        'w': 34 + (i // 20) * 4,
        'r': RADII[i % len(RADII)],
        'motion': i % 6,
        'style': (i * 7) % 60,
        'shape': shape,
        'front': front,
        'drift': 0 if i < 6 else min(5.5, (i - 5) * 0.06),
    }


CFG = [level_cfg(i) for i in range(LEVELS)]

CUSTOM_HUES = [200, 0, 40, 120, 160, 260, 300, 60, 20, 330]
CUSTOM_GOALS = [3, 6, 9, 12]
CUSTOM_STYLE_MODES = [0, 5, 10, 17, 22, 29, 34, 41, 46, 53, 58]
CUSTOM_MAX = {'hue': 10, 'style': 11, 'shape': 3, 'motion': 6, 'front': 2, 'gap': 3, 'speed': 3, 'goal': 4}
DEFAULT_CLEVEL = {'hue': 0, 'style': 7, 'shape': 1, 'motion': 0, 'front': 0, 'gap': 1, 'speed': 1, 'goal': 1}

SAVE_PATH = os.path.join(os.path.expanduser('~'), '.voidshot_save.json')
DEFAULT_SAVE = {
    'lang': 'tr', 'ball': 'classic', 'progress': 1, 'best': 0,
    'neon': True, 'snd': True, 'tut': False,
    'custom': {'c': [255, 128, 34], 'p': 'solid'},
    'clevel': dict(DEFAULT_CLEVEL),
}


def load_save():
    data = dict(DEFAULT_SAVE)
    data['clevel'] = dict(DEFAULT_CLEVEL)
    try:
        with open(SAVE_PATH, 'r', encoding='utf-8') as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            for k, v in loaded.items():
                if k in ('clevel', 'custom') and isinstance(v, dict):
                    data[k].update(v)
                else:
                    data[k] = v
    except (OSError, ValueError):
        pass
    if data.get('ball') not in BALL_TYPES and data.get('ball') != 'custom':
        data['ball'] = 'classic'
    if data.get('lang') not in TEXT:
        data['lang'] = 'tr'
    return data


def write_save(data):
    try:
        with open(SAVE_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


TEXT = {
    'tr': {
        'play': 'Oyna', 'settings': 'Ayarlar', 'back': 'Geri', 'language': 'Dil', 'ball': 'Top',
        'ballTitle': 'Top Seç', 'langTitle': 'Dil', 'chapters': 'Bölümler', 'exit': 'Çıkış',
        'neon': 'Neon ışık', 'on': 'Açık', 'off': 'Kapalı', 'sound': 'Ses',
        'partName': lambda k: f'Bölüm {k}',
        'levelsRange': lambda a, b: f'Bölüm {a}–{b}',
        'lockMsg': lambda k: f'Bu bölümü açmak için {k}. bölümü tamamla',
        'level': 'Bölüm', 'score': 'Skor', 'streak': 'Seri', 'best': 'En iyi',
        'tagline': 'Topu nişanla, boşluktan geçir',
        'hit': 'Çarptın! Tekrar dene', 'miss': 'Iskaladın',
        'praise': ['Harika!', 'Süper!', 'Tam isabet!', 'Muhteşem!'],
        'levelUp': lambda n: f'Bölüm {n} başladı!',
        'paused': 'Duraklatıldı', 'resume': 'Devam', 'exitBtn': 'Çıkış', 'partsBtn': 'Kısımlar',
        'doneTitle': lambda k: f'{k}. Bölüm tamamlandı!', 'doneBtn': 'Bölümlere dön',
        'tut': 'Fare ile yüksekliği seç, tıkla ve bırak',
        'ballNames': {'classic': 'Normal', 'watermelon': 'Karpuz', 'basketball': 'Basketbol',
                      'green': 'Yeşil', 'red': 'Kırmızı', 'blue': 'Mavi', 'purple': 'Mor',
                      'yellow': 'Sarı', 'pink': 'Pembe', 'cyan': 'Turkuaz'},
        'lk': lambda k: f'{k}. bölümü tamamla',
        'cb': {'title': 'Özel Top', 'color': 'Renk', 'pats': ['Düz', 'Çizgi', 'Nokta', 'Halka', 'Yarım', 'Yıldız']},
        'bld': {'title': 'Kendi Bölümün', 'pick': 'Kendi bölümün', 'theme': 'Tema', 'bg': 'Arka plan',
                'shape': 'Engel', 'motion': 'Hareket', 'front': 'Ön engel', 'gap': 'Boşluk',
                'speed': 'Hız', 'goal': 'Hedef', 'play': 'Oyna', 'plus': 'Yeni bölüm tasarla',
                'won': 'Bölümü tamamladın!', 'shapes': ['Düz', 'Dişli', 'Ok'],
                'gaps': ['Geniş', 'Orta', 'Dar'], 'speeds': ['Yavaş', 'Orta', 'Hızlı']},
    },
    'en': {
        'play': 'Play', 'settings': 'Settings', 'back': 'Back', 'language': 'Language', 'ball': 'Ball',
        'ballTitle': 'Choose Ball', 'langTitle': 'Language', 'chapters': 'Parts', 'exit': 'Exit',
        'neon': 'Neon light', 'on': 'On', 'off': 'Off', 'sound': 'Sound',
        'partName': lambda k: f'Part {k}',
        'levelsRange': lambda a, b: f'Levels {a}–{b}',
        'lockMsg': lambda k: f'Complete the 10 levels of Part {k} to unlock this part',
        'level': 'Level', 'score': 'Score', 'streak': 'Streak', 'best': 'Best',
        'tagline': 'Aim the ball, pass through the gap',
        'hit': 'Hit! Try again', 'miss': 'Missed',
        'praise': ['Great!', 'Super!', 'Perfect!', 'Amazing!'],
        'levelUp': lambda n: f'Level {n} started!',
        'paused': 'Paused', 'resume': 'Resume', 'exitBtn': 'Exit', 'partsBtn': 'Parts',
        'doneTitle': lambda k: f'Part {k} completed!', 'doneBtn': 'Back to parts',
        'tut': 'Move the mouse to aim, click and release to shoot',
        'ballNames': {'classic': 'Classic', 'watermelon': 'Watermelon', 'basketball': 'Basketball',
                      'green': 'Green', 'red': 'Red', 'blue': 'Blue', 'purple': 'Purple',
                      'yellow': 'Yellow', 'pink': 'Pink', 'cyan': 'Cyan'},
        'lk': lambda k: f'Complete Part {k}',
        'cb': {'title': 'Custom Ball', 'color': 'Color', 'pats': ['Plain', 'Stripes', 'Dots', 'Ring', 'Split', 'Star']},
        'bld': {'title': 'Your Level', 'pick': 'Your level', 'theme': 'Theme', 'bg': 'Background',
                'shape': 'Obstacle', 'motion': 'Motion', 'front': 'Front obstacle', 'gap': 'Gap',
                'speed': 'Speed', 'goal': 'Goal', 'play': 'Play', 'plus': 'Design a new level',
                'won': 'Level complete!', 'shapes': ['Plain', 'Teeth', 'Arrow'],
                'gaps': ['Wide', 'Medium', 'Narrow'], 'speeds': ['Slow', 'Medium', 'Fast']},
    },
}

VERSION = 'v1.0.0'

# Lisans ve gizlilik ekrani metinleri (her dil icin satir listesi)
TEXT_LIC = {
    'tr': {
        'licTitle': 'Lisans', 'licClose': 'Kapat',
        'lic': [
            'Void Shot ücretsizdir. Oynayabilir, kopyalayıp arkadaşlarınızla paylaşabilirsiniz. Oyunu satmak ve "Void Shot" adıyla değiştirilmiş sürümler yayınlamak yasaktır.',
            'Gizlilik: Bu oyun verilerinizi toplamaz. İnternet bağlantısı kullanmaz; reklam, takip ya da çevrimiçi hesap içermez. İlerlemeniz yalnızca kendi bilgisayarınızda, ~/.voidshot_save.json dosyasında tutulur. Dilediğinizde silebilirsiniz.',
            'İçerik: Ses efektleri ve grafikler kodda üretilir. Dışarıdan gelen tek dosyalar fontlardır: Fira Sans (SIL Open Font License 1.1). Tam metin: tasarim/fonts/OFL.txt',
            'Kütüphaneler: pygame (GNU LGPL-2.1), numpy (BSD 3-Clause).',
            'Oyun "olduğu gibi" sunulur; herhangi bir garanti verilmez.',
            '© 2026 Emre Kebabcı. Tüm hakları saklıdır.',
        ],
    },
    'en': {
        'licTitle': 'License', 'licClose': 'Close',
        'lic': [
            'Void Shot is free. You may play it, copy it and share it with friends. Selling the game and publishing modified versions under the name "Void Shot" is prohibited.',
            'Privacy: This game does not collect your data. It uses no internet connection and contains no ads, tracking or online accounts. Your progress is stored only on your computer, in ~/.voidshot_save.json. You can delete it at any time.',
            'Content: Sound effects and graphics are generated by the code. The only external files are fonts: Fira Sans (SIL Open Font License 1.1). Full text: tasarim/fonts/OFL.txt',
            'Libraries: pygame (GNU LGPL-2.1), numpy (BSD 3-Clause).',
            'The game is provided "as is", without any warranty.',
            '© 2026 Emre Kebabcı. All rights reserved.',
        ],
    },
}
for _lang in TEXT:
    TEXT[_lang].update(TEXT_LIC[_lang])

LANG_NAMES = {'tr': 'Türkçe', 'en': 'English'}
