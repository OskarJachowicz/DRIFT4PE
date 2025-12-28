# =============================================================================
# KONFIGURACJA GRY DRIFT4PE
# =============================================================================
# Parametry konfiguracyjne dla gry Drift4PE
# Każdy parametr zawiera notatki użytkowe i wskazówki do dostrajania

# =============================================================================
# GRANICE ŚWIATA
# =============================================================================
MIN_X = 0
MAX_X = 1920
MIN_Y = 0
MAX_Y = 1080

# =============================================================================
# DYNAMIKA POJAZDU
# =============================================================================

# --- Prędkość i Przyspieszenie ---
# MAX_SPEED_FORWARD: maksymalna prędkość do przodu
#   ↑ zwiększ => wyższa prędkość maksymalna
#   ↓ zmniejsz => wolniejsze przyspieszenie
MAX_SPEED_FORWARD = 18

# MAX_SPEED_BACKWARD: maksymalna prędkość do tyłu
#   ↑ bardziej ujemna => szybszy cofanie
#   ↓ mniej ujemna => wolniejszy wsteczny
MAX_SPEED_BACKWARD = -5

# Podstawowe przyspieszenie na tick podczas trzymania 'w'
#   ↑ zwiększ => szybsze przyspieszenie
#   ↓ zmniejsz => wolniejsze przyspieszenie
ACCELERATION_BASE = 0.05

# ACCELERATION_HOLD_INCREASE: dodatkowy mnożnik na tick
ACCELERATION_HOLD_INCREASE = 0.015

# ACCELERATION_MAX_HOLD_MULTIPLIER: maksymalny mnożnik
ACCELERATION_MAX_HOLD_MULTIPLIER = 1.5

# --- Tarcie i Ruch ---
# Opóźnienie tarcia gdy nie ma żadnego wejścia
#   ↑ zwiększ => szybsze zwalnianie
#   ↓ zmniejsz => więcej tarcia
FRICTION = 0.03

# MOVEMENT_FACTOR: mnoży prędkość aby uzyskać ruch na tick
#   ↑ zwiększ => szybszy ruch przy tej samej prędkości
#   ↓ zmniejsz => wolniejszy ruch przy tej samej prędkości
MOVEMENT_FACTOR = 0.8

# --- Sterowanie Kierownicą ---
# STEERING_TORQUE: podstawowy impuls kątowy na tick przy A/D
#   ↑ zwiększ => ostrzejsze skręty
#   ↓ zmniejsz => płynniejsze wchodzenie w zakręt
STEERING_TORQUE = 1000.0

# MIN_STEER_EFF: minimalna skuteczność kierowania przy max prędkości (0..1)
#   ↑ zwiększ => łatwiejsze kierowanie przy dużej prędkości
#   ↓ zmniejsz => trudniejsze kierowanie przy dużej prędkości
MIN_STEER_EFF = 0.6

# STEERING_HOLD_INCREASE: dodatkowy mnożnik momentu na tick podczas trzymania klawisza skrętu
STEERING_HOLD_INCREASE = 0.4

# MAX_STEERING_FACTOR: limit dla mnożnika momentu opartego na trzymaniu
MAX_STEERING_FACTOR = 10.0

# TURN_FRICTION: dodatkowe opóźnienie podczas kierowania
#   ↑ zwiększ => większa utrata prędkości na zakręcie
#   ↓ zmniejsz => płynniejsza prędkość na zakręcie
TURN_FRICTION = 0.05

# =============================================================================
# SYSTEM KOLIZJI
# =============================================================================

# --- Kolizje Graczy ---
# BOUNCE_FACTOR: siła odbicia przy kolizji (0..1)
#   ↑ zwiększ => bardziej sprężysty uderzenie
#   ↓ zmniejsz => łagodniejszy uderzenie
BOUNCE_FACTOR = 0.7

# PLAYER_HITBOX_RADIUS: promień hitboxa w pikselach dla kolizji 2D
#   ↑ zwiększ => łatwiej się zderzyć
#   ↓ zmniejsz => trudniej się zderzyć
PLAYER_HITBOX_RADIUS = 25

# COLLISION_IMPACT_MULTIPLIER: skaluje prędkość uderzonego gracza
#   ↑ zwiększ => większy odrzut
#   ↓ zmniejsz => łagodniejszy wpływ
COLLISION_IMPACT_MULTIPLIER = 1.5

