#!/usr/bin/env python3
"""
Test systemu checkpointów dla Drift4PE
Sprawdza poprawność działania detekcji i walidacji checkpointów
"""

import sys
import os
import logging

# Dodaj ścieżkę do modułów
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Konfiguracja logowania
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('test_checkpoint_system.log')
    ]
)


def test_manual_checkpoint_helper():
    """Test pomocnika do ręcznego tworzenia checkpointów"""
    print("\n" + "="*60)
    print("🧪 TEST 1: Manual Checkpoint Helper")
    print("="*60)

    try:
        from manual_checkpoint_helper import verify_checkpoint_colors

        checkpoint_file = "assets/game/track_manual_checkpoints.png"

        if os.path.exists(checkpoint_file):
            print(f"✓ Plik checkpointów istnieje: {checkpoint_file}")
            result = verify_checkpoint_colors(checkpoint_file)

            if result:
                print("✅ Wszystkie checkpointy zostały znalezione!")
                return True
            else:
                print("⚠️ Niektóre checkpointy mogą brakować")
                return False
        else:
            print(f"❌ Plik checkpointów nie istnieje: {checkpoint_file}")
            return False

    except Exception as e:
        print(f"❌ Błąd podczas testu manual checkpoint helper: {e}")
        return False


def test_checkpoint_system_import():
    """Test importowania systemu checkpointów"""
    print("\n" + "="*60)
    print("🧪 TEST 2: Import systemu checkpointów")
    print("="*60)

    try:
        from utils.checkpoint_system import CheckpointSystem, initialize_checkpoints
        from utils import config

        print("✅ Import CheckpointSystem - OK")
        print("✅ Import initialize_checkpoints - OK")
        print("✅ Import config - OK")

        print(f"📋 CHECKPOINT_ENABLED: {config.CHECKPOINT_ENABLED}")
        print(
            f"📋 Liczba kolorów checkpointów: {len(config.CHECKPOINT_COLORS)}")
        print(f"📋 Tolerancja kolorów: {config.CHECKPOINT_COLOR_TOLERANCE}")
        print(f"📋 Promień detekcji: {config.CHECKPOINT_DETECTION_RADIUS}")

        return True

    except Exception as e:
        print(f"❌ Błąd podczas importowania: {e}")
        return False


