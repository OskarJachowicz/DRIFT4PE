from utils.ui_utils import vertical_buttons_layout, draw_svg_button, fade
from client.scenes.obligatory_help_screen import obligatory_help_screen
from client.scenes.help_screen import help_screen
import pygame
import glob
import os
import sys

# Dodaj ścieżkę do głównego katalogu
project_root = os.path.abspath(os.path.join(
    os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)


def main_menu(screen, server_discovery=None, launch_client=None):
    CLICKED_DURATION = 300  # ms
    FONT_SIZE = 80
    LOGO_TOP_MARGIN = 60
    BUTTONS_TOP_MARGIN = 60
    BACKGROUND_ANIMATION_SLOWDOWN = 1.5  # ile razy dłużej wyświetlać jedną klatkę

    buttons = [
        {'text': "START", 'font_size': FONT_SIZE,
            'clicked': False, 'click_time': 0},
        {'text': "POMOC", 'font_size': FONT_SIZE,
            'clicked': False, 'click_time': 0},
        {'text': "EXIT", 'font_size': FONT_SIZE,
            'clicked': False, 'click_time': 0},
    ]

    frame_paths = sorted(glob.glob("assets/menu/backgroundFrames/frame_*.png"))
    first_bg = pygame.image.load(frame_paths[0]).convert()
    bg = pygame.transform.smoothscale(first_bg, screen.get_size())
    logo_img = pygame.image.load("assets/menu/logo.svg").convert_alpha()
    w, _ = screen.get_size()
    logo_rect = logo_img.get_rect(midtop=(w // 2, LOGO_TOP_MARGIN))
    buttons_top = logo_rect.bottom + BUTTONS_TOP_MARGIN
    rects = vertical_buttons_layout(
        screen, buttons, spacing=40, top=buttons_top)

    # Wyświetl statyczną pierwszą klatkę i przyciski (bez animacji)
    screen.blit(bg, (0, 0))
    screen.blit(logo_img, logo_rect)
    for btn, rect in zip(buttons, rects):
        draw_svg_button(
            screen, rect, btn['text'], btn['font_size'], btn['clicked'])
    pygame.display.flip()

    # Teraz wczytujemy resztę klatek (może chwilę potrwać)
    background_frames = [pygame.image.load(
        path).convert() for path in frame_paths]
    frame_count = len(background_frames)
    frame_idx = 0
    frame_hold = 0

    running = True
    while running:
        bg = pygame.transform.smoothscale(
            background_frames[frame_idx], screen.get_size())
        screen.blit(bg, (0, 0))
        frame_hold += 1
        if frame_hold >= BACKGROUND_ANIMATION_SLOWDOWN:
            frame_hold = 0
            frame_idx = (frame_idx + 1) % frame_count

        w, _ = screen.get_size()
        logo_rect = logo_img.get_rect(midtop=(w // 2, LOGO_TOP_MARGIN))
        screen.blit(logo_img, logo_rect)
        buttons_top = logo_rect.bottom + BUTTONS_TOP_MARGIN
        rects = vertical_buttons_layout(
            screen, buttons, spacing=40, top=buttons_top)

        for btn, rect in zip(buttons, rects):
            draw_svg_button(
                screen, rect, btn['text'], btn['font_size'], btn['clicked'])

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    for i, rect in enumerate(rects):
                        if rect.collidepoint(event.pos):
                            buttons[i]['clicked'] = True
                            buttons[i]['click_time'] = pygame.time.get_ticks()

        for i, btn in enumerate(buttons):
            if btn['clicked']:
                mouse_pressed = pygame.mouse.get_pressed()
                elapsed = pygame.time.get_ticks() - btn['click_time']
                if btn['text'] == "EXIT" and elapsed > CLICKED_DURATION // 2:
                    running = False
                elif btn['text'] == "POMOC" and elapsed > CLICKED_DURATION // 2:
                    def draw_all():
                        screen.blit(bg, (0, 0))
                        screen.blit(logo_img, logo_rect)
                        for b, r in zip(buttons, rects):
                            draw_svg_button(
                                screen, r, b['text'], b['font_size'], b['clicked'])
                    fade(screen, draw_all, "out", speed=15)
                    help_screen(screen, background_frames)
                    fade(screen, draw_all, "in", speed=15)
                    frame_hold = 0
                    frame_idx = 0
                    buttons[i]['clicked'] = False

                elif btn['text'] == "START" and elapsed > CLICKED_DURATION // 2:
                    def draw_all():
                        screen.blit(bg, (0, 0))
                        screen.blit(logo_img, logo_rect)
                        for b, r in zip(buttons, rects):
                            draw_svg_button(
                                screen, r, b['text'], b['font_size'], b['clicked'])
                    fade(screen, draw_all, "out", speed=15)

                    # ZMIANA: Przekaż background_frames do obligatory_help_screen
                    obligatory_help_screen(
                        screen, background_frames, server_discovery, launch_client)

                    fade(screen, draw_all, "in", speed=15)
                    frame_hold = 0
                    frame_idx = 0
                    buttons[i]['clicked'] = False
                elif not mouse_pressed[0]:
                    if elapsed > CLICKED_DURATION:
                        buttons[i]['clicked'] = False

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode(
        (1920, 1080), pygame.FULLSCREEN | pygame.NOFRAME)
    main_menu(screen)
    pygame.quit()