# TORQUE_COEFF: skaluje impuls kątowy z kolizji
#   ↑ zwiększ => silniejszy obrót przy uderzeniu
#   ↓ zmniejsz => mniejszy obrót
TORQUE_COEFF = 0.5

# ANGULAR_DAMPING: tłumienie prędkości kątowej na tick (0..1)
#   ↑ zwiększ => szybsza stabilizacja po obrocie
#   ↓ zmniejsz => wolniejsze ustalanie się
ANGULAR_DAMPING = 0.9

# --- Kolizje z Barierami (system masek) ---
# Ułamek 180° do obrotu przy kolizji z barierą (0..1), niższy => mniej obrotów
BARRIER_ROTATION_FACTOR = 0.3

# Maksymalny losowy offset obrotu (stopnie) zastosowany przy kolizji z barierą dla realizmu
BARRIER_ROTATION_RANDOM = 10.0

# Czy blokować gracza po kolizji z barierą do puszczenia klawisza "w"
BARRIER_BLOCK_ON_COLLISION = True

# Czas blokowania w sekundach (alternatywa do wymagania puszczenia klawisza)
BARRIER_BLOCK_TIME = 0.5

# Kolor barier i tolerancja dla kolizji z barierą
# Nominalna wartość RGB dla barier toru (żółte piksele)
BARRIER_COLOR = (255, 255, 0)

# Tolerancja na kanał przy porównywaniu kolorów pikseli z BARRIER_COLOR
BARRIER_COLOR_TOLERANCE = 5

# --- System Anty-Utknięcia ---
# Liczba kolejnych kolizji z barierą po której gracz zostaje teleportowany
BARRIER_STUCK_THRESHOLD = 5

# Promień wyszukiwania bezpiecznej pozycji (w pikselach gry)
SAFE_POSITION_SEARCH_RADIUS = 100

# Krok wyszukiwania bezpiecznej pozycji (co ile pikseli sprawdzać)
SAFE_POSITION_SEARCH_STEP = 20

# Debug informacje dla systemu kolizji
# Włącz szczegółowe logowanie systemu kolizji (wpływa na wydajność)
DEBUG_COLLISION_DETECTION = True

# =============================================================================
# SYSTEM KOLIZJI OPARTY NA MASKACH
# =============================================================================

# MASK_COLLISION_ENABLED: czy używać systemu kolizji opartego na maskach
MASK_COLLISION_ENABLED = True

# MASK_ROTATION_PRECISION: precyzja rotacji masek w stopniach (dla cache)
#   ↑ zwiększ => mniej dokładne maski ale większy cache hit rate
#   ↓ zmniejsz => dokładniejsze maski ale więcej obliczeń
MASK_ROTATION_PRECISION = 5

# MASK_CACHE_SIZE: maksymalny rozmiar cache masek
#   ↑ zwiększ => mniej ponownych obliczeń ale więcej pamięci
#   ↓ zmniejsz => mniejsze zużycie pamięci ale więcej obliczeń
MASK_CACHE_SIZE = 2000

# MASK_PERFORMANCE_LOGGING: czy logować statystyki wydajności masek
MASK_PERFORMANCE_LOGGING = True

# --- Optymalizacje systemu masek ---
# MASK_QUICK_REJECT: czy używać szybkiego odrzucania przez prostokąty
MASK_QUICK_REJECT_ENABLED = True

# MASK_SUBSAMPLE_ENABLED: czy używać subsamplingu dla większych masek
MASK_SUBSAMPLE_ENABLED = False

# MASK_SUBSAMPLE_FACTOR: czynnik subsamplingu (2 = połowa rozdzielczości)
MASK_SUBSAMPLE_FACTOR = 1

# --- Parametry predykcji kolizji - WYŁĄCZONE ---
# PREDICTION_BASE_STEPS: podstawowa liczba kroków predykcji kolizji
#   WYŁĄCZONE - predykcja więcej szkodzi niż pomaga
PREDICTION_BASE_STEPS = 0

# PREDICTION_SPEED_DIVISOR: dzielnik prędkości dla krzywej skalowania predykcji
#   NIEUŻYWANE - predykcja wyłączona
PREDICTION_SPEED_DIVISOR = 15.0

# PREDICTION_MAX_STEPS: maksymalna liczba kroków predykcji
#   WYŁĄCZONE - tylko obecna pozycja
PREDICTION_MAX_STEPS = 0

# PREDICTION_TIME_FACTOR: mnożnik czasu dla kroków predykcji
#   NIEUŻYWANE - predykcja wyłączona
PREDICTION_TIME_FACTOR = 0.8

