import subprocess
import os
import sys
import time
import json
import tempfile
import logging
# NAPRAW: Upewnij się że wszystkie typy są zaimportowane
from typing import Optional, Dict, Any
# NOWE: Import config dla timeoutów
from utils import config


class ServerLauncher:
    """Klasa do uruchamiania serwera w osobnym procesie z monitoringiem."""

    def __init__(self):
        self.server_process: Optional[subprocess.Popen] = None
        self.ipc_file = os.path.join(
            tempfile.gettempdir(), "drift4pe_server_status.json")
        # ZMIANA: Timeout z config.py
        self.launch_timeout = config.DISCOVERY_TIMEOUT  # Timeout z config

        logging.info(f"🚀 ServerLauncher initialized - IPC: {self.ipc_file}")

    def launch_server(self) -> bool:
        """Uruchamia serwer w osobnym procesie."""
        try:
            # DEBUGGING: Sprawdź czy plik istnieje i czy ma odpowiednie ścieżki
            logging.info(f"📁 IPC file path: {self.ipc_file}")

            # Uruchom serwer z przekazaniem ścieżki do IPC
            env = os.environ.copy()
            # Inform the server process how long the menu loading screen lasts (in seconds)
            env['DRIFT4PE_MENU_LOADING_TIME'] = '16'
            env['DRIFT4PE_STATUS_FILE'] = self.ipc_file

            # ZMIANA: Dodaj więcej debug info i sprawdź czy serwer się uruchamia
            logging.info(
                f"🚀 Launching server with env var: DRIFT4PE_STATUS_FILE={self.ipc_file}")
            logging.info(f"🐍 Python executable: {sys.executable}")
            logging.info(f"🔍 Working directory: {os.getcwd()}")

            # ZMIANA: Ustaw working directory na katalog główny projektu
            project_root = os.path.dirname(os.path.dirname(__file__))
            logging.info(f"📁 Setting working directory to: {project_root}")

            # ZMIANA: Uruchom jako moduł Python
            logging.info(
                "🎯 Launching server as Python module: python -m server.server")

            # NOWE: Dodaj verbose output i unbuffered dla debugging
            self.server_process = subprocess.Popen(
                # ZMIANA: Dodaj -u dla unbuffered
                [sys.executable, "-u", "-m", "server.server"],
                env=env,
                cwd=project_root,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,  # ZMIANA: Połącz stderr z stdout
                text=True,
                bufsize=0   # ZMIANA: Bez buforowania dla realtime output
            )

            logging.info(
                f"🚀 Server launched with PID: {self.server_process.pid}")

            # Immediately return success after launching process
            return True

        except Exception as e:
            logging.error(f"❌ Failed to launch server: {e}")
            import traceback
            logging.error(f"Full traceback: {traceback.format_exc()}")
            return False

    # NAPRAW: Używaj właściwych typów
    def get_server_status_realtime(self) -> Dict[str, Any]:
        """NOWE: Pobiera status serwera w czasie rzeczywistym."""
        if not self.server_process:
            return {'status': 'not_running', 'alive': False}

        is_alive = self.server_process.poll() is None

        status_info = {
            'status': 'running' if is_alive else 'dead',
            'alive': is_alive,
            'pid': self.server_process.pid,
            'returncode': self.server_process.returncode
        }

        if not is_alive and self.server_process.returncode is not None:
            # Proces się zakończył - pobierz output
            try:
                stdout, stderr = self.server_process.communicate(timeout=1)
                status_info['stdout'] = stdout
                status_info['stderr'] = stderr
            except subprocess.TimeoutExpired:
                status_info['stdout'] = "timeout"
                status_info['stderr'] = "timeout"

        return status_info

    def terminate_server(self) -> None:
        """Kończy proces serwera."""
        if self.server_process:
            try:
                logging.info(
                    f"🛑 Terminating server (PID: {self.server_process.pid})")

                # Windows - użyj terminate()
                # Czekaj maksymalnie 10 sekund na zakończenie (zwiększone z 5s)
                self.server_process.terminate()
                try:
                    self.server_process.wait(timeout=10)
                    logging.info("🛑 Server terminated gracefully")
                except subprocess.TimeoutExpired:
                    # Jeśli nie zakończył się w 10 sekund, wymuś
                    logging.warning(
                        "⏰ Server termination timeout - forcing kill")
                    self.server_process.kill()
                    self.server_process.wait()
                    logging.info("🛑 Server killed")

            except Exception as e:
                logging.error(f"❌ Error terminating server: {e}")
            finally:
                self.server_process = None

        # Wyczyść status file
        if os.path.exists(self.ipc_file):
            try:
                os.remove(self.ipc_file)
                logging.info("🗑️ Cleaned up status file")
            except Exception as e:
                logging.warning(f"⚠️ Failed to cleanup status file: {e}")

    def is_server_running(self) -> bool:
        """Sprawdza czy serwer nadal działa."""
        if not self.server_process:
            return False
        return self.server_process.poll() is None

    def wait_for_server_ready(self, timeout: float = None) -> bool:
        """Czeka aż serwer będzie gotowy. Używa timeout z config jeśli nie podano."""
        if timeout is None:
            timeout = config.DISCOVERY_TIMEOUT

        start_time = time.time()

        while time.time() - start_time < timeout:
            if not self.is_server_running():
                logging.error(
                    "💀 Server process died while waiting for ready status")
                return False

            if os.path.exists(self.ipc_file):
                try:
                    with open(self.ipc_file, 'r', encoding='utf-8') as f:
                        status = json.load(f)

                    if status.get('ready', False):
                        logging.info("✅ Server is ready!")
                        return True

                    error = status.get('error')
                    if error:
                        logging.error(f"❌ Server error: {error}")
                        return False

                except Exception as e:
                    logging.debug(f"Status read error: {e}")

            time.sleep(0.1)

        logging.error(f"⏰ Timeout waiting for server ready ({timeout}s)")
        return False

    def cleanup(self) -> None:
        """Cleanup przy zamykaniu launchera."""
        self.terminate_server()

    def make_server_visible(self) -> bool:
        """Ustawia serwer na widoczny (pokazuje okno)."""
        try:
            # Utwórz plik polecenia dla serwera
            visible_file = os.path.join(
                tempfile.gettempdir(), "drift4pe_server_visible.json")

            command_data = {
                'command': 'make_visible',
                'timestamp': time.time()
            }

            with open(visible_file, 'w', encoding='utf-8') as f:
                json.dump(command_data, f)

            logging.info(
                f"✅ Make visible command sent to server via: {visible_file}")
            return True

        except Exception as e:
            logging.error(f"❌ Failed to send make_visible command: {e}")
            return False

    def launch_server_with_config(self, server_config: Dict[str, Any]) -> bool:
        """Uruchamia serwer z określoną konfiguracją."""
        try:
            # Zapisz konfigurację do zmiennych środowiskowych
            env = os.environ.copy()
            env['DRIFT4PE_STATUS_FILE'] = self.ipc_file
            env['DRIFT4PE_MENU_LOADING_TIME'] = '16'

            # Przekaż konfigurację przez zmienne środowiskowe
            if 'max_players' in server_config:
                env['DRIFT4PE_MAX_PLAYERS'] = str(server_config['max_players'])
            if 'password' in server_config:
                env['DRIFT4PE_PASSWORD'] = server_config['password']
            if 'total_laps' in server_config:
                env['DRIFT4PE_TOTAL_LAPS'] = str(server_config['total_laps'])
            if 'port' in server_config:
                env['DRIFT4PE_PORT'] = str(server_config['port'])

            logging.info(f"🚀 Launching server with config: {server_config}")

            project_root = os.path.dirname(os.path.dirname(__file__))

            self.server_process = subprocess.Popen(
                [sys.executable, "-u", "-m", "server.server"],
                env=env,
                cwd=project_root,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=0
            )

            logging.info(
                f"🚀 Server launched with PID: {self.server_process.pid}")
            return True

        except Exception as e:
            logging.error(f"❌ Failed to launch server with config: {e}")
            import traceback
            logging.error(f"Full traceback: {traceback.format_exc()}")
            return False
