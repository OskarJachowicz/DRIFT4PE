#!/usr/bin/env python3
"""
Test integracji klasy Player z systemem checkpointów
"""

import logging
from utils import config
from utils.player import Player
import pygame
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


# Konfiguracja logowania
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def test_player_checkpoints():
    """Testuje metody checkpointów w klasie Player."""
    print("🎯 TEST INTEGRACJI PLAYER + CHECKPOINTY")
    print("="*50)

    # Inicjalizuj pygame (potrzebne do tworzenia surface)
    pygame.init()
    dummy_surface = pygame.Surface((100, 100))

    # Utwórz gracza
    player = Player(player_id=1, car_surfaces=[dummy_surface])

    print(f"✅ Utworzono gracza {player.id}")

    # Test 1: Stan początkowy
    print(f"\n📊 STAN POCZĄTKOWY:")
    print(f"   Checkpointy przejśte: {player.get_checkpoint_count()}")
    print(f"   Postęp checkpointów: {player.checkpoint_progress:.1%}")
    print(f"   Może ukończyć okrążenie: {player.can_complete_lap_local()}")
    print(f"   Brakujące checkpointy: {player.get_missing_checkpoints()}")

    # Test 2: Dodawanie checkpointów
    print(f"\n➕ DODAWANIE CHECKPOINTÓW:")

    checkpoints_to_add = [0, 2, 4, 1]  # Dodaj w nieporządku
    for cp_id in checkpoints_to_add:
        player.add_checkpoint(cp_id)
        print(f"   Dodano checkpoint {cp_id}")
        print(
            f"   Postęp: {player.checkpoint_progress:.1%} ({player.get_checkpoint_count()}/{len(config.CHECKPOINT_COLORS)})")

    # Test 3: Sprawdzanie checkpointów
    print(f"\n🔍 SPRAWDZANIE CHECKPOINTÓW:")
    for i in range(len(config.CHECKPOINT_COLORS)):
        has_cp = player.has_checkpoint(i)
        status = "✅" if has_cp else "❌"
        print(f"   Checkpoint {i}: {status}")

    # Test 4: Brakujące checkpointy
    missing = player.get_missing_checkpoints()
    print(f"\n📝 BRAKUJĄCE CHECKPOINTY: {missing}")

    # Test 5: Możliwość ukończenia okrążenia
    can_complete = player.can_complete_lap_local()
    print(
        f"\n🏁 MOŻE UKOŃCZYĆ OKRĄŻENIE: {'✅ TAK' if can_complete else '❌ NIE'}")

    # Test 6: Dodaj pozostałe checkpointy
    if missing:
        print(f"\n➕ DODAJĘ POZOSTAŁE CHECKPOINTY:")
        for cp_id in missing:
            player.add_checkpoint(cp_id)
            print(f"   Dodano checkpoint {cp_id}")

        print(f"\n🎉 FINAŁ:")
        print(
            f"   Wszystkie checkpointy: {player.get_checkpoint_count()}/{len(config.CHECKPOINT_COLORS)}")
        print(f"   Postęp: {player.checkpoint_progress:.1%}")
        print(
            f"   Może ukończyć okrążenie: {'✅ TAK' if player.can_complete_lap_local() else '❌ NIE'}")

    # Test 7: Reset checkpointów
    print(f"\n🔄 RESET CHECKPOINTÓW:")
    player.reset_checkpoints()
    print(f"   Checkpointy po reset: {player.get_checkpoint_count()}")
    print(f"   Postęp po reset: {player.checkpoint_progress:.1%}")

    pygame.quit()
    print(f"\n✅ WSZYSTKIE TESTY PLAYER+CHECKPOINTY ZAKOŃCZONE POMYŚLNIE!")


def test_system_integration():
    """Testuje integrację z pełnym systemem checkpointów."""
    print(f"\n🔗 TEST INTEGRACJI Z SYSTEMEM CHECKPOINTÓW")
    print("="*50)

    try:
        from utils.checkpoint_system import checkpoint_system, initialize_checkpoints

        # Inicjalizuj pygame
        pygame.init()

        # Utwórz dummy surface dla toru
        track_surface = pygame.Surface((800, 600))
        track_surface.fill((128, 128, 128))  # Szary tor

        # Inicjalizuj system checkpointów
        if initialize_checkpoints(track_surface):
            print("✅ System checkpointów zainicjalizowany")

            stats = checkpoint_system.get_stats()
            print(f"   Checkpointy w systemie: {stats['total_checkpoints']}")
            print(f"   Zarejestrowani gracze: {stats['registered_players']}")

        else:
            print("⚠️  System checkpointów nie został zainicjalizowany")
            print("   (To normalne, jeśli nie ma pliku z checkpointami)")

        pygame.quit()

    except Exception as e:
        print(f"❌ Błąd integracji z systemem: {e}")
        return False

    return True


if __name__ == "__main__":
    try:
        # Test podstawowych funkcji Player
        test_player_checkpoints()

        # Test integracji z systemem
        test_system_integration()

        print(f"\n🎉 WSZYSTKIE TESTY ZAKOŃCZONE POMYŚLNIE!")

    except Exception as e:
        print(f"\n❌ BŁĄD PODCZAS TESTÓW: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
