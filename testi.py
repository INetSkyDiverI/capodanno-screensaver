"""Scritte di auguri in PNG trasparente, composte con Pango (eseguire su HomeServer)."""
import colorsys
import sys
from pathlib import Path

import cairo
import gi
gi.require_version('Pango', '1.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Pango, PangoCairo

AUGURI = [
    ('Buon Anno!', 'Italiano'), ('Happy New Year!', 'English'), ('¡Feliz Año Nuevo!', 'Español'),
    ('Bonne Année !', 'Français'), ('Frohes neues Jahr!', 'Deutsch'), ('Feliz Ano Novo!', 'Português'),
    ('新年快乐！', '中文'), ('नया साल मुबारक हो!', 'हिन्दी'), ('سنة جديدة سعيدة', 'العربية'),
    ('শুভ নববর্ষ!', 'বাংলা'), ('С Новым годом!', 'Русский'), ('明けましておめでとうございます', '日本語'),
    ('새해 복 많이 받으세요!', '한국어'), ('Mutlu Yıllar!', 'Türkçe'), ('Chúc Mừng Năm Mới!', 'Tiếng Việt'),
    ('Szczęśliwego Nowego Roku!', 'Polski'), ('З Новим роком!', 'Українська'), ('Gelukkig Nieuwjaar!', 'Nederlands'),
    ('Καλή Χρονιά!', 'Ελληνικά'), ('Gott Nytt År!', 'Svenska'), ('سال نو مبارک', 'فارسی'),
    ('สวัสดีปีใหม่!', 'ไทย'), ('Selamat Tahun Baru!', 'Bahasa Indonesia'), ('Heri ya Mwaka Mpya!', 'Kiswahili'),
    ('שנה אזרחית טובה!', 'עברית'), ('La mulți ani!', 'Română'), ('نیا سال مبارک', 'اردو'),
    ('புத்தாண்டு வாழ்த்துக்கள்!', 'தமிழ்'), ('Šťastný nový rok!', 'Čeština'), ('Boldog új évet!', 'Magyar'),
]
EXTRA = [('addio', 'Ciao ciao, 2026', ''), ('grande', 'BUON ANNO!', ''), ('finale', 'Felice 2027 a tutto il mondo!', ''),
         ('firma', 'Auguri da Armando Grossi', ''), ('firma_v', 'Auguri da\nArmando Grossi', '')]


def layout_for(cr, text, size):
    layout = PangoCairo.create_layout(cr)
    font = Pango.FontDescription('Noto Sans Bold')
    font.set_absolute_size(size * Pango.SCALE)
    layout.set_font_description(font)
    layout.set_text(text, -1)
    layout.set_alignment(Pango.Alignment.CENTER)
    return layout


def draw(path, text, lingua, hue, plain=False):
    probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    main, sub = layout_for(probe, text, 150), layout_for(probe, lingua or ' ', 50)
    if main.get_unknown_glyphs_count() or sub.get_unknown_glyphs_count():
        sys.exit('Font mancante per: ' + text)
    (mw, mh), (sw, sh) = main.get_pixel_size(), sub.get_pixel_size()
    pad = 50
    w, h = max(mw, sw) + 2 * pad, mh + (sh if lingua else 0) + 2 * pad
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(surface)
    for layout, lw, top, height, small in ((main, mw, pad, mh, False), (sub, sw, pad + mh, sh, True)):
        if small and not lingua:
            continue
        cr.save()
        cr.translate((w - lw) / 2, top)
        PangoCairo.layout_path(cr, layout)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for width, alpha in (() if plain else ((34, .10), (24, .18), (14, .85))):      # alone scuro, poi bordo
            cr.set_source_rgba(.03, .01, .10, alpha)
            cr.set_line_width(width * (.6 if small else 1))
            cr.stroke_preserve()
        gradient = cairo.LinearGradient(0, height * .15, 0, height * .85)
        gradient.add_color_stop_rgb(0, 1, 1, .96)
        gradient.add_color_stop_rgb(.45, *colorsys.hsv_to_rgb(hue, .35, 1))
        gradient.add_color_stop_rgb(1, *colorsys.hsv_to_rgb(hue, .85, 1))
        cr.set_source(gradient)
        cr.fill()
        cr.restore()
    surface.write_to_png(str(path))


out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for i, (text, lingua) in enumerate(AUGURI):
    draw(out / f'a{i:02d}.png', text, lingua, (.11 + i * .618) % 1)
for name, text, lingua in EXTRA:
    draw(out / f'{name}.png', text, lingua, .12)
for i, (text, lingua) in enumerate(AUGURI):
    draw(out / f'a{i:02d}_m.png', text, lingua, 0, plain=True)
for name, text, lingua in EXTRA:
    draw(out / f'{name}_m.png', text, lingua, 0, plain=True)
print(len(AUGURI), 'lingue')
