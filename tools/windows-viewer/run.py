"""Entry point (also what PyInstaller freezes): python run.py"""
from gopro_viewer.app import main

if __name__ == "__main__":
    raise SystemExit(main())
