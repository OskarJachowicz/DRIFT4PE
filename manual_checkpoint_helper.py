#!/usr/bin/env python3
"""
Pomocnik do ręcznego tworzenia checkpointów
Generuje paletę kolorów i instrukcje
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from utils.config import CHECKPOINT_COLORS
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def create_color_palette():
    """Tworzy paletę kolorów checkpointów z instrukcjami"""

    # Wymiary palety
    palette_width = 800
    palette_height = 600

    # Tworzenie obrazu
    img = Image.new('RGB', (palette_width, palette_height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Tytuł
    title = "KOLORY CHECKPOINTÓW - INSTRUKCJA RĘCZNEGO TWORZENIA"
    try:
        font_title = ImageFont.truetype("arial.ttf", 20)
        font_text = ImageFont.truetype("arial.ttf", 14)
    except:
        font_title = ImageFont.load_default()
        font_text = ImageFont.load_default()

    # Rysowanie tytułu
    draw.text((10, 10), title, fill=(0, 0, 0), font=font_title)

    # Rysowanie instrukcji
    instructions = [
        "1. Otwórz 'assets/game/track.png' w edytorze graficznym",
        "2. Zapisz jako 'track_manual_checkpoints.png'",
        "3. Użyj narzędzia pędzel/ołówek z poniższymi kolorami:",
        "4. Narysuj checkpointy POPRZEZ TORĘ w kolejności 1-8",
        "5. Każdy checkpoint to linia 3-5 pikseli szerokości",
        "6. Checkpointy muszą przecinać tor kompletnie",
        "",
        "UWAGA: Użyj DOKŁADNIE tych kolorów RGB!"
    ]

    y_pos = 50
    for instruction in instructions:
        draw.text((10, y_pos), instruction, fill=(0, 0, 0), font=font_text)
        y_pos += 25

    # Rysowanie kolorów checkpointów
    y_start = 280
    box_size = 40

    for i, color in enumerate(CHECKPOINT_COLORS):
        x = 50
        y = y_start + i * 60

        # Prostokąt z kolorem
        draw.rectangle([x, y, x + box_size, y + box_size],
                       fill=color, outline=(0, 0, 0))

        # Tekst z informacjami
        color_text = f"Checkpoint {i+1}: RGB{color}"
        draw.text((x + box_size + 20, y + 5), color_text,
                  fill=(0, 0, 0), font=font_text)

        # Kolor w hex dla łatwości
        hex_color = f"#{color[0]:02X}{color[1]:02X}{color[2]:02X}"
        draw.text((x + box_size + 20, y + 20),
                  f"HEX: {hex_color}", fill=(0, 0, 0), font=font_text)

    # Zapisywanie palety
    img.save('checkpoint_color_palette.png')
    print("✓ Paleta kolorów zapisana jako 'checkpoint_color_palette.png'")

    # Wyświetlanie kolorów w terminalu
    print("\n" + "="*60)
    print("KOLORY CHECKPOINTÓW DO RĘCZNEGO MALOWANIA:")
    print("="*60)

    for i, color in enumerate(CHECKPOINT_COLORS):
        hex_color = f"#{color[0]:02X}{color[1]:02X}{color[2]:02X}"
        print(f"Checkpoint {i+1}: RGB{color} | HEX: {hex_color}")

    print("\n" + "="*60)
    print("INSTRUKCJE:")
    print("="*60)
    print("1. Otwórz 'assets/game/track.png' w edytorze graficznym")
    print("2. Zapisz jako 'assets/game/track_manual_checkpoints.png'")
    print("3. Użyj narzędzia pędzel/ołówek")
    print("4. Ustaw kolor na DOKŁADNIE jeden z powyższych RGB")
    print("5. Narysuj linię 3-5 pikseli szerokości POPRZEZ TOR")
    print("6. Checkpointy muszą całkowicie przecinać tor")
    print("7. Rysuj w kolejności od 1 do 8")
    print("8. Rozmieść równomiernie wokół toru")
    print("\nWAŻNE: Każdy checkpoint to pełna linia poprzez tor!")


def verify_checkpoint_colors(image_path):
    """Weryfikuje czy na obrazie są właściwe kolory checkpointów"""

    if not os.path.exists(image_path):
        print(f"❌ Plik {image_path} nie istnieje")
        return False

    img = Image.open(image_path)
    # Konwertuj do RGB jeśli obraz nie jest w tym formacie
    if img.mode != 'RGB':
        img = img.convert('RGB')

    img_array = np.array(img)

    # Sprawdź wymiary obrazu
    print(f"Wymiary obrazu: {img_array.shape}")

    found_checkpoints = []

    print(f"\n🔍 Sprawdzanie kolorów w pliku: {image_path}")
    print("="*50)

    for i, target_color in enumerate(CHECKPOINT_COLORS):
        # Konwertuj target_color do numpy array z właściwymi wymiarami
        target_color_array = np.array(target_color, dtype=np.uint8)

        # Szukanie pikseli o tym kolorze (z tolerancją)
        tolerance = 5

        # Porównanie z każdym kanałem RGB osobno
        diff = np.abs(img_array.astype(np.int16) -
                      target_color_array.astype(np.int16))
        matches = np.all(diff <= tolerance, axis=2)
        pixel_count = np.sum(matches)

        if pixel_count > 0:
            found_checkpoints.append(i + 1)
            print(
                f"✓ Checkpoint {i+1}: {pixel_count} pikseli (RGB{target_color})")
        else:
            print(f"❌ Checkpoint {i+1}: nie znaleziono (RGB{target_color})")

    print(f"\nZnaleziono checkpointy: {found_checkpoints}")
    print(
        f"Wszystkich checkpointów: {len(found_checkpoints)}/{len(CHECKPOINT_COLORS)}")

    return len(found_checkpoints) == len(CHECKPOINT_COLORS)


if __name__ == "__main__":
    print("🎨 POMOCNIK RĘCZNEGO TWORZENIA CHECKPOINTÓW")
    print("="*60)

    # Tworzenie palety kolorów
    create_color_palette()

    # Sprawdzanie czy istnieje plik z checkpointami
    manual_checkpoint_file = "assets/game/track_manual_checkpoints.png"

    if os.path.exists(manual_checkpoint_file):
        print(f"\n📁 Znaleziono plik: {manual_checkpoint_file}")
        verify_checkpoint_colors(manual_checkpoint_file)
    else:
        print(f"\n📁 Nie znaleziono pliku: {manual_checkpoint_file}")
        print("   Utwórz go ręcznie na podstawie 'assets/game/track.png'")

    print("\n🎯 NASTĘPNE KROKI:")
    print("1. Otwórz wygenerowaną paletę: 'checkpoint_color_palette.png'")
    print("2. Otwórz 'assets/game/track.png' w edytorze graficznym")
    print("3. Narysuj checkpointy używając dokładnych kolorów RGB")
    print("4. Zapisz jako 'assets/game/track_manual_checkpoints.png'")
    print("5. Uruchom ponownie ten skrypt aby zweryfikować")
