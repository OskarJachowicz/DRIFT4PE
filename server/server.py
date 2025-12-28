import pygame
import asyncio
import json
import logging
import math
import os
import sys
import time
import socket
from typing import Dict, List, Optional

# Debug na samym początku
print("🔧 SERVER: Starting module import...")
sys.stdout.flush()

# Dodajemy katalog główny do ścieżki Pythona PRZED importami utils
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)  # CRITICAL: Must be before utils imports!

print(f"🔧 SERVER: PROJECT_ROOT set to {PROJECT_ROOT}")
sys.stdout.flush()

# Konfiguracja logowania do plików BARDZO WCZEŚNIE


def setup_logging():
    """Konfiguruje logowanie do plików i konsoli."""
    logs_dir = os.path.join(PROJECT_ROOT, "logs")
    os.makedirs(logs_dir, exist_ok=True)

    # Unikatowa nazwa pliku z timestampem
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    log_filename = os.path.join(logs_dir, f"server_{timestamp}.log")

    # Konfiguracja formattera
    formatter = logging.Formatter(
        '%(asctime)s.%(msecs)03d %(levelname)s [%(filename)s:%(lineno)d] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler do pliku
    file_handler = logging.FileHandler(log_filename, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Handler do konsoli
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Konfiguracja root loggera
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    print(f"🔧 SERVER: Logowanie skonfigurowane - plik: {log_filename}")
    logging.info(f"🔧 SERVER: Logowanie uruchomione - plik: {log_filename}")

    return log_filename


# Uruchom konfigurację logowania
log_file_path = setup_logging()

print("🔧 SERVER: Logging configured")
logging.info("🔧 SERVER: Starting server.py module")
sys.stdout.flush()

try:
    # Używamy absolute importów zamiast relative
    print("🔧 SERVER: Importing ServerView...")
    sys.stdout.flush()
    from server.server_view import ServerView  # noqa: E402

    print("🔧 SERVER: Importing config...")
    sys.stdout.flush()
    from utils import config  # noqa: E402

    print("🔧 SERVER: Importing protocol...")
    sys.stdout.flush()
    from utils.protocol import encode_message, decode_message  # noqa: E402

    print("🔧 SERVER: Importing collision system...")
    sys.stdout.flush()
    # Import nowego systemu kolizji
    from utils.collision_masks import (  # noqa: E402
            initialize_collision_system,
            check_player_collision,
            handle_collision_physics,
            handle_barrier_collision,
            get_collision_stats
        )

    print("🔧 SERVER: Importing Player...")
    sys.stdout.flush()
    from utils.player import Player  # noqa: E402

    print("🔧 SERVER: All imports successful!")
    logging.info("🔧 SERVER: All imports completed successfully")
    sys.stdout.flush()

except Exception as e:
    print(f"❌ SERVER: Import failed: {e}")
    logging.error(f"❌ SERVER: Import failed: {e}")
    import traceback
    print(f"❌ SERVER: Traceback: {traceback.format_exc()}")
    logging.error(f"❌ SERVER: Traceback: {traceback.format_exc()}")
    sys.stdout.flush()
    raise

# Globalne zmienne serwera
players: Dict[int, 'Player'] = {}
writers: Dict[int, asyncio.StreamWriter] = {}
next_id = 1

# Zmienna do kontroli zamykania serwera
server_shutdown = False

# Zmienne stanu wyścigu
race_state = "waiting"  # waiting, countdown, racing, finished
countdown_start_time = None
race_start_time = None
countdown_duration = config.COUNTDOWN_DURATION

# Zasoby graficzne i widok serwera
server_view: Optional[ServerView] = None
car_surfaces: List[pygame.Surface] = []

# Globalne zmienne dla statystyk sieci
client_stats: Dict[int, Dict] = {}  # Stats per client


def initialize_pygame() -> bool:
    """Inicjalizuje Pygame i ładuje zasoby graficzne."""
    global server_view, car_surfaces
    try:
        # Inicjalizuj ServerView
        server_view = ServerView()

        # NAPRAWKA: Bardziej responsywne ładowanie tekstur
        car_surfaces.clear()
        total_textures = config.CAR_TEXTURE_COUNT

        print(f"🔧 SERVER: Starting to load {total_textures} textures...")
        sys.stdout.flush()

        textures_loaded = 0

        for i in range(1, total_textures + 1):
            rel_path = config.CAR_TEXTURE_PATTERN.format(i)
            surf_path = os.path.join(PROJECT_ROOT, rel_path)

            logging.info(f"🔧 SERVER: Loading texture {i}: {surf_path}")

            # NOWE: Sprawdź czy plik istnieje
            if not os.path.exists(surf_path):
                logging.error(f"Texture file not found: {surf_path}")
                continue

            # NOWE: Sprawdź rozmiar pliku
            try:
                file_size = os.path.getsize(surf_path)
                logging.debug(f"🔧 SERVER: File size: {file_size} bytes")
            except Exception as e:
                logging.error(f"Cannot get file size: {e}")
                continue

            try:
                logging.debug(
                    f"🔧 SERVER: Attempting to load texture: {surf_path}")
                surf = pygame.image.load(surf_path).convert_alpha()
                if surf is None:
                    raise ValueError(
                        f"Texture loading failed: {surf_path} returned None")
                logging.debug(
                    f"✅ SERVER: Texture loaded successfully: {surf.get_size()}")

                logging.debug(f"🔧 SERVER: Attempting to rotate texture")
                surf = pygame.transform.rotate(surf, -90)
                if surf is None:
                    raise ValueError(
                        f"Texture rotation failed: {surf_path} returned None")
                logging.debug(
                    f"✅ SERVER: Texture rotated successfully: {surf.get_size()}")

                try:
                    logging.debug(f"🔧 SERVER: Attempting to scale texture")
                    scaled_surf = pygame.transform.scale(
                        surf,
                        (int(surf.get_width() * config.CAR_SCALE),
                         int(surf.get_height() * config.CAR_SCALE))
                    )
                    if scaled_surf is None:
                        raise ValueError(
                            f"Texture scaling failed: {surf_path} returned None")
                    logging.debug(
                        f"✅ SERVER: Texture scaled successfully: {scaled_surf.get_size()}")
                except Exception as e:
                    logging.error(f"Error during texture scaling: {e}")
                    continue

                logging.debug(
                    f"🔧 SERVER: Adding scaled texture to car_surfaces")
                car_surfaces.append(scaled_surf)
                logging.info(
                    f"✅ SERVER: Texture {i} loaded and processed successfully!")
            except Exception as e:
                logging.error(f"Error processing texture {surf_path}: {e}")
                import traceback
                logging.error(f"Traceback: {traceback.format_exc()}")
                continue

            textures_loaded += 1            # ZMIANA: Drastycznie skróć opóźnienie między teksturami
            if i % 3 == 0:  # Co 3 tekstury daj małą przerwę dla responsywności
                logging.debug(
                    f"🔧 SERVER: Brief pause after texture {i}...")
                time.sleep(0.01)  # 10ms zamiast 50ms

        logging.info(
            f"✅ SERVER: Texture loading complete! Loaded {len(car_surfaces)} textures")

        logging.info(f"Załadowano {len(car_surfaces)} tekstur samochodów")

        if config.MASK_COLLISION_ENABLED and hasattr(server_view, 'track_surface_original'):
            # USUŃ: Wszystkie update_server_status() calls w sekcji collision

            initialize_collision_system(
                server_view.track_surface_original, car_surfaces)

            # Przekaż referencję do systemu masek do debug renderera
            logging.info("System kolizji oparty na maskach zainicjalizowany")
            if hasattr(server_view, 'set_mask_system'):
                from utils.collision_masks import collision_system
                server_view.set_mask_system(collision_system)
                logging.info("System masek zintegrowany z debug renderem")

                meta_stats = collision_system.get_meta_mask_stats()
                logging.info(f"Status maski mety: {meta_stats}")

        # NOWE: Inicjalizuj system checkpointów
        if config.CHECKPOINT_ENABLED and hasattr(server_view, 'track_surface_original'):
            from utils.checkpoint_system import initialize_checkpoints
            if initialize_checkpoints(server_view.track_surface_original):
                logging.info(
                    "✅ System checkpointów zainicjalizowany pomyślnie")
            else:
                logging.warning(
                    "⚠️ System checkpointów nie został zainicjalizowany")

        logging.info("ServerView zainicjalizowany")

        return True

    except Exception as e:
        # USUŃ: update_server_status error call
        logging.error(f"Błąd inicjalizacji serwera: {e}")
        return False


async def send_collision_notification(player1_id: int, player2_id: int) -> None:
    """Wysyła powiadomienie o kolizji do obu zaangażowanych graczy."""
    collision_message = {
        'type': 'collision',
        'player1_id': player1_id,
        'player2_id': player2_id,
        'timestamp': time.time()
    }

    # Wyślij powiadomienie do obu graczy
    for player_id in [player1_id, player2_id]:
        if player_id in writers:
            try:
                writers[player_id].write(encode_message(collision_message))
                await writers[player_id].drain()
                logging.debug(
                    f"Wysłano powiadomienie o kolizji do gracza {player_id}")
            except Exception as e:
                logging.warning(
                    f"Błąd wysyłania powiadomienia o kolizji do gracza {player_id}: {e}")


def check_collision(player1: Player, player2: Player) -> bool:
    """Sprawdza i obsługuje kolizję między dwoma graczami."""
    if check_player_collision(player1, player2):
        handle_collision_physics(player1, player2)

        # NOWE: Wyślij powiadomienie o kolizji do obu graczy
        asyncio.create_task(
            send_collision_notification(player1.id, player2.id))

        return True
    return False


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    """Obsługuje połączenie z klientem - UPROSZCZONE z filtrowaniem testowych połączeń."""
    global next_id, server_shutdown

    # NOWE: Sprawdź czy serwer się zamyka
    if server_shutdown:
        writer.close()
        return

    # NOWE: Sprawdź limit graczy PRZED utworzeniem gracza
    if len(players) >= config.MAX_PLAYERS:
        try:
            # ZMIANA: Sprawdź czy wyścig się skończył i dostosuj komunikat
            if race_state == "finished":
                rejection_message = {
                    'type': 'server_full',
                    'message': f'Race has ended - server no longer accepting new players',
                    'max_players': config.MAX_PLAYERS,
                    'current_players': len(players),
                    'race_finished': True  # NOWE: Dodaj flagę że wyścig się skończył
                }
                logging.info(
                    f"🏁 Rejected connection - race finished (limit set to 0)")
            else:
                rejection_message = {
                    'type': 'server_full',
                    'message': f'Server is full ({config.MAX_PLAYERS} players maximum)',
                    'max_players': config.MAX_PLAYERS,
                    'current_players': len(players),
                    'race_finished': False
                }
                logging.info(
                    f"🚫 Rejected connection - server full ({len(players)}/{config.MAX_PLAYERS})")

            writer.write(encode_message(rejection_message))
            await writer.drain()

            # Krótkie opóźnienie żeby wiadomość dotarła
            await asyncio.sleep(0.5)
        except Exception as e:
            logging.warning(f"Błąd wysyłania rejection message: {e}")
        finally:
            writer.close()
            return

    # NOWE: Nie twórz gracza od razu - poczekaj na pierwszą wiadomość input
    player_id = None
    last_keys = None

    try:
        while not server_shutdown:  # ZMIANA: Sprawdź flagę shutdown
            # NOWE: Krótszy timeout dla responsywności
            try:
                data = await asyncio.wait_for(reader.readuntil(b'\n'), timeout=1.0)
            except asyncio.TimeoutError:
                continue  # Sprawdź ponownie server_shutdown

            message = decode_message(data)

            # Obsługa wyboru samochodu - może przyjść przed utworzeniem gracza
            if message.get('type') == 'car_selection':
                selected_car = message.get('selected_car', 0)

                # Jeśli gracz jeszcze nie istnieje, utwórz go teraz
                if player_id is None:
                    # DODATKOWE SPRAWDZENIE: Limit może się zmienić między czasem połączenia a car_selection
                    if len(players) >= config.MAX_PLAYERS:
                        try:
                            rejection_message = {
                                'type': 'server_full',
                                'message': f'Server became full ({config.MAX_PLAYERS} players maximum)',
                                'max_players': config.MAX_PLAYERS,
                                'current_players': len(players)
                            }
                            writer.write(encode_message(rejection_message))
                            await writer.drain()
                            logging.info(
                                f"🚫 Late rejection - server full during car_selection ({len(players)}/{config.MAX_PLAYERS})")
                        except Exception as e:
                            logging.warning(
                                f"Błąd wysyłania late rejection: {e}")
                        finally:
                            writer.close()
                            return

                    player_id = next_id
                    next_id += 1

                    # Przekaż track_surface i collision_system do gracza
                    # Importuj collision_system
                    track_surface = server_view.track_surface_original if server_view else None
                    from utils.collision_masks import collision_system
                    players[player_id] = Player(
                        player_id, car_surfaces, track_surface=track_surface, collision_system=collision_system)
                    writers[player_id] = writer

                    # NOWE: Zarejestruj gracza w systemie checkpointów
                    if config.CHECKPOINT_ENABLED:
                        from utils.checkpoint_system import register_player_for_checkpoints
                        register_player_for_checkpoints(player_id)
                        logging.debug(
                            f"Gracz {player_id} zarejestrowany w systemie checkpointów")

                    # NOWE: Wyślij konfigurację serwera do klienta
                    server_config_message = {
                        'type': 'server_config',
                        'total_laps': config.TOTAL_LAPS,
                        'max_players': config.MAX_PLAYERS,
                        'min_players_to_start': config.MAX_PLAYERS,
                        'countdown_duration': config.COUNTDOWN_DURATION,
                        'checkpoint_enabled': config.CHECKPOINT_ENABLED
                    }
                    writer.write(encode_message(server_config_message))
                    await writer.drain()

                    # Poinformuj klienta o jego ID
                    welcome_message = {'type': 'welcome', 'id': player_id}
                    writer.write(encode_message(welcome_message))
                    await writer.drain()

                    logging.info(
                        f'Gracz {player_id} dołączył do gry ({len(players)}/{config.MAX_PLAYERS})')

                # Ustaw teksturę auta dla gracza
                if player_id in players:
                    players[player_id].tex_idx = selected_car
                    logging.info(
                        f"Gracz {player_id} wybrał auto: {selected_car} (tex_idx = {players[player_id].tex_idx})")
                else:
                    logging.warning(
                        f"Otrzymano car_selection ale gracz {player_id} nie istnieje")
                continue

            # NOWE: Obsługa uwierzytelniania
            elif message.get('type') == 'auth':
                client_password = message.get('password', '')
                nickname = message.get('nickname', 'Player')

                # Sprawdź hasło serwera
                server_password = getattr(config, 'SERVER_PASSWORD', '')
                if server_password and client_password != server_password:
                    # Nieprawidłowe hasło - odrzuć połączenie
                    try:
                        auth_error_message = {
                            'type': 'auth_error',
                            'message': 'Incorrect password',
                            'error_code': 'wrong_password'
                        }
                        writer.write(encode_message(auth_error_message))
                        await writer.drain()
                        logging.info(
                            f"🔒 Authentication failed - wrong password from client")
                    except Exception as e:
                        logging.warning(f"Błąd wysyłania auth error: {e}")
                    finally:
                        writer.close()
                        return

                # Hasło poprawne - utwórz gracza jeśli jeszcze nie istnieje
                if player_id is None:
                    # DODATKOWE SPRAWDZENIE: Limit może się zmienić między czasem połączenia a auth
                    if len(players) >= config.MAX_PLAYERS:
                        try:
                            rejection_message = {
                                'type': 'server_full',
                                'message': f'Server became full ({config.MAX_PLAYERS} players maximum)',
                                'max_players': config.MAX_PLAYERS,
                                'current_players': len(players)
                            }
                            writer.write(encode_message(rejection_message))
                            await writer.drain()
                            logging.info(
                                f"🚫 Late rejection - server full during auth ({len(players)}/{config.MAX_PLAYERS})")
                        except Exception as e:
                            logging.warning(
                                f"Błąd wysyłania late rejection: {e}")
                        finally:
                            writer.close()
                            return

                    player_id = next_id
                    next_id += 1

                    # Przekaż track_surface i collision_system do gracza
                    track_surface = server_view.track_surface_original if server_view else None
                    from utils.collision_masks import collision_system
                    players[player_id] = Player(
                        player_id, car_surfaces, track_surface=track_surface, collision_system=collision_system)

                    # NOWE: Ustaw nickname gracza
                    players[player_id].nickname = nickname

                    writers[player_id] = writer

                    # NOWE: Zarejestruj gracza w systemie checkpointów
                    if config.CHECKPOINT_ENABLED:
                        from utils.checkpoint_system import register_player_for_checkpoints
                        register_player_for_checkpoints(player_id)
                        logging.debug(
                            # NOWE: Wyślij konfigurację serwera do klienta
                            f"Gracz {player_id} zarejestrowany w systemie checkpointów")
                    server_config_message = {
                        'type': 'server_config',
                        'total_laps': config.TOTAL_LAPS,
                        'max_players': config.MAX_PLAYERS,
                        'min_players_to_start': config.MAX_PLAYERS if config.MAX_PLAYERS > 1 else 1,
                        'countdown_duration': config.COUNTDOWN_DURATION,
                        'checkpoint_enabled': config.CHECKPOINT_ENABLED
                    }
                    writer.write(encode_message(server_config_message))
                    await writer.drain()

                    # Poinformuj klienta o pomyślnym uwierzytelnieniu i jego ID
                    auth_success_message = {
                        'type': 'auth_success',
                        'id': player_id,
                        'nickname': nickname
                    }
                    writer.write(encode_message(auth_success_message))
                    await writer.drain()

                    logging.info(
                        f'🔒 Gracz {player_id} ({nickname}) uwierzytelniony i dołączył do gry ({len(players)}/{config.MAX_PLAYERS})')

                continue

            elif message.get('type') == 'input':
                # NOWE: Stwórz gracza dopiero przy pierwszej wiadomości input (jeśli nie został utworzony przez car_selection)
                if player_id is None:
                    # DODATKOWE SPRAWDZENIE: Limit może się zmienić między czasem połączenia a pierwszym inputem
                    if len(players) >= config.MAX_PLAYERS:
                        try:
                            rejection_message = {
                                'type': 'server_full',
                                'message': f'Server became full ({config.MAX_PLAYERS} players maximum)',
                                'max_players': config.MAX_PLAYERS,
                                'current_players': len(players)
                            }
                            writer.write(encode_message(rejection_message))
                            await writer.drain()
                            logging.info(
                                f"🚫 Late rejection - server full during input ({len(players)}/{config.MAX_PLAYERS})")
                        except Exception as e:
                            logging.warning(
                                f"Błąd wysyłania late rejection: {e}")
                        finally:
                            writer.close()
                            return

                    player_id = next_id
                    next_id += 1

                    # Przekaż track_surface i collision_system do gracza
                    # Importuj collision_system
                    track_surface = server_view.track_surface_original if server_view else None
                    from utils.collision_masks import collision_system
                    players[player_id] = Player(
                        player_id, car_surfaces, track_surface=track_surface, collision_system=collision_system)
                    writers[player_id] = writer

                    # NOWE: Zarejestruj gracza w systemie checkpointów
                    if config.CHECKPOINT_ENABLED:
                        from utils.checkpoint_system import register_player_for_checkpoints
                        register_player_for_checkpoints(player_id)
                        logging.debug(
                            f"Gracz {player_id} zarejestrowany w systemie checkpointów")

                    # NOWE: Wyślij konfigurację serwera do klienta
                    server_config_message = {
                        'type': 'server_config',
                        'total_laps': config.TOTAL_LAPS,
                        'max_players': config.MAX_PLAYERS,
                        'min_players_to_start': config.MAX_PLAYERS,
                        'countdown_duration': config.COUNTDOWN_DURATION,
                        'checkpoint_enabled': config.CHECKPOINT_ENABLED
                    }
                    writer.write(encode_message(server_config_message))
                    await writer.drain()

                    # Poinformuj klienta o jego ID
                    welcome_message = {'type': 'welcome', 'id': player_id}
                    writer.write(encode_message(welcome_message))
                    await writer.drain()

                    logging.info(
                        f'Gracz {player_id} dołączył do gry ({len(players)}/{config.MAX_PLAYERS})')

                keys = message.get('keys', [])

                # Log only on key changes
                if keys != last_keys:
                    if keys:
                        logging.debug(f'[{player_id}] Input: {keys}')
                    else:
                        logging.debug(f'[{player_id}] No input')
                    # NOWE: Aktualizuj fizykę tylko jeśli wyścig trwa lub gracz nie ukończył
                    last_keys = keys
                if player_id in players:
                    player = players[player_id]
                    # Blokuj ruch jeśli wyścig się nie rozpoczął lub gracz ukończył
                    if race_state == "racing" and not player.race_finished:
                        player.update_physics(keys)
                    # Podczas odliczania i oczekiwania - brak ruchu
                continue

    except (asyncio.IncompleteReadError, ConnectionResetError):
        # NOWE: Testowe połączenia często kończą się tutaj - nie loguj jako błąd
        if player_id is not None:
            logging.info(f'Gracz {player_id} rozłączony (connection closed)')
        else:
            logging.debug('Testowe połączenie zakończone')
    except Exception as e:
        if not server_shutdown:  # Loguj tylko jeśli to nie shutdown
            if player_id is not None:
                logging.warning(f"Gracz {player_id} błąd: {e}")
            else:
                logging.debug(f"Połączenie testowe błąd: {e}")
    finally:
        # Rozłączenie klienta - tylko jeśli gracz został utworzony
        if player_id is not None:
            logging.info(f'Gracz {player_id} opuścił grę')

            # NOWE: Wyrejestruj gracza z systemu checkpointów
            if config.CHECKPOINT_ENABLED:
                from utils.checkpoint_system import unregister_player_from_checkpoints
                unregister_player_from_checkpoints(player_id)
                logging.debug(
                    f"Gracz {player_id} wyrejestrowany z systemu checkpointów")

            if player_id in players:
                del players[player_id]
            if player_id in writers:
                del writers[player_id]
        else:
            logging.debug('Połączenie testowe zamknięte')

        try:
            writer.close()
        except:
            pass


async def broadcast_loop() -> None:
    """Regularnie wysyła stan gry."""
    global race_state, countdown_start_time, race_start_time, server_shutdown
    last_player_states = {}
    broadcast_count = 0
    race_finished_sent = False  # NOWE: Flaga czy wysłano wyniki końcowe

    while not server_shutdown:
        try:
            # Czekaj na tick serwera
            await asyncio.sleep(1 / config.BROADCAST_FPS)

            # NOWE: Sprawdź czy serwer powinien się zamknąć
            if server_shutdown:
                logging.info("📡 Broadcast loop shutting down...")
                break

            # Pobierz listę graczy
            players_list = list(players.values())
            if not players_list:
                continue

            # NOWE: Zarządzanie stanem wyścigu
            current_time = time.time()            # Sprawdź czy można rozpocząć odliczanie
            # ZMIANA: Użyj MAX_PLAYERS zamiast MIN_PLAYERS_TO_START
            players_needed = config.MAX_PLAYERS if config.MAX_PLAYERS > 1 else 1
            if race_state == "waiting" and len(players_list) >= players_needed:
                race_state = "countdown"
                countdown_start_time = current_time
                logging.info(
                    f"🏁 Rozpoczynam odliczanie! Graczy: {len(players_list)}")

                # Zresetuj wszystkich graczy do pozycji startowych
                for player in players_list:
                    player.reset_to_start_position()

            # Sprawdź czy skończyło się odliczanie
            elif race_state == "countdown" and countdown_start_time:
                elapsed = current_time - countdown_start_time
                if elapsed >= config.COUNTDOWN_DURATION + config.RACE_START_DELAY:
                    race_state = "racing"
                    race_start_time = current_time
                    logging.info("🏁 WYŚCIG ROZPOCZĘTY!")

                    # ZMIANA: Ustaw czas startu dla wszystkich graczy DOPIERO TERAZ
                    for player in players_list:
                        player.race_start_time = current_time
                        player.lap_start_time = current_time
                        logging.debug(
                            # Sprawdź czy za mało graczy podczas odliczania
                            f"Gracz {player.id}: Ustawiono czas startu {current_time:.2f}")
            # ZMIANA: Użyj tej samej logiki co przy startowaniu
            elif race_state == "countdown" and len(players_list) < players_needed:
                race_state = "waiting"
                countdown_start_time = None
                logging.info("❌ Za mało graczy - anulowanie odliczania")

            # DEBUG: Loguj co robi system
            if broadcast_count % 300 == 0:  # Co 5 sekund przy 60 FPS
                logging.info(
                    f"Broadcast {broadcast_count}: {len(players_list)} graczy, stan: {race_state}")

            # TYLKO podczas wyścigu uruchamiaj kolizje
            if race_state == "racing":
                # Obsługa kolizji między graczami
                if len(players_list) <= 11:
                    for i in range(len(players_list)):
                        for j in range(i + 1, len(players_list)):
                            check_collision(players_list[i], players_list[j])

                # Sprawdź kolizje z barierami - TYLKO MASKI
                _check_barrier_collisions(players_list)

                # NOWE: Sprawdź czy wszyscy ukończyli wyścig
                players_list = list(players.values())
                if players_list:  # Sprawdź czy są gracze
                    all_finished = all(p.race_finished for p in players_list)
                    if all_finished and not race_finished_sent:
                        race_state = "finished"
                        race_finished_sent = True
                        logging.info("🏁 Wszyscy gracze ukończyli wyścig!")

                        # NOWE: Ustaw limit graczy na 0 po zakończeniu wyścigu
                        old_max_players = config.MAX_PLAYERS
                        config.MAX_PLAYERS = 0
                        logging.info(
                            # Przygotuj wyniki końcowe
                            f"🚫 Zmieniono limit graczy z {old_max_players} na 0 - serwer zablokowany dla nowych połączeń")
                        final_results = []
                        for player in sorted(players_list, key=lambda x: x.finish_time or float('inf')):
                            final_results.append({
                                'player_id': player.id,
                                # NOWE: Dodaj nickname
                                'nickname': getattr(player, 'nickname', f'Player {player.id}'),
                                'position': len([p for p in players_list if (p.finish_time or float('inf')) <= (player.finish_time or float('inf'))]),
                                'total_time': player.finish_time or 0.0,
                                'formatted_time': player.get_formatted_race_time(),
                                'last_lap_time': getattr(player, 'last_lap_time', 0.0),
                                'laps_completed': min(player.current_lap, config.TOTAL_LAPS)
                            })

                        # NOWE: Store results in server view
                        if server_view and hasattr(server_view, 'store_race_results'):
                            server_view.store_race_results(final_results)

                        # Wyślij wyniki końcowe
                        race_end_message = {
                            'type': 'race_finished',
                            'final_results': final_results
                        }
                        encoded_end = encode_message(race_end_message)
                        for writer in list(writers.values()):
                            try:
                                writer.write(encoded_end)
                                await writer.drain()
                            except:
                                pass  # Ignoruj błędy disconnected klientów

                        logging.info(
                            f"📊 Wysłano wyniki końcowe do {len(writers)} klientów")

            # Przygotuj i wyślij stan gry
            changed_players = []
            for player in players_list:
                current_state = player.to_dict()
                player_id = player.id

                if (player_id not in last_player_states or
                        last_player_states[player_id] != current_state):
                    changed_players.append(player)
                    last_player_states[player_id] = current_state

            # Wyślij stan jeśli są zmiany
            if changed_players or len(players_list) <= 4:
                game_state = _prepare_game_state(players_list)

                # NOWE: Dodaj informacje o stanie wyścigu
                game_state['race_state'] = race_state
                game_state['countdown_time'] = None
                game_state['min_players'] = config.MAX_PLAYERS

                if race_state == "countdown" and countdown_start_time:
                    elapsed = current_time - countdown_start_time
                    remaining = max(0, config.COUNTDOWN_DURATION - elapsed)
                    game_state['countdown_time'] = remaining

                encoded_data = encode_message(game_state)

                if writers:
                    # Prosta wysyłka do wszystkich
                    for writer in list(writers.values()):
                        writer.write(encoded_data)
                    await asyncio.gather(
                        *(writer.drain() for writer in writers.values()),
                        return_exceptions=True
                    )

            broadcast_count += 1

        except Exception as e:
            logging.exception(f'Błąd w broadcast_loop: {e}')
            if server_shutdown:
                break


async def send_barrier_collision_notification(player_id: int) -> None:
    """Wysyła powiadomienie o kolizji z barierą do gracza."""
    collision_message = {
        'type': 'barrier_collision',
        'player_id': player_id,
        'timestamp': time.time()
    }

    if player_id in writers:
        try:
            writers[player_id].write(encode_message(collision_message))
            await writers[player_id].drain()
            logging.debug(
                f"Wysłano powiadomienie o kolizji z barierą do gracza {player_id}")
        except Exception as e:
            logging.warning(
                f"Błąd wysyłania powiadomienia o kolizji z barierą do gracza {player_id}: {e}")


def _check_barrier_collisions(players_list: List[Player]) -> None:
    """Sprawdza kolizje graczy z barierami toru - ULEPSZONE z wymuszeniem masek."""
    if server_view is None or server_view.track_surface_original is None:
        return

    collision_count = 0
    for player in players_list:
        # WYMUSZENIE: Używaj TYLKO systemu masek dla kolizji
        if config.MASK_COLLISION_ENABLED:
            if handle_barrier_collision(player):
                collision_count += 1
                # NOWE: Wyślij powiadomienie o kolizji z barierą
                asyncio.create_task(
                    send_barrier_collision_notification(player.id))
        else:
            # Fallback tylko dla testów - nie powinien być używany
            logging.warning(
                f"Gracz {player.id}: System masek wyłączony - brak sprawdzania kolizji!")

    if collision_count > 0:
        logging.debug(
            f"_check_barrier_collisions: {collision_count} kolizji obsłużonych (maski)")


def _prepare_game_state(players_list: List[Player]) -> dict:
    """Przygotowuje obiekt JSON ze stanem gry do wysłania klientom."""
    # Sortowanie graczy według pozycji na torze (ranking)
    ranking = sorted(
        players_list, key=lambda player: (-player.current_lap, -player.track_pos))

    # NOWE: Dodaj pozycję w rankingu do każdego gracza
    total_players = len(players_list)  # NOWE: Całkowita liczba graczy
    players_with_position = []
    for i, player in enumerate(ranking):
        player_data = player.to_dict()
        player_data['position'] = i + 1  # NOWE: Pozycja 1-based
        # NOWE: Całkowita liczba graczy
        player_data['total_players'] = total_players
        players_with_position.append(player_data)

    return {
        'type': 'state',
        'players': players_with_position,
        'ranking': [player.id for player in ranking]
    }


async def render_loop() -> None:
    """Pętla renderowania podglądu serwera."""
    global server_shutdown

    if server_view is None:
        logging.error("ServerView nie został zainicjalizowany")
        return

    while server_view.is_running() and not server_shutdown:
        players_list = list(players.values())
        if not server_view.render_frame(players_list):
            logging.info("🖼️ Okno serwera zostało zamknięte przez użytkownika")
            # ZMIANA: Ustaw flagę shutdown zamiast bezpośredniego powrotu
            server_shutdown = True
            break

        await asyncio.sleep(1 / 60)  # ZMIANA: Dodaj małe opóźnienie dla CPU

    logging.info("🖼️ Render loop zakończony")


async def graceful_shutdown():
    """Gracefully shutdown serwera."""
    global server_shutdown

    logging.info("🛑 Rozpoczynam graceful shutdown...")
    server_shutdown = True

    # Powiadom wszystkich klientów o zamknięciu
    if writers:
        shutdown_message = {
            'type': 'server_shutdown',
            'message': 'Server is shutting down'
        }
        encoded_msg = encode_message(shutdown_message)

        for writer in list(writers.values()):
            try:
                writer.write(encoded_msg)
                await writer.drain()
                writer.close()
            except:
                pass  # Ignoruj błędy podczas zamykania    # Wyczyść listę klientów
    writers.clear()
    players.clear()

    logging.info("🛑 Graceful shutdown completed")


def load_server_config_from_env() -> None:
    """Wczytuje konfigurację serwera ze zmiennych środowiskowych."""
    try:
        # Sprawdź maksymalną liczbę graczy
        max_players = os.getenv('DRIFT4PE_MAX_PLAYERS')
        if max_players:
            try:
                max_players = int(max_players)
                if 1 <= max_players <= 8:
                    config.MAX_PLAYERS = max_players
                    logging.info(
                        f"🔧 Ustawiono maksymalną liczbę graczy: {max_players}")
            except ValueError:
                logging.warning(
                    f"⚠️ Nieprawidłowa wartość DRIFT4PE_MAX_PLAYERS: {max_players}")

        # Sprawdź hasło serwera
        password = os.getenv('DRIFT4PE_PASSWORD')
        if password:
            config.SERVER_PASSWORD = password
            logging.info("🔒 Ustawiono hasło serwera")

        # Sprawdź liczbę okrążeń
        total_laps = os.getenv('DRIFT4PE_TOTAL_LAPS')
        if total_laps:
            try:
                total_laps = int(total_laps)
                if 1 <= total_laps <= 10:
                    config.TOTAL_LAPS = total_laps
                    logging.info(f"🏁 Ustawiono liczbę okrążeń: {total_laps}")
            except ValueError:
                logging.warning(
                    f"⚠️ Nieprawidłowa wartość DRIFT4PE_TOTAL_LAPS: {total_laps}")

        # Sprawdź port serwera
        port = os.getenv('DRIFT4PE_PORT')
        if port:
            try:
                port = int(port)
                if 1024 <= port <= 65535:
                    config.SERVER_PORT = port
                    logging.info(f"🔌 Ustawiono port serwera: {port}")
            except ValueError:
                logging.warning(
                    f"⚠️ Nieprawidłowa wartość DRIFT4PE_PORT: {port}")

        logging.info(
            "✅ Konfiguracja serwera wczytana ze zmiennych środowiskowych")

    except Exception as e:
        logging.error(
            f"❌ Błąd wczytywania konfiguracji ze zmiennych środowiskowych: {e}")


async def main() -> None:
    """Główna funkcja serwera."""
    global server_shutdown

    # NOWE: Wczytaj konfigurację ze zmiennych środowiskowych
    load_server_config_from_env()

    # USUŃ: status_file logging - nie potrzebujemy już IPC
    logging.info(f"📁 Log file path: {log_file_path}")

    # USUŃ: Wszystkie update_server_status() calls z main()

    if not initialize_pygame():
        logging.error("Nie udało się zainicjalizować zasobów serwera")
        return

    logging.info("Uruchamianie serwera Drift4PE")

    server = None

    try:
        # NOWE: Uruchom auto-discovery
        await server_discovery.start()

        # Uruchom serwer asynchroniczny
        server = await asyncio.start_server(handle_client, '0.0.0.0', config.SERVER_PORT)

        logging.info(f"Serwer nasłuchuje na porcie {config.SERVER_PORT}")

        # USUŃ: update_server_status ready call
        logging.info("🔧 [ASYNC DEBUG] Uruchomiono async rendering @ 30 FPS")
        logging.info("🚀 Serwer gotowy do przyjęcia połączeń!")

        # NOWE: Powiadom ServerView że serwer jest gotowy
        if server_view and hasattr(server_view, 'server_ready_callback'):
            server_view.server_ready_callback()

        try:
            async with server:
                # ZMIANA: Użyj poprawnego TaskGroup
                tasks = []

                # Utwórz zadania
                server_task = asyncio.create_task(server.serve_forever())
                broadcast_task = asyncio.create_task(broadcast_loop())
                render_task = asyncio.create_task(render_loop())

                tasks = [server_task, broadcast_task, render_task]

                # Czekaj aż któreś zadanie się zakończy
                done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

                # Anuluj pozostałe zadania
                for task in pending:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass                # Wykonaj graceful shutdown
                await graceful_shutdown()

        except asyncio.CancelledError:
            logging.info("🛑 Serwer został anulowany")
        except KeyboardInterrupt:
            logging.info("🛑 Serwer przerwany przez użytkownika (Ctrl+C)")
        except Exception as e:
            # USUŃ: update_server_status error call
            logging.exception(f"❌ Błąd serwera: {e}")

    finally:
        # ZMIANA: Ulepszone cleanup
        logging.info("🧹 Rozpoczynam cleanup serwera...")

        # NOWE: Zatrzymaj auto-discovery
        await server_discovery.stop()

        if server:
            server.close()
            try:
                await asyncio.wait_for(server.wait_closed(), timeout=5.0)
            except asyncio.TimeoutError:
                logging.warning("⏰ Timeout podczas zamykania serwera")

        if server_view:
            try:
                server_view.cleanup()
            except Exception as e:
                logging.warning(f"⚠️ Błąd podczas cleanup ServerView: {e}")

        if pygame.get_init():
            try:
                pygame.quit()
            except Exception as e:
                logging.warning(f"⚠️ Błąd podczas quit pygame: {e}")

        logging.info("✅ Cleanup serwera zakończony")
        logging.info(f"📁 Logi zapisane w: {log_file_path}")

# NOWE: Klasa auto-discovery serwera


class ServerDiscovery:
    """Klasa obsługująca auto-discovery serwera przez broadcast UDP."""

    def __init__(self):
        self.running = False
        self.sock = None
        self.task = None

    async def start(self):
        """Uruchamia broadcast discovery."""
        if self.running:
            return

        try:
            # Tworzenie UDP socket dla broadcast
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            self.sock.setblocking(False)

            self.running = True
            self.task = asyncio.create_task(self._broadcast_loop())
            logging.info(
                f"🔍 Server discovery uruchomiony na porcie {config.DISCOVERY_PORT}")

        except Exception as e:
            logging.error(f"❌ Błąd uruchamiania discovery: {e}")
            await self.stop()

    async def stop(self):
        """Zatrzymuje broadcast discovery."""
        self.running = False

        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
            self.task = None

        if self.sock:
            self.sock.close()
            self.sock = None

        logging.info("🔍 Server discovery zatrzymany")

    async def _broadcast_loop(self):
        """Główna pętla wysyłająca broadcast."""
        try:
            while self.running:
                try:
                    # Preparuj wiadomość discovery
                    message = json.dumps({
                        "type": "server_discovery",
                        "message": config.DISCOVERY_MESSAGE,
                        "port": config.SERVER_PORT,
                        "timestamp": time.time()
                    }).encode('utf-8')

                    # Wyślij broadcast
                    self.sock.sendto(
                        message, ('<broadcast>', config.DISCOVERY_PORT))

                    # Czekaj przed następnym broadcast
                    await asyncio.sleep(config.DISCOVERY_BROADCAST_INTERVAL)

                except Exception as e:
                    if self.running:  # Loguj tylko jeśli nie zamykamy
                        logging.warning(f"⚠️ Błąd broadcast discovery: {e}")
                    await asyncio.sleep(1.0)  # Krótka pauza przed ponownieniem

        except asyncio.CancelledError:
            logging.info("🔍 Discovery broadcast loop zakończony")
        except Exception as e:
            logging.error(f"❌ Błąd krytyczny w discovery loop: {e}")


# Globalna instancja discovery
server_discovery = ServerDiscovery()

if __name__ == '__main__':
    """Punkt wejścia serwera."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Zatrzymywanie serwera na żądanie użytkownika")
    except Exception as e:
        logging.exception(f"Serwer crash: {e}")
    finally:
        if server_view:
            server_view.cleanup()
        if pygame.get_init():
            pygame.quit()
        logging.info("Serwer został wyłączony")
        logging.info(f"📁 Logi zapisane w: {log_file_path}")

# NOWE: Dodajemy wsparcie dla uruchomienia jako moduł
if __name__ == '__main__' or (hasattr(sys.modules[__name__], '__package__') and sys.modules[__name__].__package__ is not None):
    """Punkt wejścia gdy uruchamiany jako moduł (-m server.server)."""
    if __name__ != '__main__':  # Tylko gdy uruchamiany jako moduł
        logging.info("🔧 SERVER: Module execution detected, starting main()")
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            logging.info("Zatrzymywanie serwera na żądanie użytkownika")
        except Exception as e:
            logging.exception(f"Serwer crash: {e}")
        finally:
            if server_view:
                server_view.cleanup()
            if pygame.get_init():
                pygame.quit()
            logging.info("Serwer został wyłączony")
            logging.info(f"📁 Logi zapisane w: {log_file_path}")
