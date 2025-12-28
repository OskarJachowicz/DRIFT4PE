"""
Moduł zawierający klasę Player reprezentującą gracza w grze Drift4PE.
"""

import math
from typing import List, Optional
import logging
import numpy as np  # NOWE: NumPy dla szybszych operacji matematycznych
import time

from . import config


class Player:
    """Reprezentuje gracza w grze."""

    def __init__(self, player_id: int, car_surfaces: Optional[List] = None, name: Optional[str] = None, track_surface: Optional[np.ndarray] = None, collision_system: Optional[object] = None):
        self.id = player_id
        self.name = name if name else f'Player {player_id}'
        # NOWE: Dodaj pole nickname (może być różne od name)
        self.nickname = name if name else f'Player {player_id}'
        self.track_surface = track_surface  # Inicjalizacja track_surface
        self.collision_system = collision_system  # Inicjalizacja collision_system

        # Pozycja startowa - prosty grid (odwrócony: gracz 1 najdalej w X)
        col = (player_id - 1) // config.START_POS_CARS_PER_ROW
        row = (player_id - 1) % config.START_POS_CARS_PER_ROW

        # ODWRÓCONE: gracz 1 ma najwyższą wartość X (najdalej w przód)
        self.x = config.START_POS_BASE_X - col * config.START_POS_SPACING_X
        self.y = config.START_POS_BASE_Y + row * config.START_POS_SPACING_Y

        self.last_valid_x = self.x
        self.last_valid_y = self.y

        # Fizyka ruchu
        self.speed = 0.0
        self.track_pos = 0.0
        self.rotation = 0.0
        self.angular_velocity = 0.0        # Tekstura i hitbox
        # POPRAWIONE: Nie ustawiaj domyślnej tekstury na podstawie ID gracza
        # Pozwól klientowi wybrać auto za pomocą car_selection message
        self.tex_idx = 0  # Domyślnie auto 0, będzie ustawione przez klienta
        self._car_hitbox = None  # Zabezpieczenia
        self.out_of_bounds_count = 0

        self.current_lap = 0  # ZMIANA: Zaczynamy od 0, nie -1
        self.distance_from_finish = 0.0
        self.last_finish_cross_time = 0.0
        self.lap_valid = True

        # NOWE: System checkpointów
        self.checkpoints_completed = set()  # Zestaw ID przejśtych checkpointów
        self.last_checkpoint_time = {}  # checkpoint_id -> timestamp
        self.checkpoint_progress = 0.0  # Postęp w checkpointach (0.0-1.0)
        self.race_finished = False
        self.finish_time = None
        self.race_start_time = None  # ZMIANA: Będzie ustawiony przez serwer po odliczaniu
        self.lap_start_time = None   # ZMIANA: Będzie ustawiony przez serwer po odliczaniu

        # NOWE: Tracking kierunku dla walidacji mety
        self.last_positions = []  # Historia pozycji dla sprawdzania kierunku
        self.max_position_history = 10  # Ile pozycji pamiętać

    def update_physics(self, keys: List[str]) -> bool:
        """Aktualizuje fizykę gracza na podstawie wciśniętych klawiszy."""
        # NOWE: Blokuj ruch po ukończeniu wyścigu
        if self.race_finished:
            return False

        self._update_acceleration(keys)
        self._update_steering(keys)
        self._update_movement()
        self._update_rotation()
        self._check_bounds_safety()
        self._update_lap_system()  # NOWE: Aktualizuj system okrążeń
        return True

    def _update_acceleration(self, keys: List[str]) -> None:
        """Aktualizuje przyspieszenie."""
        if not hasattr(self, 'w_hold_ticks'):
            self.w_hold_ticks = 0
        if not hasattr(self, 's_hold_ticks'):
            self.s_hold_ticks = 0

        if 'w' in keys:
            self.w_hold_ticks += 1
            self.s_hold_ticks = 0
            hold_multiplier = min(
                1.0 + self.w_hold_ticks * config.ACCELERATION_HOLD_INCREASE,
                config.ACCELERATION_MAX_HOLD_MULTIPLIER
            )
            self.speed += config.ACCELERATION_BASE * hold_multiplier
        elif 's' in keys:
            self.s_hold_ticks += 1
            self.w_hold_ticks = 0
            hold_multiplier = min(
                1.0 + self.s_hold_ticks * config.ACCELERATION_HOLD_INCREASE,
                config.ACCELERATION_MAX_HOLD_MULTIPLIER
            )
            backward_acceleration = config.ACCELERATION_BASE * 2.5
            self.speed -= backward_acceleration * hold_multiplier
        else:
            self.w_hold_ticks = 0
            self.s_hold_ticks = 0
            friction = config.FRICTION
            if self.speed > 0:
                self.speed = max(0.0, self.speed - friction)
            elif self.speed < 0:
                self.speed = min(0.0, self.speed + friction)

        self.speed = max(config.MAX_SPEED_BACKWARD, min(
            self.speed, config.MAX_SPEED_FORWARD))

    def _update_steering(self, keys: List[str]) -> None:
        """Aktualizuje sterowanie."""
        if not hasattr(self, 'a_hold_ticks'):
            self.a_hold_ticks = 0
        if not hasattr(self, 'd_hold_ticks'):
            self.d_hold_ticks = 0

        base_steer_angle = config.STEERING_TORQUE * 0.02
        speed_abs = abs(self.speed)
        max_speed = max(config.MAX_SPEED_FORWARD,
                        abs(config.MAX_SPEED_BACKWARD))
        speed_ratio = speed_abs / max_speed if max_speed > 0 else 0

        steering_efficiency = config.MIN_STEER_EFF + \
            (1.0 - config.MIN_STEER_EFF) * (1.0 - speed_ratio)
        base_steer_angle *= steering_efficiency

        if 'a' in keys:
            self.a_hold_ticks += 1
            self.d_hold_ticks = 0
            hold_multiplier = min(
                1.0 + self.a_hold_ticks * config.STEERING_HOLD_INCREASE,
                config.MAX_STEERING_FACTOR
            )
            final_steer_angle = base_steer_angle * hold_multiplier

            if self.speed < 0:
                self.angular_velocity = final_steer_angle
            else:
                self.angular_velocity = -final_steer_angle

        elif 'd' in keys:
            self.d_hold_ticks += 1
            self.a_hold_ticks = 0
            hold_multiplier = min(
                1.0 + self.d_hold_ticks * config.STEERING_HOLD_INCREASE,
                config.MAX_STEERING_FACTOR
            )
            final_steer_angle = base_steer_angle * hold_multiplier

            if self.speed < 0:
                self.angular_velocity = -final_steer_angle
            else:
                self.angular_velocity = final_steer_angle
        else:
            self.a_hold_ticks = 0
            self.d_hold_ticks = 0
            self.angular_velocity = 0.0

    def _update_rotation(self) -> None:
        """Aktualizuje rotację na podstawie prędkości kątowej."""
        delta_time = 1 / config.BROADCAST_FPS
        self.rotation = (
            self.rotation + self.angular_velocity * delta_time) % 360

    def _update_movement(self) -> None:
        """Aktualizuje pozycję na podstawie prędkości i kierunku - ZOPTYMALIZOWANE z NumPy."""
        # NOWE: Używamy NumPy dla szybkich obliczeń trygonometrycznych
        theta = np.radians(self.rotation)
        direction_vector = np.array(
            [np.cos(theta), np.sin(theta)], dtype=np.float64)
        movement = direction_vector * self.speed * config.MOVEMENT_FACTOR

        current_pos = np.array([self.x, self.y], dtype=np.float64)
        new_pos = current_pos + movement

        # Aktualizuj last_valid_position PRZED zmianą pozycji
        if self._is_position_safe(new_pos[0], new_pos[1]):
            self.last_valid_x, self.last_valid_y = self.x, self.y
            self.out_of_bounds_count = 0

        # NOWE: Zapisz pozycję do historii (przed aktualizacją)
        self.last_positions.append((self.x, self.y))
        if len(self.last_positions) > self.max_position_history:
            self.last_positions.pop(0)

        # Aktualizuj pozycję z ograniczeniem do granic mapy (NumPy clip)
        bounds_min = np.array([config.MIN_X, config.MIN_Y])
        bounds_max = np.array([config.MAX_X, config.MAX_Y])
        clipped_pos = np.clip(new_pos, bounds_min, bounds_max)

        self.x, self.y = float(clipped_pos[0]), float(clipped_pos[1])
        self.track_pos += self.speed * config.MOVEMENT_FACTOR

    def _is_position_safe(self, x: float, y: float) -> bool:
        """Sprawdza czy pozycja jest bezpieczna (na torze) - używa systemu masek."""

        # Sprawdź, czy pozycja znajduje się na torze
        if self.track_surface is None:
            logging.error(
                "track_surface is None. Cannot check position safety.")
            return False

        if self.collision_system is None:
            logging.error(
                "collision_system is None. Cannot check position safety.")
            return False

        scale_x = self.track_surface.get_width() / config.MAX_X
        scale_y = self.track_surface.get_height() / config.MAX_Y

        scaled_x = int(x * scale_x)
        scaled_y = int(y * scale_y)

        # Sprawdź granice skalowanej powierzchni
        if (scaled_x < 0 or scaled_y < 0 or
            scaled_x >= self.track_surface.get_width() or
                scaled_y >= self.track_surface.get_height()):
            logging.debug(
                f"Pozycja poza powierzchnią toru: ({x}, {y}) -> ({scaled_x}, {scaled_y})")
            return False

        # Sprawdź czy jest bariera (jeśli tak, pozycja niebezpieczna)
        if self.collision_system.barrier_mask.get_at((scaled_x, scaled_y)):
            logging.debug(f"Pozycja na barierze: ({x}, {y})")
            return False

        return True

    def _check_bounds_safety(self) -> None:
        """Sprawdza czy gracz nie wyszedł poza bezpieczne granice."""
        if not self._is_position_safe(self.x, self.y):
            self.out_of_bounds_count += 1

            if self.out_of_bounds_count >= 3:
                logging.warning(f"Gracz {self.id} poza torem! Teleportacja: "
                                f"({self.x:.1f}, {self.y:.1f}) -> ({self.last_valid_x:.1f}, {self.last_valid_y:.1f})")

                if self._is_position_safe(self.last_valid_x, self.last_valid_y):
                    self.x = self.last_valid_x
                    self.y = self.last_valid_y
                else:
                    logging.warning(
                        f"Gracz {self.id}: last_valid też niebezpieczna - zatrzymanie na miejscu")

                self.speed = 0
                self.angular_velocity = 0
                self.out_of_bounds_count = 0

    def _is_crossing_finish_line(self) -> bool:
        """Sprawdza czy gracz przekracza linię mety używając systemu masek."""
        try:
            from utils.collision_masks import check_finish_line_crossing

            # Sprawdź czy gracz jest w obszarze mety według maski
            is_at_finish = check_finish_line_crossing(self.x, self.y)

            if is_at_finish:
                # Użyj konfigurowanych parametrów
                min_speed = getattr(config, 'FINISH_MIN_SPEED', 1.0)

                if abs(self.speed) > min_speed:
                    # Sprawdź kierunek ruchu
                    if self._is_moving_forward_through_finish():
                        logging.info(f"🏁 Gracz {self.id}: PRZEKRACZA METĘ! "
                                     f"Pozycja: ({self.x:.1f}, {self.y:.1f}), "
                                     f"Prędkość: {self.speed:.1f}, "
                                     f"Kierunek: do przodu")
                        return True
                    else:
                        logging.debug(f"Gracz {self.id}: Jedzie przez metę w złym kierunku "
                                      f"(speed: {self.speed:.2f}, rotation: {self.rotation:.1f})")
                else:
                    logging.debug(
                        f"Gracz {self.id}: Za mała prędkość przy mecie: {self.speed:.1f} < {min_speed}")

            return False

        except ImportError:
            logging.warning(
                "System masek niedostępny - sprawdzanie mety wyłączone")
            return False
        except Exception as e:
            logging.warning(f"Błąd sprawdzania mety: {e}")
            return False

    def _is_moving_forward_through_finish(self) -> bool:
        """ULEPSZONE: Sprawdza czy gracz jedzie do przodu przez metę."""
        # Użyj konfigurowanych parametrów
        direction_threshold = getattr(
            config, 'FINISH_DIRECTION_THRESHOLD', 0.5)

        # Sprawdzenie 1: Czy prędkość jest dodatnia
        if self.speed <= 0:
            logging.debug(
                f"Gracz {self.id}: Prędkość ujemna/zero: {self.speed:.2f}")
            return False        # Sprawdzenie 2: Historia pozycji - ZOPTYMALIZOWANE z NumPy
        if len(self.last_positions) >= 3:
            recent_positions = self.last_positions[-3:]

            # NOWE: Używamy NumPy dla obliczeń wektorowych
            current_pos = np.array([self.x, self.y], dtype=np.float64)
            start_pos = np.array(recent_positions[0], dtype=np.float64)
            movement_vector = current_pos - start_pos

            # Sprawdź czy jest wystarczający ruch
            movement_magnitude = np.linalg.norm(movement_vector)
            if movement_magnitude < 0.5:
                # Za mały ruch - załóż że OK
                return True

            # Oblicz kierunek samochodu (NumPy)
            theta = np.radians(self.rotation)
            car_direction = np.array(
                [np.cos(theta), np.sin(theta)], dtype=np.float64)

            # Znormalizuj kierunek ruchu
            movement_direction = movement_vector / movement_magnitude

            # Iloczyn skalarny (NumPy)
            dot_product = np.dot(movement_direction, car_direction)

            if dot_product > direction_threshold:
                return True
            else:
                logging.debug(
                    f"Gracz {self.id}: Kierunek niezgodny (dot: {dot_product:.2f} < {direction_threshold})")
                return False        # Fallback: tylko prędkość dodatnia
        return self.speed > getattr(config, 'FINISH_MIN_SPEED', 1.0)

    def _update_lap_system(self) -> None:
        """Aktualizuje system okrążeń i sprawdza przekroczenie mety - z systemem checkpointów."""
        # NOWE: Sprawdź checkpointy jeśli system jest włączony
        if config.CHECKPOINT_ENABLED:
            self._update_checkpoint_system()

        # Aktualizuj odległość od mety (zachowane dla kompatybilności)
        self._update_distance_from_finish()

        # Walidacja okrążenia - ZMIENIONA logika z checkpointami
        if config.CHECKPOINT_ENABLED:
            # Z checkpointami: sprawdź czy przeszedł przez wszystkie
            from utils.checkpoint_system import can_player_complete_lap
            self.lap_valid = can_player_complete_lap(self.id)
        else:
            # Stara logika: odległość od mety
            if self.distance_from_finish > config.LAP_VALIDATION_DISTANCE:
                if not self.lap_valid:
                    logging.debug(
                        f"Gracz {self.id}: Okrążenie znów ważne - odległość: {self.distance_from_finish:.1f}")
                self.lap_valid = True

        # Sprawdź czy gracz przekroczył metę
        if self._is_crossing_finish_line():
            current_time = time.time()
            cooldown = getattr(config, 'FINISH_COOLDOWN', 2.0)

            logging.debug(f"Gracz {self.id}: Wykryto przekroczenie mety! "
                          f"Lap valid: {self.lap_valid}, "
                          f"Odległość: {self.distance_from_finish:.1f}, "
                          f"Cooldown: {current_time - self.last_finish_cross_time:.1f}s")

            # Sprawdź cooldown
            if current_time - self.last_finish_cross_time > cooldown:
                # Sprawdź czy okrążenie może być zaliczone
                if self.lap_valid:
                    self._complete_lap(current_time)
                    self.last_finish_cross_time = current_time

                    # NOWE: Reset checkpointów po ukończeniu okrążenia
                    if config.CHECKPOINT_ENABLED:
                        from utils.checkpoint_system import reset_player_checkpoints
                        reset_player_checkpoints(self.id)
                        logging.debug(
                            f"Gracz {self.id}: Checkpointy zresetowane po okrążeniu")
                elif config.CHECKPOINT_ENABLED:
                    from utils.checkpoint_system import checkpoint_system
                    missing = len(checkpoint_system.checkpoints) - \
                        len(checkpoint_system.player_checkpoints.get(self.id, set()))
                    logging.info(
                        f"Gracz {self.id}: Okrążenie nieważne - brakuje {missing} checkpointów")
                else:
                    logging.info(
                        f"Gracz {self.id}: Okrążenie nieważne - odległość: {self.distance_from_finish:.1f} < {config.LAP_VALIDATION_DISTANCE}")

    def _update_checkpoint_system(self) -> None:
        """Aktualizuje system checkpointów dla gracza."""
        try:
            from utils.checkpoint_system import check_player_checkpoint

            # Sprawdź czy przeszedł przez checkpoint
            checkpoint_id = check_player_checkpoint(
                self.id, self.x, self.y, self.speed)

            if checkpoint_id is not None:
                # Użyj lokalnej metody do dodania checkpointu
                self.add_checkpoint(checkpoint_id)

        except ImportError:
            logging.warning("System checkpointów niedostępny")
        except Exception as e:
            logging.warning(
                f"Błąd systemu checkpointów dla gracza {self.id}: {e}")

    def _update_distance_from_finish(self) -> None:
        """Aktualizuje odległość gracza od linii mety - dla kompatybilności."""
        try:
            # Oblicz odległość od mety
            finish_x = getattr(config, 'FINISH_LINE_X_MIN', config.MAX_X - 100)
            finish_y = getattr(config, 'FINISH_LINE_Y', config.MAX_Y - 100)

            # Prosta odległość euklidesowa
            dx = self.x - finish_x
            dy = self.y - finish_y
            self.distance_from_finish = math.sqrt(dx * dx + dy * dy)

        except Exception as e:
            logging.debug(f"Błąd obliczania odległości od mety: {e}")
            self.distance_from_finish = 0.0

    def _complete_lap(self, current_time: float) -> None:
        """Kończy okrążenie gracza - NAPRAWIONA logika."""
        old_lap = self.current_lap
        self.current_lap += 1

        # Reset walidacji okrążenia
        self.lap_valid = False

        # NOWE: Zapisz czas okrążenia
        if hasattr(self, 'lap_start_time'):
            self.last_lap_time = current_time - self.lap_start_time
        else:
            self.last_lap_time = 0.0

        # Reset czasu okrążenia
        self.lap_start_time = current_time

        # NAPRAWIONE: Sprawdź czy wyścig został ukończony - używa config tylko jako fallback
        # Fallback do config jeśli nie ma server config
        total_laps = getattr(config, 'TOTAL_LAPS', 3)
        if self.current_lap >= total_laps and not self.race_finished:
            self.race_finished = True
            # ZMIANA: Czas relatywny do startu
            self.finish_time = current_time - self.race_start_time
            logging.info(
                f"🏆 Gracz {self.id} ukończył wyścig! Czas: {self.finish_time:.2f}s, Okrążenia: {self.current_lap}/{total_laps}")

        logging.info(
            f"🏁 Gracz {self.id}: OKRĄŻENIE ZALICZONE! {old_lap} -> {self.current_lap}, Czas okrążenia: {getattr(self, 'last_lap_time', 0):.2f}s")

    def get_display_lap(self) -> int:
        """Zwraca numer okrążenia do wyświetlenia w HUD - NAPRAWIONE."""
        total_laps = getattr(config, 'TOTAL_LAPS', 3)  # Fallback do config
        if self.race_finished:
            return total_laps  # ZMIANA: Pokazuj maksymalną liczbę po ukończeniu
        # ZMIANA: Nie przekraczaj maksimum
        return min(self.current_lap + 1, total_laps)

    def get_race_time(self) -> float:
        """NOWE: Zwraca aktualny czas wyścigu."""
        if self.race_finished and self.finish_time:
            return self.finish_time
        # ZMIANA: Zwróć 0 jeśli wyścig się nie rozpoczął
        if self.race_start_time is None:
            return 0.0
        return time.time() - self.race_start_time

    def get_formatted_race_time(self) -> str:
        """NOWE: Zwraca sformatowany czas wyścigu."""
        race_time = self.get_race_time()
        minutes = int(race_time // 60)
        seconds = race_time % 60
        return f"{minutes:02d}:{seconds:05.2f}"

    def get_current_lap_time(self) -> float:
        """NOWE: Zwraca czas aktualnego okrążenia."""
        # ZMIANA: Zwróć 0 jeśli wyścig się nie rozpoczął
        if not hasattr(self, 'lap_start_time') or self.lap_start_time is None:
            return 0.0
        return time.time() - self.lap_start_time

    def get_formatted_lap_time(self) -> str:
        """NOWE: Zwraca sformatowany czas aktualnego okrążenia."""
        lap_time = self.get_current_lap_time()
        minutes = int(lap_time // 60)
        seconds = lap_time % 60
        return f"{minutes:02d}:{seconds:05.2f}"

    def get_lap_progress(self) -> float:
        """Zwraca postęp okrążenia (0.0 - 1.0) - używa checkpointów lub fallback."""
        if self.current_lap < 0:
            return 0.0

        # NOWE: Preferuj system checkpointów jeśli dostępny
        if config.CHECKPOINT_ENABLED:
            try:
                from utils.checkpoint_system import get_player_checkpoint_progress
                return get_player_checkpoint_progress(self.id)
            except ImportError:
                logging.debug(
                    "System checkpointów niedostępny - używam fallback")
            except Exception as e:
                # FALLBACK: Bez konkretnej pozycji mety używamy dolnej krawędzi
                logging.debug(f"Błąd checkpointów - używam fallback: {e}")
        finish_y = config.MAX_Y - 100  # Dolna część toru
        track_length = config.MAX_Y - finish_y
        if track_length <= 0:
            return 0.0

        progress = (config.MAX_Y - self.y) / track_length
        # NOWE: Używamy NumPy clip dla ograniczenia wartości
        return float(np.clip(progress, 0.0, 1.0))

    def set_car_hitbox(self, hitbox_points: List[tuple]) -> None:
        """Ustawia hitbox samochodu dla tego gracza."""
        self._car_hitbox = hitbox_points

    def get_car_hitbox(self) -> Optional[List[tuple]]:
        """Zwraca hitbox samochodu dla tego gracza."""
        return self._car_hitbox

    def to_dict(self) -> dict:
        """Konwertuje gracza do słownika do wysyłania przez sieć."""
        return {
            'id': self.id,
            # NOWE: Dodaj nickname
            'nickname': getattr(self, 'nickname', f'Player {self.id}'),
            'x': round(self.x, 1),
            'y': round(self.y, 1),
            'speed': round(self.speed, 2),
            'track_pos': round(self.track_pos, 1),
            'rotation': round(self.rotation),
            'angular_velocity': round(self.angular_velocity, 2),
            'tex_idx': self.tex_idx,
            'current_lap': self.current_lap,
            'display_lap': self.get_display_lap(),
            'lap_progress': round(self.get_lap_progress(), 3),
            'race_finished': self.race_finished,
            'finish_time': self.finish_time,
            # NOWE: Aktualny czas wyścigu
            'race_time': round(self.get_race_time(), 2),
            'formatted_time': self.get_formatted_race_time(),  # NOWE: Sformatowany czas
            # NOWE: Czas aktualnego okrążenia
            'current_lap_time': round(self.get_current_lap_time(), 2),
            # NOWE: Sformatowany czas okrążenia
            'formatted_lap_time': self.get_formatted_lap_time(),
            # NOWE: Czas ostatniego okrążenia
            'last_lap_time': round(getattr(self, 'last_lap_time', 0.0), 2),
        }

    def reset_to_start_position(self) -> None:
        """Resetuje gracza do pozycji startowej - NOWE dla systemu startowego."""
        # Oblicz pozycję startową tak samo jak w __init__
        col = (self.id - 1) // config.START_POS_CARS_PER_ROW
        row = (self.id - 1) % config.START_POS_CARS_PER_ROW

        # ODWRÓCONE: gracz 1 ma najwyższą wartość X (najdalej w przód)
        self.x = config.START_POS_BASE_X - col * config.START_POS_SPACING_X
        self.y = config.START_POS_BASE_Y + row * config.START_POS_SPACING_Y

        # Reset fizyki
        self.speed = 0.0
        self.rotation = 0.0
        self.angular_velocity = 0.0

        # Reset pozycji bezpiecznej
        self.last_valid_x = self.x
        self.last_valid_y = self.y

        # Reset systemu okrążeń
        self.current_lap = 0
        self.race_finished = False
        self.finish_time = None
        self.lap_valid = True
        self.distance_from_finish = 0.0
        # ZMIANA: Zresetuj czasy - będą ustawione przez serwer
        self.race_start_time = None
        self.lap_start_time = None

        logging.info(
            f"Gracz {self.id} zresetowany do pozycji startowej: ({self.x:.1f}, {self.y:.1f})")

    # NOWE: Metody do obsługi checkpointów
    def add_checkpoint(self, checkpoint_id: int) -> None:
        """Dodaje checkpoint do listy przejśtych checkpointów."""
        self.checkpoints_completed.add(checkpoint_id)
        self.last_checkpoint_time[checkpoint_id] = time.time()

        # Oblicz postęp
        if config.CHECKPOINT_ENABLED:
            total_checkpoints = len(config.CHECKPOINT_COLORS)
            if total_checkpoints > 0:
                self.checkpoint_progress = len(
                    self.checkpoints_completed) / total_checkpoints

        logging.info(f"Gracz {self.id}: Dodał checkpoint {checkpoint_id} "
                     f"({len(self.checkpoints_completed)} przejśtych, postęp: {self.checkpoint_progress:.1%})")

    def reset_checkpoints(self) -> None:
        """Resetuje wszystkie checkpointy gracza."""
        self.checkpoints_completed.clear()
        self.last_checkpoint_time.clear()
        self.checkpoint_progress = 0.0
        logging.debug(f"Gracz {self.id}: Checkpointy zresetowane")

    def has_checkpoint(self, checkpoint_id: int) -> bool:
        """Sprawdza czy gracz przeszedł przez dany checkpoint."""
        return checkpoint_id in self.checkpoints_completed

    def get_checkpoint_count(self) -> int:
        """Zwraca liczbę przejśtych checkpointów."""
        return len(self.checkpoints_completed)

    def can_complete_lap_local(self) -> bool:
        """Sprawdza czy gracz może ukończyć okrążenie na podstawie lokalnych checkpointów."""
        if not config.CHECKPOINT_ENABLED:
            return True

        total_checkpoints = len(config.CHECKPOINT_COLORS)
        if total_checkpoints == 0:
            return True

        completed_checkpoints = len(self.checkpoints_completed)
        return completed_checkpoints >= total_checkpoints

    def get_missing_checkpoints(self) -> List[int]:
        """Zwraca listę checkpointów, które gracz jeszcze nie przeszedł."""
        if not config.CHECKPOINT_ENABLED:
            return []

        total_checkpoints = len(config.CHECKPOINT_COLORS)
        all_checkpoints = set(range(total_checkpoints))
        missing = all_checkpoints - self.checkpoints_completed
        return sorted(list(missing))
