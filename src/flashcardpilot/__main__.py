# Copyright (c) 2026 Fabian Kossmann.
# Source code authored by Fabian Kossmann and released under the MIT License.

import sys

from PyQt6.QtWidgets import QApplication

from .app import FlashcardPilotApp


def main():
    """Start FlashcardPilot when running `python -m flashcardpilot`."""
    app = QApplication(sys.argv)
    window = FlashcardPilotApp()
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
