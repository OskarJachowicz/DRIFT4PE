from client.scenes.waiting_screen import waiting_screen
from utils import config
import pygame
import sys
import os
sys.path.insert(0, os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..')))

CAR_TEXTURE_COUNT = config.CAR_TEXTURE_COUNT
CAR_TEXTURE_PATTERN = config.CAR_TEXTURE_PATTERN
CAR_SCALE = config.CAR_SCALE
WINDOW_SIZE = (1200, 700)
BG_COLOR = (30, 0, 0)

project_root = os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))


def load_car_images():
    car_imgs = []
    for i in range(1, CAR_TEXTURE_COUNT + 1):
        path = os.path.join(project_root, CAR_TEXTURE_PATTERN.format(i))
        try:
            img = pygame.image.load(path).convert_alpha()
            car_imgs.append(img)
        except Exception as e:
            print(f"Nie można załadować {path}: {e}")
    return car_imgs


def load_background_frames():
    frame_dir = os.path.join(project_root, "assets",
                             "menu", "backgroundFrames")
    frame_paths = sorted([os.path.join(frame_dir, f)
                         for f in os.listdir(frame_dir) if f.endswith('.png')])
    return [pygame.image.load(p).convert() for p in frame_paths]


def load_button_images():
    base_dir = project_root
    btn_normal = pygame.image.load(os.path.join(
        base_dir, "assets", "menu", "button", "button_normal.svg")).convert_alpha()
    btn_clicked = pygame.image.load(os.path.join(
        base_dir, "assets", "menu", "button", "button_clicked.svg")).convert_alpha()
    return btn_normal, btn_clicked


def draw_svg_button(surface, rect, text, font, clicked, btn_normal, btn_clicked):
    img = btn_clicked if clicked else btn_normal
    img = pygame.transform.smoothscale(img, (rect.width, rect.height))
    surface.blit(img, rect)
    text_surf = font.render(text, True, (255, 255, 255))
    text_rect = text_surf.get_rect(center=rect.center)
    surface.blit(text_surf, text_rect)


def animate_car_slide(screen, car_imgs, selected, direction, center_x, center_y, offset, small_scale, big_scale, bg_frame, btns, dots, choose_btn, font, btn_normal, btn_clicked):
    # Etap 1: animacja skalowania (tylko dwa auta: środek i kierunek)
    scale_frames = 18
    for f in range(1, scale_frames+1):
        t = f / scale_frames
        bg_scaled = pygame.transform.smoothscale(bg_frame, screen.get_size())
        screen.blit(bg_scaled, (0, 0))
        for i, rel in [(-2, small_scale), (-1, small_scale), (0, big_scale), (1, small_scale), (2, small_scale)]:
            idx = (selected + i) % len(car_imgs)
            if i == 0:
                scale = big_scale - (big_scale - small_scale) * t
            elif i == direction:
                scale = small_scale + (big_scale - small_scale) * t
            else:
                scale = small_scale
            img = car_imgs[idx]
            img_scaled = pygame.transform.smoothscale(
                img, (int(img.get_width()*scale), int(img.get_height()*scale)))
            alpha_img = img_scaled.copy()
            if i != 0 and i != direction:
                alpha_img.set_alpha(180)
            pos_x = center_x + i*offset
            rect = alpha_img.get_rect(center=(pos_x, center_y))
            screen.blit(alpha_img, rect)
        for btn in btns:
            draw_svg_button(screen, *btn)
        # Kolory kółek wyboru: zawsze według starego selected
        for i, (dot_x, dot_y) in enumerate(dots):
            color = (255, 0, 0) if i == selected else (255, 255, 255)
            pygame.draw.circle(screen, color, (dot_x, dot_y),
                               18, 0 if i == selected else 3)
        draw_svg_button(screen, *choose_btn)
        pygame.display.flip()
        pygame.time.delay(20)
    # Etap 2: przesuwanie wszystkich aut równocześnie o jedną pozycję
    move_frames = 18
    for f in range(1, move_frames+1):
        t = f / move_frames
        slide = offset * direction * t
        bg_scaled = pygame.transform.smoothscale(bg_frame, screen.get_size())
        screen.blit(bg_scaled, (0, 0))
        for i, rel in [(-2, small_scale), (-1, small_scale), (0, big_scale), (1, small_scale), (2, small_scale)]:
            idx = (selected + i) % len(car_imgs)
            scale = big_scale if (i - direction) == 0 else small_scale
            img = car_imgs[idx]
            img_scaled = pygame.transform.smoothscale(
                img, (int(img.get_width()*scale), int(img.get_height()*scale)))
            alpha_img = img_scaled.copy()
            if (i - direction) != 0:
                alpha_img.set_alpha(180)
            pos_x = center_x + i*offset - slide
            rect = alpha_img.get_rect(center=(pos_x, center_y))
            screen.blit(alpha_img, rect)
        for btn in btns:
            draw_svg_button(screen, *btn)
        # Kolory kółek wyboru: zawsze według starego selected
        for i, (dot_x, dot_y) in enumerate(dots):
            color = (255, 0, 0) if i == selected else (255, 255, 255)
            pygame.draw.circle(screen, color, (dot_x, dot_y),
                               18, 0 if i == selected else 3)
        draw_svg_button(screen, *choose_btn)
        pygame.display.flip()
        pygame.time.delay(20)
    # Zwracamy nowy indeks selected
    return (selected + direction) % len(car_imgs)


