# Pliki Dźwiękowe dla Drift4PE

## System Powiadamiania o Kolizjach

Ten katalog zawiera pliki dźwiękowe używane przez system powiadamiania o kolizjach:

### Wymagane Pliki:

1. **collision_player.wav** - Dźwięk kolizji z innym graczem
   - Format: WAV, 44.1kHz, 16-bit stereo
   - Długość: 0.5-2 sekundy
   - Charakterystyka: Metaliczny dźwięk uderzenia

2. **collision_barrier.wav** - Dźwięk kolizji z barierą toru
   - Format: WAV, 44.1kHz, 16-bit stereo
   - Długość: 0.3-1.5 sekundy
   - Charakterystyka: Dźwięk skrobania/uderzenia

### Opcjonalne Pliki:

3. **engine.wav** - Dźwięk silnika pojazdu
   - Format: WAV, 44.1kHz, 16-bit stereo
   - Długość: 1-3 sekundy (loopowalne)

4. **tire_screech.wav** - Dźwięk piszczenia opon
   - Format: WAV, 44.1kHz, 16-bit stereo
   - Długość: 1-2 sekundy

## Konfiguracja

Ustawienia dźwięku można znaleźć w `utils/config.py`:

- `SOUND_ENABLED` - włącza/wyłącza cały system dźwięku
- `COLLISION_SOUND_ENABLED` - włącza/wyłącza dźwięki kolizji
- `COLLISION_SOUND_PLAYER_VOLUME` - głośność kolizji z graczami (0.0-1.0)
- `COLLISION_SOUND_BARRIER_VOLUME` - głośność kolizji z barierami (0.0-1.0)
- `COLLISION_SOUND_COOLDOWN` - czas między odtwarzaniem dźwięków (sekundy)

## Implementacja

System automatycznie wykrywa obecność plików dźwiękowych i:
- Ładuje je podczas inicjalizacji klienta
- Odtwarza odpowiednie dźwięki przy kolizjach
- Stosuje system cooldown aby uniknąć nakładania się dźwięków
- Loguje informacje o ładowaniu/błędach w logach klienta

Jeśli pliki dźwiękowe nie są obecne, system będzie działał normalnie ale bez odtwarzania dźwięków (tylko logi w konsoli).
