import math
import logging
import random
import time
import os
import pickle
from typing import List, Tuple, Optional, Dict
import pygame
import numpy as np

from utils import config
# Dodano logikę ignorowania kolizji w obszarze mety
from utils.config import FINISH_LINE_RECT

# Funkcje pomocnicze z NumPy dla wydajności


def normalize_vector_np(vector: np.ndarray) -> np.ndarray:
    """Szybka normalizacja wektora używając NumPy"""
    norm = np.linalg.norm(vector)
    return vector / norm if norm > 0 else vector


def rotate_points_np(points: np.ndarray, angle_rad: float, center: np.ndarray) -> np.ndarray:
    """Szybka rotacja punktów używając macierzy rotacji NumPy"""
    cos_a, sin_a = np.cos(angle_rad), np.sin(angle_rad)
    rotation_matrix = np.array([[cos_a, -sin_a], [sin_a, cos_a]])

    # Przesuń do początku układu współrzędnych
    centered_points = points - center
    # Obróć
    rotated_points = np.dot(centered_points, rotation_matrix.T)
    # Przesuń z powrotem
    return rotated_points + center


def calculate_collision_vectors_np(pos1: np.ndarray, pos2: np.ndarray,
                                   vel1: np.ndarray, vel2: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Szybkie obliczenie wektorów kolizji używając NumPy"""
    # Wektor różnicy pozycji
    delta = pos2 - pos1
    distance = np.linalg.norm(delta)

    if distance == 0:
        normal = np.array([1.0, 0.0])
    else:
        normal = delta / distance

    # Składowe prędkości wzdłuż normalnej
    vel1_normal = np.dot(vel1, normal)
    vel2_normal = np.dot(vel2, normal)

    return normal, np.array([vel1_normal]), np.array([vel2_normal])


class MaskCollisionSystem:
    """System kolizji oparty na maskach pygame z cache'owaniem"""

    def __init__(self):
        # Cache masek samochodów
        self.car_mask_cache: Dict[Tuple[int, int], pygame.mask.Mask] = {}
        self.car_surface_cache: Dict[int, pygame.Surface] = {}
        self.cache_access_order: List[Tuple[int, int]] = []

        # Maski podstawowe
        self.barrier_mask: Optional[pygame.mask.Mask] = None
        self.track_surface: Optional[pygame.Surface] = None
        self.base_car_masks: List[pygame.mask.Mask] = []
        self.meta_mask: Optional[pygame.mask.Mask] = None

        # Statystyki wydajności
        self.collision_checks = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.cache_evictions = 0

        # Cache optymalizacji
        self.basic_rotation_cache: Dict[Tuple[int, int], pygame.mask.Mask] = {}
        self.outline_cache: Dict[int, List[Tuple[int, int]]] = {}
        self.mask_size_cache: Dict[int, Tuple[int, int]] = {}

        # Konfiguracja
        self.max_cache_size = config.MASK_CACHE_SIZE
        self.rotation_precision = config.MASK_ROTATION_PRECISION
        self.use_fast_rotation = True
        self.basic_rotation_step = 45

        # Debug
        self.debug_enabled = False
        self.debug_output_dir = "debug_masks"

    def initialize_track_mask(self, track_surface: pygame.Surface) -> None:
        """Inicjalizuje maskę bariery z cache'owaniem"""
        self.track_surface = track_surface

        # Sprawdź lokalny cache
        cache_dir = "cache"
        cache_filename = os.path.join(cache_dir, "track_mask.pkl")
        os.makedirs(cache_dir, exist_ok=True)

        if os.path.exists(cache_filename):
            if self._load_mask_from_cache(cache_filename, track_surface.get_size()):
                self._generate_additional_masks()
                return

        # Fallback: generuj maskę lokalnie
        logging.info("Generowanie maski lokalnie...")
        self._generate_mask_fallback(track_surface)
        self._generate_additional_masks()

    def _generate_additional_masks(self) -> None:
        """Generuje dodatkowe maski tylko gdy są potrzebne"""
        self._generate_or_load_meta_mask()
        if self.debug_enabled:
            self._generate_debug_png()

    def _generate_mask_fallback(self, track_surface: pygame.Surface) -> None:
        """Fallback: generuj maskę bez zewnętrznego cache"""
        cache_dir = "cache"
        cache_filename = os.path.join(cache_dir, "track_mask.pkl")
        os.makedirs(cache_dir, exist_ok=True)

        # Sprawdź lokalny cache
        if os.path.exists(cache_filename):
            if self._load_mask_from_cache(cache_filename, track_surface.get_size()):
                return

        # Generuj nową maskę
        logging.info("Generowanie nowej maski...")
        start_time = time.time()

        barrier_surface = pygame.Surface(
            track_surface.get_size(), pygame.SRCALPHA)
        barrier_surface.fill((0, 0, 0, 0))

        barrier_count = 0
        for x in range(track_surface.get_width()):
            for y in range(track_surface.get_height()):
                pixel = track_surface.get_at((x, y))[:3]
                if self._is_barrier_pixel(pixel):
                    barrier_surface.set_at((x, y), (255, 255, 255, 255))
                    barrier_count += 1

        self.barrier_mask = pygame.mask.from_surface(barrier_surface)
        generation_time = time.time() - start_time

        # Zapisz do cache używając nowej funkcji
        self._save_mask_to_cache(
            cache_filename, generation_time, barrier_count, track_surface.get_size())

        logging.info(
            f"Maska wygenerowana w {generation_time:.2f}s: {barrier_count} barier")

    def initialize_car_masks(self, car_surfaces: List[pygame.Surface]) -> None:
        """Inicjalizuje maski samochodów"""
        self.base_car_masks.clear()
        self.car_surface_cache.clear()

        for i, surface in enumerate(car_surfaces):
            self.car_surface_cache[i] = surface.copy()
            outline_mask = pygame.mask.from_surface(surface)
            self.base_car_masks.append(outline_mask)

        logging.info(
            f"Zainicjalizowano {len(self.base_car_masks)} masek samochodów")

    def _is_barrier_pixel(self, pixel_color: Tuple[int, int, int]) -> bool:
        """Sprawdza czy piksel to bariera (żółty) lub ignoruje szare piksele."""
        r, g, b = pixel_color

        # Ignoruj szare piksele
        if 100 <= r <= 150 and 100 <= g <= 150 and 100 <= b <= 150:
            return False

        target_r, target_g, target_b = config.BARRIER_COLOR
        tolerance = config.BARRIER_COLOR_TOLERANCE

        return (abs(r - target_r) <= tolerance and
                abs(g - target_g) <= tolerance and
                abs(b - target_b) <= tolerance)

    def get_car_mask(self, car_index: int, rotation_degrees: int) -> pygame.mask.Mask:
        """Pobiera maskę samochodu z cache"""
        if car_index >= len(self.base_car_masks):
            return None

        rotation_rounded = round(
            rotation_degrees / self.rotation_precision) * self.rotation_precision
        cache_key = (car_index, rotation_rounded)

        if cache_key in self.car_mask_cache:
            self.cache_hits += 1
            self._update_cache_access(cache_key)
            return self.car_mask_cache[cache_key]

        self.cache_misses += 1
        rotated_mask = self._create_rotated_mask(car_index, rotation_rounded)

        if rotated_mask:
            self._add_to_cache(cache_key, rotated_mask)

        return rotated_mask

    def _create_rotated_mask(self, car_index: int, rotation_degrees: int) -> pygame.mask.Mask:
        """Tworzy obrócöną maskę samochodu"""
        if car_index not in self.car_surface_cache:
            return None

        base_mask = self.base_car_masks[car_index]

        # Dla małych rotacji zwróć bazową maskę
        if abs(rotation_degrees) < 15:
            return base_mask.copy()

        # Sprawdź cache podstawowych obrotów
        if self.use_fast_rotation:
            base_rotation = round(
                rotation_degrees / self.basic_rotation_step) * self.basic_rotation_step
            basic_cache_key = (car_index, base_rotation)

            if basic_cache_key in self.basic_rotation_cache:
                if abs(rotation_degrees - base_rotation) < 15:
                    return self.basic_rotation_cache[basic_cache_key].copy()

        # Obrót matematyczny punktów (szybszy)
        if car_index not in self.outline_cache:
            try:
                outline_points = base_mask.outline()
                self.outline_cache[car_index] = outline_points
                self.mask_size_cache[car_index] = base_mask.get_size()
            except ValueError:
                outline_points = []
        else:
            outline_points = self.outline_cache[car_index]

        try:
            if len(outline_points) >= 3:
                rotated_points = self._rotate_points(
                    outline_points, rotation_degrees, self.mask_size_cache[car_index])

                mask_surface = pygame.Surface(
                    self.mask_size_cache[car_index], pygame.SRCALPHA)
                mask_surface.fill((0, 0, 0, 0))

                if len(rotated_points) >= 3:
                    pygame.draw.polygon(
                        mask_surface, (255, 255, 255, 255), rotated_points)

                result_mask = pygame.mask.from_surface(mask_surface)

                # Cache podstawowe obroty
                if self.use_fast_rotation and rotation_degrees % self.basic_rotation_step == 0:
                    basic_cache_key = (car_index, rotation_degrees)
                    if len(self.basic_rotation_cache) < 100:
                        self.basic_rotation_cache[basic_cache_key] = result_mask.copy(
                        )

                return result_mask

        except (ValueError, IndexError):
            pass

        # Fallback: standardowy obrót powierzchni
        base_surface = self.car_surface_cache[car_index]
        rotated_surface = pygame.transform.rotate(
            base_surface, -rotation_degrees)
        return pygame.mask.from_surface(rotated_surface)

    def _rotate_points(self, points: List[Tuple[int, int]], angle_degrees: float,
                       surface_size: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Obraca punkty matematycznie"""
        angle_rad = math.radians(-angle_degrees)
        cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)
        cx, cy = surface_size[0] // 2, surface_size[1] // 2

        rotated_points = []
        for x, y in points:
            x_centered, y_centered = x - cx, y - cy
            x_rot = x_centered * cos_a - y_centered * sin_a
            y_rot = x_centered * sin_a + y_centered * cos_a
            x_final = max(0, min(surface_size[0] - 1, x_rot + cx))
            y_final = max(0, min(surface_size[1] - 1, y_rot + cy))
            rotated_points.append((int(x_final), int(y_final)))

        return rotated_points

    def _add_to_cache(self, cache_key: Tuple[int, int], mask: pygame.mask.Mask) -> None:
        """Dodaje maskę do cache"""
        if len(self.car_mask_cache) >= self.max_cache_size:
            self._evict_cache_entries()

        self.car_mask_cache[cache_key] = mask
        self.cache_access_order.append(cache_key)

    def _update_cache_access(self, cache_key: Tuple[int, int]) -> None:
        """Aktualizuje kolejność dostępu (LRU)"""
        if cache_key in self.cache_access_order:
            self.cache_access_order.remove(cache_key)
        self.cache_access_order.append(cache_key)

    def _evict_cache_entries(self) -> None:
        """Usuwa najstarsze wpisy z cache"""
        entries_to_remove = max(1, len(self.car_mask_cache) // 4)
        for _ in range(entries_to_remove):
            if self.cache_access_order:
                oldest_key = self.cache_access_order.pop(0)
                if oldest_key in self.car_mask_cache:
                    del self.car_mask_cache[oldest_key]
                    self.cache_evictions += 1

    def clear_cache(self) -> None:
        """Czyści cache masek"""
        self.car_mask_cache.clear()
        self.cache_access_order.clear()
        logging.info("Cache wyczyszczony")

    def check_barrier_collision(self, player) -> bool:
        """Sprawdza kolizję gracza z barierą"""
        if not self.barrier_mask or not self.track_surface:
            return False

        self.collision_checks += 1
        car_mask = self.get_car_mask(player.tex_idx, player.rotation)
        if not car_mask:
            return False

        return self._check_collision_at_position(car_mask, player.x, player.y)

    def _check_collision_at_position(self, car_mask: pygame.mask.Mask, pos_x: float, pos_y: float) -> bool:
        """Sprawdza kolizję w konkretnej pozycji"""
        scale_x = self.track_surface.get_width() / config.MAX_X
        scale_y = self.track_surface.get_height() / config.MAX_Y

        scaled_x = int(pos_x * scale_x)
        scaled_y = int(pos_y * scale_y)

        car_rect = car_mask.get_rect()
        car_rect.center = (scaled_x, scaled_y)

        # Sprawdź granice toru
        if (car_rect.left < 0 or car_rect.top < 0 or
            car_rect.right >= self.track_surface.get_width() or
                car_rect.bottom >= self.track_surface.get_height()):
            return True

        # Sprawdź czarne obszary
        if self._check_black_area_collision_optimized(car_mask, car_rect):
            return True

        # Sprawdź kolizję z barierami
        offset = (car_rect.x, car_rect.y)
        collision_point = self.barrier_mask.overlap(car_mask, offset)
        # Dodaj logowanie dla kolizji z barierami
        if collision_point is not None:
            logging.debug(f"Kolizja z barierą w punkcie: {collision_point}")

        return collision_point is not None

    def _check_black_area_collision_optimized(self, car_mask: pygame.mask.Mask, car_rect: pygame.Rect) -> bool:
        """Sprawdza kolizję z czarnymi obszarami (zoptymalizowane)"""
        try:
            outline_points = car_mask.outline()
            if not outline_points:
                return False
        except ValueError:
            return self._check_black_area_collision(car_mask, car_rect)

        sample_points = outline_points[::5]
        black_threshold = 50
        black_count = 0
        total_checked = 0
        meta_pixels_ignored = 0  # Debug: count ignored meta pixels

        for x, y in sample_points[:15]:
            track_x = car_rect.x + x
            track_y = car_rect.y + y

            if (0 <= track_x < self.track_surface.get_width() and
                    0 <= track_y < self.track_surface.get_height()):

                total_checked += 1

                # Ignoruj piksele w obszarze mety
                if self._is_in_finish_line_area(track_x, track_y):
                    continue

                pixel = self.track_surface.get_at((track_x, track_y))[:3]

                if all(c <= black_threshold for c in pixel):
                    black_count += 1        # Debug: log gdy ignorujemy wiele pikseli mety
        if meta_pixels_ignored > 3:
            logging.debug(
                f"Kolizja: Zignorowano {meta_pixels_ignored} pikseli mety z {total_checked + meta_pixels_ignored} sprawdzonych")

        # Dodaj logowanie dla próbkowanych punktów
        logging.debug(f"Próbkowane punkty: {sample_points[:15]}")

        # Debug: loguj liczbę sprawdzonych pikseli
        logging.debug(
            f"Sprawdzono {total_checked} pikseli, czarnych: {black_count}")

        return total_checked > 0 and black_count > total_checked * 0.25

    def _check_black_area_collision(self, car_mask: pygame.mask.Mask, car_rect: pygame.Rect) -> bool:
        """Fallback dla sprawdzania czarnych obszarów"""
        sample_points = []
        for x in range(0, car_rect.width, 3):
            for y in range(0, car_rect.height, 3):
                if car_mask.get_at((x, y)):
                    track_x = car_rect.x + x
                    track_y = car_rect.y + y
                    sample_points.append((track_x, track_y))

        black_threshold = 50
        black_count = 0

        for track_x, track_y in sample_points[:20]:
            if (0 <= track_x < self.track_surface.get_width() and
                    0 <= track_y < self.track_surface.get_height()):
                pixel = self.track_surface.get_at((track_x, track_y))[:3]

                # NAPRAWKA: Ignoruj piksele mety także w funkcji fallback
                if self._is_meta_area_pixel(track_x, track_y, pixel):
                    continue

                if all(c <= black_threshold for c in pixel):
                    black_count += 1

        # Dodaj logowanie dla fallbacku
        logging.debug("Uruchomiono fallback dla sprawdzania czarnych obszarów")

        return black_count > len(sample_points[:20]) * 0.3

    def check_player_collision(self, player1, player2) -> bool:
        """Sprawdza kolizję między graczami"""
        self.collision_checks += 1

        mask1 = self.get_car_mask(player1.tex_idx, player1.rotation)
        mask2 = self.get_car_mask(player2.tex_idx, player2.rotation)

        if not mask1 or not mask2:
            return False

        rect1 = mask1.get_rect()
        rect2 = mask2.get_rect()
        rect1.center = (int(player1.x), int(player1.y))
        rect2.center = (int(player2.x), int(player2.y))

        if not rect1.colliderect(rect2):
            return False

        offset = (rect2.x - rect1.x, rect2.y - rect1.y)
        collision_point = mask1.overlap(mask2, offset)
        return collision_point is not None

    def handle_barrier_collision(self, player) -> bool:
        """Obsługuje kolizję z barierą"""
        # Sprawdź, czy gracz znajduje się w obszarze mety
        if (FINISH_LINE_RECT['x_min'] <= player.x <= FINISH_LINE_RECT['x_max'] and
                FINISH_LINE_RECT['y_min'] <= player.y <= FINISH_LINE_RECT['y_max']):
            return False  # Ignoruj kolizję w obszarze mety

        if not self.check_barrier_collision(player):
            if hasattr(player, 'barrier_collision_count'):
                player.barrier_collision_count = 0
            if hasattr(player, 'blocked_by_barrier'):
                player.blocked_by_barrier = False
            player.last_valid_x, player.last_valid_y = player.x, player.y
            return False

        if not hasattr(player, 'barrier_collision_count'):
            player.barrier_collision_count = 0
        player.barrier_collision_count += 1

        # Teleportacja przy utknięciu
        if player.barrier_collision_count >= config.BARRIER_STUCK_THRESHOLD:
            safe_pos = self._find_safe_position(player)
            if safe_pos:
                old_x, old_y = player.x, player.y
                player.x, player.y = safe_pos
                player.speed = 0
                player.angular_velocity = 0
                player.barrier_collision_count = 0
                if hasattr(player, 'blocked_by_barrier'):
                    player.blocked_by_barrier = False

                logging.warning(f"Gracz {player.id}: Teleportacja z ({old_x:.1f}, {old_y:.1f}) "
                                f"na ({player.x:.1f}, {player.y:.1f})")
                return True

        # Cofnij do bezpiecznej pozycji
        if hasattr(player, 'last_valid_x') and hasattr(player, 'last_valid_y'):
            player.x, player.y = player.last_valid_x, player.last_valid_y

        # Odbicie
        player.speed = -player.speed * config.BOUNCE_FACTOR
        bounce_angle = 180 * config.BARRIER_ROTATION_FACTOR
        random_offset = (random.random() - 0.5) * \
            config.BARRIER_ROTATION_RANDOM * 2
        player.rotation = (player.rotation +
                           bounce_angle + random_offset) % 360
        player.angular_velocity += (random.random() - 0.5) * 50

        return True

    def _find_safe_position(self, player) -> Optional[Tuple[float, float]]:
        """Znajdź bezpieczną pozycję"""
        start_x, start_y = player.x, player.y
        search_radius = config.SAFE_POSITION_SEARCH_RADIUS
        search_step = config.SAFE_POSITION_SEARCH_STEP

        for radius in range(search_step, search_radius + 1, search_step):
            num_points = max(8, radius // 10)

            for i in range(num_points):
                angle = 2 * math.pi * i / num_points
                test_x = start_x + math.cos(angle) * radius
                test_y = start_y + math.sin(angle) * radius

                if not (config.MIN_X <= test_x <= config.MAX_X and
                        config.MIN_Y <= test_y <= config.MAX_Y):
                    continue

                old_x, old_y = player.x, player.y
                player.x, player.y = test_x, test_y

                if not self.check_barrier_collision(player):
                    player.x, player.y = old_x, old_y
                    return (test_x, test_y)

                player.x, player.y = old_x, old_y

        # Fallback: pozycja startowa
        col = (player.id - 1) // config.START_POS_CARS_PER_ROW
        row = (player.id - 1) % config.START_POS_CARS_PER_ROW
        max_cols = (config.CAR_TEXTURE_COUNT +
                    config.START_POS_CARS_PER_ROW - 1) // config.START_POS_CARS_PER_ROW
        col = (max_cols - 1) - col

        fallback_x = config.START_POS_BASE_X + col * config.START_POS_SPACING_X
        fallback_y = config.START_POS_BASE_Y + row * config.START_POS_SPACING_Y
        return (fallback_x, fallback_y)

    def handle_player_collision_physics(self, player1, player2) -> None:
        """Obsługuje fizykę kolizji między graczami - ZOPTYMALIZOWANE z NumPy"""
        # Używamy NumPy dla wszystkich operacji wektorowych
        pos1 = np.array([player1.x, player1.y], dtype=np.float64)
        pos2 = np.array([player2.x, player2.y], dtype=np.float64)

        # Szybkie obliczenie rotacji i prędkości
        rot1_rad = np.radians(player1.rotation)
        rot2_rad = np.radians(player2.rotation)

        velocity1 = np.array([np.cos(rot1_rad), np.sin(
            rot1_rad)], dtype=np.float64) * player1.speed
        velocity2 = np.array([np.cos(rot2_rad), np.sin(
            rot2_rad)], dtype=np.float64) * player2.speed

        # Używamy zoptymalizowanej funkcji NumPy
        normal, vel1_normal_arr, vel2_normal_arr = calculate_collision_vectors_np(
            pos1, pos2, velocity1, velocity2)
        vel1_normal = vel1_normal_arr[0]
        vel2_normal = vel2_normal_arr[0]

        # Składowe styczne (wektorowo)
        velocity1_tangent = velocity1 - vel1_normal * normal
        velocity2_tangent = velocity2 - vel2_normal * normal

        # Odbicie z NumPy
        bounce = config.BOUNCE_FACTOR
        velocity1_normal_post = -vel1_normal * bounce
        velocity2_normal_post = -vel2_normal * bounce

        # Nowe prędkości (wektorowo)
        new_velocity1 = velocity1_tangent + velocity1_normal_post * normal
        new_velocity2 = velocity2_tangent + velocity2_normal_post * normal

        # Szybkie obliczenie magnitud
        player1.speed = np.linalg.norm(new_velocity1)
        player2.speed = np.linalg.norm(
            new_velocity2) * config.COLLISION_IMPACT_MULTIPLIER

        # Impulsy kątowe
        impulse1 = velocity1_normal_post - vel1_normal
        impulse2 = (velocity2_normal_post - vel2_normal) * \
            config.COLLISION_IMPACT_MULTIPLIER

        radius1 = getattr(player1, 'hitbox_radius',
                          config.PLAYER_HITBOX_RADIUS)
        radius2 = getattr(player2, 'hitbox_radius',
                          config.PLAYER_HITBOX_RADIUS)

        player1.angular_velocity += impulse1 * radius1 * config.TORQUE_COEFF
        player2.angular_velocity += impulse2 * radius2 * config.TORQUE_COEFF

        # Separacja z NumPy
        distance = np.linalg.norm(pos2 - pos1)
        overlap = (radius1 + radius2) - distance
        if overlap > 0:
            total_radius = radius1 + radius2
            separation_ratio1 = radius2 / total_radius
            separation_ratio2 = radius1 / total_radius

            separation_vector = normal * overlap
            player1.x -= separation_vector[0] * separation_ratio1
            player1.y -= separation_vector[1] * separation_ratio1
            player2.x += separation_vector[0] * separation_ratio2
            player2.y += separation_vector[1] * separation_ratio2

    def get_stats(self) -> Dict[str, int]:
        """Zwraca statystyki wydajności"""
        cache_hit_rate = (self.cache_hits /
                          max(1, self.collision_checks)) * 100
        return {
            'collision_checks': self.collision_checks,
            'cache_hits': self.cache_hits,
            'cache_hit_rate': f"{cache_hit_rate:.1f}%",
            'cached_masks': len(self.car_mask_cache)
        }

    def get_meta_mask_stats(self) -> dict:
        """Zwraca statystyki maski mety"""
        if not self.meta_mask:
            return {'meta_mask_available': False}

        return {
            'meta_mask_available': True,
            'meta_mask_size': self.meta_mask.get_size(),
            'meta_pixel_count': self.meta_mask.count(),
            'debug_enabled': self.debug_enabled
        }

    def _is_meta_area_pixel(self, x: int, y: int, pixel: tuple) -> bool:
        """Sprawdza czy piksel jest w obszarze mety"""
        # OPTYMALIZACJA: Najpierw sprawdź bezpośrednio w masce mety (szybsze)
        if (self.meta_mask and
            0 <= x < self.meta_mask.get_size()[0] and
                0 <= y < self.meta_mask.get_size()[1]):
            if self.meta_mask.get_at((x, y)):
                return True

        # Fallback: sprawdzanie wzorców kolorów (wolniejsze)
        r, g, b = pixel

        is_meta_color = (
            (r >= 250 and g >= 250 and b >= 250) or  # Biały
            (r <= 5 and g <= 5 and b <= 5)           # Czarny
        )

        if not is_meta_color:
            return False

        return self._has_meta_pattern_nearby(x, y)

    def _has_meta_pattern_nearby(self, x: int, y: int, radius: int = 10) -> bool:
        """Sprawdza wzór kratki mety w otoczeniu"""
        white_count = 0
        black_count = 0
        total_checked = 0

        for dx in range(-radius, radius + 1, 3):
            for dy in range(-radius, radius + 1, 3):
                check_x = x + dx
                check_y = y + dy

                if (0 <= check_x < self.track_surface.get_width() and
                        0 <= check_y < self.track_surface.get_height()):

                    total_checked += 1
                    pixel = self.track_surface.get_at((check_x, check_y))[:3]
                    r, g, b = pixel

                    if r >= 250 and g >= 250 and b >= 250:
                        white_count += 1
                    elif r <= 5 and g <= 5 and b <= 5:
                        black_count += 1

        if total_checked >= 5:
            white_ratio = white_count / total_checked
            black_ratio = black_count / total_checked
            return (white_ratio >= 0.15 and black_ratio >= 0.15 and
                    white_ratio + black_ratio >= 0.5)

        return False

    def enable_debug_output(self, output_dir: str = "debug_masks") -> None:
        """Włącza debug PNG"""
        self.debug_enabled = True
        self.debug_output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        logging.info(f"Debug PNG włączony: {output_dir}")

    def disable_debug_output(self) -> None:
        """Wyłącza debug PNG"""
        self.debug_enabled = False
        logging.info("Debug PNG wyłączony")

    def _generate_or_load_meta_mask(self) -> None:
        """Generuje lub ładuje maskę mety z cache"""
        if not self.track_surface:
            return

        cache_dir = "cache"
        meta_cache_filename = os.path.join(cache_dir, "meta_mask.pkl")
        os.makedirs(cache_dir, exist_ok=True)

        # Sprawdź cache mety
        if os.path.exists(meta_cache_filename):
            try:
                with open(meta_cache_filename, "rb") as f:
                    cached_meta_data = pickle.load(f)

                if (cached_meta_data.get('track_size') == self.track_surface.get_size() and
                        'meta_mask_data' in cached_meta_data):

                    mask_data = cached_meta_data['meta_mask_data']
                    self.meta_mask = self._recreate_meta_mask_from_points(
                        mask_data)

                    if self.meta_mask:
                        mask_pixels = self.meta_mask.count()
                        generation_time = cached_meta_data.get(
                            'generation_time', 0)
                        logging.info(
                            f"🏁 Maska mety z cache: {mask_pixels:,} pikseli ({generation_time:.2f}s)")
                        return
                else:
                    logging.warning(
                        "Cache mety nieaktualny lub uszkodzony - będzie regenerowany")

            except Exception as e:
                logging.warning(f"Błąd cache mety: {e} - regeneruję maskę")

        # Generuj nową maskę mety
        logging.info("🏁 Generowanie maski mety...")
        start_time = time.time()

        meta_surface = pygame.Surface(
            self.track_surface.get_size(), pygame.SRCALPHA)
        meta_surface.fill((0, 0, 0, 0))

        meta_pixel_count = 0
        width, height = self.track_surface.get_size()

        for x in range(0, width, 2):
            for y in range(0, height, 2):
                pixel = self.track_surface.get_at((x, y))[:3]

                if self._is_meta_area_pixel(x, y, pixel):
                    for dx in range(-1, 2):
                        for dy in range(-1, 2):
                            px, py = x + dx, y + dy
                            if 0 <= px < width and 0 <= py < height:
                                meta_surface.set_at(
                                    (px, py), (255, 255, 255, 255))
                                meta_pixel_count += 1

        self.meta_mask = pygame.mask.from_surface(meta_surface)
        generation_time = time.time() - start_time
        mask_pixels = self.meta_mask.count() if self.meta_mask else 0

        meta_points = []
        mask_size = self.meta_mask.get_size()
        for x in range(mask_size[0]):
            for y in range(mask_size[1]):
                if self.meta_mask.get_at((x, y)):
                    meta_points.append((x, y))

        # Spróbuj zapisać kontur dla wizualizacji debug
        meta_outline = []
        try:
            meta_outline = self.meta_mask.outline()
        except ValueError:
            pass

        mask_data = {
            'size': self.meta_mask.get_size(),
            'points': meta_points,  # Wszystkie punkty maski
            'outline': meta_outline,  # Kontur dla wizualizacji
            'count': mask_pixels
        }

        try:
            meta_cache_data = {
                'meta_mask_data': mask_data,  # Format punktów jak w barierach
                'track_size': self.track_surface.get_size(),
                'meta_pixel_count': meta_pixel_count,
                'generation_time': generation_time,
                'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'generator_version': '1.0'
            }
            with open(meta_cache_filename, "wb") as f:
                pickle.dump(meta_cache_data, f)
            logging.info(f"Maska mety zapisana do cache")
        except Exception as e:
            logging.warning(f"Nie udało się zapisać cache mety: {e}")

        logging.info(
            f"✅ Maska mety: {generation_time:.2f}s, {mask_pixels:,} pikseli")

    def _recreate_meta_mask_from_points(self, mask_data: dict) -> pygame.mask.Mask:
        """Odtwarza maskę mety z danych punktów"""
        if not mask_data:
            return None

        size = mask_data.get('size', (0, 0))
        if size[0] == 0 or size[1] == 0:
            return None

        # Stwórz pustą powierzchnię
        surface = pygame.Surface(size, pygame.SRCALPHA)
        surface.fill((0, 0, 0, 0))

        # Odtwórz maskę z zapisanych punktów
        points = mask_data.get('points', [])
        if points:
            for x, y in points:
                try:
                    surface.set_at((x, y), (255, 255, 255, 255))
                except IndexError:
                    continue
        else:
            # Fallback: użyj konturu jeśli punkty nie są dostępne
            outline = mask_data.get('outline', [])
            if outline and len(outline) >= 3:
                pygame.draw.polygon(surface, (255, 255, 255, 255), outline)

        return pygame.mask.from_surface(surface)

    def check_finish_line_crossing(self, player_x: float, player_y: float, car_mask=None) -> bool:
        """Sprawdza przekrocenie mety"""
        if not self.meta_mask:
            return False

        scale_x = self.track_surface.get_width() / config.MAX_X
        scale_y = self.track_surface.get_height() / config.MAX_Y

        scaled_x = int(player_x * scale_x)
        scaled_y = int(player_y * scale_y)

        if (0 <= scaled_x < self.meta_mask.get_size()[0] and
                0 <= scaled_y < self.meta_mask.get_size()[1]):
            return self.meta_mask.get_at((scaled_x, scaled_y))

        return False

    def _is_in_finish_line_area(self, x: int, y: int) -> bool:
        """Sprawdza, czy punkt znajduje się w prostokątnym obszarze mety."""
        return (
            FINISH_LINE_RECT['x_min'] <= x <= FINISH_LINE_RECT['x_max'] and
            FINISH_LINE_RECT['y_min'] <= y <= FINISH_LINE_RECT['y_max']
        )

    def _save_mask_to_cache(self, cache_filename: str, generation_time: float, barrier_count: int, track_size: Tuple[int, int]) -> None:
        """Zapisuje maskę do cache w formie serializowalnej"""
        try:
            # Konwertuj maskę pygame na listę wszystkich punktów bariery (nie tylko outline)
            barrier_points = []
            for x in range(track_size[0]):
                for y in range(track_size[1]):
                    if self.barrier_mask.get_at((x, y)):
                        barrier_points.append((x, y))

            mask_data = {
                'points': barrier_points,  # Wszystkie punkty bariery
                'size': track_size,
                'count': barrier_count
            }

            cache_data = {
                'mask_data': mask_data,                'track_size': track_size,
                'barrier_count': barrier_count,
                'generation_time': generation_time
            }

            with open(cache_filename, "wb") as f:
                pickle.dump(cache_data, f)
            logging.info(
                f"Maska zapisana do cache ({len(barrier_points)} punktów bariery)")
        except Exception as e:
            logging.warning(f"Nie udało się zapisać cache: {e}")

    def _load_mask_from_cache(self, cache_filename: str, track_size: Tuple[int, int]) -> bool:
        """Ładuje maskę z cache"""
        try:
            with open(cache_filename, "rb") as f:
                cached_data = pickle.load(f)

            if (cached_data.get('track_size') == track_size and
                    'mask_data' in cached_data):

                mask_data = cached_data['mask_data']

                # Nowy format: wszystkie punkty bariery
                if 'points' in mask_data and mask_data['points']:
                    # Utwórz pustą maskę
                    self.barrier_mask = pygame.mask.Mask(track_size)

                    # Ustaw wszystkie punkty bariery
                    barrier_points = mask_data['points']
                    for x, y in barrier_points:
                        if 0 <= x < track_size[0] and 0 <= y < track_size[1]:
                            self.barrier_mask.set_at((x, y))

                    barrier_count = len(barrier_points)
                    generation_time = cached_data.get('generation_time', 0)

                    logging.info(
                        f"Maska z cache: {barrier_count:,} punktów bariery ({generation_time:.2f}s)")
                    return True

                # Stary format: outline (dla kompatybilności wstecznej)
                elif 'outline' in mask_data and mask_data['outline']:
                    # Wypełnij maskę na podstawie outline
                    outline_points = mask_data['outline']
                    temp_surface = pygame.Surface(track_size, pygame.SRCALPHA)
                    temp_surface.fill((0, 0, 0, 0))

                    # Narysuj outline na surface
                    if len(outline_points) > 2:
                        pygame.draw.polygon(
                            temp_surface, (255, 255, 255), outline_points)

                    self.barrier_mask = pygame.mask.from_surface(temp_surface)

                    barrier_count = cached_data.get('barrier_count', 0)
                    generation_time = cached_data.get('generation_time', 0)

                    logging.info(
                        f"Maska ze starego cache (outline): {barrier_count:,} pikseli ({generation_time:.2f}s)")
                    return True

        except Exception as e:
            logging.warning(f"Błąd ładowania cache: {e}")

        return False


# Globalna instancja systemu kolizji
collision_system = MaskCollisionSystem()

# API kompatybilności


def initialize_collision_system(track_surface: pygame.Surface, car_surfaces: List[pygame.Surface]) -> None:
    """Inicjalizuje system kolizji"""
    collision_system.initialize_track_mask(track_surface)
    collision_system.initialize_car_masks(car_surfaces)
    logging.info("System kolizji zainicjalizowany")


def check_player_collision(player1, player2) -> bool:
    """Sprawdza kolizję między graczami"""
    return collision_system.check_player_collision(player1, player2)


def handle_collision_physics(player1, player2) -> None:
    """Obsługuje fizykę kolizji"""
    collision_system.handle_player_collision_physics(player1, player2)


def handle_barrier_collision(player, track_surface=None) -> bool:
    """Obsługuje kolizję z barierą"""
    return collision_system.handle_barrier_collision(player)


def get_collision_stats() -> Dict[str, int]:
    """Zwraca statystyki systemu kolizji"""
    return collision_system.get_stats()


def enable_collision_debug(output_dir: str = "debug_masks") -> None:
    """Włącza debug PNG"""
    collision_system.enable_debug_output(output_dir)


def disable_collision_debug() -> None:
    """Wyłącza debug PNG"""
    collision_system.disable_debug_output()


def check_finish_line_crossing(player_x: float, player_y: float, car_mask=None) -> bool:
    """Sprawdza przekroczenie mety"""
    return collision_system.check_finish_line_crossing(player_x, player_y, car_mask)


def get_meta_mask_stats() -> dict:
    """Zwraca statystyki maski mety"""
    return collision_system.get_meta_mask_stats()


def regenerate_meta_mask() -> None:
    """Wymusza regenerację maski mety"""
    cache_dir = "cache"
    meta_cache_filename = os.path.join(cache_dir, "meta_mask.pkl")

    # Usuń cache mety jeśli istnieje
    if os.path.exists(meta_cache_filename):
        try:
            os.remove(meta_cache_filename)
            logging.info("Cache mety usunięty")
        except Exception as e:
            logging.warning(f"Nie udało się usunąć cache mety: {e}")

    # Wygeneruj nową maskę
    if collision_system.track_surface:
        collision_system._generate_or_load_meta_mask()
        if collision_system.debug_enabled:
            collision_system._generate_debug_png()


def clear_all_cache() -> None:
    """Czyści wszystkie pliki cache"""
    cache_dir = "cache"
    cache_files = ["track_mask.pkl", "meta_mask.pkl"]

    for cache_file in cache_files:
        cache_path = os.path.join(cache_dir, cache_file)
        if os.path.exists(cache_path):
            try:
                os.remove(cache_path)
                logging.info(f"Usunięto cache: {cache_file}")
            except Exception as e:
                logging.warning(f"Nie udało się usunąć {cache_file}: {e}")

    # Wyczyść cache w pamięci
    collision_system.clear_cache()
