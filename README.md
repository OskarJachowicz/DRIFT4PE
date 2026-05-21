# Drift4pe
Wyścigowa gra multiplayer oparta o architekturę klient-serwer. 

## Wymagania
- Python 3.8 lub nowszy
- pip (menedżer pakietów Python)

## Optymalizacja wydajności (opcjonalne)

Aby przyspieszyć uruchamianie gry, możesz wygenerować cache masek kolizji przed pierwszym uruchomieniem:

### Windows
```bash
generate_cache.bat
```

### Lub ręcznie
```bash
python utils/generate_collision_cache.py
```

### Opcje generatora cache
```bash
python utils/generate_collision_cache.py --help
python utils/generate_collision_cache.py --force    # Wymuś regenerację
python utils/generate_collision_cache.py --quiet    # Tryb cichy
```
## Uruchomienie projektu

### 1. Utworzenie wirtualnego środowiska Python

#### Windows
```bash
python -m venv venv
venv\Scripts\activate
```

#### Linux/macOS
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Instalacja zależności
Po aktywacji wirtualnego środowiska, zainstaluj wymagane pakiety:

```bash
pip install -r requirements.txt
```

### 3. Uruchomienie aplikacji

```bash
python run_client.py # klient
python run_server.py # serwer
```

## Struktura projektu
- `run_client.py` - skrypt uruchamiający klienta
- `run_server.py` - skrypt uruchamiający serwer
- `requirements.txt` - lista zależności projektu
