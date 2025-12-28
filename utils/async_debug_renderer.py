"""
Asynchroniczny renderer debug - renderuje overlay w osobnym wątku
żeby nie obciążać głównej pętli gry.
"""

import pygame
import threading
import logging
import time
import os
from typing import List, Optional
from . import config
from .server_view_debug import DebugRenderer

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class AsyncDebugRenderer:
    """Asynchroniczny renderer debug z cache'owaniem i optymalizacjami."""

    def __init__(self, target_fps: int = 30):
        """
        Inicjalizuje asynchroniczny renderer.

        Args:
            target_fps: Docelowe FPS dla debug renderingu (niższe = mniejsze obciążenie)
        """
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps

        # Główny renderer debug
        self.debug_renderer = DebugRenderer()

        # Threading
        self.render_thread = None
        self.stop_event = threading.Event()
        self.running = False

        # Cache dla renderowanej maski barier
        self.barrier_cache_surface = None
        self.barrier_cache_valid = False

        # NOWE: Cache dla maski mety
        self.meta_cache_surface = None
        self.meta_cache_valid = False

        self.cache_scale_x = 0
        self.cache_scale_y = 0

        # Dane do renderowania
        self.current_players = []
        self.current_surface = None
        self.current_scale_x = 1.0
        self.current_scale_y = 1.0

        # Mutex dla bezpieczeństwa wątków
        self.data_lock = threading.Lock()

        # Statystyki wydajności
        self.debug_fps = 0
        self.last_render_time = 0
        self.render_count = 0

        # Czcionka dla renderowania tekstu
        try:
            font_path = os.path.join(
                PROJECT_ROOT, "assets/fonts/VCR_OSD_MONO_1.001.ttf")
            self.font = pygame.font.Font(font_path, 24)
            logging.info(
                "✅ Successfully loaded VCR OSD Mono font for AsyncDebugRenderer.")
        except Exception as e:
            logging.error(
                f"❌ Failed to load VCR OSD Mono font: {e}. Using fallback.")
            self.font = pygame.font.Font(None, 24)

    def set_mask_system(self, mask_system):
        """Ustawia referencję do systemu masek."""
        self.debug_renderer.set_mask_system(mask_system)
        # Invaliduj cache gdy system się zmienia
        self.barrier_cache_valid = False
        self.meta_cache_valid = False  # NOWE: Invaliduj też cache mety

    def start_async_rendering(self):
        """Uruchamia asynchroniczne renderowanie debug."""
        if self.running:
            return

        self.running = True
        self.stop_event.clear()
        self.render_thread = threading.Thread(
            target=self._render_loop, daemon=True)
        self.render_thread.start()
        # ZMIANA: Usuń print() - tylko logging
        logging.info(
            f"🔧 [ASYNC DEBUG] Uruchomiono async rendering @ {self.target_fps} FPS")

    def stop_async_rendering(self):
        """Zatrzymuje asynchroniczne renderowanie."""
        if not self.running:
            return

        self.running = False
        self.stop_event.set()

        if self.render_thread and self.render_thread.is_alive():
            self.render_thread.join(timeout=1.0)

        # ZMIANA: Usuń print() - tylko logging
        logging.info("🔧 [ASYNC DEBUG] Zatrzymano async rendering")

    def update_render_data(self, surface: pygame.Surface, players: List,
                           scale_x: float, scale_y: float):
        """
        Aktualizuje dane do renderowania (wywoływane z głównego wątku).

        Args:
            surface: Powierzchnia do renderowania
            players: Lista graczy
            scale_x, scale_y: Współczynniki skalowania
        """
        with self.data_lock:
            self.current_surface = surface
            self.current_players = players.copy() if players else []
            self.current_scale_x = scale_x
            self.current_scale_y = scale_y

            # Sprawdź czy cache masek jest nadal ważny
            if (self.cache_scale_x != scale_x or
                self.cache_scale_y != scale_y or
                    not self.barrier_cache_valid):
                self.barrier_cache_valid = False
                self.meta_cache_valid = False  # NOWE: Invaliduj też metę

    def render_debug_overlay(self, surface: pygame.Surface, players: List,
                             track_surface_original: Optional[pygame.Surface] = None,
                             scale_x: float = 1.0, scale_y: float = 1.0):
        """
        Główna metoda renderowania debug (wywoływana z głównego wątku).
        Renderuje tylko szybkie elementy, maski są renderowane asynchronicznie.
        """
        if not config.DEBUG_RENDER_ENABLED:
            return

        # Aktualizuj dane dla async renderingu
        self.update_render_data(surface, players, scale_x, scale_y)

        # Renderuj szybkie elementy bezpośrednio
        self._render_fast_elements(surface, players, scale_x, scale_y)

        # Nałóż cache masek jeśli dostępny
        self._overlay_cached_meta(surface)  # NOWE: Nałóż cache mety

        # Dodano rysowanie prostokątnego obszaru mety w asynchronicznym rendererze
        if config.DEBUG_RENDER_ENABLED:
            # Rysowanie prostokątnego obszaru mety
            finish_rect = pygame.Rect(
                config.FINISH_LINE_RECT['x_min'] * scale_x,
                config.FINISH_LINE_RECT['y_min'] * scale_y,
                (config.FINISH_LINE_RECT['x_max'] -
                 config.FINISH_LINE_RECT['x_min']) * scale_x,
                (config.FINISH_LINE_RECT['y_max'] -
                 config.FINISH_LINE_RECT['y_min']) * scale_y
            )
            pygame.draw.rect(surface, config.DEBUG_COLOR_FINISH_LINE,
                             finish_rect, 2)  # Grubość linii = 2

    def _render_fast_elements(self, surface: pygame.Surface, players: List,
                              scale_x: float, scale_y: float):
        """Renderuje szybkie elementy debug (bezpośrednio w głównym wątku)."""
        self.debug_renderer.scale_x = scale_x
        self.debug_renderer.scale_y = scale_y

        # Pozycje startowe - szybkie
        if config.DEBUG_RENDER_POSITIONS:
            self.debug_renderer.draw_start_positions(surface)

        # Ruch graczy - szybkie
        if config.DEBUG_RENDER_MOVEMENT:
            for player in players:
                self.debug_renderer.draw_player_movement(surface, player)

    def _render_loop(self):
        """Główna pętla renderowania w osobnym wątku."""
        last_time = time.time()

        while self.running and not self.stop_event.is_set():
            start_time = time.time()

            # Renderuj kosztowne elementy
            self._render_expensive_elements()

            # Aktualizuj statystyki
            self.render_count += 1
            if start_time - last_time >= 1.0:
                self.debug_fps = self.render_count
                self.render_count = 0
                last_time = start_time

            # Ograniczenie FPS
            elapsed = time.time() - start_time
            sleep_time = max(0, self.frame_time - elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)

    def _render_expensive_elements(self):
        """Renderuje kosztowne elementy w tle."""
        with self.data_lock:
            if not self.current_surface or not self.debug_renderer.mask_system:
                return

            surface_size = (self.current_surface.get_width(),
                            self.current_surface.get_height())
            scale_x = self.current_scale_x
            scale_y = self.current_scale_y

        # Sprawdź czy cache barier jest ważny
        if (config.DEBUG_RENDER_BARRIERS and (
            not self.barrier_cache_valid or
            self.cache_scale_x != scale_x or
            self.cache_scale_y != scale_y or
            not self.barrier_cache_surface or
                self.barrier_cache_surface.get_size() != surface_size)):

            self._rebuild_barrier_cache(surface_size, scale_x, scale_y)

        # NOWE: Sprawdź czy cache mety jest ważny
        if (self.debug_renderer.mask_system and
            hasattr(self.debug_renderer.mask_system, 'meta_mask') and
            self.debug_renderer.mask_system.meta_mask and (
                not self.meta_cache_valid or
                self.cache_scale_x != scale_x or
                self.cache_scale_y != scale_y or
                not self.meta_cache_surface or
                self.meta_cache_surface.get_size() != surface_size)):

            self._rebuild_meta_cache(surface_size, scale_x, scale_y)

    def _rebuild_barrier_cache(self, surface_size: tuple, scale_x: float, scale_y: float):
        """Przebudowuje cache masek barier."""
        try:
            # Stwórz nową powierzchnię cache
            cache_surface = pygame.Surface(surface_size, pygame.SRCALPHA)
            cache_surface.fill((0, 0, 0, 0))  # Przezroczyste tło

            # Renderuj maski na cache
            self.debug_renderer.scale_x = scale_x
            self.debug_renderer.scale_y = scale_y
            self.debug_renderer._draw_barriers_from_mask(cache_surface)

            # Atomowe przypisanie cache
            self.barrier_cache_surface = cache_surface
            self.cache_scale_x = scale_x
            self.cache_scale_y = scale_y
            self.barrier_cache_valid = True

            self.last_render_time = time.time()

        except Exception as e:
            # ZMIANA: Usuń print() - tylko logging
            logging.error(f"❌ [ASYNC DEBUG] Błąd przy budowaniu cache: {e}")
            self.barrier_cache_valid = False

    def _rebuild_meta_cache(self, surface_size: tuple, scale_x: float, scale_y: float):
        """NOWE: Przebudowuje cache maski mety."""
        try:
            # Stwórz nową powierzchnię cache dla mety
            cache_surface = pygame.Surface(surface_size, pygame.SRCALPHA)
            cache_surface.fill((0, 0, 0, 0))  # Przezroczyste tło

            # Renderuj maskę mety na cache
            self.debug_renderer.scale_x = scale_x
            self.debug_renderer.scale_y = scale_y
            self.debug_renderer._draw_meta_from_mask(cache_surface)

            # Atomowe przypisanie cache
            self.meta_cache_surface = cache_surface
            self.meta_cache_valid = True

        except Exception as e:
            # ZMIANA: Usuń print() - tylko logging
            logging.error(
                f"❌ [ASYNC DEBUG] Błąd przy budowaniu cache mety: {e}")
            self.meta_cache_valid = False

    def _overlay_cached_barriers(self, surface: pygame.Surface):
        """Nakłada cache masek barier na powierzchnię główną."""
        if (self.barrier_cache_valid and
            self.barrier_cache_surface and
                surface.get_size() == self.barrier_cache_surface.get_size()):

            # Bardzo szybkie blitowanie z cache
            surface.blit(self.barrier_cache_surface, (0, 0))

    def _overlay_cached_meta(self, surface: pygame.Surface):
        """NOWE: Nakłada cache maski mety na powierzchnię główną."""
        if (self.meta_cache_valid and
            self.meta_cache_surface and
                surface.get_size() == self.meta_cache_surface.get_size()):

            # Bardzo szybkie blitowanie z cache
            surface.blit(self.meta_cache_surface, (0, 0))

    def get_debug_stats(self) -> dict:
        """Zwraca ranking graczy."""
        ranking = [player.name for player in self.current_players]
        return {
            'ranking': ranking,
            'async_running': self.running
        }

    def invalidate_cache(self):
        """Wymusza przebudowanie cache (np. po zmianie konfiguracji)."""
        self.barrier_cache_valid = False
        self.meta_cache_valid = False  # NOWE: Invaliduj też cache mety

    def __del__(self):
        """Cleanup przy usuwaniu obiektu."""
        self.stop_async_rendering()