# PREDICTION_SPEED_THRESHOLD: próg prędkości dla dalszej predykcji
#   NIEUŻYWANE - predykcja wyłączona
PREDICTION_SPEED_THRESHOLD = 8.0

# PREDICTION_PRIORITY_STEPS: liczba kroków o wysokim priorytecie
#   WYŁĄCZONE - tylko obecna pozycja ma priorytet
PREDICTION_PRIORITY_STEPS = 0

# =============================================================================
# ZASOBY GRY I RENDEROWANIE
# =============================================================================

# --- Tekstury Samochodów ---
# CAR_TEXTURE_PATTERN: wzorzec dla plików tekstur samochodów (będzie formatowany z numerami)
CAR_TEXTURE_PATTERN = "assets/game/cars/a{}.png"

# CAR_TEXTURE_COUNT: liczba tekstur samochodów do załadowania (a1.png do a{count}.png)
CAR_TEXTURE_COUNT = 11

# CAR_SCALE: czynnik skali dla sprite'ów samochodów
#   ↑ zwiększ => większe samochody na ekranie
#   ↓ zmniejsz => mniejsze samochody na ekranie
CAR_SCALE = 0.15

# --- Pozycje Startowe ---
# START_POS_BASE_X, START_POS_BASE_Y: współrzędne bazowe dla siatki startowej
START_POS_BASE_X = 1080.0
START_POS_BASE_Y = 970.0

# START_POS_SPACING_X: poziomy odstęp między samochodami w tym samym rzędzie
START_POS_SPACING_X = 80

# START_POS_SPACING_Y: pionowy odstęp między rzędami
START_POS_SPACING_Y = 60

# START_POS_CARS_PER_ROW: ile samochodów w jednym rzędzie (grid width)
START_POS_CARS_PER_ROW = 2

# --- Ustawienia Kamery ---
# Czynnik powiększenia dla kamery klienta (viewport pokazuje mniejszy obszar skalowany do pełnego ekranu)
#   >1 => przybliż, <1 => oddal
CAMERA_ZOOM = 4.0

# Współczynnik interpolacji kamery dla płynnego ruchu (0.0-1.0)
#   1.0 => natychmiastowe podążanie za graczem
#   <1.0 => płynne interpolowanie pozycji kamery
CAMERA_SMOOTHING = 0.9

# --- Ustawienia Minimapy ---
# MINIMAP_SIZE_PERCENT: rozmiar minimapy jako procent szerokości ekranu (5-25%)
MINIMAP_SIZE_PERCENT = 22.0  # 15% szerokości ekranu

# MINIMAP_ASPECT_RATIO: proporcje minimapy (szerokość / wysokość)
MINIMAP_ASPECT_RATIO = 1.5  # 3:2 proporcje

# MINIMAP_ALPHA: przezroczystość minimapy (0-255)
MINIMAP_ALPHA = 180

# MINIMAP_MARGIN: margines od krawędzi ekranu w pikselach
MINIMAP_MARGIN = 20

# --- Ustawienia HUD ---
# HUD_SPACING_Y: odstęp pionowy między elementami HUD w pikselach
#   ↑ zwiększ => większe odstępy między elementami
#   ↓ zmniejsz => elementy bliżej siebie
HUD_SPACING_Y = 40

# HUD_POSITION_X: pozycja X lewego HUD (margines od lewej krawędzi)
HUD_POSITION_X = 20

# HUD_POSITION_Y: pozycja Y lewego HUD (margines od górnej krawędzi)
HUD_POSITION_Y = 20

# --- Ustawienia Systemu Startowego ---
# MIN_PLAYERS_TO_START: minimalna liczba graczy do rozpoczęcia wyścigu
MIN_PLAYERS_TO_START = 2

# COUNTDOWN_DURATION: czas odliczania w sekundach
COUNTDOWN_DURATION = 3

# RACE_START_DELAY: dodatkowe opóźnienie po odliczaniu (sekundy)
RACE_START_DELAY = 0.5

# =============================================================================
# SIEĆ
# =============================================================================

# BROADCAST_FPS: częstotliwość aktualizacji serwera w Hz
#   ↑ zwiększ => płynniejsze aktualizacje
#   ↓ zmniejsz => mniejsze pasmo
BROADCAST_FPS = 60

# Konfiguracja serwera
SERVER_PORT = 12345

# Auto-discovery serwera
# DISCOVERY_PORT: port dla broadcast discovery (UDP)
DISCOVERY_PORT = 8889

