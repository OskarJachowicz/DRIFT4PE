import pygame
import glob
import os
import time
import logging
import sys
import subprocess
from server.help_screen import help_screen
from server.server_specs_screen import login_screen
from utils.ui_utils import vertical_buttons_layout, draw_svg_button, fade

# NOWE: Dodaj import ścieżki projektu
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# NOWE: Konfiguracja logowania dla menu


def setup_menu_logging():
    """Konfiguruje logowanie menu do plików."""
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    logs_dir = os.path.join(BASE_DIR, "logs")
    os.makedirs(logs_dir, exist_ok=True)

    # Unikatowa nazwa pliku z timestampem
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    log_filename = os.path.join(logs_dir, f"menu_{timestamp}.log")

    # Konfiguracja formattera
    formatter = logging.Formatter(
        '%(asctime)s.%(msecs)03d %(levelname)s [%(filename)s:%(lineno)d] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler do pliku
    file_handler = logging.FileHandler(log_filename, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    # Handler do konsoli (tylko ERROR)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.ERROR)
    console_handler.setFormatter(formatter)

    # Konfiguracja root loggera
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    logging.info(f"🎮 MENU: Logowanie uruchomione - plik: {log_filename}")
    return log_filename


def main_menu(screen):
    # Uruchom logowanie
    menu_log_file = setup_menu_logging()
    logging.info("🎮 MENU: Starting main menu")

    CLICKED_DURATION = 300  # ms
    FONT_SIZE = 80
    LOGO_TOP_MARGIN = 40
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
    logo_img = pygame.image.load("assets/menu/logo_server.svg").convert_alpha()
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
                logging.info("🚪 User closed main menu")
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    for i, rect in enumerate(rects):
                        if rect.collidepoint(event.pos):
                            logging.info(
                                f"🖱️ Button clicked: {buttons[i]['text']}")
                            buttons[i]['clicked'] = True
                            buttons[i]['click_time'] = pygame.time.get_ticks()

        for i, btn in enumerate(buttons):
            if btn['clicked']:
                mouse_pressed = pygame.mouse.get_pressed()
                elapsed = pygame.time.get_ticks() - btn['click_time']

                if btn['text'] == "EXIT" and elapsed > CLICKED_DURATION // 2:
                    logging.info("🚪 Exit button activated")
                    running = False

                elif btn['text'] == "POMOC" and elapsed > CLICKED_DURATION // 2:
                    logging.info("❓ Help button activated")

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
                    logging.info("🚀 Start button activated")

                    def draw_all():
                        screen.blit(bg, (0, 0))
                        screen.blit(logo_img, logo_rect)
                        for b, r in zip(buttons, rects):
                            draw_svg_button(
                                # Fade out menu
                                screen, r, b['text'], b['font_size'], b['clicked'])
                    fade(screen, draw_all, "out", speed=15)

                    try:
                        # Przejście do ekranu specyfikacji serwera
                        result = login_screen(screen)

                        if isinstance(result, tuple) and len(result) == 2:
                            # Nowy format: (action, config)
                            action, server_config = result

                            if action == "server_loading":
                                # Uruchom serwer z konfiguracją
                                logging.info(
                                    f"🚀 Starting server with config: {server_config}")

                                # Importuj loading screen
                                from server.server_loading_screen import show_server_loading_screen_with_config
                                from server.server_launcher import ServerLauncher

                                # Uruchom loading screen z konfiguracją serwera
                                launcher = ServerLauncher()
                                success = show_server_loading_screen_with_config(
                                    screen, background_frames, launcher, server_config)

                                if success:
                                    logging.info(
                                        "✅ Server started successfully - menu will close")
                                    running = False
                                else:
                                    logging.error(
                                        "❌ Server failed to start - returning to menu")
                                    fade(screen, draw_all, "in", speed=15)
                                    buttons[i]['clicked'] = False
                            elif action == "main_menu":
                                # Powrót do menu głównego
                                logging.info(
                                    "🔙 Returning to main menu from server specs screen")
                                fade(screen, draw_all, "in", speed=15)
                                buttons[i]['clicked'] = False
                        elif isinstance(result, tuple) and len(result) == 3:
                            # Stary format: (action, login_text, haslo_text)
                            action, login_text, haslo_text = result
                            if action == "main_menu":
                                logging.info(
                                    "🔙 Returning to main menu from server specs screen (old format)")
                                fade(screen, draw_all, "in", speed=15)
                                buttons[i]['clicked'] = False
                            else:
                                logging.info(
                                    "✅ Server started (old format) - menu will close")
                                running = False
                        else:
                            # Nieznany format
                            logging.error(f"❌ Unknown result format: {result}")
                            fade(screen, draw_all, "in", speed=15)
                            buttons[i]['clicked'] = False

                    except ImportError as e:
                        logging.error(f"❌ Import error: {e}")
                        fade(screen, draw_all, "in", speed=15)
                        buttons[i]['clicked'] = False

                    except Exception as e:
                        logging.error(f"❌ Unexpected error: {e}")
                        # DODAJ: więcej szczegółów błędu
                        import traceback
                        logging.error(f"❌ Traceback: {traceback.format_exc()}")
                        fade(screen, draw_all, "in", speed=15)
                        buttons[i]['clicked'] = False

                elif not mouse_pressed[0]:
                    if elapsed > CLICKED_DURATION:
                        buttons[i]['clicked'] = False

        pygame.display.flip()

    logging.info("🎮 MENU: Main menu closed")
    logging.info(f"📁 Menu logi zapisane w: {menu_log_file}")
    pygame.quit()


if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode(
        (1920, 1080), pygame.FULLSCREEN | pygame.NOFRAME)
    main_menu(screen)
    pygame.quit()
