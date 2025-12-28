"""
Moduł do obsługi widoku serwera (server view).
Odpowiedzialny za renderowanie i wyświetlanie stanu gry dla administratora serwera.
"""

import pygame
import sys
import os
import logging
import time
import json
import csv
from datetime import datetime

# Dodaj ścieżkę do katalogu głównego projektu PRZED importami utils
# CRITICAL: Must be before utils imports!
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Importy utils - muszą być AFTER sys.path.append() - nie sortuj tych importów!
from utils import config  # noqa: E402
from utils.server_view_debug import DebugRenderer  # noqa: E402
from utils.async_debug_renderer import AsyncDebugRenderer  # noqa: E402


class ServerView:
    """Klasa do obsługi widoku serwera."""

    def __init__(self, window_width: int = 1720, window_height: int = 880):
        """Inicjalizuje widok serwera."""
        pygame.init()

        # Create window hidden during initial loading
        self.screen = pygame.display.set_mode(
            (window_width, window_height), pygame.RESIZABLE | pygame.HIDDEN)
        pygame.display.set_caption("Drift4PE Server View")
        self.window_shown = False  # Window starts hidden
        logging.info("🖼️ Okno serwera utworzone i ukryte (HIDDEN)")

        self.window_width = window_width
        self.window_height = window_height
        self.clock = pygame.time.Clock()
        self.running = True
        # Panel always visible; D toggles overlay
        self.show_overlay = False  # Debug overlay domyślnie wyłączony
        self.panel_width = 250  # Width of info panel

        # NOWE: Results viewing
        self.show_results_table = False  # R toggles results table
        self.last_race_results = None  # Store last race results
        self.race_finished = False  # NOWE: Track if race is finished
        self.results_message_time = 0  # NOWE: Timer for "not available" message
        self.show_results_message = False  # NOWE: Show message flag

        # Load fonts for debug panel
        try:
            font_path = os.path.join(os.path.dirname(os.path.dirname(
                __file__)), "assets/fonts/VCR_OSD_MONO_1.001.ttf")
            self.font_large = pygame.font.Font(
                font_path, 30)  # Zmniejszony rozmiar czcionki
            self.font_medium = pygame.font.Font(font_path, 18)
            self.font_small = pygame.font.Font(font_path, 16)

            logging.info(
                "✅ Successfully loaded VCR OSD Mono font for ServerView.")
        except Exception as e:
            logging.error(
                f"❌ Failed to load VCR OSD Mono font: {e}. Using fallback.")
            # Fallback in case font fails
            self.font_large = pygame.font.Font(None, 36)
            self.font_medium = pygame.font.Font(None, 24)
            self.font_small = pygame.font.Font(None, 20)

        # Ładowanie toru
        self.track_surface_original = None
        self.track_surface_scaled = None
        self.load_track()        # Oblicz współczynniki skalowania
        self.scale_x = window_width / config.MAX_X
        self.scale_y = window_height / config.MAX_Y

        # Debug renderer - wybór między sync/async
        if config.DEBUG_ASYNC_ENABLED:
            self.debug_renderer = AsyncDebugRenderer(
                target_fps=config.DEBUG_ASYNC_FPS)
            print(
                f"[SERVER VIEW] Używam asynchronicznego debug renderingu @ {config.DEBUG_ASYNC_FPS} FPS")
        else:
            self.debug_renderer = DebugRenderer()
            print("[SERVER VIEW] Używam synchronicznego debug renderingu")

        # Flaga do śledzenia czy async rendering został uruchomiony
        self.async_debug_started = False

    def load_track(self):
        """Ładuje i skaluje tor do wyświetlenia."""
        try:
            track_path = os.path.join(os.path.dirname(
                os.path.dirname(__file__)), "assets", "game", "track.png")
            self.track_surface_original = pygame.image.load(track_path)

            # Przeskaluj tor do rozmiaru okna
            self.track_surface_scaled = pygame.transform.scale(
                self.track_surface_original,
                (self.window_width, self.window_height)
            )
            print(
                f"[SERVER VIEW] Tor załadowany i przeskalowany do {self.window_width}x{self.window_height}")

            # Dodano logowanie stanu toru
            print(
                f"[SERVER VIEW] track_surface_original: {self.track_surface_original}")
            print(
                f"[SERVER VIEW] track_surface_scaled: {self.track_surface_scaled}")

        except Exception as e:
            print(f"[SERVER VIEW] Błąd ładowania toru: {e}")
            # Stwórz prostą czarną powierzchnię jako fallback
            self.track_surface_original = pygame.Surface(
                (config.MAX_X, config.MAX_Y))
            self.track_surface_original.fill((0, 0, 0))
            self.track_surface_scaled = pygame.Surface(
                (self.window_width, self.window_height))
            self.track_surface_scaled.fill((0, 0, 0))

    def handle_events(self):
        """Obsługuje zdarzenia okna serwera."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                logging.info("🖼️ Użytkownik zamknął okno serwera (X)")
                self.running = False
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_h:  # H = toggle visibility
                    if self.window_shown:
                        self.hide_window()
                    else:
                        self.show_window()
                elif event.key == pygame.K_ESCAPE:  # ESC = zamknij serwer
                    logging.info("🖼️ Użytkownik zamknął serwer (ESC)")
                    self.running = False
                    return False
                elif event.key == pygame.K_d:  # D = toggle debug overlay
                    self.show_overlay = not self.show_overlay
                    logging.info(
                        f"🔧 Debug overlay {'enabled' if self.show_overlay else 'disabled'}")
                    return True
                elif event.key == pygame.K_r:  # R = toggle results table
                    # NOWE: Sprawdź czy wyścig się skończył
                    if self.race_finished and self.last_race_results:
                        self.show_results_table = not self.show_results_table
                        logging.info(
                            f"📊 Tabela wyników {'pokazana' if self.show_results_table else 'ukryta'}")
                    else:
                        # NOWE: Pokaż komunikat że opcja niedostępna
                        self.show_results_message = True
                        self.results_message_time = pygame.time.get_ticks()
                        logging.info(
                            "📊 Próba pokazania wyników przed końcem wyścigu")
                    return True
                elif event.key == pygame.K_F1:  # F1 = info o klawiszach
                    logging.info(
                        "🔧 Klawisze: H=ukryj/pokaż, ESC=zamknij, D=debug panel, R=tabela wyników, F1=pomoc")
        return True

    def show_window(self):
        """Pokazuje okno serwera."""
        if not self.window_shown:
            try:
                # Show window by removing HIDDEN flag
                self.screen = pygame.display.set_mode(
                    (self.window_width, self.window_height), pygame.RESIZABLE)
                pygame.display.set_caption(
                    "Drift4PE Server View - Server Ready ✅")
                self.window_shown = True
                logging.info("🖼️ Okno serwera pokazane (VISIBLE)")

            except Exception as e:
                logging.warning(f"Nie udało się pokazać okna: {e}")

    def hide_window(self):
        """Ukrywa okno serwera."""
        if self.window_shown:
            try:
                # Hide window again
                self.screen = pygame.display.set_mode(
                    (self.window_width, self.window_height), pygame.RESIZABLE | pygame.HIDDEN)
                self.window_shown = False
                logging.info("🖼️ Okno serwera ukryte (HIDDEN)")

            except Exception as e:
                logging.warning(f"Nie udało się ukryć okna: {e}")

    def server_ready_callback(self):
        """Callback gdy serwer jest gotowy"""
        logging.info("🚀 Serwer gotowy - pokazuję okno serwera")
        self.show_window()

    def render_frame(self, players: list):
        """Renderuje jedną klatkę widoku serwera."""
        if not self.running:
            return False

        # Obsługa zdarzeń
        if not self.handle_events():
            return False

        # NOWE: Sprawdź czy ukryć komunikat o niedostępności wyników
        current_time = pygame.time.get_ticks()
        if self.show_results_message and current_time - self.results_message_time > 3000:  # 3 sekundy
            self.show_results_message = False

        # NOWE: Pokaż okno przy pierwszym renderowaniu (jeśli jeszcze nie)
        if not self.window_shown:
            self.server_ready_callback()

        # Clear entire screen
        self.screen.fill((0, 0, 0))

        # NOWE: Automatycznie przełącz na wyniki po zakończeniu wyścigu
        if self.race_finished and self.last_race_results and not self.show_results_table:
            # Automatycznie pokaż wyniki 2 sekundy po zakończeniu wyścigu
            if current_time - getattr(self, 'race_finished_time', 0) > 2000:
                self.show_results_table = True
                logging.info("📊 Automatyczne przełączenie na tabelę wyników")

        # Show results table if enabled
        if self.show_results_table and self.last_race_results:
            self._render_results_table()
        else:
            # Normal game view
            # Draw side panel (info always visible)
            self._render_debug_panel(players)
            # Draw track view in remaining area
            if self.track_surface_scaled:
                panel_w = self.panel_width
                view_width = self.window_width - panel_w
                # scale track to remaining width
                track = pygame.transform.scale(
                    self.track_surface_original, (view_width, self.window_height))
                self.screen.blit(track, (panel_w, 0))

            # Render players
            self.render_players(players)

            # Render checkpoints if enabled
            if config.CHECKPOINT_ENABLED:
                self.render_checkpoints(players)

            # Render debug info
            if config.DEBUG_RENDER_ENABLED and self.show_overlay:
                # start async rendering on first use
                if config.DEBUG_ASYNC_ENABLED and not self.async_debug_started:
                    self.async_debug_started = True
                    self.debug_renderer.start_async_rendering()
                # Prepare subsurface for track area to offset overlay
                panel_w = self.panel_width
                view_width = self.window_width - panel_w
                view_rect = pygame.Rect(
                    panel_w, 0, view_width, self.window_height)
                view_surf = self.screen.subsurface(view_rect)
                # Debug overlay draw into track region
                scale_x = view_width / config.MAX_X
                scale_y = self.window_height / config.MAX_Y
                if hasattr(self.debug_renderer, 'render_debug_overlay'):
                    # Async renderer
                    self.debug_renderer.render_debug_overlay(
                        view_surf, players, self.track_surface_original, scale_x, scale_y
                    )
                else:
                    # Sync renderer
                    self.debug_renderer.render_all_debug_info(
                        view_surf, players, self.track_surface_original, scale_x, scale_y
                    )

        # NOWE: Renderuj komunikat o niedostępności wyników
        if self.show_results_message:
            self._render_results_not_available_message()

        # Wyświetl klatkę
        pygame.display.flip()
        self.clock.tick(config.BROADCAST_FPS)

        return True

    def _render_debug_panel(self, players: list) -> None:
        """Rysuje panel informacyjny po lewej stronie."""
        # Panel background
        panel_h = self.window_height
        panel_w = self.panel_width
        panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel_surf.fill((0, 0, 0, 180))
        self.screen.blit(panel_surf, (0, 0))

        # Prepare info lines
        lines = []
        lines.append("DEBUG PANEL (D)")
        lines.append("Press 'D' to toggle debug overlay")

        # NOWE: Zmień tekst w zależności od stanu wyścigu
        if self.race_finished:
            lines.append("Press 'R' to toggle results table")
            # NOWE: Informacja o zablokowanym serwerze
            lines.append("RACE FINISHED - Server locked")
        else:
            lines.append("Results available after race finish")

        # ZMIANA: Pokaż limit graczy z informacją o blokowaniu
        from utils import config
        if config.MAX_PLAYERS == 0:
            lines.append(f"Player limit: {config.MAX_PLAYERS} (BLOCKED)")
        else:
            lines.append(f"Player limit: {config.MAX_PLAYERS}")

        lines.append(f"FPS: {self.clock.get_fps():.1f}")
        lines.append(f"Current players: {len(players)}")

        # Ranking graczy
        lines.append("Player Rankings:")
        # Zmiana sortowania graczy w debug panelu na podstawie pozycji na torze
        # Zmiana wyświetlania nazwy gracza na ID, jeśli atrybut 'name' nie istnieje
        for idx, player in enumerate(sorted(players, key=lambda p: p.track_pos, reverse=True), start=1):
            player_name = getattr(player, 'name', f'Player {player.id}')
            lines.append(f"{idx}. {player_name} - {player.track_pos:.1f} m")

        # Zmiana offsetu dla legendy
        if self.show_overlay and config.DEBUG_ASYNC_ENABLED:
            # Przesunięcie legendy poniżej linii debug panelu
            y = 20 + len(lines) * 20
            legend_items = [
                {"color": (0, 255, 0), "text": "Finish line hitbox (green)"},
            ]
            for item in legend_items:
                pygame.draw.rect(self.screen, item["color"], (10, y, 15, 15))
                txt = self.font_small.render(
                    item["text"], True, (255, 255, 255))
                self.screen.blit(txt, (30, y))
                y += 20
            arrow_explanation = [
                "Arrow tip:",
                "Indicates the player's",
                "direction, useful",
                "for tracking movement"
            ]
            for line in arrow_explanation:
                txt = self.font_small.render(line, True, (255, 255, 255))
                self.screen.blit(txt, (10, y))
                y += txt.get_height() + 5

        # Przesunięcie tekstu debug panelu poniżej linii
        for idx, line in enumerate(lines):
            txt = self.font_small.render(line, True, (255, 255, 255))
            self.screen.blit(txt, (10, 20 + idx * 20))

        # Renderowanie debug panelu dużo niżej
        panel_y_offset = self.window_height
        self.screen.blit(panel_surf, (0, panel_y_offset))

    def _render_results_not_available_message(self) -> None:
        """NOWE: Renderuje komunikat o niedostępności wyników."""
        message = "Results table available after all players finish the race"
        message_surface = self.font_medium.render(
            message, True, (255, 200, 0))  # Żółty kolor

        # Pozycja na środku ekranu
        message_rect = message_surface.get_rect(
            center=(self.window_width // 2, self.window_height // 2))

        # Tło dla komunikatu
        bg_surface = pygame.Surface(
            (message_rect.width + 40, message_rect.height + 20), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, 200))
        self.screen.blit(
            bg_surface, (message_rect.x - 20, message_rect.y - 10))

        # Renderuj komunikat
        self.screen.blit(message_surface, message_rect)

    def render_players(self, players: list):
        """Renderuje wszystkich graczy na ekranie."""
        # Recalculate scales and offset due to debug panel
        panel_w = self.panel_width
        view_w = self.window_width - panel_w
        scale_x = view_w / config.MAX_X
        scale_y = self.window_height / config.MAX_Y
        for player in players:
            # Skalowane współrzędne gracza z offsetem panelu
            scaled_x = int(player.x * scale_x) + panel_w
            scaled_y = int(player.y * scale_y)

            # Renderuj samochód gracza jako kolorowe kółko
            color = self.get_player_color(player.id)
            radius = max(3, int(config.PLAYER_HITBOX_RADIUS *
                         min(scale_x, scale_y) * 0.8))

            pygame.draw.circle(self.screen, color,
                               (scaled_x, scaled_y), radius)

            # Rysuj kierunek (mały znacznik)
            import math
            direction_length = radius * 1.5
            end_x = scaled_x + \
                math.cos(math.radians(player.rotation)) * direction_length
            end_y = scaled_y + \
                math.sin(math.radians(player.rotation)) * direction_length

            pygame.draw.line(self.screen, (255, 255, 255),
                             (scaled_x, scaled_y), (int(end_x), int(end_y)), 2)

    def get_player_color(self, player_id: int) -> tuple:
        """Zwraca kolor dla gracza na podstawie ID."""
        colors = [
            (255, 100, 100),  # Czerwony
            (100, 255, 100),  # Zielony
            (100, 100, 255),  # Niebieski
            (255, 255, 100),  # Żółty
            (255, 100, 255),  # Magenta
            (100, 255, 255),  # Cyan            (255, 150, 100),  # Pomarańczowy
            (150, 100, 255)]  # Fioletowy
        return colors[player_id % len(colors)]

    def set_mask_system(self, mask_system):
        """Ustawia system masek dla debug renderingu."""
        self.debug_renderer.set_mask_system(mask_system)

    def render_checkpoints(self, players: list):
        """Renderuje checkpointy i postęp graczy w systemie checkpointów."""
        if not config.CHECKPOINT_ENABLED:
            return

        try:
            from utils.checkpoint_system import checkpoint_system

            if not checkpoint_system.initialized:
                return

            # Renderuj pozycje checkpointów na torze
            self._render_checkpoint_positions()

            # Renderuj postęp graczy w checkpointach
            self._render_checkpoint_progress(players)

        except ImportError:
            # System checkpointów niedostępny
            pass
        except Exception as e:
            logging.debug(f"Błąd renderowania checkpointów: {e}")

    def _render_checkpoint_positions(self):
        """Renderuje pozycje checkpointów na torze."""
        try:
            from utils.checkpoint_system import checkpoint_system

            if not checkpoint_system.checkpoints:
                return

            # Oblicz skalowanie dla obszaru toru (z uwzględnieniem panelu)
            panel_w = self.panel_width
            view_w = self.window_width - panel_w
            scale_x = view_w / config.MAX_X
            scale_y = self.window_height / config.MAX_Y

            # Renderuj każdy checkpoint
            for checkpoint_id, positions in checkpoint_system.checkpoints.items():
                if not positions:
                    continue

                # Kolor checkpointu z konfiguracji
                checkpoint_color = config.CHECKPOINT_COLORS[checkpoint_id] if checkpoint_id < len(
                    config.CHECKPOINT_COLORS) else (255, 255, 255)

                # Renderuj reprezentatywne pozycje checkpointu
                # Maksymalnie 20 punktów na checkpoint
                sample_positions = positions[::max(1, len(positions) // 20)]

                for pos in sample_positions:
                    # Pozycje checkpointów są w skali mapy, przelicz na pozycje świata gry
                    world_x = (
                        pos[0] / checkpoint_system.track_surface.get_width()) * config.MAX_X
                    world_y = (
                        pos[1] / checkpoint_system.track_surface.get_height()) * config.MAX_Y

                    # Przelicz na pozycje ekranu
                    screen_x = int(world_x * scale_x) + panel_w
                    screen_y = int(world_y * scale_y)

                    # Renderuj checkpoint jako małe koło
                    pygame.draw.circle(
                        self.screen, checkpoint_color, (screen_x, screen_y), 3)

                # Dodaj numer checkpointu w środku
                if sample_positions:
                    center_pos = sample_positions[len(sample_positions) // 2]
                    world_x = (
                        center_pos[0] / checkpoint_system.track_surface.get_width()) * config.MAX_X
                    world_y = (
                        center_pos[1] / checkpoint_system.track_surface.get_height()) * config.MAX_Y
                    screen_x = int(world_x * scale_x) + panel_w
                    screen_y = int(world_y * scale_y)

                    # Renderuj numer checkpointu
                    text = self.font_small.render(
                        str(checkpoint_id + 1), True, (255, 255, 255))
                    text_rect = text.get_rect(center=(screen_x, screen_y))
                    self.screen.blit(text, text_rect)

        except Exception as e:
            logging.debug(f"Błąd renderowania pozycji checkpointów: {e}")

    def _render_checkpoint_progress(self, players: list):
        """Renderuje postęp checkpointów w panelu debug."""
        try:
            from utils.checkpoint_system import checkpoint_system

            if not checkpoint_system.initialized or not players:
                return

            # Dodaj informacje o checkpointach do panelu debug
            y_offset = 200  # Offset od góry panelu

            # Nagłówek
            title_text = self.font_medium.render(
                "CHECKPOINTS", True, (255, 255, 255))
            self.screen.blit(title_text, (10, y_offset))
            y_offset += 25

            # Statystyki systemu
            total_checkpoints = checkpoint_system.total_checkpoints
            info_text = self.font_small.render(
                f"Total: {total_checkpoints}", True, (200, 200, 200))
            self.screen.blit(info_text, (10, y_offset))
            y_offset += 20

            # Postęp każdego gracza
            for player in players:
                player_checkpoints = checkpoint_system.player_checkpoints.get(
                    player.id, set())
                completed = len(player_checkpoints)
                progress = (completed / total_checkpoints *
                            100) if total_checkpoints > 0 else 0

                # Kolor na podstawie postępu
                if progress == 100:
                    color = (0, 255, 0)  # Zielony - ukończone
                elif progress > 50:
                    color = (255, 255, 0)  # Żółty - w połowie
                else:
                    color = (255, 100, 100)  # Czerwony - początek

                progress_text = self.font_small.render(
                    f"P{player.id}: {completed}/{total_checkpoints} ({progress:.0f}%)",
                    True, color
                )
                self.screen.blit(progress_text, (10, y_offset))
                y_offset += 18

        except Exception as e:
            logging.debug(f"Błąd renderowania postępu checkpointów: {e}")

    def get_debug_stats(self) -> dict:
        """Zwraca statystyki debug renderingu."""
        if hasattr(self.debug_renderer, 'get_debug_stats'):
            return self.debug_renderer.get_debug_stats()
        return {}

    def is_running(self) -> bool:
        """Zwraca True jeśli okno serwera jest aktywne."""
        return self.running

    def cleanup(self):
        """Czyści zasoby widoku serwera."""
        try:
            # Zatrzymaj async debug rendering
            if (config.DEBUG_ASYNC_ENABLED and
                    hasattr(self.debug_renderer, 'stop_async_rendering')):
                self.debug_renderer.stop_async_rendering()
                print("[SERVER VIEW] Async debug rendering stopped.")
            else:
                print(
                    "[SERVER VIEW] Debug renderer not initialized or async rendering not enabled.")

            # Zamknij pygame
            if pygame.get_init():
                pygame.quit()
                print("[SERVER VIEW] Pygame resources cleaned up.")
            else:
                print("[SERVER VIEW] Pygame was not initialized.")

        except Exception as e:
            print(f"[SERVER VIEW] Error during cleanup: {e}")

        print("[SERVER VIEW] Widok serwera zamknięty")

    def _render_results_table(self) -> None:
        """Render race results table overlay."""
        if not self.last_race_results:
            return

        # Full screen overlay
        overlay = pygame.Surface(
            (self.window_width, self.window_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        # Title
        title_text = "RACE RESULTS"
        title_surface = self.font_large.render(
            title_text, True, (255, 255, 255))
        title_rect = title_surface.get_rect(
            center=(self.window_width // 2, 80))
        self.screen.blit(title_surface, title_rect)        # Table headers
        headers = ["PLACE", "NAME", "TIME", "LAPS"]  # ZMIANA: PLAYER -> NAME
        header_positions = [
            self.window_width // 6,
            self.window_width // 2.5,
            self.window_width // 1.8,
            self.window_width // 1.3
        ]

        start_y = 150
        for i, header in enumerate(headers):
            header_surf = self.font_medium.render(header, True, (255, 255, 0))
            header_rect = header_surf.get_rect(
                center=(header_positions[i], start_y))
            self.screen.blit(header_surf, header_rect)

        # Header line
        pygame.draw.line(self.screen, (255, 255, 255),
                         (self.window_width // 6 - 50, start_y + 25),
                         (self.window_width // 1.2, start_y + 25), 2)

        # Results rows
        row_height = 40
        for i, result in enumerate(self.last_race_results[:10]):  # Show max 10
            y_pos = start_y + 50 + (i * row_height)

            # Position color
            if result['position'] == 1:
                pos_color = (255, 215, 0)  # Gold
            elif result['position'] == 2:
                pos_color = (192, 192, 192)  # Silver
            elif result['position'] == 3:
                pos_color = (205, 127, 50)  # Bronze
            else:
                pos_color = (255, 255, 255)  # White

            # Position
            pos_surf = self.font_small.render(
                str(result['position']), True, pos_color)
            pos_rect = pos_surf.get_rect(center=(header_positions[0], y_pos))
            # Player - używaj nickname jeśli dostępny
            self.screen.blit(pos_surf, pos_rect)
            player_name = result.get(
                'nickname', f"Gracz {result['player_id']}")
            player_surf = self.font_small.render(
                player_name, True, (255, 255, 255))
            player_rect = player_surf.get_rect(
                center=(header_positions[1], y_pos))
            self.screen.blit(player_surf, player_rect)

            # Time
            time_surf = self.font_small.render(
                result['formatted_time'], True, (255, 255, 255))
            time_rect = time_surf.get_rect(center=(header_positions[2], y_pos))
            self.screen.blit(time_surf, time_rect)

            # Laps
            laps_surf = self.font_small.render(
                str(result['laps_completed']), True, (255, 255, 255))
            laps_rect = laps_surf.get_rect(center=(header_positions[3], y_pos))
            self.screen.blit(laps_surf, laps_rect)

    def store_race_results(self, race_results: list) -> None:
        """Store race results for viewing and save to file."""
        self.last_race_results = race_results
        self.race_finished = True  # NOWE: Oznacz że wyścig się skończył
        self.race_finished_time = pygame.time.get_ticks()  # NOWE: Zapisz czas zakończenia
        self._save_results_to_file(race_results)
        logging.info(
            f"🏁 Wyniki wyścigu zapisane do pliku ({len(race_results)} graczy)")

    def _save_results_to_file(self, race_results: list) -> None:
        """Save race results to both JSON and CSV files."""
        try:
            # Create results directory
            results_dir = os.path.join(os.path.dirname(
                os.path.dirname(__file__)), "results")
            os.makedirs(results_dir, exist_ok=True)

            # Generate timestamp for filenames
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            # Save as JSON
            json_filename = os.path.join(
                results_dir, f"race_results_{timestamp}.json")
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'race_results': race_results
                }, f, indent=2)            # Save as CSV
            csv_filename = os.path.join(
                results_dir, f"race_results_{timestamp}.csv")

            with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Position', 'Player_ID', 'Nickname', 'Total_Time',  # DODANO Nickname
                                'Formatted_Time', 'Last_Lap_Time', 'Laps_Completed'])

                for result in race_results:
                    writer.writerow([
                        result['position'],
                        result['player_id'],
                        # DODANO nickname
                        result.get(
                            'nickname', f"Player {result['player_id']}"),
                        result.get('total_time', 0.0),
                        result['formatted_time'],
                        result.get('last_lap_time', 0.0),
                        result['laps_completed']
                    ])

            logging.info(
                f"✅ Wyniki zapisane do: {json_filename} i {csv_filename}")

        except Exception as e:
            logging.error(
                f"❌ Nie udało się zapisać wyników wyścigu do pliku: {e}")