# DISCOVERY_BROADCAST_INTERVAL: częstotliwość wysyłania broadcast przez serwer (sekundy)
DISCOVERY_BROADCAST_INTERVAL = 2.0

# DISCOVERY_TIMEOUT: timeout dla klienta podczas szukania serwera (sekundy)
DISCOVERY_TIMEOUT = 10.0

# SERVER_RETRY_ENABLED: czy automatycznie próbować ponownie po timeout
SERVER_RETRY_ENABLED = True

# SERVER_MAX_RETRIES: maksymalna liczba prób (0 = nieskończone próby)
SERVER_MAX_RETRIES = 0  # 0 = próbuj w nieskończoność aż do ESC

# FALLBACK_SERVER_IP: fallback IP jeśli auto-discovery nie zadziała
FALLBACK_SERVER_IP = "127.0.0.1"

# Zmienne konfiguracyjne serwera
# MAX_PLAYERS: maksymalna liczba graczy na serwerze
MAX_PLAYERS = 8

# SERVER_PASSWORD: hasło serwera (puste oznacza brak hasła)
SERVER_PASSWORD = ""

# TOTAL_LAPS jest już zdefiniowane w sekcji okrążeń, ale powtarzamy tutaj dla zmiennych środowiskowych
# TOTAL_LAPS: liczba okrążeń do ukończenia wyścigu (nadpisywana przez zmienne środowiskowe)
# (Rzeczywista definicja TOTAL_LAPS jest w sekcji "SYSTEM OKRĄŻEŃ I META")

# DISCOVERY_MESSAGE: wiadomość broadcast wysyłana przez serwer
DISCOVERY_MESSAGE = "DRIFT4PE_SERVER"

# Konfiguracja ładowania serwera
# LOADING_STEP_DELAY: opóźnienie między krokami ładowania (sekundy)
LOADING_STEP_DELAY = 0.02

# LOADING_TEXTURE_DELAY: opóźnienie między ładowaniem tekstur (sekundy)
LOADING_TEXTURE_DELAY = 0.01

# LOADING_MIN_DISPLAY_TIME: minimalny czas wyświetlania każdego statusu
LOADING_MIN_DISPLAY_TIME = 0.02

# =============================================================================
# DEBUG I RENDEROWANIE
# =============================================================================

# --- Debug Renderowanie na Serwerze ---
# DEBUG_RENDER_ENABLED: główna flaga włączająca debug renderowanie na server view
#   True => rysuje hitboxy, granice, kierunki ruchu itp.
#   False => standardowe renderowanie bez debug info
DEBUG_RENDER_ENABLED = True

# DEBUG_RENDER_HITBOXES: rysuj hitboxy samochodów
DEBUG_RENDER_HITBOXES = True

# DEBUG_RENDER_BARRIERS: rysuj granice toru (żółte piksele)
DEBUG_RENDER_BARRIERS = True

# DEBUG_RENDER_MOVEMENT: rysuj kierunki ruchu i prędkość
DEBUG_RENDER_MOVEMENT = True

# DEBUG_RENDER_POSITIONS: rysuj pozycje startowe
DEBUG_RENDER_POSITIONS = True

# DEBUG_RENDER_TRACK_BOUNDS: rysuj granice świata gry
DEBUG_RENDER_TRACK_BOUNDS = True

# DEBUG_MASK_RENDER_PERCENTAGE: procent pikseli maski do renderowania (1-100)
#   ↑ zwiększ => więcej szczegółów ale gorsza wydajność
#   ↓ zmniejsz => mniej szczegółów ale lepsza wydajność
DEBUG_MASK_RENDER_PERCENTAGE = 15

# DEBUG_MASK_MIN_STEP: minimalny krok próbkowania maski (w pikselach)
#   ↑ zwiększ => rzadsze próbkowanie ale lepsza wydajność
#   ↓ zmniejsz => gęstsze próbkowanie ale gorsza wydajność
DEBUG_MASK_MIN_STEP = 20

# DEBUG_MASK_POINT_SIZE: rozmiar kwadracików barier w debug view
#   ↑ zwiększ => większe, bardziej widoczne punkty
#   ↓ zmniejsz => mniejsze, subtelniejsze punkty
DEBUG_MASK_POINT_SIZE = 6

# DEBUG_MASK_BORDER: czy rysować obramowanie wokół punktów barier
DEBUG_MASK_BORDER = True