def test_checkpoint_system_initialization():
    """Test inicjalizacji systemu checkpointów"""
    print("\n" + "="*60)
    print("🧪 TEST 3: Inicjalizacja systemu checkpointów")
    print("="*60)

    try:
        import pygame
        from utils.checkpoint_system import CheckpointSystem

        # Inicjalizuj pygame (potrzebne do Surface)
        pygame.init()

        # Utwórz fikcyjną powierzchnię toru
        dummy_surface = pygame.Surface((100, 100))
        dummy_surface.fill((128, 128, 128))  # Szary kolor toru

        # Utwórz system checkpointów
        checkpoint_system = CheckpointSystem()

        print("✅ Utworzono instancję CheckpointSystem")

        # Sprawdź inicjalizację
        result = checkpoint_system.initialize(dummy_surface)

        if result:
            print("✅ Inicjalizacja systemu checkpointów - OK")
            stats = checkpoint_system.get_stats()
            print(f"📊 Statystyki systemu:")
            for key, value in stats.items():
                print(f"   {key}: {value}")
        else:
            print("⚠️ Inicjalizacja nie powiodła się (może brakować pliku checkpointów)")

        return result

    except Exception as e:
        print(f"❌ Błąd podczas inicjalizacji: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_checkpoint_detection():
    """Test detekcji checkpointów"""
    print("\n" + "="*60)
    print("🧪 TEST 4: Detekcja checkpointów")
    print("="*60)

    try:
        import pygame
        from utils.checkpoint_system import CheckpointSystem

        pygame.init()
        dummy_surface = pygame.Surface((100, 100))

        checkpoint_system = CheckpointSystem()

        if not checkpoint_system.initialize(dummy_surface):
            print("⚠️ System nie został zainicjalizowany - pomijam test detekcji")
            return False

        # Zarejestruj testowego gracza
        test_player_id = 999
        checkpoint_system.register_player(test_player_id)
        print(f"✅ Zarejestrowano gracza {test_player_id}")

        # Testuj detekcję checkpointu (fikcyjne pozycje)
        test_positions = [
            (50.0, 50.0, 5.0),   # pozycja x, y, prędkość
            (100.0, 100.0, 10.0),
            (150.0, 150.0, 0.1),  # za wolno
        ]

        for i, (x, y, speed) in enumerate(test_positions):
            checkpoint_id = checkpoint_system.check_checkpoint(
                test_player_id, x, y, speed)
            if checkpoint_id is not None:
                print(
                    f"✅ Wykryto checkpoint {checkpoint_id} na pozycji ({x}, {y})")
            else:
                print(
                    f"ℹ️ Brak checkpointu na pozycji ({x}, {y}) z prędkością {speed}")

        # Sprawdź postęp gracza
        progress = checkpoint_system.get_player_progress(test_player_id)
        print(f"📈 Postęp gracza: {progress:.1%}")

        # Sprawdź czy może ukończyć okrążenie
        can_complete = checkpoint_system.can_complete_lap(test_player_id)
        print(f"🏁 Może ukończyć okrążenie: {can_complete}")

        return True

    except Exception as e:
        print(f"❌ Błąd podczas testu detekcji: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_player_integration():
    """Test integracji z klasą Player"""
    print("\n" + "="*60)
    print("🧪 TEST 5: Integracja z klasą Player")
    print("="*60)

    try:
        from utils.player import Player
        from utils import config
        # Utwórz testowego gracza
        test_player = Player(player_id=1, name="TestPlayer")

        print(f"✅ Utworzono gracza: {test_player.name}")
        print(f"📋 Checkpoint progress: {test_player.checkpoint_progress}")
        print(
            f"📋 Checkpoints completed: {len(test_player.checkpoints_completed)}")

        # Test resetowania checkpointów
        test_player.reset_checkpoint_progress()
        print("✅ Zresetowano checkpointy gracza")

        # Test dodawania checkpointu
        test_player.add_checkpoint(0)
        print(
            f"✅ Dodano checkpoint 0, aktualne: {test_player.checkpoints_completed}")

        # Test walidacji okrążenia
        if hasattr(test_player, 'can_complete_lap_with_checkpoints'):
            can_complete = test_player.can_complete_lap_with_checkpoints(
                8)  # 8 checkpointów
            print(
                f"🏁 Może ukończyć okrążenie (checkpoint validation): {can_complete}")

        return True

    except Exception as e:
        print(f"❌ Błąd podczas testu integracji Player: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Główna funkcja testowa"""
    print("🚀 ROZPOCZYNAM TESTY SYSTEMU CHECKPOINTÓW")
    print("="*60)

    tests = [
        ("Manual Checkpoint Helper", test_manual_checkpoint_helper),
        ("Import systemu", test_checkpoint_system_import),
        ("Inicjalizacja systemu", test_checkpoint_system_initialization),
        ("Detekcja checkpointów", test_checkpoint_detection),
        ("Integracja z Player", test_player_integration),
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ KRYTYCZNY BŁĄD w teście '{test_name}': {e}")
            results.append((test_name, False))

    # Podsumowanie
    print("\n" + "="*60)
    print("📊 PODSUMOWANIE TESTÓW")
    print("="*60)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
        if result:
            passed += 1

    print(f"\n🎯 WYNIK: {passed}/{total} testów przeszło pomyślnie")

    if passed == total:
        print("🎉 Wszystkie testy przeszły! System checkpointów jest gotowy!")
    else:
        print("⚠️ Niektóre testy nie przeszły. Sprawdź logi powyżej.")

    # Dodatkowe informacje
    print("\n💡 NASTĘPNE KROKI:")
    if passed < total:
        print("1. Napraw błędy pokazane w testach")
        print("2. Uruchom testy ponownie")
    else:
        print("1. Uruchom serwer: python run_server.py")
        print("2. Uruchom klienta: python run_client.py")
        print("3. Testuj system checkpointów w grze")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
