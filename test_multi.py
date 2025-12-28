import subprocess
import time
import os
import sys
from concurrent.futures import ThreadPoolExecutor
import logging

# Konfiguracja logowania
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)


def run_single_client(client_id: int) -> int:
    """Uruchamia pojedynczego klienta z unikalnym ID."""
    try:
        logging.info(f"Uruchamianie klienta {client_id}")

        # Ścieżka do run_client.py
        client_script = os.path.join(
            os.path.dirname(__file__), "run_client.py")

        # Uruchom klienta jako osobny proces
        process = subprocess.Popen(
            [sys.executable, client_script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Czekaj na zakończenie procesu
        stdout, stderr = process.communicate()

        if process.returncode == 0:
            logging.info(f"Klient {client_id} zakończył się pomyślnie")
        else:
            logging.error(
                f"Klient {client_id} zakończył się z błędem: {stderr}")

        return process.returncode

    except Exception as e:
        logging.error(f"Błąd uruchamiania klienta {client_id}: {e}")
        return -1


def main():
    """Główna funkcja uruchamiająca x klientów."""
    logging.info("=== Test wielokrotnego uruchomienia klientów ===")

    # KONFIGURACJA TESTU
    num_clients = 3  # ZMNIEJSZONE dla pierwszych testów
    server_host = "192.168.1.254"  # Zmień na IP innej maszyny do testów sieciowych
    stagger_delay = 0  # Zwiększone opóźnienie między uruchomieniami
    max_workers = min(num_clients, 8)  # Ogranicz concurrent workers

    # Sprawdź czy run_client.py istnieje
    client_script = os.path.join(os.path.dirname(__file__), "run_client.py")
    if not os.path.exists(client_script):
        logging.error(f"Nie znaleziono pliku {client_script}")
        return

    logging.info(f"Uruchamianie {num_clients} klientów równocześnie...")
    logging.info(
        f"Server: {server_host}, Workers: {max_workers}, Delay: {stagger_delay}s")

    # OPTYMALIZACJA: Użyj ograniczonej liczby workerów
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Uruchom wszystkich klientów z większym opóźnieniem
        futures = []
        for i in range(1, num_clients + 1):
            future = executor.submit(run_single_client, i)
            futures.append(future)
            # Większe opóźnienie między uruchomieniami
            time.sleep(stagger_delay)

        logging.info(f"Wszystkie {num_clients} klientów zostało uruchomionych")
        logging.info("Oczekiwanie na zakończenie wszystkich klientów...")

        # Czekaj na zakończenie wszystkich klientów z dłuższym timeoutem
        results = []
        for i, future in enumerate(futures, 1):
            try:
                result = future.result(timeout=600)  # 10 minut timeout
                results.append(result)
                logging.info(f"Klient {i} zakończony z kodem: {result}")
            except Exception as e:
                logging.error(f"Błąd oczekiwania na klienta {i}: {e}")
                results.append(-1)

    # Podsumowanie wyników
    successful = sum(1 for r in results if r == 0)
    failed = len(results) - successful

    logging.info("=== Podsumowanie ===")
    logging.info(f"Uruchomiono klientów: {num_clients}")
    logging.info(f"Zakończonych pomyślnie: {successful}")
    logging.info(f"Zakończonych z błędem: {failed}")

    if failed > 0:
        logging.warning("Niektórzy klienci zakończyli się z błędami!")
    else:
        logging.info("Wszyscy klienci zakończyli się pomyślnie!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logging.info("Test przerwany przez użytkownika")
    except Exception as e:
        logging.exception(f"Błąd testu: {e}")
