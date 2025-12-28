"""
Kompletny moduł do renderowania informacji debug na serwerze.
Używa wyłącznie nowego systemu kolizji masek.
"""

import pygame
import math
import numpy as np  # NOWE: NumPy dla szybszych operacji matematycznych
from typing import List, Optional
from . import config

# Import systemu masek (wymagany)
try:
    from .collision_masks import MaskCollisionSystem
except ImportError:
    print("❌ Błąd: Nie można zaimportować systemu masek - debug view wyłączony")
    MaskCollisionSystem = None


class DebugRenderer:
    """Kompletna klasa do renderowania debug info."""

    def __init__(self, font_size: int = 16):
        """Inicjalizuje renderer debug."""
        pygame.font.init()
        self.font = pygame.font.Font(None, font_size)
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.mask_system = None  # Referencja do systemu masek

    def set_mask_system(self, mask_system):
        """Ustawia referencję do systemu masek dla debug renderingu."""
        self.mask_system = mask_system

    def render_all_debug_info(self, surface: pygame.Surface, players: List, track_surface_original: Optional[pygame.Surface] = None, scale_x: float = 1.0, scale_y: float = 1.0):
        """Renderuje wszystkie informacje debug jeśli są włączone."""
        if not config.DEBUG_RENDER_ENABLED:
            return

        self.scale_x = scale_x
        self.scale_y = scale_y

        # Renderuj granice świata gry
        if config.DEBUG_RENDER_TRACK_BOUNDS:
            self.draw_track_bounds(surface)

        # Renderuj pozycje startowe
        if config.DEBUG_RENDER_POSITIONS:
            self.draw_start_positions(surface)

        for player in players:
            if config.DEBUG_RENDER_MOVEMENT:
                self.draw_player_movement(surface, player)

        # Renderuj bariery toru z systemu masek
        if config.DEBUG_RENDER_BARRIERS and self.mask_system:
            self._draw_barriers_from_mask(surface)

        # Renderuj legendę debug
        self.draw_debug_legend(surface)

        # NOWE: Zapisz informacje o graczach dla legend
        finished_count = sum(
            1 for p in players if getattr(p, 'race_finished', False))
        self._last_players_info = {
            'count': len(players),
            'finished': finished_count,
            'racing': len(players) - finished_count
        }

    def draw_track_bounds(self, surface: pygame.Surface):
        """Rysuje granice świata gry."""
        min_x = int(config.MIN_X * self.scale_x)
        min_y = int(config.MIN_Y * self.scale_y)
        max_x = int(config.MAX_X * self.scale_x)
        max_y = int(config.MAX_Y * self.scale_y)
        pygame.draw.rect(surface, config.DEBUG_COLOR_BOUNDS,
                         (min_x, min_y, max_x - min_x, max_y - min_y), 3)

    def draw_start_positions(self, surface: pygame.Surface):
        """Rysuje pozycje startowe graczy w prostym gridzie."""
        max_players = config.NUM_PLAYERS

        for i in range(max_players):
            player_id = i + 1

            # Prosty grid (odwrócony: gracz 1 najdalej w X)
            col = i // config.START_POS_CARS_PER_ROW
            row = i % config.START_POS_CARS_PER_ROW

            # ODWRÓCONE: gracz 1 ma najwyższą wartość X (najdalej w przód)
            start_x = config.START_POS_BASE_X - col * config.START_POS_SPACING_X
            start_y = config.START_POS_BASE_Y + row * config.START_POS_SPACING_Y

            # Skalowane współrzędne pozycji startowej
            scaled_x = int(start_x * self.scale_x)
            scaled_y = int(start_y * self.scale_y)
            scaled_radius = int(15 * min(self.scale_x, self.scale_y))

            # Rysuj kółko dla pozycji startowej
            pygame.draw.circle(surface, config.DEBUG_COLOR_POSITION,
                               (scaled_x, scaled_y), scaled_radius, 2)

            # Numer pozycji
            text = self.font.render(
                str(player_id), True, config.DEBUG_COLOR_TEXT)
            text_rect = text.get_rect(center=(scaled_x, scaled_y))
            surface.blit(text, text_rect)

    def draw_player_movement(self, surface: pygame.Surface, player):
        """Rysuje kierunek ruchu i prędkość gracza."""
        if abs(player.speed) < 0.1:
            return  # Nie rysuj jeśli gracz się nie porusza

        # Oblicz kierunek ruchu
        theta = math.radians(player.rotation)
        # Długość strzałki proporcjonalna do prędkości
        arrow_length = min(abs(player.speed) * 3, 50)

        end_x = player.x + math.cos(theta) * arrow_length
        end_y = player.y + math.sin(theta) * arrow_length

        # Skalowane współrzędne
        scaled_start_x = int(player.x * self.scale_x)
        scaled_start_y = int(player.y * self.scale_y)
        scaled_end_x = int(end_x * self.scale_x)
        scaled_end_y = int(end_y * self.scale_y)

        # Rysuj strzałkę kierunku
        pygame.draw.line(surface, config.DEBUG_COLOR_MOVEMENT,
                         (scaled_start_x, scaled_start_y), (scaled_end_x, scaled_end_y), 3)

        # Rysuj grotą strzałki
        arrow_size = int(8 * min(self.scale_x, self.scale_y))
        arrow_angle = 0.5  # radiany

        # Lewy róg grota
        left_x = end_x - arrow_size * \
            math.cos(theta - arrow_angle) / min(self.scale_x, self.scale_y)
        left_y = end_y - arrow_size * \
            math.sin(theta - arrow_angle) / min(self.scale_x, self.scale_y)

        # Prawy róg grota
        right_x = end_x - arrow_size * \
            math.cos(theta + arrow_angle) / min(self.scale_x, self.scale_y)
        right_y = end_y - arrow_size * \
            math.sin(theta + arrow_angle) / min(self.scale_x,
                                                self.scale_y)        # Skalowane współrzędne grota
        scaled_left_x = int(left_x * self.scale_x)
        scaled_left_y = int(left_y * self.scale_y)
        scaled_right_x = int(right_x * self.scale_x)
        scaled_right_y = int(right_y * self.scale_y)
        pygame.draw.polygon(surface, config.DEBUG_COLOR_MOVEMENT,
                            [(scaled_end_x, scaled_end_y), (scaled_left_x, scaled_left_y), (scaled_right_x, scaled_right_y)])

        # Pokaż prędkość jako tekst
        speed_text = f"{player.speed:.1f}"
        text = self.font.render(speed_text, True, config.DEBUG_COLOR_TEXT)
        text_offset_x = int((player.x + 25) * self.scale_x)
        text_offset_y = int((player.y - 15) * self.scale_y)
        surface.blit(text, (text_offset_x, text_offset_y))

    def _draw_barriers_from_mask(self, surface: pygame.Surface):
        """Rysuje bariery używając systemu masek."""
        if not self.mask_system or not hasattr(self.mask_system, 'barrier_mask'):
            return

        barrier_mask = self.mask_system.barrier_mask
        if not barrier_mask:
            return

        # Pobierz rozmiary
        mask_width = barrier_mask.get_size()[0]
        mask_height = barrier_mask.get_size()[1]
        dest_width = surface.get_width()
        dest_height = surface.get_height()

        # Oblicz współczynniki skalowania
        scale_x_barriers = dest_width / mask_width
        # Oblicz krok próbkowania na podstawie konfiguracji
        scale_y_barriers = dest_height / mask_height
        # Im mniejszy procent, tym większy krok (rzadsze próbkowanie)
        percentage = max(1, min(100, config.DEBUG_MASK_RENDER_PERCENTAGE))
        # 100% = krok 1, 10% = krok 10, 1% = krok 100
        base_step = int(100 / percentage)

        # Dostosuj krok do skali i zastosuj minimum
        adjusted_step = max(config.DEBUG_MASK_MIN_STEP,
                            int(base_step / min(scale_x_barriers, scale_y_barriers)))

        # Renderuj próbki masek
        points_drawn = 0
        total_checked = 0

        for x in range(0, mask_width, adjusted_step):
            for y in range(0, mask_height, adjusted_step):
                total_checked += 1
                try:                    # Sprawdź czy piksel jest częścią bariery w masce
                    if barrier_mask.get_at((x, y)):
                        # Skaluj pozycję bariery na powierzchnię docelową
                        scaled_x = int(x * scale_x_barriers)
                        # Większy rozmiar punktu dla lepszej widoczności
                        scaled_y = int(y * scale_y_barriers)
                        base_size = config.DEBUG_MASK_POINT_SIZE
                        point_size = max(base_size, int(
                            base_size * min(scale_x_barriers, scale_y_barriers)))

                        # Podświetlenie dla maksymalnej widoczności
                        if config.DEBUG_MASK_HIGHLIGHT:
                            # Białe tło dla maksymalnego kontrastu
                            pygame.draw.rect(surface, (255, 255, 255),
                                             (scaled_x - 1, scaled_y - 1, point_size + 2, point_size + 2))

                        # Główny kwadracik (pomarańczowo-czerwony)
                        pygame.draw.rect(surface, config.DEBUG_COLOR_BARRIER,
                                         (scaled_x, scaled_y, point_size, point_size))

                        # Obramowanie dla kontrastu
                        if config.DEBUG_MASK_BORDER:
                            border_color = (0, 0, 0) if config.DEBUG_MASK_HIGHLIGHT else (
                                255, 255, 255)
                            pygame.draw.rect(surface, border_color,
                                             (scaled_x - 1, scaled_y - 1, point_size + 2, point_size + 2), 1)

                        points_drawn += 1
                except IndexError:
                    # Pomiń błędne współrzędne
                    continue

    def _draw_meta_from_mask(self, surface: pygame.Surface):
        """Rysuje metę używając systemu masek (potrzebne dla AsyncDebugRenderer)."""
        if not self.mask_system or not hasattr(self.mask_system, 'meta_mask'):
            return

        meta_mask = self.mask_system.meta_mask
        if not meta_mask:
            return

        # Pobierz rozmiary
        mask_width = meta_mask.get_size()[0]
        mask_height = meta_mask.get_size()[1]
        dest_width = surface.get_width()
        dest_height = surface.get_height()

        # Oblicz współczynniki skalowania
        scale_x_meta = dest_width / mask_width
        scale_y_meta = dest_height / mask_height

        # Krok próbkowania - meta może być bardziej gęsta
        percentage = max(1, min(100, config.DEBUG_MASK_RENDER_PERCENTAGE))
        base_step = int(100 / percentage)
        adjusted_step = max(config.DEBUG_MASK_MIN_STEP,
                            int(base_step / min(scale_x_meta, scale_y_meta)))

        # Renderuj próbki maski mety
        points_drawn = 0

        for x in range(0, mask_width, adjusted_step):
            for y in range(0, mask_height, adjusted_step):
                try:
                    # Sprawdź czy piksel jest częścią mety w masce
                    if meta_mask.get_at((x, y)):
                        # Skaluj pozycję mety na powierzchnię docelową
                        scaled_x = int(x * scale_x_meta)
                        scaled_y = int(y * scale_y_meta)
                        base_size = config.DEBUG_MASK_POINT_SIZE
                        point_size = max(base_size, int(
                            base_size * min(scale_x_meta, scale_y_meta)))

                        # Podświetlenie dla maksymalnej widoczności
                        if config.DEBUG_MASK_HIGHLIGHT:
                            # Białe tło dla maksymalnego kontrastu
                            pygame.draw.rect(surface, (255, 255, 255),
                                             (scaled_x - 1, scaled_y - 1, point_size + 2, point_size + 2))

                        # Główny kwadracik (zielony dla mety)
                        pygame.draw.rect(surface, (0, 255, 0),
                                         (scaled_x, scaled_y, point_size, point_size))

                        # Obramowanie dla kontrastu
                        if config.DEBUG_MASK_BORDER:
                            border_color = (0, 0, 0) if config.DEBUG_MASK_HIGHLIGHT else (
                                255, 255, 255)
                            pygame.draw.rect(surface, border_color,
                                             (scaled_x - 1, scaled_y - 1, point_size + 2, point_size + 2), 1)

                        points_drawn += 1
                except IndexError:
                    # Pomiń błędne współrzędne
                    continue

    def draw_debug_legend(self, surface: pygame.Surface):
        """Rysuje legendę informacji debug."""
        legend_items = []

        if config.DEBUG_RENDER_MOVEMENT:
            legend_items.append(("Movement", config.DEBUG_COLOR_MOVEMENT))
        if config.DEBUG_RENDER_POSITIONS:
            legend_items.append(
                ("Start positions", config.DEBUG_COLOR_POSITION))
        if config.DEBUG_RENDER_TRACK_BOUNDS:
            legend_items.append(("World bounds", config.DEBUG_COLOR_BOUNDS))
        if config.DEBUG_RENDER_BARRIERS and self.mask_system:
            legend_items.append(
                ("Barriers (masks)", config.DEBUG_COLOR_BARRIER))

        # NOWE: Status systemu masek
        if self.mask_system:
            meta_stats = self.mask_system.get_meta_mask_stats()
            if meta_stats.get('meta_mask_available', False):
                legend_items.append(("Finish line (masks)", (0, 255, 0)))
            else:
                legend_items.append(("Finish line (MISSING)", (255, 0, 0)))

        if not legend_items:
            return

        y_offset = 10
        for i, (text, color) in enumerate(legend_items):
            # Kolorowy kwadracik
            pygame.draw.rect(surface, color, (10, y_offset + i * 25, 15, 15))
            # Tekst opisu
            text_surface = self.font.render(
                text, True, config.DEBUG_COLOR_TEXT)
            surface.blit(text_surface, (30, y_offset + i * 25))

        # NOWE: Dodaj informację o liczbie graczy i ich statusie okrążeń
        if hasattr(self, '_last_players_info'):
            info_y = y_offset + len(legend_items) * 25 + 20
            info_text = f"Players: {self._last_players_info.get('count', 0)}"
            info_surface = self.font.render(
                info_text, True, config.DEBUG_COLOR_TEXT)
            surface.blit(info_surface, (10, info_y))
