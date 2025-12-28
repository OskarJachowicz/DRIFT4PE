#!/usr/bin/env python3
"""
Skrypt uruchamiający menu serwera gry Drift4PE.
"""

import os
import sys
import logging

# Dodajemy katalog główny projektu do ścieżki Pythona
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

# Konfiguracja logowania
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s.%(msecs)03d %(levelname)s %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

if __name__ == "__main__":
    try:
        # Informacja o uruchomieniu
        logging.info("Starting Drift4PE server menu...")

        # ZMIANA: Uruchom menu zamiast bezpośrednio serwer
        from server.main_menu import main_menu
        import pygame

        pygame.init()
        screen = pygame.display.set_mode(
            (1920, 1080), pygame.FULLSCREEN | pygame.NOFRAME)
        pygame.display.set_caption("Drift4PE Server Menu")
        main_menu(screen)

    except ImportError as e:
        logging.error(f"Import error: {e}")
        logging.error(
            "Make sure the server directory contains all required files.")
        sys.exit(1)
    except Exception as e:
        logging.exception(f"Menu error: {e}")
        sys.exit(1)
    finally:
        pygame.quit()
        logging.info("Menu closed")