# DEBUG_MASK_HIGHLIGHT: czy używać podświetlenia dla maksymalnej widoczności
#   True => białe tło + czarne obramowanie dla maksymalnego kontrastu
#   False => tylko kolorowy kwadracik
DEBUG_MASK_HIGHLIGHT = True

# --- Asynchroniczne Renderowanie Debug ---
# DEBUG_ASYNC_ENABLED: czy używać asynchronicznego renderowania debug
#   True => kosztowne elementy renderowane w tle, lepsza wydajność głównej pętli
#   False => standardowe renderowanie w głównym wątku
DEBUG_ASYNC_ENABLED = True

# DEBUG_ASYNC_FPS: docelowe FPS dla asynchronicznego renderingu debug
#   ↑ zwiększ => płynniejszy debug ale większe obciążenie
#   ↓ zmniejsz => mniejsze obciążenie ale mniej płynny debug
DEBUG_ASYNC_FPS = 30

# DEBUG_CACHE_LIFETIME: czas życia cache w sekundach (0 = bez wygasania)
#   ↑ zwiększ => cache trzymany dłużej, mniej przebudowań
#   ↓ zmniejsz => częstsze odświeżanie cache
DEBUG_CACHE_LIFETIME = 5.0

# --- Kolory Debug Renderowania ---
# Biały dla hitboxów (bardzo widoczny)
DEBUG_COLOR_HITBOX = (255, 255, 255)
# Jasny, kontrastowy kolor dla barier - pomarańczowo-czerwony
DEBUG_COLOR_BARRIER = (255, 120, 0)
DEBUG_COLOR_MOVEMENT = (0, 255, 0)      # Zielony dla kierunku ruchu
DEBUG_COLOR_POSITION = (0, 0, 255)      # Niebieski dla pozycji
DEBUG_COLOR_BOUNDS = (255, 0, 255)      # Magenta dla granic
DEBUG_COLOR_TEXT = (255, 255, 255)      # Biały dla tekstu

# --- System zabezpieczeń przed wypadaniem z toru ---
BOUNDS_CHECK_MARGIN = 50  # Margines bezpieczeństwa od krawędzi toru
OUT_OF_BOUNDS_TOLERANCE = 3  # Ile ticków tolerancji przed teleportacją

# =============================================================================
# SYSTEM CHECKPOINTÓW
# =============================================================================

# CHECKPOINT_ENABLED: czy używać systemu checkpointów dla okrążeń
CHECKPOINT_ENABLED = True

# CHECKPOINT_COLORS: kolory checkpointów na mapie (RGB)
# Każdy checkpoint ma unikalny kolor, gracze muszą przejść przez nie w kolejności
CHECKPOINT_COLORS = [
    (255, 0, 255),    # Magenta - checkpoint 1
    (0, 255, 255),    # Cyan - checkpoint 2
    (255, 128, 0),    # Pomarańczowy - checkpoint 3
    (128, 0, 255),    # Fioletowy - checkpoint 4
    (255, 192, 0),    # Pomarańczowo-żółty - checkpoint 5
    (0, 128, 255),    # Niebieski - checkpoint 6
    (255, 0, 128),    # Różowy - checkpoint 7
    (128, 255, 0),    # Zielono-żółty - checkpoint 8
]

# CHECKPOINT_COLOR_TOLERANCE: tolerancja dla rozpoznawania kolorów checkpointów
CHECKPOINT_COLOR_TOLERANCE = 30

# CHECKPOINT_DETECTION_RADIUS: promień detekcji checkpointu w pikselach
CHECKPOINT_DETECTION_RADIUS = 20

# CHECKPOINT_MIN_SPEED: minimalna prędkość do zaliczenia przejścia przez checkpoint
CHECKPOINT_MIN_SPEED = 0.5

# CHECKPOINT_COOLDOWN: czas w sekundach między przejściami przez ten sam checkpoint
CHECKPOINT_COOLDOWN = 1.0

# =============================================================================
# SYSTEM OKRĄŻEŃ I META
# =============================================================================

# --- Parametry okrążeń ---
# TOTAL_LAPS: całkowita liczba okrążeń do ukończenia wyścigu
TOTAL_LAPS = 3

# INITIAL_LAP: początkowe okrążenie gracza (-1 = przed pierwszym okrążeniem)
INITIAL_LAP = -1

# LAP_VALIDATION_DISTANCE: minimalna odległość od mety wymagana przed następnym okrążeniem
# Zapobiega łatwemu oszukiwaniu przez cofanie/jeżdżenie w kółko przy mecie
LAP_VALIDATION_DISTANCE = 150.0

