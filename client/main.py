import pygame
import os
import sys
import subprocess
import json
import socket
import time

# Dodaj ścieżkę do głównego katalogu PRZED importami
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

# ZMIANA: Import AFTER adding path
from client.scenes.main_menu import main_menu  # noqa


class ServerDiscovery:
    """Klasa obsługująca auto-discovery serwerów."""

    def __init__(self):
        self.discovered_servers = []
        self.discovery_socket = None
        self.discovery_running = False

    def start_discovery(self):
        """Uruchamia nasłuchiwanie serwerów."""
        if self.discovery_running:
            return

        try:
            # Import config tutaj żeby uniknąć problemów z path
            project_root = os.path.abspath(
                os.path.join(os.path.dirname(__file__), '..'))
            sys.path.insert(0, project_root)
            from utils import config

            self.discovery_socket = socket.socket(
                socket.AF_INET, socket.SOCK_DGRAM)

            # NAPRAWKA: Dodaj opcje socket'a dla broadcast
            self.discovery_socket.setsockopt(
                socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.discovery_socket.setsockopt(
                socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            self.discovery_socket.settimeout(0.1)

            # Bind do wszystkich interfejsów
            self.discovery_socket.bind(('', config.DISCOVERY_PORT))
            self.discovery_running = True
            self.discovered_servers.clear()
            print(
                f"🔍 Rozpoczęto wyszukiwanie serwerów na porcie {config.DISCOVERY_PORT}...")
        except Exception as e:
            print(f"❌ Błąd uruchamiania discovery: {e}")
            import traceback
            traceback.print_exc()

    def stop_discovery(self):
        """Zatrzymuje nasłuchiwanie serwerów."""
        self.discovery_running = False
        if self.discovery_socket:
            self.discovery_socket.close()
            self.discovery_socket = None

    def update_discovery(self):
        """Aktualizuje listę odkrytych serwerów."""
        if not self.discovery_running or not self.discovery_socket:
            return

        try:
            data, addr = self.discovery_socket.recvfrom(1024)
            message = json.loads(data.decode('utf-8'))

            if message.get('type') == 'server_discovery':
                project_root = os.path.abspath(
                    os.path.join(os.path.dirname(__file__), '..'))
                sys.path.insert(0, project_root)
                from utils import config

                server_info = {
                    'address': addr[0],
                    'port': message.get('port', config.SERVER_PORT),
                    'message': message.get('message', 'Drift4PE Server'),
                    'timestamp': time.time()
                }

                # Sprawdź czy serwer już istnieje
                existing = False
                for server in self.discovered_servers:
                    if server['address'] == server_info['address'] and server['port'] == server_info['port']:
                        server['timestamp'] = server_info['timestamp']
                        existing = True
                        break

                if not existing:
                    self.discovered_servers.append(server_info)
                    print(
                        f"🔍 Odkryto serwer: {server_info['address']}:{server_info['port']}")
        except (socket.timeout, json.JSONDecodeError):
            pass
        except Exception as e:
            pass

        # Usuń stare serwery
        current_time = time.time()
        self.discovered_servers = [
            server for server in self.discovered_servers
            if current_time - server['timestamp'] < 10.0
        ]


def launch_client(server_address='localhost', server_port=None, player_name='Player', selected_car=0, password=''):
    """Uruchamia klienta gry z podanymi parametrami."""
    try:
        project_root = os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..'))
        sys.path.insert(0, project_root)
        from utils import config  # noqa

        if server_port is None:
            server_port = config.SERVER_PORT

        client_args = [
            sys.executable,
            os.path.join(project_root, 'client', 'client.py'),
            '--server', server_address,
            '--port', str(server_port),
            '--name', player_name,
            '--password', password,  # NOWE: Dodaj hasło
            '--car', str(selected_car),  # NOWE: Dodaj wybrane auto
            '--fullscreen'
        ]

        print(f"🚀 Uruchamiam klienta: {' '.join(client_args)}")

        # Zatrzymaj muzykę menu
        pygame.mixer.music.stop()

        # Uruchom klienta
        result = subprocess.run(client_args)

        # Po powrocie uruchom ponownie muzykę menu
        project_root = os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..'))
        music_path = os.path.join(
            project_root, "assets", "music", "lobby_music.mp3")

        if os.path.exists(music_path):
            try:
                pygame.mixer.music.load(music_path)
                pygame.mixer.music.set_volume(0.5)
                pygame.mixer.music.play(-1)
            except Exception as e:
                print(f"Błąd ponownego uruchomienia muzyki: {e}")

        return result.returncode == 0

    except Exception as e:
        print(f"❌ Błąd uruchamiania klienta: {e}")
        return False


def main():
    pygame.init()

    # Inicjalizacja modułu muzycznego
    pygame.mixer.init()

    # Ścieżka do pliku muzycznego dla lobby/menu
    project_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..'))
    music_path = os.path.join(project_root, "assets",
                              "music", "lobby_music.mp3")

    # Sprawdź czy plik istnieje i odtwórz muzykę
    if os.path.exists(music_path):
        try:
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(0.5)  # Ustaw głośność (0.0 do 1.0)
            pygame.mixer.music.play(-1)  # -1 oznacza odtwarzanie w pętli
            print(f"Muzyka w lobby uruchomiona: {music_path}")
        except Exception as e:
            print(f"Błąd odtwarzania muzyki lobby: {e}")
    else:
        print(f"Plik muzyczny lobby nie został znaleziony: {music_path}")

    # Utwórz instancję server discovery
    server_discovery = ServerDiscovery()

    screen = pygame.display.set_mode(
        (0, 0), pygame.FULLSCREEN | pygame.NOFRAME)

    # Przekaż server_discovery i launch_client do menu
    main_menu(screen, server_discovery, launch_client)

    # Cleanup
    server_discovery.stop_discovery()
    pygame.mixer.music.stop()


if __name__ == "__main__":
    import os
    import sys

    project_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..'))
    sys.path.insert(0, project_root)

    main()
