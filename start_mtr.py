"""Prepare a local demo and open it in the default browser."""

from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parent
ADDRESS = "127.0.0.1:8000"
URL = f"http://{ADDRESS}/login/"


def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def open_when_ready():
    for _ in range(30):
        time.sleep(0.5)
        try:
            with urlopen(URL, timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(URL)
                    return
        except OSError:
            continue


def main():
    if sys.prefix == sys.base_prefix:
        sys.exit("Create a virtual environment first or use START_MTR.cmd.")
    run("-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt")
    run("src/manage.py", "migrate", "--noinput")
    print("\nNew accounts only - keep these local demo passwords private.", flush=True)
    run("src/manage.py", "seed_demo", "--if-empty")
    print(f"\nOpen {URL}   |   Stop server with Ctrl+C\n", flush=True)
    if "--no-browser" not in sys.argv:
        threading.Thread(target=open_when_ready, daemon=True).start()
    run("src/manage.py", "runserver", ADDRESS, "--noreload")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
