import pygame
import glob
import math
from utils.ui_utils import fade

def waiting_screen(screen):
    """
    Wyświetla ekran oczekiwania z animowanym tłem.
    Pokazuje waiting_text.png na górze i licznik graczy na dole.
    """
    BACKGROUND_ANIMATION_SLOWDOWN = 1.5  # Spowolnienie animacji jak w main_menu
    WAITING_TEXT_TOP_MARGIN = 60  # Margines górny dla obrazu waiting_text
    COUNTER_FONT_SIZE = 80  # Rozmiar czcionki dla licznika graczy
    PLAYERS_ID_FONT_SIZE = 45  # Rozmiar czcionki dla identyfikatora gracza    
    GRID_ROWS = 3  # Liczba rzędów samochodów
    GRID_COLS = 5  # Liczba kolumn samochodów w każdym rzędzie
    CAR_SPACING = 250  # Odstęp poziomy między samochodami
    CAR_VERTICAL_SPACING = 250  # Odstęp pionowy między rzędami samochodów
    
    # Parametry animacji fade in dla samochodów
    FADE_DURATION = 1000  # 1 sekunda na fade in (w milisekundach)
    car_fade_times = {}  # Słownik do przechowywania czasu rozpoczęcia fade dla każdego samochodu
import glob
import math
from utils.ui_utils import fade

