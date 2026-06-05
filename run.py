# Copyright (c) 2026 Fabian Kossmann.
# Source code authored by Fabian Kossmann and released under the MIT License.

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

# Keep the project runnable without installing the package in editable mode.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from flashcardpilot.app import FlashcardPilotApp


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FlashcardPilotApp()
    window.showMaximized()
    sys.exit(app.exec())