def choose_car_screen(screen=None, server_discovery=None, launch_client=None, user_credentials=None):
    if screen is None:
        pygame.init()
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.display.set_caption("Wybierz auto")

    project_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    font_path = os.path.join(project_root, "assets",
                             "fonts", "VCR_OSD_MONO_1.001.ttf")
    font = pygame.font.Font(font_path, 54)
    car_imgs = load_car_images()
    bg_frames = load_background_frames()
    btn_normal, btn_clicked = load_button_images()
    selected = 0
    clock = pygame.time.Clock()
    running = True
    frame_idx = 0
    w, h = screen.get_size()
    offset = int(w * 0.22)
    small_scale = 0.8
    big_scale = 2.0

    while running:
        bg_scaled = pygame.transform.smoothscale(
            bg_frames[frame_idx], screen.get_size())
        screen.blit(bg_scaled, (0, 0))
        w, h = screen.get_size()
        center_y = h//2 - 80  # auta wyżej
        center_x = w//2
        # --- MINIATURY AUT ---
        for i, rel in [(-2, small_scale), (-1, small_scale), (0, big_scale), (1, small_scale), (2, small_scale)]:
            idx = (selected + i) % len(car_imgs)
            img = car_imgs[idx]
            scale = big_scale if i == 0 else small_scale
            img_scaled = pygame.transform.smoothscale(
                img, (int(img.get_width()*scale), int(img.get_height()*scale)))
            alpha_img = img_scaled.copy()
            if i != 0:
                alpha_img.set_alpha(180)
            pos_x = center_x + i * offset
            # auta wyżej nad kropkami
            rect = alpha_img.get_rect(center=(pos_x, center_y - 50))
            screen.blit(alpha_img, rect)
        # --- PRZYCISKI SVG ---
        arrow_btn_width = int(w * 0.13)
        arrow_btn_height = int(h * 0.13)
        choose_btn_width = int(w * 0.28)
        choose_btn_height = int(h * 0.11)
        arrow_left_rect = pygame.Rect(
            center_x - int(w * 0.35), center_y+int(h*0.17), arrow_btn_width, arrow_btn_height)
        arrow_right_rect = pygame.Rect(
            center_x + int(w * 0.20), center_y+int(h*0.17), arrow_btn_width, arrow_btn_height)
        choose_rect = pygame.Rect(center_x-choose_btn_width//2,
                                  center_y+int(h*0.32), choose_btn_width, choose_btn_height)
        btn_font_size = int(h * 0.065)
        btn_font = pygame.font.Font(font_path, btn_font_size)
        btns = [
            (arrow_left_rect, "<", btn_font, False, btn_normal, btn_clicked),
            (arrow_right_rect, ">", btn_font, False, btn_normal, btn_clicked)
        ]
        for btn in btns:
            draw_svg_button(screen, *btn)
        # --- KÓŁKA WYBORU ---
        dots = []
        dot_radius = int(h * 0.012)  # jeszcze mniejsze kółka
        # Wyśrodkowanie paska pomiędzy przyciskami lewo/prawo, ale z marginesem od przycisków
        left_x = arrow_left_rect.right + int(w * 0.02)
        right_x = arrow_right_rect.left - int(w * 0.02)
        dot_y = (arrow_left_rect.top + arrow_left_rect.bottom) // 2
        if len(car_imgs) > 1:
            dot_offset = (right_x - left_x) // (len(car_imgs)-1)
        else:
            dot_offset = 0
        for i in range(len(car_imgs)):
            x = left_x + i * dot_offset
            y = dot_y
            color = (255, 0, 0) if i == selected else (255, 255, 255)
            pygame.draw.circle(screen, color, (x, y), dot_radius,
                               0 if i == selected else max(2, dot_radius//6))
            dots.append((x, y))
        # --- PRZYCISK WYBIERZ ---
        choose_btn = (choose_rect, "WYBIERZ", btn_font,
                      False, btn_normal, btn_clicked)
        draw_svg_button(screen, *choose_btn)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                if arrow_left_rect.collidepoint(mx, my):
                    selected = animate_car_slide(screen, car_imgs, selected, 1, center_x, center_y, offset, small_scale,
                                                 big_scale, bg_frames[frame_idx], btns, dots, choose_btn, font, btn_normal, btn_clicked)
                if arrow_right_rect.collidepoint(mx, my):
                    selected = animate_car_slide(screen, car_imgs, selected, -1, center_x, center_y, offset, small_scale,
                                                 big_scale, bg_frames[frame_idx], btns, dots, choose_btn, font, btn_normal, btn_clicked)
                if choose_rect.collidepoint(mx, my):
                    print(f"Wybrano auto: {selected}")
                    # ZMIANA: Auto-discovery i uruchomienie klienta
                    if server_discovery and launch_client and user_credentials:
                        success = auto_connect_and_launch(
                            screen, server_discovery, launch_client, user_credentials, selected)
                        if success:
                            running = False
                    else:
                        # Fallback - stary sposób
                        waiting_screen(screen)
                        running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    selected = animate_car_slide(screen, car_imgs, selected, 1, center_x, center_y, offset, small_scale,
                                                 big_scale, bg_frames[frame_idx], btns, dots, choose_btn, font, btn_normal, btn_clicked)
                elif event.key == pygame.K_RIGHT:
                    selected = animate_car_slide(screen, car_imgs, selected, -1, center_x, center_y, offset, small_scale,
                                                 big_scale, bg_frames[frame_idx], btns, dots, choose_btn, font, btn_normal, btn_clicked)
                elif event.key == pygame.K_RETURN:
                    print(f"Wybrano auto: {selected}")
                    # ZMIANA: Auto-discovery i uruchomienie klienta
                    if server_discovery and launch_client and user_credentials:
                        success = auto_connect_and_launch(
                            screen, server_discovery, launch_client, user_credentials, selected)
                        if success:
                            running = False
                    else:
                        # Fallback - stary sposób
                        waiting_screen(screen)
                        running = False
        frame_idx = (frame_idx + 1) % len(bg_frames)
        clock.tick(60)

    if screen and 'pygame.display.set_mode' in locals():
        pygame.quit()
    return selected


def auto_connect_and_launch(screen, server_discovery, launch_client, user_credentials, selected_car):
    """Automatyczne wyszukiwanie serwera i uruchomienie klienta."""

    # Wyświetl ekran wyszukiwania
    show_searching_screen(screen)

    # Uruchom discovery
    server_discovery.start_discovery()

    # Czekaj na znalezienie serwera (maksymalnie 10 sekund)
    search_time = 0
    # max_search_time = 10.0
    max_search_time = 10.0
    dt = 0.1

    while search_time < max_search_time:
        server_discovery.update_discovery()

        if server_discovery.discovered_servers:
            # Znaleziono serwer!
            # Pierwszy znaleziony
            server = server_discovery.discovered_servers[0]

            print(f"🎯 Łączę z serwerem: {server['address']}:{server['port']}")
            show_connecting_screen(screen, server['address'], server['port'])

            # Zatrzymaj discovery
            # Uruchom klienta z danymi użytkownika
            server_discovery.stop_discovery()
            player_name = user_credentials.get('login', 'Player')
            password = user_credentials.get('password', '')
            success = launch_client(
                server_address=server['address'],
                server_port=server['port'],
                player_name=player_name,
                selected_car=selected_car,
                password=password
            )

            return success

        # Aktualizuj ekran wyszukiwania
        show_searching_screen(screen, search_time, max_search_time)

        pygame.time.wait(int(dt * 1000))
        search_time += dt    # Nie znaleziono serwera przez discovery - spróbuj fallback IP
    server_discovery.stop_discovery()

    print(
        f"🔄 Discovery nie znalazł serwera, próbuje fallback IP: {config.FALLBACK_SERVER_IP}")
    show_fallback_connecting_screen(
        screen, config.FALLBACK_SERVER_IP, config.SERVER_PORT)

    # Spróbuj połączyć z fallback IP
    player_name = user_credentials.get('login', 'Player')
    password = user_credentials.get('password', '')

    success = launch_client(
        server_address=config.FALLBACK_SERVER_IP,
        server_port=config.SERVER_PORT,
        player_name=player_name,
        selected_car=selected_car,
        password=password
    )

    if success:
        return True

    # Fallback też nie zadziałał - pokaż błąd
    show_no_server_screen(screen)
    return False


def show_searching_screen(screen, current_time=0, max_time=10):
    """Wyświetla ekran wyszukiwania serwera."""
    screen.fill((20, 20, 40))

    project_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))

    font_path = os.path.join(project_root, "assets",
                             "fonts", "VCR_OSD_MONO_1.001.ttf")

    try:
        font = pygame.font.Font(font_path, 48)
        small_font = pygame.font.Font(font_path, 32)
    except:
        font = pygame.font.Font(None, 48)
        small_font = pygame.font.Font(None, 32)

    w, h = screen.get_size()

    # Tytuł
    title = font.render("SEARCHING FOR SERVERS...", True, (255, 255, 255))
    title_rect = title.get_rect(center=(w//2, h//2 - 100))
    screen.blit(title, title_rect)

    # Animowany wskaźnik
    dots = "." * (int(current_time * 3) % 4)
    searching_text = f"Please wait{dots}"
    searching = small_font.render(searching_text, True, (150, 150, 255))
    searching_rect = searching.get_rect(center=(w//2, h//2 - 50))
    screen.blit(searching, searching_rect)

    # Pasek postępu
    if max_time > 0:
        progress = min(current_time / max_time, 1.0)
        bar_width = 400
        bar_height = 20
        bar_x = w//2 - bar_width//2
        bar_y = h//2 + 50

        # Tło paska
        pygame.draw.rect(screen, (50, 50, 50),
                         (bar_x, bar_y, bar_width, bar_height))
        # Postęp
        pygame.draw.rect(screen, (0, 255, 0), (bar_x, bar_y,
                         int(bar_width * progress), bar_height))
        # Ramka
        pygame.draw.rect(screen, (255, 255, 255),
                         (bar_x, bar_y, bar_width, bar_height), 2)

        # Czas
        time_text = f"{current_time:.1f}s / {max_time:.1f}s"
        time_surface = small_font.render(time_text, True, (255, 255, 255))
        time_rect = time_surface.get_rect(
            center=(w//2, bar_y + bar_height + 30))
        screen.blit(time_surface, time_rect)

    pygame.display.flip()


def show_connecting_screen(screen, server_address, server_port):
    """Wyświetla ekran łączenia z serwerem."""
    screen.fill((20, 40, 20))

    project_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))

    font_path = os.path.join(project_root, "assets",
                             "fonts", "VCR_OSD_MONO_1.001.ttf")

    try:
        font = pygame.font.Font(font_path, 48)
        small_font = pygame.font.Font(font_path, 32)
    except:
        font = pygame.font.Font(None, 48)
        small_font = pygame.font.Font(None, 32)

    w, h = screen.get_size()

    # Tytuł
    title = font.render("SERVER FOUND!", True, (0, 255, 0))
    title_rect = title.get_rect(center=(w//2, h//2 - 100))
    screen.blit(title, title_rect)

    # Adres serwera
    server_text = f"Connecting to: {server_address}:{server_port}"
    server_surface = small_font.render(server_text, True, (255, 255, 255))
    server_rect = server_surface.get_rect(center=(w//2, h//2 - 50))
    screen.blit(server_surface, server_rect)

    # Komunikat
    connecting_text = "Starting game..."
    connecting_surface = small_font.render(
        connecting_text, True, (150, 255, 150))
    connecting_rect = connecting_surface.get_rect(center=(w//2, h//2 + 50))
    screen.blit(connecting_surface, connecting_rect)

    pygame.display.flip()
    pygame.time.wait(2000)  # Pokaż przez 2 sekundy


def show_no_server_screen(screen):
    """Wyświetla ekran gdy nie znaleziono serwera."""
    screen.fill((40, 20, 20))

    project_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))

    font_path = os.path.join(project_root, "assets",
                             "fonts", "VCR_OSD_MONO_1.001.ttf")

    try:
        font = pygame.font.Font(font_path, 48)
        small_font = pygame.font.Font(font_path, 32)
    except:
        font = pygame.font.Font(None, 48)
        small_font = pygame.font.Font(None, 32)

    w, h = screen.get_size()

    # Tytuł
    title = font.render("NO SERVER FOUND", True, (255, 0, 0))
    title_rect = title.get_rect(center=(w//2, h//2 - 100))
    screen.blit(title, title_rect)

    # Komunikat
    message1 = small_font.render(
        "Make sure the server is running", True, (255, 255, 255))
    message1_rect = message1.get_rect(center=(w//2, h//2 - 50))
    screen.blit(message1, message1_rect)

    message2 = small_font.render("and try again", True, (255, 255, 255))
    message2_rect = message2.get_rect(center=(w//2, h//2 - 20))
    screen.blit(message2, message2_rect)

    # Instrukcja
    instruction = small_font.render(
        "Press any key to return to menu", True, (200, 200, 200))
    instruction_rect = instruction.get_rect(center=(w//2, h//2 + 50))
    screen.blit(instruction, instruction_rect)

    pygame.display.flip()

    # Czekaj na klawisz
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or event.type == pygame.KEYDOWN:
                waiting = False


def show_fallback_connecting_screen(screen, server_address, server_port):
    """Wyświetla ekran łączenia z fallback IP."""
    screen.fill((40, 40, 20))

    project_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))

    font_path = os.path.join(project_root, "assets",
                             "fonts", "VCR_OSD_MONO_1.001.ttf")

    try:
        font = pygame.font.Font(font_path, 48)
        small_font = pygame.font.Font(font_path, 32)
    except:
        font = pygame.font.Font(None, 48)
        small_font = pygame.font.Font(None, 32)

    w, h = screen.get_size()

    # Tytuł
    title = font.render("USING FALLBACK IP", True, (255, 255, 0))
    title_rect = title.get_rect(center=(w//2, h//2 - 100))
    screen.blit(title, title_rect)

    # Adres serwera
    server_text = f"Connecting to: {server_address}:{server_port}"
    server_surface = small_font.render(server_text, True, (255, 255, 255))
    server_rect = server_surface.get_rect(center=(w//2, h//2 - 50))
    screen.blit(server_surface, server_rect)

    # Komunikat
    connecting_text = "Auto-discovery failed, trying fallback..."
    connecting_surface = small_font.render(
        connecting_text, True, (255, 255, 150))
    connecting_rect = connecting_surface.get_rect(center=(w//2, h//2 + 50))
    screen.blit(connecting_surface, connecting_rect)

    pygame.display.flip()
    pygame.time.wait(1500)  # Pokaż przez 1.5 sekundy


if __name__ == "__main__":
    choose_car_screen()