def waiting_screen(screen):
    """
    Wyświetla ekran oczekiwania z animowanym tłem.
    Pokazuje waiting_text.png na górze i licznik graczy na dole.
    """
    BACKGROUND_ANIMATION_SLOWDOWN = 1.5  # Spowolnienie animacji jak w main_menu
    WAITING_TEXT_TOP_MARGIN = 60  # Margines górny dla obrazu waiting_text
    COUNTER_FONT_SIZE = 80  # Rozmiar czcionki dla licznika graczy
    PLAYERS_ID_FONT_SIZE = 45  # Rozmiar czcionki dla identyfikatora gracza    
    GRID_ROWS = 3  # Liczba rzędów samochodów
    GRID_COLS = 5  # Liczba kolumn samochodów w każdym rzędzie
    CAR_SPACING = 250  # Odstęp poziomy między samochodami
    CAR_VERTICAL_SPACING = 250  # Odstęp pionowy między rzędami samochodów
    
    # Wczytaj klatki animacji tła
    frame_paths = sorted(glob.glob("assets/menu/backgroundFrames/frame_*.png"))
    first_bg = pygame.image.load(frame_paths[0]).convert()
    bg = pygame.transform.smoothscale(first_bg, screen.get_size())    # Wczytaj obrazy tekstów oczekiwania
    waiting_for_players_img = pygame.image.load("assets/menu/waiting_for_players_text.png").convert_alpha()
    waiting_text_img = pygame.image.load("assets/menu/waiting_text.png").convert_alpha()
    
    # Początkowo używamy obrazu "waiting_for_players"
    current_waiting_img = waiting_for_players_img
    
    w, _ = screen.get_size()
    waiting_text_rect = current_waiting_img.get_rect(midtop=(w // 2, WAITING_TEXT_TOP_MARGIN))
    
    # Wczytaj obraz samochodu i obróć go o 90 stopni
    car_img = pygame.image.load("assets/game/cars/a1.png").convert_alpha()
    car_img = pygame.transform.rotate(car_img, 90)
      # Wyświetl statyczną pierwszą klatkę i tekst oczekiwania (przed wczytaniem pełnej animacji)
    screen.blit(bg, (0, 0))
    screen.blit(current_waiting_img, waiting_text_rect)
    
    # Przygotuj tekst licznika graczy
    font = pygame.font.Font("assets/fonts/VCR_OSD_MONO_1.001.ttf", COUNTER_FONT_SIZE)
    counter_text = "0/15"
    counter_surf = font.render(counter_text, True, (255, 255, 255))
    counter_rect = counter_surf.get_rect(midbottom=(w // 2, screen.get_height() - 60))  # Pozycja na dole
    screen.blit(counter_surf, counter_rect)
    
    pygame.display.flip()
    
    # Wczytaj wszystkie klatki tła
    background_frames = [pygame.image.load(path).convert() for path in frame_paths]
    frame_count = len(background_frames)
    frame_idx = 0
    frame_hold = 0    # Liczba graczy (byłaby aktualizowana przez logikę gry w rzeczywistej implementacji)
    player_count = 0
    max_players = GRID_ROWS * GRID_COLS  # Maksymalna liczba graczy to liczba miejsc w siatce
      # Parametry animacji fade in dla samochodów
    FADE_DURATION = 800  # 0.8 sekundy na fade in (w milisekundach)
    car_fade_times = {}  # Słownik do przechowywania czasu rozpoczęcia fade dla każdego samochodu
    
    # Parametry automatycznego dodawania graczy
    PLAYER_ADD_INTERVAL = 500  # Dodawaj gracza co 2 sekundy (w milisekundach)
    last_player_add_time = pygame.time.get_ticks()
    
    running = True
    while running:
        # Aktualizuj animację tła
        bg = pygame.transform.smoothscale(
            background_frames[frame_idx], screen.get_size())
        screen.blit(bg, (0, 0))
        frame_hold += 1
        if frame_hold >= BACKGROUND_ANIMATION_SLOWDOWN:
            frame_hold = 0
            frame_idx = (frame_idx + 1) % frame_count        # Sprawdź, czy zmienić obraz na górze ekranu
        if player_count >= max_players:
            current_waiting_img = waiting_text_img  # Gdy wszystkie auta załadowane
        else:
            current_waiting_img = waiting_for_players_img  # Gdy wciąż oczekujemy na graczy
        
        # Aktualizuj pozycję tekstu oczekiwania (w przypadku zmiany rozmiaru okna)
        w, h = screen.get_size()
        waiting_text_rect = current_waiting_img.get_rect(midtop=(w // 2, WAITING_TEXT_TOP_MARGIN))
        screen.blit(current_waiting_img, waiting_text_rect)
          # Wyświetl siatkę samochodów
        id_font = pygame.font.Font("assets/fonts/VCR_OSD_MONO_1.001.ttf", PLAYERS_ID_FONT_SIZE)
        grid_width = GRID_COLS * CAR_SPACING
        start_x = (w - grid_width) // 2 + CAR_SPACING // 2
        start_y = waiting_text_rect.bottom + 120  # Zwiększony początek siatki pod tekstem waiting_text
        
        current_time = pygame.time.get_ticks()
        
        # Przygotuj powierzchnię z przezroczystością do rysowania samochodów z fade
        cars_surface = pygame.Surface((w, h), pygame.SRCALPHA)
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                idx = row * GRID_COLS + col
                x = start_x + col * CAR_SPACING
                y = start_y + row * CAR_SPACING
                
                if idx < player_count:
                    # Sprawdź czy to nowy samochód, który potrzebuje animacji fade
                    if idx not in car_fade_times:
                        car_fade_times[idx] = current_time
                    
                    # Oblicz przezroczystość na podstawie czasu
                    fade_elapsed = current_time - car_fade_times[idx]
                    alpha = min(255, fade_elapsed * 255 // FADE_DURATION)
                    
                    # Stwórz nową powierzchnię dla samochodu z przezroczystością
                    car_with_alpha = pygame.Surface(car_img.get_size(), pygame.SRCALPHA)
                    car_with_alpha.fill((255, 255, 255, 0))  # Przeźroczyste tło
                    car_with_alpha.blit(car_img, (0, 0))
                    car_with_alpha.set_alpha(alpha)
                    
                    # Wyświetl samochód z przezroczystością
                    car_rect = car_img.get_rect(center=(x, y))
                    cars_surface.blit(car_with_alpha, car_rect)
                    
                    # Wyświetl identyfikator pod samochodem z tą samą przezroczystością
                    id_text = "251199"
                    id_surf = id_font.render(id_text, True, (255, 255, 255))
                    id_surf.set_alpha(alpha)
                    id_rect = id_surf.get_rect(midtop=(x, car_rect.bottom - 50))  # Zmniejszony odstęp
                    cars_surface.blit(id_surf, id_rect)
        
        # Narysuj całą powierzchnię z samochodami i identyfikatorami
        screen.blit(cars_surface, (0, 0))
        
        # Aktualizuj i wyświetl licznik graczy
        counter_text = f"{player_count}/{max_players}"
        counter_surf = font.render(counter_text, True, (255, 255, 255))
        counter_rect = counter_surf.get_rect(midbottom=(w // 2, h - 60))
        screen.blit(counter_surf, counter_rect)        # Obsługa zdarzeń
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
        
        # Automatyczne dodawanie graczy w regularnych odstępach czasu
        current_time = pygame.time.get_ticks()
        if current_time - last_player_add_time > PLAYER_ADD_INTERVAL and player_count < max_players:
            player_count += 1
            last_player_add_time = current_time
        
        pygame.display.flip()
    
    return "back_to_menu"  # Wartość zwracana, aby wskazać gdzie przejść po tym ekranie



if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((1920, 1080), pygame.FULLSCREEN | pygame.NOFRAME)
    waiting_screen(screen)
    pygame.quit()
