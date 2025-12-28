"""
System checkpointów dla prawidłowego liczenia okrążeń w grze Drift4PE.
Automatycznie wykrywa checkpointy na podstawie kolorów na mapie toru.
"""

import logging
import time
from typing import Dict, List, Tuple, Set, Optional
import pygame
import numpy as np

from utils import config


class CheckpointSystem:
    """System zarządzania checkpointami dla okrążeń."""

    def __init__(self):
        # checkpoint_id -> lista pozycji
        self.checkpoints: Dict[int, List[Tuple[int, int]]] = {}
        self.track_surface: Optional[pygame.Surface] = None
        # player_id -> set checkpoint_ids
        self.player_checkpoints: Dict[int, Set[int]] = {}
        # player_id -> checkpoint_id -> timestamp
        self.player_last_checkpoint_time: Dict[int, Dict[int, float]] = {}
        self.total_checkpoints = 0
        self.initialized = False

    def initialize(self, track_surface: pygame.Surface) -> bool:
        """Inicjalizuje system checkpointów poprzez skanowanie mapy."""
        if not config.CHECKPOINT_ENABLED:
            logging.info("System checkpointów wyłączony w konfiguracji")
            return False

        self.track_surface = track_surface
        return self._load_manual_checkpoints()

    def _scan_checkpoints(self) -> bool:
        """Skanuje mapę w poszukiwaniu checkpointów na podstawie kolorów."""
        if not self.track_surface:
            return False

        logging.info("🔍 Rozpoczynam skanowanie checkpointów na mapie...")
        start_time = time.time()

        width, height = self.track_surface.get_size()
        self.checkpoints.clear()

        # Skanuj każdy piksel mapy
        for x in range(0, width, 2):  # Co drugi piksel dla wydajności
            for y in range(0, height, 2):
                pixel = self.track_surface.get_at((x, y))[:3]  # RGB bez alpha

                # Sprawdź czy piksel pasuje do któregoś checkpointu
                checkpoint_id = self._get_checkpoint_id_for_color(pixel)
                if checkpoint_id is not None:
                    if checkpoint_id not in self.checkpoints:
                        self.checkpoints[checkpoint_id] = []
                    self.checkpoints[checkpoint_id].append((x, y))

        # Przetwórz wykryte checkpointy
        self.total_checkpoints = len(self.checkpoints)

        if self.total_checkpoints == 0:
            logging.warning("❌ Nie znaleziono żadnych checkpointów na mapie!")
            return False

        # Wyczyść i zoptymalizuj pozycje checkpointów
        for checkpoint_id in self.checkpoints:
            original_count = len(self.checkpoints[checkpoint_id])
            # Usuń duplikaty i zredukuj liczbę punktów
            self.checkpoints[checkpoint_id] = self._optimize_checkpoint_positions(
                self.checkpoints[checkpoint_id]
            )
            optimized_count = len(self.checkpoints[checkpoint_id])

            logging.info(f"✅ Checkpoint {checkpoint_id}: {optimized_count} pozycji "
                         f"(było {original_count}, kolor: {config.CHECKPOINT_COLORS[checkpoint_id]})")

        scan_time = time.time() - start_time
        logging.info(f"✅ Skanowanie checkpointów zakończone w {scan_time:.2f}s - "
                     f"znaleziono {self.total_checkpoints} checkpointów")

        self.initialized = True
        return True

    def _get_checkpoint_id_for_color(self, pixel_color: Tuple[int, int, int]) -> Optional[int]:
        """Sprawdza czy kolor piksela odpowiada checkpointowi i zwraca jego ID."""
        r, g, b = pixel_color
        tolerance = config.CHECKPOINT_COLOR_TOLERANCE

        for checkpoint_id, target_color in enumerate(config.CHECKPOINT_COLORS):
            target_r, target_g, target_b = target_color

            if (abs(r - target_r) <= tolerance and
                abs(g - target_g) <= tolerance and
                    abs(b - target_b) <= tolerance):
                return checkpoint_id

        return None

    def _optimize_checkpoint_positions(self, positions: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
        """Optymalizuje listę pozycji checkpointu, usuwając zbędne punkty."""
        if not positions:
            return []

        # Usuń duplikaty
        unique_positions = list(set(positions))

        # Jeśli jest zbyt wiele punktów, wybierz reprezentatywne
        max_points = 50  # Maksymalnie 50 punktów na checkpoint
        if len(unique_positions) > max_points:
            # Wybierz punkty równomiernie rozłożone
            step = len(unique_positions) // max_points
            unique_positions = unique_positions[::step]

        return unique_positions

    def register_player(self, player_id: int) -> None:
        """Rejestruje gracza w systemie checkpointów."""
        self.player_checkpoints[player_id] = set()
        self.player_last_checkpoint_time[player_id] = {}
        logging.debug(
            f"Gracz {player_id} zarejestrowany w systemie checkpointów")

    def unregister_player(self, player_id: int) -> None:
        """Wyrejestrowuje gracza z systemu checkpointów."""
        if player_id in self.player_checkpoints:
            del self.player_checkpoints[player_id]
        if player_id in self.player_last_checkpoint_time:
            del self.player_last_checkpoint_time[player_id]
        logging.debug(
            f"Gracz {player_id} wyrejestrowany z systemu checkpointów")

    def reset_player_checkpoints(self, player_id: int) -> None:
        """Resetuje checkpointy gracza (np. przy nowym okrążeniu)."""
        if player_id in self.player_checkpoints:
            self.player_checkpoints[player_id].clear()
        if player_id in self.player_last_checkpoint_time:
            self.player_last_checkpoint_time[player_id].clear()
        logging.debug(f"Checkpointy gracza {player_id} zresetowane")

    def check_checkpoint(self, player_id: int, player_x: float, player_y: float, player_speed: float) -> Optional[int]:
        """
        Sprawdza czy gracz przeszedł przez checkpoint.
        Zwraca ID checkpointu jeśli został przejśty, None w przeciwnym razie.
        """
        if not self.initialized or not config.CHECKPOINT_ENABLED:
            return None

        if player_id not in self.player_checkpoints:
            self.register_player(player_id)

        # Sprawdź minimalną prędkość
        if abs(player_speed) < config.CHECKPOINT_MIN_SPEED:
            return None

        # Przeskaluj pozycję gracza do rozmiaru mapy
        if not self.track_surface:
            return None

        scale_x = self.track_surface.get_width() / config.MAX_X
        scale_y = self.track_surface.get_height() / config.MAX_Y

        scaled_x = int(player_x * scale_x)
        scaled_y = int(player_y * scale_y)

        current_time = time.time()

        # Sprawdź każdy checkpoint
        for checkpoint_id, positions in self.checkpoints.items():
            # Sprawdź cooldown
            if (player_id in self.player_last_checkpoint_time and
                    checkpoint_id in self.player_last_checkpoint_time[player_id]):
                last_time = self.player_last_checkpoint_time[player_id][checkpoint_id]
                if current_time - last_time < config.CHECKPOINT_COOLDOWN:
                    continue

            # Sprawdź czy gracz jest w pobliżu checkpointu
            if self._is_near_checkpoint(scaled_x, scaled_y, positions):
                # Oznacz checkpoint jako przejśty
                self.player_checkpoints[player_id].add(checkpoint_id)
                self.player_last_checkpoint_time[player_id][checkpoint_id] = current_time

                logging.info(f"🏁 Gracz {player_id} przeszedł przez checkpoint {checkpoint_id} "
                             f"({len(self.player_checkpoints[player_id])}/{self.total_checkpoints})")

                return checkpoint_id

        return None

    def _is_near_checkpoint(self, x: int, y: int, checkpoint_positions: List[Tuple[int, int]]) -> bool:
        """Sprawdza czy pozycja jest blisko checkpointu."""
        radius_sq = config.CHECKPOINT_DETECTION_RADIUS ** 2

        for cp_x, cp_y in checkpoint_positions:
            distance_sq = (x - cp_x) ** 2 + (y - cp_y) ** 2
            if distance_sq <= radius_sq:
                return True

        return False

    def can_complete_lap(self, player_id: int) -> bool:
        """Sprawdza czy gracz może ukończyć okrążenie (przeszedł przez wszystkie checkpointy)."""
        if not self.initialized or player_id not in self.player_checkpoints:
            return True  # Fallback - pozwól na ukończenie jeśli system nie działa

        required_checkpoints = set(range(self.total_checkpoints))
        player_checkpoints = self.player_checkpoints[player_id]

        missing_checkpoints = required_checkpoints - player_checkpoints

        if missing_checkpoints:
            logging.debug(f"Gracz {player_id} nie może ukończyć okrążenia - "
                          f"brakuje checkpointów: {sorted(missing_checkpoints)}")
            return False

        return True

    def get_player_progress(self, player_id: int) -> float:
        """Zwraca postęp gracza w okrążeniu (0.0 - 1.0) na podstawie checkpointów."""
        if not self.initialized or player_id not in self.player_checkpoints:
            return 0.0

        if self.total_checkpoints == 0:
            return 0.0

        completed_checkpoints = len(self.player_checkpoints[player_id])
        return completed_checkpoints / self.total_checkpoints

    def get_stats(self) -> Dict:
        """Zwraca statystyki systemu checkpointów."""
        return {
            'initialized': self.initialized,
            'total_checkpoints': self.total_checkpoints,
            'registered_players': len(self.player_checkpoints),
            'checkpoint_positions': {
                cp_id: len(positions) for cp_id, positions in self.checkpoints.items()
            }
        }

    def generate_debug_info(self) -> str:
        """Generuje informacje debug do wyświetlenia."""
        if not self.initialized:
            return "Checkpointy: NIEAKTYWNE"

        lines = [f"Checkpointy: {self.total_checkpoints} aktywnych"]

        for player_id, checkpoints in self.player_checkpoints.items():
            progress = self.get_player_progress(player_id)
            lines.append(
                f"Gracz {player_id}: {len(checkpoints)}/{self.total_checkpoints} ({progress:.1%})")

        return "\n".join(lines)

    def _load_manual_checkpoints(self) -> bool:
        """Ładuje checkpointy z pliku track_manual_checkpoints.png."""
        import os
        from PIL import Image

        checkpoint_file = "assets/game/track_manual_checkpoints.png"

        if not os.path.exists(checkpoint_file):
            logging.warning(
                f"❌ Plik z checkpointami nie istnieje: {checkpoint_file}")
            logging.info("🔄 Przełączam na automatyczne skanowanie toru...")
            return self._scan_checkpoints()

        try:
            logging.info(f"🔍 Ładuję checkpointy z pliku: {checkpoint_file}")
            start_time = time.time()

            # Wczytaj obraz z checkpointami
            checkpoint_image = Image.open(checkpoint_file)
            if checkpoint_image.mode != 'RGB':
                checkpoint_image = checkpoint_image.convert('RGB')

            checkpoint_array = np.array(checkpoint_image)
            height, width = checkpoint_array.shape[:2]

            logging.info(f"📐 Wymiary obrazu checkpointów: {width}x{height}")

            self.checkpoints.clear()

            # Skanuj obraz w poszukiwaniu kolorów checkpointów
            for checkpoint_id, target_color in enumerate(config.CHECKPOINT_COLORS):
                target_color_array = np.array(target_color, dtype=np.uint8)
                tolerance = config.CHECKPOINT_COLOR_TOLERANCE

                # Znajdź piksele o tym kolorze
                diff = np.abs(checkpoint_array.astype(np.int16) -
                              target_color_array.astype(np.int16))
                matches = np.all(diff <= tolerance, axis=2)

                # Pobierz pozycje dopasowanych pikseli
                y_coords, x_coords = np.where(matches)

                if len(x_coords) > 0:
                    positions = list(zip(x_coords.tolist(), y_coords.tolist()))
                    self.checkpoints[checkpoint_id] = self._optimize_checkpoint_positions(
                        positions)

                    logging.info(f"✅ Checkpoint {checkpoint_id+1}: {len(self.checkpoints[checkpoint_id])} pozycji "
                                 f"(kolor: RGB{target_color})")
                else:
                    logging.warning(
                        f"❌ Checkpoint {checkpoint_id+1}: nie znaleziono (kolor: RGB{target_color})")

            self.total_checkpoints = len(self.checkpoints)

            if self.total_checkpoints == 0:
                logging.warning(
                    "❌ Nie znaleziono żadnych checkpointów w pliku!")
                return False

            # Sprawdź czy wszystkie checkpointy zostały znalezione
            missing_checkpoints = []
            for i in range(len(config.CHECKPOINT_COLORS)):
                if i not in self.checkpoints:
                    missing_checkpoints.append(i + 1)

            if missing_checkpoints:
                logging.warning(
                    f"⚠️ Brakuje checkpointów: {missing_checkpoints}")
                logging.info(
                    "💡 Uruchom 'python manual_checkpoint_helper.py' aby sprawdzić kolory")

            load_time = time.time() - start_time
            logging.info(f"✅ Ładowanie checkpointów zakończone w {load_time:.2f}s - "
                         f"znaleziono {self.total_checkpoints}/{len(config.CHECKPOINT_COLORS)} checkpointów")

            self.initialized = True
            return True

        except Exception as e:
            logging.error(f"❌ Błąd podczas ładowania checkpointów: {e}")
            logging.info("🔄 Przełączam na automatyczne skanowanie toru...")
            return self._scan_checkpoints()


# Globalna instancja systemu checkpointów
checkpoint_system = CheckpointSystem()


# API funkcje dla kompatybilności
def initialize_checkpoints(track_surface: pygame.Surface) -> bool:
    """Inicjalizuje system checkpointów."""
    return checkpoint_system.initialize(track_surface)


def register_player_for_checkpoints(player_id: int) -> None:
    """Rejestruje gracza w systemie checkpointów."""
    checkpoint_system.register_player(player_id)


def unregister_player_from_checkpoints(player_id: int) -> None:
    """Wyrejestrowuje gracza z systemu checkpointów."""
    checkpoint_system.unregister_player(player_id)


def reset_player_checkpoints(player_id: int) -> None:
    """Resetuje checkpointy gracza."""
    checkpoint_system.reset_player_checkpoints(player_id)


def check_player_checkpoint(player_id: int, x: float, y: float, speed: float) -> Optional[int]:
    """Sprawdza przejście gracza przez checkpoint."""
    return checkpoint_system.check_checkpoint(player_id, x, y, speed)


def can_player_complete_lap(player_id: int) -> bool:
    """Sprawdza czy gracz może ukończyć okrążenie."""
    return checkpoint_system.can_complete_lap(player_id)


def get_player_checkpoint_progress(player_id: int) -> float:
    """Zwraca postęp gracza w checkpointach."""
    return checkpoint_system.get_player_progress(player_id)


def get_checkpoint_stats() -> Dict:
    """Zwraca statystyki checkpointów."""
    return checkpoint_system.get_stats()
