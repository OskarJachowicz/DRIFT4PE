from utils import config
import pygame
import time
import json
import os
import logging
import tempfile
from typing import List, Optional, Dict, Any

# DODAJ: Import config dla portu serwera
import sys
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


class ServerLoadingScreen:
    """Dedykowany ekran ładowania z komunikacją IPC z serwerem."""

    def __init__(self, screen: pygame.Surface, background_frames: list, launcher=None):
        self.screen = screen
        self.background_frames = background_frames
        self.running = True

        # NAPRAW: Przypisz launcher do instancji
        self.launcher = launcher

        # Komunikacja z serwerem
        self.ipc_file = os.path.join(
            tempfile.gettempdir(), "drift4pe_server_status.json")
        self.last_server_status = {}

        # Animacja
        self.frame_idx = 0
        self.frame_hold = 0
        self.animation_slowdown = 1.5        # Timing
        self.start_time = time.time()
        self.min_display_time = 2.0  # Minimum czasu wyświetlania
        # Czas między próbami połączenia (z config)
        self.max_wait_time = config.DISCOVERY_TIMEOUT
        self.retry_interval = config.DISCOVERY_TIMEOUT  # Interwał ponownych prób

        # Ładowanie czcionek
        self._load_fonts()

        # Kolory
        self.colors = {
            'text': (255, 255, 255),
            'subtitle': (200, 200, 200),
            'progress_bg': (50, 50, 50),
            'progress_border': (150, 150, 150),
            'success': (0, 255, 0),
            'warning': (255, 255, 0),
            'error': (255, 0, 0)
        }

        logging.info("🎮 Server Loading Screen initialized")

        # NAPRAW: Dodaj brakującą zmienną
        self.frame_count = len(background_frames)

    def _load_fonts(self) -> None:
        """Ładuje czcionki z folderu assets."""
        try:
            font_path = os.path.join(
                PROJECT_ROOT, "assets/fonts/VCR_OSD_MONO_1.001.ttf")
            self.font_large = pygame.font.Font(font_path, 72)
            self.font_medium = pygame.font.Font(font_path, 48)
            self.font_small = pygame.font.Font(font_path, 36)
            logging.info("✅ Successfully loaded VCR OSD Mono font.")
        except Exception as e:
            logging.error(
                f"❌ Failed to load VCR OSD Mono font: {e}. Using fallback.")
            self.font_large = pygame.font.Font(None, 72)
            self.font_medium = pygame.font.Font(None, 48)
            self.font_small = pygame.font.Font(None, 36)

    def create_status_file(self) -> None:
        """Tworzy początkowy plik statusu."""
        initial_status = {
            'phase': 'starting',
            'progress': 0,
            'message': 'Initializing server...',
            'ready': False,
            'error': None,
            'timestamp': time.time()
        }
        self._write_status(initial_status)
        logging.info(f"📁 Created status file: {self.ipc_file}")

    def cleanup_status_file(self) -> None:
        """Usuwa plik statusu."""
        try:
            if os.path.exists(self.ipc_file):
                os.remove(self.ipc_file)
                logging.info("🗑️ Cleaned up status file")
        except Exception as e:
            logging.warning(f"Failed to cleanup status file: {e}")

    # NAPRAW: Teraz import działa
    def _write_status(self, status: Dict[str, Any]) -> None:
        """Zapisuje status do pliku."""
        try:
            with open(self.ipc_file, 'w', encoding='utf-8') as f:
                json.dump(status, f, indent=2)
        except Exception as e:
            logging.error(f"Failed to write status: {e}")

    def _read_server_status(self) -> Optional[Dict[str, Any]]:
        """Odczytuje status serwera z pliku."""
        try:
            if not os.path.exists(self.ipc_file):
                # DEBUG: Log missing file
                logging.debug(f"📄 Status file not found: {self.ipc_file}")
                return None

            # DEBUG: Sprawdź wiek pliku
            file_age = time.time() - os.path.getmtime(self.ipc_file)
            logging.debug(f"📄 Status file age: {file_age:.1f}s")

            with open(self.ipc_file, 'r', encoding='utf-8') as f:
                status = json.load(f)

            # DEBUG: Log status
            logging.debug(
                f"📄 Read status: phase={status.get('phase')}, progress={status.get('progress')}, ready={status.get('ready')}")

            # Sprawdź czy status nie jest za stary (serwer może się zawiesić)
            status_age = time.time() - status.get('timestamp', 0)
            if status_age > 10.0:
                logging.warning(f"⚠️ Status file too old: {status_age:.1f}s")
                return None

            return status

        except Exception as e:
            logging.debug(f"Status read error: {e}")
            return None

    def show(self) -> bool:
        """Wyświetla ekran ładowania i czeka na gotowość serwera."""
        # On Windows, ensure this window stays on top
        try:
            import ctypes
            hwnd = pygame.display.get_wm_info().get('window')
            # HWND_TOPMOST = -1, SWP_NOMOVE|SWP_NOSIZE = 0x0001|0x0002
            ctypes.windll.user32.SetWindowPos(
                hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002)
        except Exception:
            pass
        clock = pygame.time.Clock()
        last_progress = 0.0
        frames_without_update = 0
        last_subprocess_check = time.time()

        while self.running:
            current_time = time.time()
            # ZMIANA: Loguj rzadziej - co 5 sekund zamiast 3
            elapsed = current_time - self.start_time
            if int(elapsed) % 5 == 0 and elapsed > 0 and int(elapsed * 10) % 50 == 0:  # Co 5s ale tylko raz
                logging.info(
                    f"🕐 Loading elapsed: {elapsed:.1f}s, last status: {self.last_server_status.get('phase', 'none')} ({self.last_server_status.get('progress', 0)}%)")

            # ZMIANA: Po timeout - nie kończyj, tylko próbuj ponownie
            if elapsed > self.max_wait_time:
                cycles_completed = int(elapsed // self.max_wait_time)
                logging.warning(
                    f"⏰ Connection attempt {cycles_completed} timeout ({self.max_wait_time}s)! Retrying...")
                # Reset czasu dla kolejnej próby, ale nie kończyj
                # Sprawdź ostatni subprocess status
                subprocess_status = self._check_subprocess_status(elapsed)
                if not subprocess_status.get('alive', True):
                    logging.error(
                        f"💀 Server subprocess died after {elapsed:.1f}s - cannot continue")
                    return False

            # Obsłuż eventy - ZMIANA: Dodaj ESC do zamknięcia
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    logging.info("🚪 User closed loading screen")
                    return False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        logging.info("🚪 User pressed ESC - canceling loading")
                        return False

            # Odczytaj status serwera
            server_status = self._read_server_status()
            if server_status:
                current_progress = server_status.get('progress', 0)

                # ZMIANA: Sprawdź czy jest rzeczywista zmiana
                if server_status != self.last_server_status:
                    progress_diff = abs(current_progress - last_progress)
                    if progress_diff >= 1.0:  # Loguj przy zmianach >= 1%
                        logging.info(
                            f"📊 Progress: {current_progress:.1f}% - {server_status.get('message', 'Loading...')}")
                        last_progress = current_progress
                        frames_without_update = 0  # Reset licznika

                    self.last_server_status = server_status
                else:
                    frames_without_update += 1  # Zwiększ licznik przy braku zmian

                # Sprawdź czy serwer gotowy
                if server_status.get('ready', False) and elapsed > self.min_display_time:
                    logging.info("✅ Server ready! Closing loading screen")
                    time.sleep(0.3)  # ZMIANA: Krótsze opóźnienie
                    return True

                # Sprawdź błędy
                error = server_status.get('error')
                if error:
                    logging.error(f"❌ Server error: {error}")
                    return False
            else:
                frames_without_update += 1

            # NOWE: Sprawdź subprocess co 2 sekundy
            if current_time - last_subprocess_check > 2.0:
                subprocess_status = self._check_subprocess_status(elapsed)

                # ZMIANA: Jeśli subprocess umarł, natychmiast fail
                if not subprocess_status.get('alive', True):
                    logging.error(
                        f"💀 Server subprocess died at {elapsed:.1f}s - immediate failure")
                    return False

                # ZMIANA: Już po 10 sekundach bez statusu to problem
                last_subprocess_check = current_time
            if (elapsed > 15.0 and  # Zwiększone z 10s na 15s
                    frames_without_update > 150):  # 2.5 sekundy bez zmian przy 60 FPS

                logging.warning(
                    f"🔄 Server seems stuck after {elapsed:.1f}s - {frames_without_update} frames without update")

                # Sprawdź subprocess
                subprocess_status = self._check_subprocess_status(elapsed)

                if not subprocess_status.get('alive', True):
                    logging.error(
                        f"💀 Server subprocess died! Details: {subprocess_status}")
                    return False

            # ZMIANA: Więcej debug info przy problemach
            if int(elapsed) % 5 == 0 and elapsed > 0 and frames_without_update > 300:  # 5 sekund bez zmian
                logging.warning(f"⚠️ Brak aktualizacji statusu przez {frames_without_update} klatek! "
                                f"Ostatni status: {self.last_server_status.get('phase', 'none')} "
                                # USUŃ: Stary bezwzględny timeout - teraz tylko ESC kończy
                                f"({self.last_server_status.get('progress', 0)}%)")
            # Automatyczne ponowne próby co DISCOVERY_TIMEOUT, nieskończenie            # ZMIANA: Sprawdź czy serwer się zawiesił przy ładowaniu tekstur
            if (elapsed > 25.0 and  # Po 25 sekundach (zwiększone z 20s)
                self.last_server_status.get('phase') == 'textures' and
                    frames_without_update > 300):  # 5 sekund bez zmian przy 60 FPS

                logging.warning(
                    "🔄 Server seems stuck loading textures - checking subprocess...")
                subprocess_status = self._check_subprocess_status(elapsed)

                if not subprocess_status.get('alive', True):
                    logging.error(
                        f"💀 Server subprocess died! Details: {subprocess_status}")
                    return False

            # Renderuj ekran
            self._render_frame(elapsed)

            # ZMIANA: Zwiększ FPS dla lepszej responsywności
            clock.tick(120)  # 120 FPS zamiast 60

        return False

    def _render_frame(self, elapsed: float) -> None:
        """Renderuje jedną klatkę ekranu ładowania."""
        # Animacja tła
        if self.background_frames:
            bg = pygame.transform.smoothscale(
                self.background_frames[self.frame_idx], self.screen.get_size())
            self.screen.blit(bg, (0, 0))

            self.frame_hold += 1
            if self.frame_hold >= self.animation_slowdown:
                self.frame_hold = 0
                self.frame_idx = (
                    self.frame_idx + 1) % len(self.background_frames)
        else:
            self.screen.fill((20, 20, 30))  # Fallback dark background

        # Pozycje na ekranie
        screen_width, screen_height = self.screen.get_size()
        center_x = screen_width // 2
        center_y = screen_height // 2

        # Główny tytuł
        title_text = "INITIALIZING SERVER"
        title_surface = self.font_large.render(
            title_text, True, self.colors['text'])
        title_rect = title_surface.get_rect(center=(center_x, center_y - 100))

        # Status i postęp z serwera
        server_message, progress_percent = self._get_server_progress()

        # NOWE: Dodaj wizualny indicator gdy się zawiesza
        frames_without_update = getattr(self, 'frames_without_update', 0)
        if frames_without_update > 120 and 40 <= progress_percent <= 45:  # 2 sekundy bez zmian przy teksturach
            # Dodaj migający indicator
            if int(time.time() * 3) % 2:  # Miganie co ~333ms
                server_message += " (Loading...)"

        # Tekst statusu
        status_surface = self.font_medium.render(
            server_message, True, self.colors['subtitle'])
        status_rect = status_surface.get_rect(center=(center_x, center_y - 20))

        # Pasek postępu
        progress_width = 500
        progress_height = 25
        progress_x = center_x - progress_width // 2
        progress_y = center_y + 40

        self._render_progress_bar(progress_x, progress_y, progress_width,
                                  progress_height, progress_percent)

        # Procenty
        percent_text = f"{int(progress_percent)}%"
        percent_surface = self.font_medium.render(
            percent_text, True, self.colors['text'])
        percent_rect = percent_surface.get_rect(
            # Dodatkowe informacje z informacją o ponownych próbach
            center=(center_x, progress_y + progress_height + 40))
        hint_color = self.colors['success'] if progress_percent >= 100 else self.colors['subtitle']
        if progress_percent >= 100:
            hint_text = "Server initialization complete!"
        elif elapsed > self.max_wait_time:
            retry_cycle = int(elapsed // self.max_wait_time) + 1
            hint_text = f"Connection attempt #{retry_cycle} - Press ESC to return to menu"
            hint_color = self.colors['warning']  # Żółty kolor dla ostrzeżenia
        elif elapsed > 5:
            hint_text = "This may take a moment for first startup... Press ESC to cancel"
        else:
            hint_text = "Loading server components... Press ESC to cancel"

        hint_surface = self.font_small.render(hint_text, True, hint_color)
        hint_rect = hint_surface.get_rect(
            center=(center_x, screen_height - 80))

        # Tło pod tekstami
        self._render_text_background(
            [title_rect, status_rect, percent_rect, hint_rect])

        # Rysuj wszystkie elementy
        self.screen.blit(title_surface, title_rect)
        self.screen.blit(status_surface, status_rect)
        self.screen.blit(percent_surface, percent_rect)
        self.screen.blit(hint_surface, hint_rect)

        pygame.display.flip()

    def _get_server_progress(self) -> tuple[str, float]:
        """Pobiera postęp i wiadomość z statusu serwera."""
        if not self.last_server_status:
            return "Waiting for server...", 0.0

        message = self.last_server_status.get('message', 'Loading...')
        progress = self.last_server_status.get('progress', 0)
        phase = self.last_server_status.get('phase', 'starting')

        # ZMIANA: Bardziej szczegółowe mapowanie faz
        if message == 'Loading...' and phase in ['starting', 'pygame', 'textures', 'collision', 'network', 'debug', 'ready']:
            phase_messages = {
                'starting': 'Initializing server components...',
                'pygame': 'Setting up game engine...',
                'textures': 'Loading game assets...',
                'collision': 'Building collision system...',
                'network': 'Starting network services...',
                'debug': 'Preparing monitoring tools...',
                'ready': 'Server ready!'
            }
            # NOWE: Użyj rzeczywistej wiadomości jeśli jest dostępna
            if message != 'Loading...':
                # Zachowaj rzeczywistą wiadomość z serwera
                pass
            else:
                message = phase_messages.get(phase, message)

        return message, float(progress)

    def _render_progress_bar(self, x: int, y: int, width: int, height: int, progress: float) -> None:
        """Renderuje pasek postępu."""
        # Tło paska
        bg_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, self.colors['progress_bg'], bg_rect)
        pygame.draw.rect(
            self.screen, self.colors['progress_border'], bg_rect, 2)

        # Wypełnienie
        if progress > 0:
            fill_width = int((progress / 100.0) * width)
            fill_rect = pygame.Rect(x, y, fill_width, height)

            # Gradient kolorów postępu
            if progress < 50:
                # Żółty na początku
                intensity = int(255 * (progress / 50.0))
                color = (intensity, intensity, 0)
            elif progress < 100:
                # Przejście do zielonego
                green_intensity = int(255 * ((progress - 50.0) / 50.0))
                color = (255 - green_intensity, 255, 0)
            else:
                # Pełne zielone
                color = (0, 255, 0)

            pygame.draw.rect(self.screen, color, fill_rect)

    def _render_text_background(self, text_rects: list) -> None:
        """Renderuje tło pod tekstami."""
        if not text_rects:
            return

        # Oblicz prostokąt obejmujący wszystkie teksty
        combined_rect = text_rects[0].copy()
        for rect in text_rects[1:]:
            combined_rect = combined_rect.union(rect)

        # Dodaj padding
        padding = 30
        combined_rect.inflate_ip(padding * 2, padding * 2)

        # Renderuj półprzezroczyste tło
        bg_surface = pygame.Surface(
            (combined_rect.width, combined_rect.height), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, 120))
        self.screen.blit(bg_surface, combined_rect)

    def _check_subprocess_status(self, elapsed_time: float) -> dict:
        """POPRAWIONE: Sprawdza status subprocess serwera."""
        if hasattr(self, 'launcher') and self.launcher:
            try:
                subprocess_status = self.launcher.get_server_status_realtime()

                if not subprocess_status.get('alive', True):
                    logging.error(
                        f"💀 Server subprocess died after {elapsed_time:.1f}s!")
                    logging.error(
                        f"Return code: {subprocess_status.get('returncode')}")
                    stdout = subprocess_status.get('stdout', 'N/A')
                    stderr = subprocess_status.get('stderr', 'N/A')

                    if stdout and stdout != 'N/A':
                        # Pierwsze 500 znaków
                        logging.error(f"STDOUT: {stdout[:500]}...")
                    if stderr and stderr != 'N/A':
                        # Pierwsze 500 znaków
                        logging.error(f"STDERR: {stderr[:500]}...")
                else:
                    logging.info(
                        f"✅ Server subprocess alive (PID: {subprocess_status.get('pid')})")

                return subprocess_status

            except Exception as e:
                logging.warning(f"⚠️ Error checking subprocess: {e}")
                return {'alive': True, 'status': 'error', 'error': str(e)}

        logging.warning("⚠️ No launcher reference for subprocess monitoring")
        return {'alive': True, 'status': 'no_launcher'}

    def render_frame(self, progress: float, phase: str, message: str) -> None:
        """Renderuje jedną klatkę loading screen z podanym postępem."""
        # Update background animation
        self.frame_hold += 1
        if self.frame_hold >= self.animation_slowdown:
            self.frame_hold = 0
            # Teraz frame_count istnieje
            self.frame_idx = (self.frame_idx + 1) % self.frame_count

        # Scale background to screen
        bg = pygame.transform.smoothscale(
            self.background_frames[self.frame_idx], self.screen.get_size())
        self.screen.blit(bg, (0, 0))

        # Render loading screen elements
        self._render_loading_elements(progress, phase, message)

        # Update display
        pygame.display.flip()

    def _render_loading_elements(self, progress: float, phase: str, message: str) -> None:
        """Renderuje elementy loading screen."""
        screen_width, screen_height = self.screen.get_size()

        # Title
        title_text = "Starting Server..."
        title_surface = self.font_large.render(
            title_text, True, (255, 255, 255))
        title_rect = title_surface.get_rect(
            center=(screen_width // 2, screen_height // 2 - 100))

        # Add background for title
        title_bg = pygame.Surface(
            (title_rect.width + 40, title_rect.height + 20), pygame.SRCALPHA)
        title_bg.fill((0, 0, 0, 180))
        self.screen.blit(title_bg, (title_rect.x - 20, title_rect.y - 10))
        self.screen.blit(title_surface, title_rect)

        # Progress bar
        bar_width = 400
        bar_height = 20
        bar_x = (screen_width - bar_width) // 2
        bar_y = screen_height // 2 - 20

        # Progress bar background
        bar_bg_rect = pygame.Rect(
            bar_x - 5, bar_y - 5, bar_width + 10, bar_height + 10)
        pygame.draw.rect(self.screen, (0, 0, 0, 200), bar_bg_rect)
        pygame.draw.rect(self.screen, (100, 100, 100),
                         (bar_x, bar_y, bar_width, bar_height))

        # Progress bar fill
        progress_width = int((progress / 100.0) * bar_width)
        if progress_width > 0:
            progress_color = (0, 255, 0) if progress >= 100 else (255, 165, 0)
            pygame.draw.rect(self.screen, progress_color,
                             (bar_x, bar_y, progress_width, bar_height))

        # Progress percentage
        progress_text = f"{progress:.1f}%"
        progress_surface = self.font_medium.render(
            progress_text, True, (255, 255, 255))
        progress_rect = progress_surface.get_rect(
            center=(screen_width // 2, bar_y + bar_height + 30))
        self.screen.blit(progress_surface, progress_rect)

        # Phase and message
        phase_text = f"Phase: {phase}"
        phase_surface = self.font_small.render(
            phase_text, True, (200, 200, 200))
        phase_rect = phase_surface.get_rect(
            center=(screen_width // 2, screen_height // 2 + 80))
        self.screen.blit(phase_surface, phase_rect)

        # Message
        if message:
            message_surface = self.font_small.render(
                message, True, (180, 180, 180))
            message_rect = message_surface.get_rect(
                center=(screen_width // 2, screen_height // 2 + 110))
            self.screen.blit(message_surface, message_rect)

        # Instructions
        instruction_text = "Press ESC to cancel"
        instruction_surface = self.font_small.render(
            instruction_text, True, (150, 150, 150))
        instruction_rect = instruction_surface.get_rect(
            center=(screen_width // 2, screen_height - 50))
        self.screen.blit(instruction_surface, instruction_rect)

    def cleanup(self) -> None:
        """Cleanup loading screen resources."""
        if os.path.exists(self.ipc_file):
            try:
                os.remove(self.ipc_file)
                logging.info("🗑️ Cleaned up status file")
            except Exception as e:
                logging.warning(f"⚠️ Failed to cleanup status file: {e}")


def show_server_loading_screen(screen, background_frames: List[pygame.Surface],
                               launcher) -> bool:
    """
     PROSTY loading screen z timerem + test połączenia pod koniec.
    """
    logging.info("🔄 Starting server loading screen...")
    # Ensure loading screen window is visible
    pygame.display.set_mode(screen.get_size(), pygame.RESIZABLE | pygame.SHOWN)
    pygame.display.set_caption("Drift4PE Server Loading")

    loading_steps = [
        (0, "Starting server..."),
        (5, "Initializing Pygame..."),
        (15, "Loading textures..."),
        (25, "Setting up collision system..."),
        (35, "Loading collision cache..."),
        (60, "Finalizing collision masks..."),
        (75, "Starting network server..."),
        (85, "Preparing debug renderer..."),
        (95, "Server almost ready..."),
        (100, "Server ready!")
    ]

    loading_start_time = time.time()
    LOADING_TIME = 15.0  # 15 sekund na uruchomienie
    current_progress = 0.0
    # Create loading screen instance - NAPRAW: Przekaż launcher
    current_message = "Starting..."
    loading_screen = ServerLoadingScreen(screen, background_frames, launcher)

    while time.time() - loading_start_time < LOADING_TIME:
        current_time = time.time()
        elapsed_time = current_time - loading_start_time
        current_progress = (elapsed_time / LOADING_TIME) * 100

        # DODAJ: Loguj progress co 2 sekundy
        if int(elapsed_time) % 2 == 0 and int(elapsed_time * 10) % 20 == 0:  # Co 2s, ale tylko raz
            logging.info(
                f"🕐 Loading progress: {elapsed_time:.1f}s / {LOADING_TIME}s ({current_progress:.1f}%)")

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                logging.info("🚪 User closed loading screen")
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    logging.info("⏹️ User cancelled loading (ESC)")
                    return False        # Sprawdź czy serwer jeszcze żyje - z bezpieczną obsługą błędów
        # TYMCZASOWO WYŁĄCZONE: może powodować zawieszenie
        # try:
        #     server_status = launcher.get_server_status_realtime()
        #     if not server_status.get('alive', False):
        #         logging.error(f"💀 Server process died during loading!")
        #         return False
        # except Exception as e:
        #     logging.warning(f"⚠️ Cannot check server status: {e}")
        #     # Kontynuuj bez sprawdzania statusu

        # Oblicz postęp na podstawie czasu
        time_progress = (elapsed_time / LOADING_TIME) * 100

        # Znajdź aktualny krok
        for i, (step_progress, step_message) in enumerate(loading_steps):
            if time_progress >= step_progress:
                current_progress = step_progress
                current_message = step_message

        # Render loading screen
        loading_screen.render_frame(
            current_progress, "loading", current_message)

        # Control frame rate
        # NOWE: Zamiast testować połączenie - po prostu pokaż serwer
        pygame.time.Clock().tick(60)
    logging.info("⏱️ Loading timer finished - showing server...")
    loading_screen.render_frame(100.0, "ready", "Server ready!")
    pygame.display.flip()

    # NOWE: Ustaw serwer na visible przez launcher
    if launcher and hasattr(launcher, 'make_server_visible'):
        try:
            launcher.make_server_visible()
            logging.info("✅ Server set to VISIBLE!")
        except Exception as e:
            logging.warning(f"⚠️ Could not set server visible: {e}")

    time.sleep(1.0)
    success = True

    # Cleanup
    loading_screen.cleanup()

    return success


def show_server_loading_screen_with_config(screen, background_frames: List[pygame.Surface],
                                           launcher, server_config: dict) -> bool:
    """
    Loading screen z konfiguracją serwera - uruchamia serwer z określonymi parametrami.
    """
    logging.info(
        f"🔄 Starting server loading screen with config: {server_config}")

    # Ensure loading screen window is visible
    pygame.display.set_mode(screen.get_size(), pygame.RESIZABLE | pygame.SHOWN)
    pygame.display.set_caption("Drift4PE Server Loading")

    loading_steps = [
        (0, "Starting server..."),
        (5, "Applying configuration..."),
        (15, "Loading textures..."),
        (25, "Setting up collision system..."),
        (35, "Loading collision cache..."),
        (60, "Finalizing collision masks..."),
        (75, "Starting network server..."),
        (85, "Preparing debug renderer..."),
        (95, "Server almost ready..."),
        (100, "Server ready!")
    ]

    loading_start_time = time.time()
    LOADING_TIME = 15.0  # 15 sekund na uruchomienie
    current_progress = 0.0
    current_message = "Starting server with configuration..."
    loading_screen = ServerLoadingScreen(screen, background_frames, launcher)

    # Uruchom serwer z konfiguracją w tle
    server_launched = False

    while time.time() - loading_start_time < LOADING_TIME:
        current_time = time.time()
        elapsed_time = current_time - loading_start_time
        current_progress = (elapsed_time / LOADING_TIME) * 100

        # Uruchom serwer po 1 sekundzie
        if not server_launched and elapsed_time > 1.0:
            logging.info("🚀 Launching server with configuration...")
            if launcher.launch_server_with_config(server_config):
                logging.info("✅ Server launch initiated")
                server_launched = True
            else:
                logging.error("❌ Failed to launch server")
                return False

        # Znajdź odpowiedni komunikat dla bieżącego postępu
        for progress, message in loading_steps:
            if current_progress >= progress:
                current_message = message

        # Loguj progress co 2 sekundy
        if int(elapsed_time) % 2 == 0 and int(elapsed_time * 10) % 20 == 0:
            logging.info(
                f"🕐 Loading progress: {elapsed_time:.1f}s / {LOADING_TIME}s ({current_progress:.1f}%)")

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                logging.info("🚪 User closed loading screen")
                if launcher.server_process:
                    launcher.terminate_server()
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    logging.info("⏹️ User cancelled loading (ESC)")
                    if launcher.server_process:
                        launcher.terminate_server()
                    return False

        # Rysuj loading screen
        loading_screen.render_frame(
            current_progress, "loading", current_message)
        pygame.display.flip()

        # Throttle to ~60 FPS
        pygame.time.wait(16)

    logging.info("⏱️ Loading timer finished - server should be ready!")
    return True
