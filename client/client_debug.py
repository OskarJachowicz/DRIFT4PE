# Konfiguracja debug dla klienta Drift4PE
# Ustaw te wartości na True aby włączyć debug dla różnych aspektów

# Debug interpolacji - pokazuje informacje o współczynnikach interpolacji
DEBUG_INTERPOLATION = False

# Debug sieci - pokazuje opóźnienia sieciowe
DEBUG_NETWORK = False

# Debug wydajności - pokazuje informacje o FPS i cache
DEBUG_PERFORMANCE = False

# Debug pozycji - pokazuje pozycje graczy i kamery
DEBUG_POSITIONS = False

# Zmień tę wartość na True aby włączyć wszystkie debug
DEBUG_ALL = False

if DEBUG_ALL:
    DEBUG_INTERPOLATION = True
    DEBUG_NETWORK = True
    DEBUG_PERFORMANCE = True
    DEBUG_POSITIONS = True
