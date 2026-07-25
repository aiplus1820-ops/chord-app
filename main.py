import sys
import os
import webbrowser
import threading
import time
import signal

if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(sys.executable))
else:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

from app import app, run_server

def open_browser():
    time.sleep(1.5)
    webbrowser.open('http://localhost:5000')

def run_desktop():
    threading.Thread(target=open_browser, daemon=True).start()
    print("   Chord App iniciada en http://localhost:5000")
    print("   Presiona Ctrl+C para cerrar")
    try:
        run_server(host='127.0.0.1', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\n   Cerrando...")

if __name__ == '__main__':
    run_desktop()
