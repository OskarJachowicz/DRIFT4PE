#!/usr/bin/env python3
"""
Skrypt uruchamiający klienta gry Drift4PE.
Uruchamia główne menu przez client/main.py.
"""

import os
import sys
import subprocess


def main():
    """Główna funkcja uruchamiająca klienta."""
    try:
        # Dodaj katalog główny projektu do ścieżki
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))

        # Przygotuj argumenty dla main.py
        client_main_args = [
            sys.executable,
            os.path.join(BASE_DIR, 'client', 'main.py')
        ]

        print(f"🚀 Uruchamiam główne menu klienta...")
        print(f"Komenda: {' '.join(client_main_args)}")

        # Uruchom główne menu
        result = subprocess.run(client_main_args)

        print(f"✅ Menu klienta zakończone z kodem: {result.returncode}")
        return result.returncode

    except KeyboardInterrupt:
        print("\n👋 Launcher przerwany przez użytkownika")
        return 1
    except Exception as e:
        print(f"❌ Błąd uruchamiania menu klienta: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
