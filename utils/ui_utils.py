import pygame


def draw_svg_button(surface, rect, text, font_size, clicked):
    img = pygame.image.load(
        "assets/menu/button/button_clicked.svg" if clicked else "assets/menu/button/button_normal.svg"
    ).convert_alpha()
    img = pygame.transform.smoothscale(img, (rect.width, rect.height))
    surface.blit(img, rect)
    font = pygame.font.Font("assets/fonts/VCR_OSD_MONO_1.001.ttf", font_size)
    text_surf = font.render(text, True, (255, 255, 255))
    text_rect = text_surf.get_rect(center=rect.center)
    surface.blit(text_surf, text_rect)


def vertical_buttons_layout(surface, button_defs, spacing=40, top=None):
    """Rozmieszcza przyciski pionowo na środku ekranu.
    button_defs: lista słowników z kluczami: 'text', 'font_size', 'clicked'
    Zwraca listę rectów przycisków (do obsługi kolizji).
    """
    w, h = surface.get_size()
    button_height = []
    button_imgs = []

    for btn in button_defs:
        font = pygame.font.Font(
            "assets/fonts/VCR_OSD_MONO_1.001.ttf", btn['font_size'])
        img = pygame.image.load(
            "assets/menu/button/button_normal.svg").convert_alpha()
        button_imgs.append((img, font, btn['text']))
        button_height.append(img.get_height())
    total_height = sum(button_height) + spacing * (len(button_defs) - 1)
    if top is not None:
        start_y = top
    else:
        start_y = (h - total_height) // 2
    rects = []
    y = start_y

    for i, btn in enumerate(button_defs):
        img = pygame.image.load(
            "assets/menu/button/button_clicked.svg" if btn['clicked'] else "assets/menu/button/button_normal.svg").convert_alpha()
        font = pygame.font.Font(
            "assets/fonts/VCR_OSD_MONO_1.001.ttf", btn['font_size'])
        rect = img.get_rect(center=(w // 2, y + img.get_height() // 2))
        surface.blit(img, rect)
        text_surf = font.render(btn['text'], True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=rect.center)
        surface.blit(text_surf, text_rect)
        rects.append(rect)
        y += img.get_height() + spacing
    return rects

def fade(screen, draw_func, direction="out", speed=15):
    overlay = pygame.Surface(screen.get_size())
    overlay.fill((0, 0, 0))
    for alpha in (range(0, 256, speed) if direction == "out" else range(255, -1, -speed)):
        draw_func()
        overlay.set_alpha(alpha)
        screen.blit(overlay, (0, 0))
        pygame.display.flip()
        pygame.time.delay(10)