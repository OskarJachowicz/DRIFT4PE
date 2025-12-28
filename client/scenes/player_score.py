import pygame
import glob
import os
import logging


def player_result_screen(screen, player_place=1, player_time="1:23.45", background_frames=None):
    """Individual player result screen."""

    # Loading resources
    try:
        base_dir = os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))))

        # Fonts
        font_path = os.path.join(
            base_dir, "assets/fonts/VCR_OSD_MONO_1.001.ttf")
        if os.path.exists(font_path):
            font_large = pygame.font.Font(font_path, 80)
            font_medium = pygame.font.Font(font_path, 48)
            font_small = pygame.font.Font(font_path, 32)
        else:
            font_large = pygame.font.Font(None, 80)
            font_medium = pygame.font.Font(None, 48)
            font_small = pygame.font.Font(None, 32)

        # Title
        title_path = os.path.join(
            base_dir, "assets/menu/ukonczyles_wyscig_text.png")
        if os.path.exists(title_path):
            title_img = pygame.image.load(title_path).convert_alpha()
        else:
            # Fallback text
            title_img = font_large.render(
                "RACE COMPLETED!", True, (255, 255, 255))

    except Exception as e:
        logging.warning(f"Error loading resources: {e}")
        font_large = pygame.font.Font(None, 80)
        font_medium = pygame.font.Font(None, 48)
        font_small = pygame.font.Font(None, 32)
        title_img = font_large.render("RACE COMPLETED!", True, (255, 255, 255))

    # Background animation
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

    running = True
    show_continue_timer = 0
    continue_delay = 3.0  # 3 seconds auto-transition

    clock = pygame.time.Clock()

    while running:
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                    return "score_table"
                elif event.key == pygame.K_ESCAPE:
                    return "quit"
            elif event.type == pygame.MOUSEBUTTONDOWN:
                return "score_table"

        # Background animation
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

        # Background for entire screen
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        screen.blit(overlay, (0, 0))

        # Title
        title_rect = title_img.get_rect(center=(w // 2, h // 6))
        screen.blit(title_img, title_rect)

        # Your place
        place_text = "YOUR PLACE:"
        place_surface = font_medium.render(place_text, True, (255, 255, 255))
        place_rect = place_surface.get_rect(center=(w // 2, h // 2.5))
        screen.blit(place_surface, place_rect)

        # Place number (large, colored)
        if player_place == 1:
            place_color = (255, 215, 0)  # Gold
            medal = "1st"
        elif player_place == 2:
            place_color = (192, 192, 192)  # Silver
            medal = "2nd"
        elif player_place == 3:
            place_color = (205, 127, 50)  # Bronze
            medal = "3rd"
        else:
            place_color = (255, 255, 255)  # White
            medal = f"{player_place}th"

        place_number = medal
        number_surface = font_large.render(place_number, True, place_color)
        number_rect = number_surface.get_rect(center=(w // 2, h // 2))
        screen.blit(number_surface, number_rect)

        # Your time
        time_text = f"YOUR TIME: {player_time}"
        time_surface = font_medium.render(time_text, True, (255, 255, 255))
        time_rect = time_surface.get_rect(center=(w // 2, h // 1.6))
        screen.blit(time_surface, time_rect)

        # Instructions and timer
        show_continue_timer += clock.get_time() / 1000.0
        if show_continue_timer >= continue_delay:
            return "score_table"

        remaining = continue_delay - show_continue_timer
        instruction = f"Press SPACE or wait {remaining:.1f}s"
        instruction_surface = font_small.render(
            instruction, True, (200, 200, 200))
        instruction_rect = instruction_surface.get_rect(
            center=(w // 2, h - 100))
        screen.blit(instruction_surface, instruction_rect)

        pygame.display.flip()
        clock.tick(60)

    return "score_table"
