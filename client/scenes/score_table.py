import pygame
import glob
import os
import logging


def score_table(screen, background_frames=None, race_results=None):
    """Score table screen showing all players' results."""

    # Loading fonts
    try:
        base_dir = os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))))

        font_path = os.path.join(
            base_dir, "assets/fonts/VCR_OSD_MONO_1.001.ttf")

        if os.path.exists(font_path):
            font_large = pygame.font.Font(font_path, 64)
            font_medium = pygame.font.Font(font_path, 40)
            font_small = pygame.font.Font(font_path, 32)
        else:
            font_large = pygame.font.Font(None, 64)
            font_medium = pygame.font.Font(None, 40)
            font_small = pygame.font.Font(None, 32)

    except Exception as e:
        logging.warning(f"Error loading fonts: {e}")
        font_large = pygame.font.Font(None, 64)
        font_medium = pygame.font.Font(None, 40)
        font_small = pygame.font.Font(None, 32)

    # Animacja tła
    if background_frames is None:
        base_dir = os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))))
        frame_paths = sorted(glob.glob(os.path.join(
            base_dir, "assets/menu/backgroundFrames/frame_*.png")))
        background_frames = [pygame.image.load(
            path).convert() for path in frame_paths]

    frame_count = len(background_frames)
    frame_idx = 0
    frame_hold = 0
    frame_slowdown = 2

    # Sample data if none provided
    if race_results is None:
        race_results = [
            {'player_id': 1, 'position': 1,
                'formatted_time': '1:23.45', 'laps_completed': 3},
            {'player_id': 2, 'position': 2,
                'formatted_time': '1:25.12', 'laps_completed': 3},
            {'player_id': 3, 'position': 3,
                'formatted_time': '1:27.89', 'laps_completed': 3},
            {'player_id': 4, 'position': 4,
                'formatted_time': '1:30.22', 'laps_completed': 2},
        ]

    running = True
    clock = pygame.time.Clock()

    while running:
        # Obsługa eventów - TYLKO ESC do wyjścia
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "main_menu"

        # Animacja tła
        if background_frames:
            bg = pygame.transform.smoothscale(
                background_frames[frame_idx], screen.get_size())
            screen.blit(bg, (0, 0))

            frame_hold += 1
            if frame_hold >= frame_slowdown:
                frame_hold = 0
                frame_idx = (frame_idx + 1) % frame_count
        else:
            screen.fill((20, 20, 40))

        w, h = screen.get_size()

        # Tło dla tabeli
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))

        # Tytuł
        title_text = "FINAL RESULTS"
        title_surface = font_large.render(title_text, True, (255, 255, 255))
        title_rect = title_surface.get_rect(center=(w // 2, 100))
        screen.blit(title_surface, title_rect)

        # Results table
        start_y = 200
        row_height = 60        # Table headers
        headers = ["POS", "NAME", "TIME", "LAPS"]  # ZMIANA: PLAYER -> NAME
        header_x_positions = [w // 6, w // 2.5, w // 1.8, w // 1.3]

        for i, header in enumerate(headers):
            header_surface = font_medium.render(header, True, (255, 255, 0))
            header_rect = header_surface.get_rect(
                center=(header_x_positions[i], start_y))
            screen.blit(header_surface, header_rect)

        # Draw line under headers
        pygame.draw.line(screen, (255, 255, 255),
                         (w // 6 - 50, start_y + 30),
                         (w // 1.2, start_y + 30), 3)

        # Results rows
        for i, result in enumerate(race_results[:8]):  # Show max 8 players
            y_pos = start_y + 60 + (i * row_height)

            # Position color based on rank
            if result['position'] == 1:
                pos_color = (255, 215, 0)  # Gold
            elif result['position'] == 2:
                pos_color = (192, 192, 192)  # Silver
            elif result['position'] == 3:
                pos_color = (205, 127, 50)  # Bronze
            else:
                pos_color = (255, 255, 255)  # White

            # Position
            pos_text = str(result['position'])
            pos_surface = font_medium.render(pos_text, True, pos_color)
            pos_rect = pos_surface.get_rect(
                center=(header_x_positions[0], y_pos))
            # Player name - używaj nickname jeśli dostępny
            screen.blit(pos_surface, pos_rect)
            player_name = result.get(
                'nickname', f"Player {result['player_id']}")
            player_surface = font_medium.render(
                player_name, True, (255, 255, 255))
            player_rect = player_surface.get_rect(
                center=(header_x_positions[1], y_pos))
            screen.blit(player_surface, player_rect)

            # Time
            time_surface = font_medium.render(
                result['formatted_time'], True, (255, 255, 255))
            time_rect = time_surface.get_rect(
                center=(header_x_positions[2], y_pos))
            screen.blit(time_surface, time_rect)

            # Laps
            laps_text = str(result['laps_completed'])
            laps_surface = font_medium.render(laps_text, True, (255, 255, 255))
            laps_rect = laps_surface.get_rect(
                center=(header_x_positions[3], y_pos))
            screen.blit(laps_surface, laps_rect)

        # Instructions - ONLY ESC
        instruction_text = "Press ESC to return to main menu"
        instruction_surface = font_small.render(
            instruction_text, True, (200, 200, 200))
        instruction_rect = instruction_surface.get_rect(
            center=(w // 2, h - 60))
        screen.blit(instruction_surface, instruction_rect)

        pygame.display.flip()
        clock.tick(60)

    return "main_menu"
