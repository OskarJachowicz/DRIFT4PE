import pygame
import glob
from utils.ui_utils import draw_svg_button, vertical_buttons_layout, fade


def help_screen(screen, background_frames=None):
    FONT_SIZE = 80
    BACKGROUND_ANIMATION_SLOWDOWN = 1.5
    BUTTONS_TOP_MARGIN = 60

    buttons = [
        {'text': "BACK", 'font_size': FONT_SIZE,
            'clicked': False, 'click_time': 0},
    ]

    # Załadowanie board.png zamiast help_instruction.png
    board_img = pygame.image.load("assets/menu/framesets/board.png").convert_alpha()
    # Możliwość zmiany rozmiaru board
    orig_size = board_img.get_size()
    scale_factor = 0.5
    new_size = (int(orig_size[0] * scale_factor), int(orig_size[1] * scale_factor))
    board_img = pygame.transform.smoothscale(board_img, new_size)
    board_rect = board_img.get_rect(center=(screen.get_width() // 2, screen.get_height() // 2.6))

    # Tekst do wyświetlenia na board
    font_title = pygame.font.Font("assets/fonts/VCR_OSD_MONO_1.001.ttf", 80)  # WIĘKSZA CZCIONKA DLA TYTUŁU
    font_text = pygame.font.Font("assets/fonts/VCR_OSD_MONO_1.001.ttf", 40)   # MNIEJSZA DLA RESZTY
    
    help_text = [
        "INSTRUKCJE SERWERA:",
        "",
        "1. URUCHOM SERWER PRZED KLIENTAMI",
        "2. MONITORUJ POLACZENIA GRACZY",
        "3. ZARZADZAJ SESJA WYSCIGU",
        "4. SPRAWDZAJ LOGI SERWERA",
        "",
        "KLAWISZE:",
        "D - URUCHOM NAKLADKE DEBUG"
    ]

    # Jeśli przekazano background_frames, użyj ich, jeśli nie - załaduj lokalnie
    if background_frames is None:
        frame_paths = sorted(
            glob.glob("assets/menu/backgroundFrames/frame_*.png"))
        background_frames = [pygame.image.load(
            path).convert() for path in frame_paths]
    frame_count = len(background_frames)
    frame_idx = 0
    frame_hold = 0

    running = True
    fade_out_requested = False
    last_bg = None
    last_rects = None
    last_buttons = None
    
    while running:
        bg = pygame.transform.smoothscale(
            background_frames[frame_idx], screen.get_size())
        screen.blit(bg, (0, 0))
        last_bg = bg.copy()
        frame_hold += 1
        if frame_hold >= BACKGROUND_ANIMATION_SLOWDOWN:
            frame_hold = 0
            frame_idx = (frame_idx + 1) % frame_count

        # Wyświetlanie board
        screen.blit(board_img, board_rect)

        # Wyświetlanie tekstu na board
        text_start_y = board_rect.top + 80
        line_height = 48
        for i, line in enumerate(help_text):
            if line:  # Pomijaj puste linie w renderowaniu
                # UŻYJ WIĘKSZEJ CZCIONKI DLA TYTUŁU
                if i == 0:  # Pierwszy wiersz to tytuł
                    text_surface = font_title.render(line, True, (255, 255, 255))
                else:
                    text_surface = font_text.render(line, True, (255, 255, 255))
                    
                text_rect = text_surface.get_rect(center=(board_rect.centerx, text_start_y + i * line_height))
                screen.blit(text_surface, text_rect)

        rects = vertical_buttons_layout(
            screen, buttons, spacing=40, top=board_rect.bottom + BUTTONS_TOP_MARGIN)
        last_rects = rects
        last_buttons = [b.copy() for b in buttons]
        for btn, rect in zip(buttons, rects):
            draw_svg_button(
                screen, rect, btn['text'], btn['font_size'], btn['clicked'])

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    fade_out_requested = True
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
                if elapsed > 150:
                    fade_out_requested = True
                elif not mouse_pressed[0]:
                    if elapsed > 300:
                        buttons[i]['clicked'] = False

        pygame.display.flip()

        if fade_out_requested:
            def draw_fade():
                screen.blit(last_bg, (0, 0))
                screen.blit(board_img, board_rect)
                for i, line in enumerate(help_text):
                    if line:
                        if i == 0:
                            text_surface = font_title.render(line, True, (255, 255, 255))
                        else:
                            text_surface = font_text.render(line, True, (255, 255, 255))
                        text_rect = text_surface.get_rect(center=(board_rect.centerx, board_rect.top + 80 + i * 48))
                        screen.blit(text_surface, text_rect)
                for b, r in zip(last_buttons, last_rects):
                    draw_svg_button(screen, r, b['text'], b['font_size'], b['clicked'])
            
            fade(screen, draw_fade, "out")
            break
