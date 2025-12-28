#tu powstać ma odwołanie do gui servera, zarządzanie lobby, które z tymi ustawieniami finalnie uruchamiać będzie grę (server.py)

import os
import sys
from server import main

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

def run_server():
    #narazie importujemy main z server.py, ale docelowo będzie to GUI
    main()