import pygame
import glob
from utils.ui_utils import vertical_buttons_layout, draw_svg_button, fade
import os
# Import funkcji wyboru auta
from client.scenes.choose_car_screen import choose_car_screen


def login_screen(screen, server_discovery=None, launch_client=None):
    FONT_SIZE = 60
    LOGO_TOP_MARGIN = 60
    SVG_TOP_MARGIN = 40
    INPUT_BOX_SPACING = 30
    BACKGROUND_ANIMATION_SLOWDOWN = 1.5
    CLICKED_DURATION = 300

    frame_paths = sorted(glob.glob("assets/menu/backgroundFrames/frame_*.png"))
    first_bg = pygame.image.load(frame_paths[0]).convert()
    bg = pygame.transform.smoothscale(first_bg, screen.get_size())
    w, h = screen.get_size()

    logowanie_svg_path = os.path.join("assets", "menu", "logowanie_text.svg")
    login_box_png_path = os.path.join(
        "assets", "menu", "inputBoxes", "login_input_box.png")  # Zmieniono na PNG
    haslo_box_png_path = os.path.join(
        "assets", "menu", "inputBoxes", "haslo_input_box.png")      # Zmieniono na PNG
    empty_input_box_png_path = os.path.join(
        "assets", "menu", "inputBoxes", "empty_input_box.png")  # Zmieniono na PNG

    logowanie_img = pygame.image.load(logowanie_svg_path).convert_alpha()
    login_box_img = pygame.image.load(login_box_png_path).convert_alpha()
    haslo_box_img = pygame.image.load(haslo_box_png_path).convert_alpha()
    # Zaktualizowano zmienną    # Load all background frames
    empty_input_box_img = pygame.image.load(
        empty_input_box_png_path).convert_alpha()
    background_frames = [pygame.image.load(
        path).convert() for path in frame_paths]
    frame_count = len(background_frames)
    frame_idx = 0
    frame_hold = 0

    # Przyciski na dole ekranu
    button_font_size = 70
    buttons = [
        {'text': "LOGIN", 'font_size': button_font_size,
            'clicked': False, 'click_time': 0},
        {'text': "COFNIJ", 'font_size': button_font_size,
            'clicked': False, 'click_time': 0},
    ]

    login_active = False
    haslo_active = False
    login_text = ""
    haslo_text = ""
    cursor_visible = True
    cursor_time = 0
    cursor_blink_interval = 500
    # Powiększono o 30% (z 56 na 73)
    input_font = pygame.font.Font("assets/fonts/VCR_OSD_MONO_1.001.ttf", 90)

    done = False
    while not done:
        bg = pygame.transform.smoothscale(
            background_frames[frame_idx], screen.get_size())
        screen.blit(bg, (0, 0))
        frame_hold += 1
        if frame_hold >= BACKGROUND_ANIMATION_SLOWDOWN:
            frame_hold = 0
            frame_idx = (frame_idx + 1) % frame_count

        w, h = screen.get_size()

        scale_factor = 0.9
        logowanie_img_scaled = pygame.transform.smoothscale(
            logowanie_img,
            (int(logowanie_img.get_width() * scale_factor),
             int(logowanie_img.get_height() * scale_factor))
        )
        logowanie_rect = logowanie_img_scaled.get_rect(
            midtop=(w // 2, SVG_TOP_MARGIN - 15))
        screen.blit(logowanie_img_scaled, logowanie_rect)
        # Przywróć oryginalny rozmiar login_input_box i haslo_input_box oraz wyśrodkuj
        input_scale = 0.9  # Zmieniono na 90% domyślnego rozmiaru
        login_box_img_scaled = pygame.transform.smoothscale(
            login_box_img,
            (int(login_box_img.get_width() * input_scale),
             int(login_box_img.get_height() * input_scale))
        )
        haslo_box_img_scaled = pygame.transform.smoothscale(
            haslo_box_img,
            (int(haslo_box_img.get_width() * input_scale),
             int(haslo_box_img.get_height() * input_scale))
        )

        # Dodanie napisów LOGIN i HASŁO po lewej stronie pól
        input_label_font = pygame.font.Font(
            "assets/fonts/VCR_OSD_MONO_1.001.ttf", 80)
        login_label = input_label_font.render("LOGIN", True, (255, 255, 255))
        haslo_label = input_label_font.render("HASLO", True, (255, 255, 255))

        # Ustawienie pozycji etykiet i pól
        label_margin = 20  # Odstęp między etykietą a polem
        # Najpierw wyśrodkuj same pola input
        login_box_rect = login_box_img_scaled.get_rect()
        login_box_rect.centerx = w // 2  # Centrowanie poziome pola
        login_box_rect.top = logowanie_rect.bottom + 15  # Przesunięcie w górę o 15px

        haslo_box_rect = haslo_box_img_scaled.get_rect()
        haslo_box_rect.centerx = w // 2  # Centrowanie poziome pola
        haslo_box_rect.top = login_box_rect.bottom + INPUT_BOX_SPACING

        # Rysowanie etykiet - utrzymaj ten sam odstęp od pola, ale po lewej stronie
        login_label_rect = login_label.get_rect(
            right=login_box_rect.left - label_margin, centery=login_box_rect.centery)
        haslo_label_rect = haslo_label.get_rect(
            right=haslo_box_rect.left - label_margin, centery=haslo_box_rect.centery)

        screen.blit(login_label, login_label_rect)
        screen.blit(haslo_label, haslo_label_rect)

        # Rysowanie pól tekstowych (normalne lub aktywne)
        if login_active or login_text:
            # Używaj empty_input_box gdy pole jest aktywne lub zawiera tekst
            screen.blit(pygame.transform.smoothscale(empty_input_box_img,
                        login_box_rect.size), login_box_rect)            # Rysuj wprowadzany tekst
            text_surface = input_font.render(login_text, True, (177, 177, 177))

            # Sprawdź, czy tekst mieści się w polu
            # Zostaw 110px marginesu z każdej strony
            max_width = login_box_rect.width - 110

            # Jeśli tekst jest za długi, ogranicz go
            if text_surface.get_width() > max_width:
                # Skróć tekst, aż się zmieści
                visible_text = login_text
                while len(visible_text) > 0:
                    visible_text = visible_text[:-1]  # Usuń ostatni znak
                    test_surface = input_font.render(
                        visible_text, True, (177, 177, 177))
                    if test_surface.get_width() <= max_width:
                        break
                      # Renderuj tylko tyle tekstu, ile się zmieści
                text_surface = input_font.render(
                    visible_text, True, (177, 177, 177))

            text_rect = text_surface.get_rect()
            text_rect.centerx = login_box_rect.centerx
            text_rect.centery = login_box_rect.centery - 5  # Przesunięcie o 5 pikseli w górę
            # Rysuj migający kursor tylko gdy pole jest aktywne
            screen.blit(text_surface, text_rect)
            if cursor_visible and login_active:
                cursor_x = text_rect.right + 2
                # Użyj tej samej wysokości co tekst
                pygame.draw.line(screen, (177, 177, 177),
                                 (cursor_x, text_rect.top),
                                 (cursor_x, text_rect.bottom), 2)
        else:
            # Rysuj normalne pole loginu tylko gdy jest puste i nieaktywne
            screen.blit(login_box_img_scaled, login_box_rect)

        if haslo_active or haslo_text:
            # Używaj empty_input_box gdy pole jest aktywne lub zawiera tekst
            screen.blit(pygame.transform.smoothscale(empty_input_box_img, haslo_box_rect.size),
                        haslo_box_rect)            # Rysuj gwiazdki zamiast tekstu dla hasła
            hidden_text = '*' * len(haslo_text)
            text_surface = input_font.render(
                hidden_text, True, (177, 177, 177))

            # Sprawdź, czy tekst mieści się w polu
            # Zostaw 110px marginesu z każdej strony
            max_width = haslo_box_rect.width - 110

            # Jeśli tekst jest za długi, ogranicz go
            if text_surface.get_width() > max_width:
                # Skróć tekst, aż się zmieści
                visible_stars = hidden_text
                while len(visible_stars) > 0:
                    visible_stars = visible_stars[:-1]  # Usuń ostatni znak
                    test_surface = input_font.render(
                        visible_stars, True, (177, 177, 177))
                    if test_surface.get_width() <= max_width:
                        break

                # Renderuj tylko tyle gwiazdek, ile się zmieści
                text_surface = input_font.render(
                    visible_stars, True, (177, 177, 177))
                # Jeśli musimy obciąć gwiazdki, to również obcinamy tekst hasła
                if len(visible_stars) < len(hidden_text):
                    haslo_text = haslo_text[:len(visible_stars)]

            # Wyśrodkuj tekst poziomo, ale przesuń o 10 jednostek w górę
            text_rect = text_surface.get_rect()
            text_rect.centerx = haslo_box_rect.centerx
            text_rect.centery = haslo_box_rect.centery - 5  # Przesunięcie o 5 pikseli w górę
            # Rysuj migający kursor tylko gdy pole jest aktywne
            screen.blit(text_surface, text_rect)
            if cursor_visible and haslo_active:
                cursor_x = text_rect.right + 2
                # Użyj tej samej wysokości co tekst
                pygame.draw.line(screen, (177, 177, 177),
                                 (cursor_x, text_rect.top),
                                 (cursor_x, text_rect.bottom), 2)
        else:
            # Rysuj normalne pole hasła tylko gdy jest puste i nieaktywne
            screen.blit(haslo_box_img_scaled, haslo_box_rect)

        # Pozycjonowanie przycisków na dole ekranu - POZIOMO obok siebie
        button_width = 320
        button_height = 160
        button_spacing = 60
        total_width = button_width * 2 + button_spacing
        start_x = (w - total_width) // 2
        y = h - 180  # Pozycja od góry
        # Ręczne ustawienie przycisków obok siebie
        rects = []
        for i, btn in enumerate(buttons):
            x = start_x + i * (button_width + button_spacing)
            rect = pygame.Rect(x, y, button_width, button_height)
            rects.append(rect)
            draw_svg_button(
                screen, rect, btn['text'], btn['font_size'], btn['clicked'])

        # Obsługa zdarzeń i animacji kliknięcia
        current_time = pygame.time.get_ticks()

        # Miganie kursora
        if current_time - cursor_time > cursor_blink_interval:
            cursor_visible = not cursor_visible
            cursor_time = current_time

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                done = True
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    # Sprawdź kliknięcia na przyciski
                    for i, rect in enumerate(rects):
                        if rect.collidepoint(event.pos):
                            buttons[i]['clicked'] = True
                            buttons[i]['click_time'] = pygame.time.get_ticks()

                    # Sprawdź kliknięcia na pola tekstowe
                    if login_box_rect.collidepoint(event.pos):
                        login_active = True
                        haslo_active = False
                        cursor_visible = True
                        cursor_time = current_time
                    elif haslo_box_rect.collidepoint(event.pos):
                        login_active = False
                        haslo_active = True
                        cursor_visible = True
                        cursor_time = current_time
                    else:
                        login_active = False
                        haslo_active = False
            elif event.type == pygame.KEYDOWN:
                if login_active:
                    if event.key == pygame.K_BACKSPACE:
                        login_text = login_text[:-1]
                    elif event.key == pygame.K_RETURN:
                        login_active = False
                        # Próba logowania po naciśnięciu Enter
                        buttons[0]['clicked'] = True
                        buttons[0]['click_time'] = pygame.time.get_ticks()
                    elif event.key == pygame.K_TAB:
                        login_active = False
                        haslo_active = True
                    elif event.key == pygame.K_ESCAPE:
                        # Powrót do głównego menu po naciśnięciu Escape
                        buttons[1]['clicked'] = True
                        buttons[1]['click_time'] = pygame.time.get_ticks()
                    elif event.unicode.isprintable():
                        # Sprawdź, czy nowy tekst zmieści się w polu
                        test_text = login_text + event.unicode
                        test_surface = input_font.render(
                            test_text, True, (255, 255, 255))
                        max_width = login_box_rect.width - 40  # Zostaw 40px marginesu z każdej strony

                        # Dodaj znak tylko jeśli zmieści się w polu
                        if test_surface.get_width() <= max_width:
                            login_text += event.unicode
                    cursor_visible = True
                    cursor_time = current_time
                elif haslo_active:
                    if event.key == pygame.K_BACKSPACE:
                        haslo_text = haslo_text[:-1]
                    elif event.key == pygame.K_RETURN:
                        haslo_active = False
                        # Próba logowania po naciśnięciu Enter
                        buttons[0]['clicked'] = True
                        buttons[0]['click_time'] = pygame.time.get_ticks()
                    elif event.key == pygame.K_TAB:
                        haslo_active = False
                        login_active = True
                    elif event.key == pygame.K_ESCAPE:
                        # Powrót do głównego menu po naciśnięciu Escape
                        buttons[1]['clicked'] = True
                        buttons[1]['click_time'] = pygame.time.get_ticks()
                    elif event.unicode.isprintable():
                        # Sprawdź, czy nowy tekst zmieści się w polu
                        test_text = haslo_text + event.unicode
                        # Renderuj gwiazdki dla testu długości
                        hidden_text = '*' * len(test_text)
                        test_surface = input_font.render(
                            hidden_text, True, (255, 255, 255))
                        max_width = haslo_box_rect.width - 40  # Zostaw 20px marginesu z każdej strony
                        # Dodaj znak tylko jeśli zmieści się w polu
                        if test_surface.get_width() <= max_width:
                            haslo_text += event.unicode
                    cursor_visible = True
                    cursor_time = current_time
                elif event.key == pygame.K_ESCAPE:
                    # Powrót do głównego menu po naciśnięciu Escape
                    buttons[1]['clicked'] = True
                    buttons[1]['click_time'] = pygame.time.get_ticks()

        for i, btn in enumerate(buttons):
            if btn['clicked']:
                mouse_pressed = pygame.mouse.get_pressed()
                elapsed = pygame.time.get_ticks() - btn['click_time']
                if btn['text'] == "LOGIN" and elapsed > CLICKED_DURATION // 2:
                    # Tutaj implementacja logiki logowania z pobranymi danymi
                    user_credentials = {
                        "login": login_text,
                        "password": haslo_text
                    }
                    print(
                        f"Próba logowania - login: {user_credentials['login']}, hasło: {user_credentials['password']}")
                    print(
                        f"Dane użytkownika zapisane do zmiennej user_credentials: {user_credentials}")

                    def draw_all():
                        screen.blit(bg, (0, 0))
                        screen.blit(logowanie_img_scaled, logowanie_rect)

                        if not login_active:
                            screen.blit(login_box_img_scaled, login_box_rect)
                        if not haslo_active:
                            screen.blit(haslo_box_img_scaled, haslo_box_rect)

                        screen.blit(login_label, login_label_rect)
                        screen.blit(haslo_label, haslo_label_rect)
                        for b, r in zip(buttons, rects):
                            draw_svg_button(
                                screen, r, b['text'], b['font_size'], b['clicked'])
                    fade(screen, draw_all, "out", speed=15)
                    # ZMIANA: Przekaż wszystkie parametry do choose_car_screen
                    selected_car = choose_car_screen(
                        screen, server_discovery, launch_client, user_credentials)
                    print(f"Wybrano auto: {selected_car}")
                    # Po powrocie z ekranu wyboru auta, kończymy ten ekran
                    done = True
                    return "choose_car", login_text, haslo_text
                elif btn['text'] == "COFNIJ" and elapsed > CLICKED_DURATION // 2:
                    # Powrót do głównego menu
                    def draw_all():
                        screen.blit(bg, (0, 0))
                        screen.blit(logowanie_img_scaled, logowanie_rect)
                        if not login_active:
                            screen.blit(login_box_img_scaled, login_box_rect)
                        if not haslo_active:
                            screen.blit(haslo_box_img_scaled, haslo_box_rect)
                        screen.blit(login_label, login_label_rect)
                        screen.blit(haslo_label, haslo_label_rect)

                        for b, r in zip(buttons, rects):
                            draw_svg_button(
                                screen, r, b['text'], b['font_size'], b['clicked'])
                    fade(screen, draw_all, "out", speed=15)
                    done = True
                    return "main_menu", "", ""
                elif not mouse_pressed[0]:
                    if elapsed > CLICKED_DURATION:
                        buttons[i]['clicked'] = False

        # Miganie kursora zostało już obsłużone wcześniej w kodzie
        pygame.display.flip()

    return "main_menu", login_text, haslo_text
