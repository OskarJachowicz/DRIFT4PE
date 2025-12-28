import pygame
import glob
from .player_score import player_result_screen
from .score_table import score_table


def result_screen(screen, player_place=1, player_time="1:23.45", background_frames=None, race_results=None):
    """
    Główny ekran wyników - koordynuje przejścia między ekranami.

    Args:
        screen: powierzchnia pygame
        player_place: miejsce gracza w rankingu
        player_time: czas przejazdu gracza
        background_frames: klatki animacji tła
        race_results: pełne wyniki wyścigu

    Returns:
        string: rezultat ("quit" lub inny)
    """

    # Jeśli nie przekazano background_frames, załaduj je lokalnie
    if background_frames is None:
        frame_paths = sorted(
            glob.glob("assets/menu/backgroundFrames/frame_*.png"))
        background_frames = [pygame.image.load(
            path).convert() for path in frame_paths]

    # 1. Pokaż wynik gracza
    result = player_result_screen(
        screen, player_place, player_time, background_frames)

    if result == "quit":
        return "quit"

    # 2. Pokaż tabelę wyników
    if result == "score_table":
        result = score_table(screen, background_frames, race_results)
        return result

    return result


# test
"""if __name__ == "__main__":
    import sys
    import os
    
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    sys.path.insert(0, project_root)
    
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Test Result Screen")
    
    # Test sekwencji ekranów
    result_screen(screen, player_place=3, player_time="1:27.89")
    
    pygame.quit()"""
