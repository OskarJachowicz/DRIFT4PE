# KRYTYCZNE: Dodaj ścieżkę do głównego katalogu PRZED wszystkimi importami
import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # noqa
sys.path.insert(0, BASE_DIR)  # noqa

# Teraz importy będą działać poprawnie
from utils.protocol import encode_message, decode_message  # noqa
from utils import config  # noqa
import asyncio  # noqa
import pygame  # noqa
import logging  # noqa
import time  # noqa
import math  # noqa
import socket  # noqa
import json  # noqa
import argparse  # noqa


# ZMIANA: Popraw import result_screen - użyj względnej ścieżki
try:
    from client.scenes.result_screen import result_screen
except ImportError:
    # Fallback - jeśli import nie działa, stwórz dummy funkcję
    def result_screen(*args, **kwargs):
        print("Result screen not available")

# NOWE: Konfiguracja logowania do plików


def setup_client_logging():
    """Konfiguruje logowanie klienta do plików."""
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    logs_dir = os.path.join(BASE_DIR, "logs")
    os.makedirs(logs_dir, exist_ok=True)

    # Unikatowa nazwa pliku z timestampem
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    log_filename = os.path.join(logs_dir, f"client_{timestamp}.log")

    # Konfiguracja formattera
    formatter = logging.Formatter(
        '%(asctime)s.%(msecs)03d %(levelname)s [%(filename)s:%(lineno)d] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler do pliku (tylko INFO i wyżej dla klienta)
    file_handler = logging.FileHandler(log_filename, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    # Handler do konsoli (tylko WARNING i wyżej)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    # Konfiguracja root loggera
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    logging.info(f"🎮 CLIENT: Logowanie uruchomione - plik: {log_filename}")
    return log_filename


# Uruchom konfigurację logowania
client_log_file = setup_client_logging()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
my_id = None
race_results = None  # NOWE: Przechowuje wyniki wyścigu

# NOWE: Globalne zmienne dla konfiguracji serwera
server_config = {
    'total_laps': 3,
    'max_players': 8,
    'min_players_to_start': 2,
    'countdown_duration': 3,
    'checkpoint_enabled': False
}


async def send_inputs(writer, selected_car=0, user_credentials=None):
    """Send inputs to server - DODANO selected_car i user_credentials"""
    last_keys = []

    logging.info(f"🚗 send_inputs started with selected_car: {selected_car}")

    # NOWE: Wyślij dane uwierzytelniające jako pierwszą wiadomość
    if user_credentials:
        auth_msg = {
            "type": "auth",
            "password": user_credentials.get('password', ''),
            "nickname": user_credentials.get('login', 'Player'),
            "timestamp": time.time()
        }
        writer.write(encode_message(auth_msg))
        await writer.drain()
        logging.info(
            f"Wysłano dane uwiertelniające: login={user_credentials.get('login', 'Player')}")

    # NOWE: Wyślij informację o wybranym aucie jako drugą wiadomość
    car_selection_msg = {
        "type": "car_selection",
        "selected_car": selected_car,
        "timestamp": time.time()
    }
    writer.write(encode_message(car_selection_msg))
    await writer.drain()
    logging.info(f"Wysłano wybrane auto do serwera: {selected_car}")

    while True:
        await asyncio.sleep(0)
        keys = []
        for k, chg in [("w", pygame.K_w), ("a", pygame.K_a), ("s", pygame.K_s), ("d", pygame.K_d), (" ", pygame.K_SPACE)]:
            if pygame.key.get_pressed()[chg]:
                keys.append(k)

        msg = {
            "type": "input",
            "keys": keys,
            "timestamp": time.time()
        }
        writer.write(encode_message(msg))
        await writer.drain()

        await asyncio.sleep(1/config.BROADCAST_FPS)


# NOWE: Globalne zmienne dla systemu dźwięku kolizji
last_collision_sound_time = 0
collision_sounds = {}


def initialize_collision_sounds():
    """Inicjalizuje dźwięki kolizji."""
    global collision_sounds

    if not config.SOUND_ENABLED or not config.COLLISION_SOUND_ENABLED:
        logging.info("🔇 System dźwięków kolizji wyłączony")
        return

    try:
        # Ścieżka względem katalogu głównego projektu
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        # Załaduj dźwięki kolizji jeśli pliki istnieją
        player_collision_path = os.path.join(
            base_dir, config.SOUND_PATH_COLLISION_PLAYER)
        barrier_collision_path = os.path.join(
            base_dir, config.SOUND_PATH_COLLISION_BARRIER)

        if os.path.exists(player_collision_path):
            collision_sounds['player'] = pygame.mixer.Sound(
                player_collision_path)
            collision_sounds['player'].set_volume(
                config.COLLISION_SOUND_PLAYER_VOLUME)
            logging.info(
                f"🔊 Załadowano dźwięk kolizji z graczem: {player_collision_path}")
        else:
            logging.warning(
                f"⚠️ Nie znaleziono pliku dźwięku kolizji z graczem: {player_collision_path}")

        if os.path.exists(barrier_collision_path):
            collision_sounds['barrier'] = pygame.mixer.Sound(
                barrier_collision_path)
            collision_sounds['barrier'].set_volume(
                config.COLLISION_SOUND_BARRIER_VOLUME)
            logging.info(
                f"🔊 Załadowano dźwięk kolizji z barierą: {barrier_collision_path}")
        else:
            logging.warning(
                f"⚠️ Nie znaleziono pliku dźwięku kolizji z barierą: {barrier_collision_path}")

    except Exception as e:
        logging.error(f"❌ Błąd inicjalizacji dźwięków kolizji: {e}")


async def handle_collision_sound(collision_type: str, player1_id: int = None, player2_id: int = None):
    """Obsługuje dźwięki kolizji z systemem cooldown."""
    global my_id, last_collision_sound_time

    if not config.SOUND_ENABLED or not config.COLLISION_SOUND_ENABLED:
        return

    # Sprawdź cooldown
    current_time = time.time()
    if current_time - last_collision_sound_time < config.COLLISION_SOUND_COOLDOWN:
        return

    try:
        if collision_type == 'collision':
            if my_id == player1_id or my_id == player2_id:
                logging.info(
                    f"🔊 KOLIZJA: Gracz {my_id} zderzył się z graczem {player2_id if my_id == player1_id else player1_id}")

                # Odtwórz dźwięk kolizji z graczem
                if 'player' in collision_sounds:
                    collision_sounds['player'].play()
                    last_collision_sound_time = current_time

        elif collision_type == 'barrier_collision':
            if my_id == player1_id:
                logging.info(
                    f"🔊 KOLIZJA Z BARIERĄ: Gracz {my_id} uderzył w barierę")

                # Odtwórz dźwięk kolizji z barierą
                if 'barrier' in collision_sounds:
                    collision_sounds['barrier'].play()
                    last_collision_sound_time = current_time

    except Exception as e:
        logging.error(f"❌ Błąd odtwarzania dźwięku kolizji: {e}")


async def receive_states(reader, state_q):
    """Receive states from server - UPROSZCZONE z obsługą powiadomień o kolizjach"""
    global my_id, race_results, server_config
    last_state = None
    while True:
        try:
            data = await reader.readuntil(b"\n")
        except (asyncio.IncompleteReadError, ConnectionResetError):
            logging.info("Connection closed, stopping state receiver")
            break

        msg = decode_message(data)

        # Obsługa różnych typów wiadomości
        if msg.get('type') == 'welcome':
            my_id = msg.get('id')
            logging.info(f"Assigned player ID: {my_id}")
            continue
        elif msg.get('type') == 'server_full':
            # NOWE: Obsługa odrzucenia przez przepełniony serwer
            max_players = msg.get('max_players', 'unknown')
            current_players = msg.get('current_players', 'unknown')
            server_message = msg.get('message', 'Server is full')

            logging.warning(f"🚫 Server rejected connection: {server_message}")
            logging.warning(f"Players: {current_players}/{max_players}")

            # Dodaj komunikat do kolejki stanów dla UI
            state_q.put_nowait({
                'type': 'server_full',
                'message': server_message,
                'max_players': max_players,
                'current_players': current_players
            })
            break
        elif msg.get('type') == 'server_config':
            # NOWE: Odbierz konfigurację serwera
            server_config.update({
                'total_laps': msg.get('total_laps', 3),
                'max_players': msg.get('max_players', 8),
                'min_players_to_start': msg.get('min_players_to_start', 2),
                'countdown_duration': msg.get('countdown_duration', 3),
                'checkpoint_enabled': msg.get('checkpoint_enabled', False)
            })
            logging.info(f"Otrzymano konfigurację serwera: {server_config}")
            continue
        elif msg.get('type') == 'auth_error':
            # NOWE: Obsługa błędów uwierzytelniania
            error_message = msg.get('message', 'Authentication failed')
            error_code = msg.get('error_code', 'unknown_error')

            logging.error(
                f"🔒 Authentication error: {error_message} (code: {error_code})")

            # Dodaj komunikat do kolejki stanów dla UI
            state_q.put_nowait({
                'type': 'auth_error',
                'message': error_message,
                'error_code': error_code
            })
            break
        elif msg.get('type') == 'auth_success':
            # NOWE: Potwierdzenie pomyślnego uwierzytelnienia
            my_id = msg.get('id')
            nickname = msg.get('nickname', 'Player')

            logging.info(
                f"🔒 Authentication successful - Player ID: {my_id}, Nickname: {nickname}")
            continue
        elif msg.get('type') == 'race_finished':
            # NOWE: Obsługa końca wyścigu
            race_results = msg.get('final_results', [])
            logging.info(
                f"🏁 Otrzymano wyniki końcowe wyścigu: {len(race_results)} graczy")

            # Dodaj specjalną wiadomość do kolejki stanów
            state_q.put_nowait({
                'type': 'race_finished',
                'final_results': race_results
            })
            continue
        elif msg.get('type') == 'collision':
            # NOWE: Obsługa powiadomień o kolizjach między graczami
            player1_id = msg.get('player1_id')
            player2_id = msg.get('player2_id')
            asyncio.create_task(handle_collision_sound(
                'collision', player1_id, player2_id))
            continue
        elif msg.get('type') == 'barrier_collision':
            # NOWE: Obsługa powiadomień o kolizjach z barierami
            player_id = msg.get('player_id')
            asyncio.create_task(handle_collision_sound(
                'barrier_collision', player_id))
            continue

        # Regularne stany gry
        state = msg
        if last_state is None or state != last_state:
            last_state = state

        state_q.put_nowait(state)


async def game_loop(reader, writer, selected_car=0, user_credentials=None):
    """Main game loop - DODANO selected_car parameter i user_credentials"""
    global race_results, my_id

    logging.info(f"🚗 game_loop started with selected_car: {selected_car}")
    logging.info(f"🔒 user_credentials: {user_credentials}")
    pygame.init()

    # Inicjalizacja modułu muzycznego
    pygame.mixer.init()

    # NOWE: Inicjalizacja dźwięków kolizji
    initialize_collision_sounds()

    # Ścieżka do pliku muzycznego
    music_path = os.path.join(BASE_DIR, "assets", "music", "game_music.mp3")

    # Sprawdź czy plik istnieje i odtwórz muzykę
    if os.path.exists(music_path):
        try:
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(0.5)  # Ustaw głośność (0.0 do 1.0)
            pygame.mixer.music.play(-1)  # -1 oznacza odtwarzanie w pętli
            logging.info(f"Muzyka w tle uruchomiona: {music_path}")
        except Exception as e:
            logging.error(f"Błąd odtwarzania muzyki: {e}")
    else:
        logging.warning(f"Plik muzyczny nie został znaleziony: {music_path}")

    screen = pygame.display.set_mode((config.MAX_X, config.MAX_Y))
    pygame.display.set_caption("Drift4PE Client - Fixed Camera")

    track_path = os.path.join(BASE_DIR, "assets", "game", "track.png")
    track_img = pygame.image.load(track_path).convert()
    track_img = pygame.transform.scale(track_img, screen.get_size())

    # Load car textures
    car_imgs = []
    for i in range(1, config.CAR_TEXTURE_COUNT + 1):
        rel_path = config.CAR_TEXTURE_PATTERN.format(i)
        img_path = os.path.join(BASE_DIR, rel_path)
        try:
            img = pygame.image.load(img_path).convert_alpha()
            scale = config.CAR_SCALE
            img = pygame.transform.scale(
                img, (int(img.get_width() * scale), int(img.get_height() * scale)))
            img = pygame.transform.rotate(img, -90)
            car_imgs.append(img)
        except Exception as e:
            logging.error(f"Failed to load car image {img_path}: {e}")

    logging.info(f"Loaded {len(car_imgs)} car images")

    # NOWE: Ładowanie czcionek z assetów
    try:
        font_path = os.path.join(
            BASE_DIR, "assets", "fonts", "VCR_OSD_MONO_1.001.ttf")
        font_small_path = os.path.join(
            BASE_DIR, "assets", "fonts", "VCR_OSD_MONO_1.001.ttf")

        # Spróbuj załadować czcionki z assetów
        if os.path.exists(font_path):
            font = pygame.font.Font(font_path, 36)
            font_small = pygame.font.Font(font_small_path, 24)
            logging.info("Załadowano czcionkę VCR OSD Mono z assetów")
        else:
            # Fallback do domyślnych czcionek
            font = pygame.font.Font(None, 36)
            font_small = pygame.font.Font(None, 24)
            logging.warning(
                "Nie znaleziono VCR_OSD_MONO_1.001.ttf - używam domyślnych czcionek")
    except Exception as e:
        # Fallback jeśli wystąpi błąd
        font = pygame.font.Font(None, 36)
        font_small = pygame.font.Font(None, 24)
        logging.warning(
            f"Błąd ładowania czcionki VCR OSD Mono: {e} - używam domyślnych")

    # NOWE: Dynamiczny rozmiar minimapy na podstawie konfiguracji
    screen_width = screen.get_width()
    minimap_width = int(screen_width * (config.MINIMAP_SIZE_PERCENT / 100.0))
    minimap_height = int(minimap_width / config.MINIMAP_ASPECT_RATIO)
    minimap_alpha = config.MINIMAP_ALPHA
    minimap_pos = (screen_width - minimap_width -
                   config.MINIMAP_MARGIN, config.MINIMAP_MARGIN)

    logging.info(
        # Przygotuj powierzchnię minimapy
        f"Rozmiar minimapy: {minimap_width}x{minimap_height} ({config.MINIMAP_SIZE_PERCENT}% ekranu)")
    minimap_track = pygame.transform.scale(
        track_img, (minimap_width, minimap_height))
    minimap_surface = pygame.Surface(
        (minimap_width, minimap_height), pygame.SRCALPHA)

    state_q = asyncio.Queue()
    asyncio.create_task(receive_states(reader, state_q))
    asyncio.create_task(send_inputs(writer, selected_car, user_credentials)
                        )  # ZMIANA: Przekaż selected_car i user_credentials

    running = True
    current_state = None
    game_ended = False  # NOWE: Flaga końca gry

    # Camera variables
    camera_x, camera_y = config.MAX_X // 2, config.MAX_Y // 2
    target_camera_x, target_camera_y = camera_x, camera_y
    camera_initialized = False

    while running and not game_ended:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False

        # Get latest state from queue
        try:
            new_state = state_q.get_nowait()

            # NOWE: Sprawdź czy serwer odrzucił połączenie
            if new_state.get('type') == 'server_full':
                logging.warning("🚫 Serwer odrzucił połączenie")

                # Pobierz informacje o odrzuceniu
                message = new_state.get('message', 'Server is full')
                max_players = new_state.get('max_players', 'unknown')
                race_finished = new_state.get('race_finished', False)

                logging.warning(f"🚫 Server rejected connection: {message}")

                # ZMIANA: Różne komunikaty w zależności od przyczyny
                if race_finished:
                    # Wyścig się skończył
                    font = pygame.font.Font(None, 48)
                    big_font = pygame.font.Font(None, 72)

                    title_surface = big_font.render(
                        "RACE ENDED", True, (255, 215, 0))
                    title_rect = title_surface.get_rect(
                        center=(screen.get_width()//2, screen.get_height()//2 - 50))

                    message_surface = font.render(
                        "The race has already finished", True, (255, 255, 255))
                    message_rect = message_surface.get_rect(
                        center=(screen.get_width()//2, screen.get_height()//2))

                    instruction_surface = font.render(
                        "Returning to menu...", True, (200, 200, 200))
                    instruction_rect = instruction_surface.get_rect(
                        center=(screen.get_width()//2, screen.get_height()//2 + 50))

                    # Złoty kolor dla zakończonego wyścigu
                    screen_color = (20, 15, 0)  # Ciemno-złoty
                else:
                    # Serwer pełny
                    font = pygame.font.Font(None, 48)
                    big_font = pygame.font.Font(None, 72)

                    title_surface = big_font.render(
                        "SERVER FULL", True, (255, 0, 0))
                    title_rect = title_surface.get_rect(
                        center=(screen.get_width()//2, screen.get_height()//2 - 50))

                    message_surface = font.render(
                        f"Max players: {max_players}", True, (255, 255, 255))
                    message_rect = message_surface.get_rect(
                        center=(screen.get_width()//2, screen.get_height()//2))

                    instruction_surface = font.render(
                        "Returning to menu...", True, (200, 200, 200))
                    instruction_rect = instruction_surface.get_rect(
                        center=(screen.get_width()//2, screen.get_height()//2 + 50))

                    screen_color = (0, 0, 0)  # Czarny

                # Wyświetl komunikat przez 3 sekundy
                for i in range(180):  # 3 sekundy przy 60 FPS
                    screen.fill(screen_color)
                    screen.blit(title_surface, title_rect)
                    screen.blit(message_surface, message_rect)
                    screen.blit(instruction_surface, instruction_rect)
                    pygame.display.flip()
                    pygame.time.wait(16)  # ~60 FPS

                running = False
                game_ended = True
                break

            # NOWE: Sprawdź czy wystąpił błąd uwierzytelniania
            if new_state.get('type') == 'auth_error':
                logging.error("🔒 Authentication failed")

                # Pobierz informacje o błędzie
                error_message = new_state.get(
                    'message', 'Authentication failed')
                error_code = new_state.get('error_code', 'unknown_error')

                logging.error(
                    f"🔒 Auth error: {error_message} (code: {error_code})")

                # Wyświetl komunikat o błędzie
                font = pygame.font.Font(None, 48)
                big_font = pygame.font.Font(None, 72)

                title_surface = big_font.render(
                    "AUTHENTICATION FAILED", True, (255, 0, 0))
                title_rect = title_surface.get_rect(
                    center=(screen.get_width()//2, screen.get_height()//2 - 50))

                if error_code == 'wrong_password':
                    message_surface = font.render(
                        "Incorrect password", True, (255, 255, 255))
                else:
                    message_surface = font.render(
                        error_message, True, (255, 255, 255))

                message_rect = message_surface.get_rect(
                    center=(screen.get_width()//2, screen.get_height()//2))

                instruction_surface = font.render(
                    "Returning to menu...", True, (200, 200, 200))
                instruction_rect = instruction_surface.get_rect(
                    center=(screen.get_width()//2, screen.get_height()//2 + 50))

                # Wyświetl komunikat przez 3 sekundy
                for i in range(180):  # 3 sekundy przy 60 FPS
                    screen.fill((40, 0, 0))  # Ciemno-czerwone tło
                    screen.blit(title_surface, title_rect)
                    screen.blit(message_surface, message_rect)
                    screen.blit(instruction_surface, instruction_rect)
                    pygame.display.flip()
                    pygame.time.wait(16)  # ~60 FPS

                running = False
                game_ended = True
                break

            # NOWE: Sprawdź czy to koniec wyścigu
            if new_state.get('type') == 'race_finished':
                game_ended = True
                logging.info(
                    "🏁 Wyścig zakończony - przechodzę do ekranów wyników")
                break

            current_state = new_state
        except asyncio.QueueEmpty:
            pass

        # Camera logic
        zoom = config.CAMERA_ZOOM
        sw, sh = screen.get_size()
        vw, vh = sw/zoom, sh/zoom

        if current_state and my_id:
            for p in current_state['players']:
                if p['id'] == my_id:
                    target_camera_x, target_camera_y = p['x'], p['y']
                    if not camera_initialized:
                        camera_x, camera_y = p['x'], p['y']
                        camera_initialized = True
                    break

        # Smooth camera interpolation
        if camera_initialized:
            camera_smoothness = config.CAMERA_SMOOTHING
            camera_x += (target_camera_x - camera_x) * camera_smoothness
            camera_y += (target_camera_y - camera_y) * camera_smoothness

        # Calculate viewport position
        tw, th = track_img.get_width(), track_img.get_height()
        vx = max(0, min(camera_x - vw/2, tw - vw))
        vy = max(0, min(camera_y - vh/2, th - vh))

        # Render track
        view_surf = track_img.subsurface(
            pygame.Rect(int(vx), int(vy), int(vw), int(vh)))
        view_surf = pygame.transform.scale(view_surf, (sw, sh))
        screen.blit(view_surf, (0, 0))

        # Render cars
        my_player_data = None
        if current_state:
            for p in current_state['players']:
                world_x, world_y = p['x'], p['y']
                angle = p.get('rotation', 0)

                # Prawidłowe mapowanie pozycji świata na ekran
                screen_x = (world_x - vx) * zoom
                screen_y = (world_y - vy) * zoom

                # Check if car is in rendering area
                # POPRAWIONE: Używaj tex_idx z serwera jeśli dostępny, inaczej 0
                if -100 <= screen_x <= sw + 100 and -100 <= screen_y <= sh + 100:
                    # Domyślnie auto 0 zamiast id-1
                    tex_idx = p.get('tex_idx', 0)
                    base_img = car_imgs[tex_idx % len(car_imgs)]

                    # Rotate and scale car
                    rotated_img = pygame.transform.rotate(base_img, -angle)
                    sprite_img = pygame.transform.scale(
                        rotated_img, (int(rotated_img.get_width() * zoom), int(rotated_img.get_height() * zoom)))

                    # Render car
                    rect = sprite_img.get_rect(
                        center=(int(screen_x), int(screen_y)))
                    screen.blit(sprite_img, rect)

                # Zapisz dane mojego gracza dla HUD
                if p['id'] == my_id:
                    my_player_data = p

        # NOWE: Renderuj minimapę
        render_minimap(screen, minimap_surface, minimap_track, minimap_pos,
                       minimap_width, minimap_height, minimap_alpha, current_state, car_imgs, my_id)

        # NOWE: Renderuj HUD (licznik okrążeń)
        render_hud(screen, font, font_small, my_player_data)

        # NOWE: Renderuj status wyścigu (odliczanie/oczekiwanie)
        render_race_status(screen, font, current_state)

        pygame.display.flip()
        await asyncio.sleep(1/config.BROADCAST_FPS)

    # NOWE: Po zakończeniu gry pokaż ekrany wyników
    if game_ended and race_results:
        # Znajdź wynik aktualnego gracza
        my_result = None
        for result in race_results:
            if result['player_id'] == my_id:
                my_result = result
                break

        if my_result:
            player_place = my_result['position']
            player_time = my_result['formatted_time']

            logging.info(
                f"My result: place {player_place}, time {player_time}")

            # Show result screens
            try:
                # Load background frames
                import glob
                base_dir = os.path.dirname(
                    os.path.dirname(os.path.abspath(__file__)))
                frame_paths = sorted(glob.glob(os.path.join(
                    base_dir, "assets/menu/backgroundFrames/frame_*.png")))
                background_frames = [pygame.image.load(
                    path).convert() for path in frame_paths]

                # ZMIANA: Pass race_results to result_screen
                from client.scenes.result_screen import result_screen
                result_screen(screen, player_place, player_time,
                              background_frames, race_results)
            except Exception as e:
                logging.error(f"Error displaying result screens: {e}")

    pygame.quit()
    pygame.mixer.music.stop()
    writer.close()


def render_minimap(screen, minimap_surface, minimap_track, minimap_pos,
                   minimap_width, minimap_height, minimap_alpha, current_state, car_imgs, my_id):
    """Renderuje minimapę w prawym górnym rogu."""
    # Wyczyść powierzchnię minimapy
    minimap_surface.fill((0, 0, 0, 0))

    # Narysuj tor na minimapie
    minimap_surface.blit(minimap_track, (0, 0))

    # Narysuj graczy na minimapie
    if current_state:
        for p in current_state['players']:
            # Przelicz pozycję gracza na minimapę
            map_x = (p['x'] / config.MAX_X) * minimap_width
            map_y = (p['y'] / config.MAX_Y) * minimap_height

            # Kolor gracza - mój gracz na czerwono, inni na niebiesko
            if p['id'] == my_id:
                color = (255, 0, 0)  # Czerwony dla mojego gracza
                radius = 4
            else:
                color = (0, 100, 255)  # Niebieski dla innych
                radius = 3

            # Narysuj punkt gracza
            pygame.draw.circle(minimap_surface, color,
                               (int(map_x), int(map_y)), radius)

            # Narysuj kierunek ruchu (mały wektor)
            if abs(p.get('speed', 0)) > 0.5:
                angle = math.radians(p.get('rotation', 0))
                end_x = map_x + math.cos(angle) * 8
                end_y = map_y + math.sin(angle) * 8
                pygame.draw.line(minimap_surface, color,
                                 (int(map_x), int(map_y)),
                                 (int(end_x), int(end_y)), 2)

    # ZMIANA: Narysuj pionową metę na minimapie (białą)
    if hasattr(config, 'FINISH_LINE_Y'):
        meta_x = (config.FINISH_LINE_X_MIN / config.MAX_X) * minimap_width
        meta_y = (config.FINISH_LINE_Y / config.MAX_Y) * minimap_height
        meta_height = (getattr(config, 'FINISH_LINE_HEIGHT',
                       120) / config.MAX_Y) * minimap_height

        # Pionowa linia mety na minimapie (biała, grubsza)
        pygame.draw.line(minimap_surface, (255, 255, 255),  # ZMIANA: Biała zamiast żółtej
                         (int(meta_x), int(meta_y - meta_height/2)),
                         (int(meta_x), int(meta_y + meta_height/2)), 3)

    # Ustaw przezroczystość
    minimap_surface.set_alpha(minimap_alpha)

    # Narysuj obramowanie minimapy
    pygame.draw.rect(screen, (255, 255, 255),
                     (minimap_pos[0] - 2, minimap_pos[1] - 2,
                     minimap_width + 4, minimap_height + 4), 2)

    # Narysuj minimapę na ekranie
    screen.blit(minimap_surface, minimap_pos)


def render_hud(screen, font, font_small, my_player_data):
    """Renderuje HUD z licznikiem okrążeń, czasami i pozycją - ULEPSZONE z konfiguracją serwera."""
    if not my_player_data:
        return

    # NOWE: Używaj konfigurowalnych pozycji HUD
    hud_x = config.HUD_POSITION_X
    hud_y = config.HUD_POSITION_Y
    spacing_y = config.HUD_SPACING_Y

    # NAPRAWIONY LICZNIK OKRĄŻEŃ - używa konfiguracji serwera
    display_lap = my_player_data.get('display_lap', 1)
    # ZMIANA: Używaj konfiguracji serwera
    total_laps = server_config['total_laps']
    race_finished = my_player_data.get('race_finished', False)

    # ZMIANA: Nie pokazuj przekrocenia maksymalnej liczby okrążeń
    if race_finished:
        lap_text = f"Lap: {total_laps}/{total_laps} - FINISHED!"
    else:
        lap_text = f"Lap: {display_lap}/{total_laps}"

    # Przygotuj wszystkie teksty do zmierzenia rozmiaru
    position = my_player_data.get('position', 1)
    # NOWE: Pobierz całkowitą liczbę graczy
    total_players = my_player_data.get('total_players', 1)
    # ZMIANA: Pokaż x/y format
    position_text = f"Position: {position}/{total_players}"

    formatted_time = my_player_data.get('formatted_time', '00:00.00')
    total_time_text = f"Total: {formatted_time}"

    speed = my_player_data.get('speed', 0)
    speed_text = f"Speed: {abs(speed):.1f}"

    # ZMIANA: Sprawdź czy czas okrążenia powinien być wyświetlany
    race_time = my_player_data.get('race_time', 0)
    show_lap_time = race_time > 0  # Pokaż tylko gdy wyścig trwa

    # Przygotuj tekst czasu okrążenia/ostatniego okrążenia
    if not race_finished and show_lap_time:
        formatted_lap_time = my_player_data.get(
            'formatted_lap_time', '00:00.00')
        lap_time_text = f"Lap: {formatted_lap_time}"
    elif race_finished:
        last_lap_time = my_player_data.get('last_lap_time', 0.0)
        if last_lap_time > 0:
            minutes = int(last_lap_time // 60)
            seconds = last_lap_time % 60
            lap_time_text = f"Last lap: {minutes:02d}:{seconds:05.2f}"
        else:
            lap_time_text = ""
    else:
        lap_time_text = ""

    # NOWE: Zmierz rozmiary wszystkich tekstów aby obliczyć rozmiar tła
    lap_surface = font.render(lap_text, True, (255, 255, 255))
    position_surface = font_small.render(position_text, True, (255, 255, 255))
    total_time_surface = font_small.render(
        total_time_text, True, (255, 255, 255))
    speed_surface = font_small.render(speed_text, True, (255, 255, 255))

    if lap_time_text:
        lap_time_surface = font_small.render(
            lap_time_text, True, (255, 215, 0) if race_finished else (255, 255, 255))
        surfaces = [lap_surface, position_surface,
                    total_time_surface, lap_time_surface, speed_surface]
    else:
        lap_time_surface = None
        surfaces = [lap_surface, position_surface,
                    total_time_surface, speed_surface]

    # NAPRAWIONE: Oblicz rzeczywistą wysokość tła
    max_width = max(surface.get_width() for surface in surfaces)

    # Oblicz wysokość: wysokość pierwszego elementu + liczba spacingów + wysokości pozostałych elementów
    num_elements = len(surfaces)
    total_height = lap_surface.get_height() + (num_elements - 1) * spacing_y + \
        sum(s.get_height() for s in surfaces[1:])

    # ZMIANA: Bardziej kompaktowe obliczenie wysokości
    actual_height = lap_surface.get_height()  # Wysokość głównego tekstu
    if num_elements > 1:
        # Dodaj spacing i wysokość dla pozostałych elementów (które są mniejsze)
        # Wszystkie małe teksty mają tę samą wysokość
        small_text_height = position_surface.get_height()
        actual_height += (num_elements - 1) * spacing_y  # Spacingi
        # Nie dodawaj pełnej wysokości każdego elementu, tylko jeden reprezentatywny

    # NOWE: Narysuj jedno wspólne tło dla całego HUD
    hud_padding = 15
    bg_width = max_width + hud_padding * 2
    bg_height = actual_height + hud_padding * \
        2  # ZMIANA: Użyj poprawionej wysokości

    hud_bg_surface = pygame.Surface((bg_width, bg_height), pygame.SRCALPHA)
    hud_bg_surface.fill((0, 0, 0, 150))  # Ciemne tło z przezroczystością
    screen.blit(hud_bg_surface, (hud_x - hud_padding, hud_y - hud_padding))

    # Narysuj wszystkie teksty bez indywidualnych teł
    current_y = hud_y

    # Tekst okrążeń
    text_color = (255, 215, 0) if race_finished else (255, 255, 255)
    lap_surface = font.render(lap_text, True, text_color)
    screen.blit(lap_surface, (hud_x, current_y))
    current_y += spacing_y

    # Pozycja w rankingu
    screen.blit(position_surface, (hud_x, current_y))
    current_y += spacing_y

    # Czas całkowity wyścigu
    screen.blit(total_time_surface, (hud_x, current_y))
    current_y += spacing_y

    # Czas aktualnego/ostatniego okrążenia
    if lap_time_surface:
        screen.blit(lap_time_surface, (hud_x, current_y))
        current_y += spacing_y

    # Prędkość
    screen.blit(speed_surface, (hud_x, current_y))

    # INFORMACJA O UKOŃCZENIU WYŚCIGU - bez zmian
    if race_finished:
        finish_time = my_player_data.get('finish_time')
        if finish_time:
            finish_text = f"RACE FINISHED! Final time: {finish_time:.2f}s"
        else:
            finish_text = "RACE FINISHED!"

        finish_surface = font.render(finish_text, True, (255, 215, 0))
        finish_rect = finish_surface.get_rect(
            center=(screen.get_width()//2, 100))

        # Migające tło
        flash_alpha = int(abs(math.sin(time.time() * 5)) * 100) + 100
        flash_bg = pygame.Surface(
            (finish_rect.width + 40, finish_rect.height + 20), pygame.SRCALPHA)
        flash_bg.fill((255, 215, 0, flash_alpha))
        screen.blit(flash_bg, (finish_rect.x - 20, finish_rect.y - 10))

        screen.blit(finish_surface, finish_rect)


def render_race_status(screen, font, current_state):
    """NOWE: Renderuje status wyścigu (odliczanie, oczekiwanie) - używa konfiguracji serwera."""
    if not current_state:
        return

    race_state = current_state.get('race_state', 'waiting')

    # Pozycja na środku ekranu
    center_x = screen.get_width() // 2
    center_y = screen.get_height() // 2

    if race_state == "waiting":
        # ZMIANA: Używaj konfiguracji serwera
        min_players = server_config['min_players_to_start']
        current_players = len(current_state.get('players', []))

        waiting_text = f"Waiting for players: {current_players}/{min_players}"
        waiting_surface = font.render(waiting_text, True, (255, 255, 255))
        waiting_rect = waiting_surface.get_rect(center=(center_x, center_y))

        # Tło
        bg_surface = pygame.Surface(
            (waiting_rect.width + 40, waiting_rect.height + 20), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, 180))
        screen.blit(bg_surface, (waiting_rect.x - 20, waiting_rect.y - 10))

        screen.blit(waiting_surface, waiting_rect)

    elif race_state == "countdown":
        countdown_time = current_state.get('countdown_time', 0)

        if countdown_time > 0:
            countdown_number = int(countdown_time) + 1
            countdown_text = str(countdown_number)
            color = (255, 0, 0) if countdown_number == 1 else (255, 255, 0)
        else:
            countdown_text = "GO!"
            color = (0, 255, 0)

        # Duża czcionka dla odliczania
        big_font = pygame.font.Font(None, 120)
        countdown_surface = big_font.render(countdown_text, True, color)
        countdown_rect = countdown_surface.get_rect(
            center=(center_x, center_y))

        # Pulsujące tło
        pulse = abs(math.sin(time.time() * 8))
        alpha = int(100 + pulse * 100)
        bg_surface = pygame.Surface(
            (countdown_rect.width + 60, countdown_rect.height + 40), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, alpha))
        screen.blit(bg_surface, (countdown_rect.x - 30, countdown_rect.y - 20))

        screen.blit(countdown_surface, countdown_rect)


def parse_arguments():
    """Parsuje argumenty linii komend."""
    parser = argparse.ArgumentParser(description='Drift4PE Game Client')

    parser.add_argument('--server', '-s',
                        default='localhost',
                        help='Server address (default: localhost)')

    parser.add_argument('--port', '-p',
                        type=int,
                        default=config.SERVER_PORT,
                        help=f'Server port (default: {config.SERVER_PORT})')

    parser.add_argument('--name', '-n',
                        default='Player',
                        help='Player name (default: Player)')

    # NOWE: Dodaj argument dla hasła
    parser.add_argument('--password',
                        default='',
                        help='Server password (default: empty)')

    parser.add_argument('--car', '-c',  # NOWE: Dodaj parametr dla auta
                        type=int,
                        default=0,
                        help='Selected car index (default: 0)')

    parser.add_argument('--fullscreen', '-f',
                        action='store_true',
                        help='Start in fullscreen mode')

    parser.add_argument('--no-sound',
                        action='store_true',
                        help='Disable sound effects')

    parser.add_argument('--debug', '-d',
                        action='store_true',
                        help='Enable debug mode')

    return parser.parse_args()


async def discover_server():
    """Odkrywa serwer przez broadcast UDP."""
    logging.info("🔍 Rozpoczynam auto-discovery serwera...")

    # Stwórz UDP socket dla nasłuchiwania
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setblocking(False)

    try:
        # Bind do portu discovery
        sock.bind(('', config.DISCOVERY_PORT))
        logging.info(
            f"🔍 Nasłuchiwanie discovery na porcie {config.DISCOVERY_PORT}")

        # Timeout dla discovery
        timeout = time.time() + config.DISCOVERY_TIMEOUT

        while time.time() < timeout:
            try:
                # Sprawdź czy są dostępne dane
                data, addr = sock.recvfrom(1024)

                try:
                    message = json.loads(data.decode('utf-8'))

                    # Sprawdź czy to prawidłowa wiadomość discovery
                    if (message.get('type') == 'server_discovery' and
                            message.get('message') == config.DISCOVERY_MESSAGE):

                        server_ip = addr[0]
                        server_port = message.get('port', config.SERVER_PORT)

                        logging.info(
                            f"🎯 Znaleziono serwer: {server_ip}:{server_port}")
                        return server_ip, server_port

                except (json.JSONDecodeError, KeyError) as e:
                    logging.debug(f"🔍 Nieprawidłowa wiadomość discovery: {e}")
                    continue

            except BlockingIOError:
                # Brak danych - czekaj krótko i spróbuj ponownie
                await asyncio.sleep(0.1)
                continue
            except Exception as e:
                logging.warning(f"⚠️ Błąd discovery: {e}")
                await asyncio.sleep(0.1)
                continue

        # Timeout - nie znaleziono serwera
        logging.warning(f"⏰ Discovery timeout po {config.DISCOVERY_TIMEOUT}s")
        return None

    except Exception as e:
        logging.error(f"❌ Błąd krytyczny discovery: {e}")
        return None

    finally:
        sock.close()


async def connect_to_server():
    """Łączy się z serwerem używając auto-discovery lub fallback IP."""

    # Najpierw spróbuj auto-discovery
    discovery_result = await discover_server()

    if discovery_result:
        server_ip, server_port = discovery_result
        logging.info(
            f"🎯 Używam serwera z discovery: {server_ip}:{server_port}")
    else:
        # Fallback do konfigurowanego IP
        server_ip = config.FALLBACK_SERVER_IP
        server_port = config.SERVER_PORT
        logging.info(f"🔄 Używam fallback IP: {server_ip}:{server_port}")

    # Logika retry dla połączenia
    retry_count = 0
    max_retries = config.SERVER_MAX_RETRIES if config.SERVER_RETRY_ENABLED else 1

    while True:
        try:
            # Próbuj połączyć się z serwerem
            reader, writer = await asyncio.open_connection(server_ip, server_port)
            logging.info(f"✅ Połączono z serwerem {server_ip}:{server_port}")
            return reader, writer

        except Exception as e:
            retry_count += 1

            if config.SERVER_RETRY_ENABLED and (max_retries == 0 or retry_count < max_retries):
                # Retry enabled - próbuj ponownie
                logging.warning(
                    f"⚠️ Próba {retry_count}: Nie można połączyć się z {server_ip}:{server_port}: {e}")
                logging.info(f"🔄 Ponawiam próbę za 2 sekundy...")
                await asyncio.sleep(2.0)
                continue
            else:
                # Brak retry lub osiągnięto limit - rzuć wyjątek
                logging.error(
                    f"❌ Nie można połączyć się z serwerem {server_ip}:{server_port}: {e}")
                if retry_count > 1:
                    logging.error(
                        f"❌ Wyczerpano {retry_count-1} prób połączenia")
                raise


async def main() -> None:
    """Główna funkcja klienta."""
    # Parsuj argumenty
    args = parse_arguments()

    print(f"🚀 Drift4PE Client starting...")
    print(f"📡 Server: {args.server}:{args.port}")
    print(f"👤 Player: {args.name}")
    print(f"🚗 Selected car: {args.car}")  # NOWE: Wyświetl wybrane auto
    print(f"🖥️ Fullscreen: {args.fullscreen}")
    # Ustaw globalne ustawienia na podstawie argumentów
    print(f"🔊 Sound: {not args.no_sound}")
    config.PLAYER_NAME = args.name
    config.FULLSCREEN_MODE = args.fullscreen
    config.SOUND_ENABLED = not args.no_sound
    config.DEBUG_MODE = args.debug

    logging.info("🎮 Starting Drift4PE client...")
    logging.info(f"📁 Client log file: {client_log_file}")

    try:
        # Połącz z serwerem używając argumentów
        reader, writer = await asyncio.open_connection(args.server, args.port)
        logging.info(f"Połączono z serwerem {args.server}:{args.port}")

        # ZMIANA: Przekaż user_credentials z argumentów
        user_credentials = {
            'login': args.name,
            'password': args.password
        }
        await game_loop(reader, writer, args.car, user_credentials)
    except ConnectionRefusedError:
        logging.error(
            f"❌ Nie można połączyć się z serwerem {args.server}:{args.port}")
        print(f"❌ Connection refused to {args.server}:{args.port}")
        return
    except Exception as e:
        logging.error(f"❌ Błąd połączenia: {e}")
        print(f"❌ Connection error: {e}")
        return
    finally:
        logging.info("🎮 Client shutdown")
        logging.info(f"📁 Client logi zapisane w: {client_log_file}")

if __name__ == '__main__':
    asyncio.run(main())