# LAP_DIRECTION_THRESHOLD: próg zmiany kierunku dla walidacji okrążenia
LAP_DIRECTION_THRESHOLD = 0.5

# Parametry walidacji mety
# FINISH_MIN_SPEED: minimalna prędkość do zaliczenia przekrocenia mety
FINISH_MIN_SPEED = 1.0

# FINISH_DIRECTION_THRESHOLD: próg zgodności kierunku ruchu z orientacją samochodu
FINISH_DIRECTION_THRESHOLD = 0.5

# FINISH_COOLDOWN: czas w sekundach między przekroczeniami mety (anty-spam)
FINISH_COOLDOWN = 2.0

# Parametry prostokątnego obszaru mety
FINISH_LINE_RECT = {
    "x_min": 1100,  # Minimalna współrzędna X
    "x_max": 1150,  # Maksymalna współrzędna X
    "y_min": 946,  # Minimalna współrzędna Y
    "y_max": 1055   # Maksymalna współrzędna Y
}

# USUNIĘTE: Stare parametry wirtualnej mety - teraz używamy systemu masek
# FINISH_LINE_Y, FINISH_LINE_X_MIN, FINISH_LINE_X_MAX,
# FINISH_LINE_WIDTH, FINISH_LINE_HEIGHT

# --- Kolory debug dla mety (zachowane dla kompatybilności) ---
DEBUG_COLOR_FINISH_LINE = (255, 255, 255)  # Biały
DEBUG_COLOR_FINISH_AREA = (255, 255, 255, 100)  # Przezroczysty biały

# =============================================================================


# META MASK EXTENSION: Debug collision masks
DEBUG_COLLISION_MASKS = False  # Włącza generowanie debug PNG
DEBUG_MASKS_OUTPUT_DIR = "debug_masks"  # Folder dla plików debug
DEBUG_AUTO_REGENERATE = True  # Automatycznie generuj debug przy zmianach

# NUM_PLAYERS: liczba graczy w grze (domyślnie 16)
NUM_PLAYERS = 15

# =============================================================================
# SYSTEM DŹWIĘKU I POWIADOMIENIA O KOLIZJACH
# =============================================================================

# --- Ogólne ustawienia dźwięku ---
# SOUND_ENABLED: główna flaga włączająca/wyłączająca system dźwięku
SOUND_ENABLED = True

# SOUND_VOLUME_MASTER: główny poziom głośności (0.0-1.0)
SOUND_VOLUME_MASTER = 0.7

# SOUND_VOLUME_EFFECTS: poziom głośności efektów dźwiękowych (0.0-1.0)
SOUND_VOLUME_EFFECTS = 0.8

# SOUND_VOLUME_MUSIC: poziom głośności muzyki (0.0-1.0)
SOUND_VOLUME_MUSIC = 0.5

# --- Dźwięki kolizji ---
# COLLISION_SOUND_ENABLED: czy odtwarzać dźwięki kolizji
COLLISION_SOUND_ENABLED = True

# COLLISION_SOUND_PLAYER_VOLUME: głośność dźwięków kolizji z graczami (0.0-1.0)
COLLISION_SOUND_PLAYER_VOLUME = 0.9

# COLLISION_SOUND_BARRIER_VOLUME: głośność dźwięków kolizji z barierami (0.0-1.0)
COLLISION_SOUND_BARRIER_VOLUME = 0.7

# COLLISION_SOUND_COOLDOWN: minimalny czas między odtwarzaniem dźwięków kolizji (sekundy)
COLLISION_SOUND_COOLDOWN = 0.3

# --- Ścieżki do plików dźwiękowych ---
# SOUND_PATH_COLLISION_PLAYER: ścieżka do dźwięku kolizji z graczem
SOUND_PATH_COLLISION_PLAYER = "assets/sounds/collision_player.wav"

# SOUND_PATH_COLLISION_BARRIER: ścieżka do dźwięku kolizji z barierą
SOUND_PATH_COLLISION_BARRIER = "assets/sounds/collision_barrier.wav"

# SOUND_PATH_ENGINE: ścieżka do dźwięku silnika (opcjonalne)
SOUND_PATH_ENGINE = "assets/sounds/engine.wav"

# SOUND_PATH_TIRE_SCREECH: ścieżka do dźwięku piszczenia opon (opcjonalne)
SOUND_PATH_TIRE_SCREECH = "assets/sounds/tire_screech.wav"
