# Copyright (c) 2026 Fabian Kossmann.
# Source code authored by Fabian Kossmann and released under the MIT License.

import os
import sys
from dataclasses import dataclass


def project_root() -> str:
    """Return the repository root while running from the src package layout."""
    return os.path.dirname(os.path.dirname(os.path.dirname(__file__)))


def resource_path(relative_path: str) -> str:
    """Resolve bundled read-only assets in both development and PyInstaller builds."""
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(project_root(), relative_path)


def app_data_path(relative_path: str) -> str:
    """Resolve writable app data paths near the executable or project root."""
    if getattr(sys, 'frozen', False):
        executable_folder = os.path.dirname(sys.executable)
        project_folder = os.path.dirname(executable_folder)
        if (
            os.path.basename(executable_folder).lower() == "dist"
            and (
                os.path.exists(os.path.join(project_folder, "run.py"))
                or os.path.exists(os.path.join(project_folder, "flashcardpilot.spec"))
            )
        ):
            return os.path.join(project_folder, relative_path)
        return os.path.join(executable_folder, relative_path)
    return os.path.join(project_root(), relative_path)


def safe_deck_name(path: str) -> str:
    """Create a filesystem-friendly deck name from a PDF path."""
    deck_name = os.path.splitext(os.path.basename(path))[0]
    return "".join(
        c if c.isalnum() or c in "._-" else "_"
        for c in deck_name
    )


@dataclass
class DeckPaths:
    """Build all per-deck paths from the selected PDF and active card mode."""

    pdf_path: str
    deck_name: str
    annotation_folder: str

    @classmethod
    def from_pdf_path(cls, path: str):
        """Create deck path metadata and ensure its annotation folder exists."""
        annotation_folder = os.path.join(os.path.dirname(path), "annotations")
        os.makedirs(annotation_folder, exist_ok=True)
        return cls(
            pdf_path=path,
            deck_name=safe_deck_name(path),
            annotation_folder=annotation_folder,
        )

    @staticmethod
    def mode_name(single_card_mode: bool) -> str:
        """Return the storage suffix for the selected card mode."""
        return "single" if single_card_mode else "frontback"

    def category_file_path(self, single_card_mode: bool) -> str:
        return os.path.join(
            self.annotation_folder,
            f"categories_{self.deck_name}_{self.mode_name(single_card_mode)}.json",
        )

    def priority_file_path(self, single_card_mode: bool) -> str:
        return os.path.join(
            self.annotation_folder,
            f"exam_priorities_{self.deck_name}_{self.mode_name(single_card_mode)}.json",
        )

    def annotation_file_path(self, card_index: int, mode_name: str) -> str:
        if mode_name == "single":
            filename = f"annotation_{self.deck_name}_single_card_{card_index + 1}.pdf"
        else:
            filename = f"annotation_{self.deck_name}_card_{card_index + 1}.pdf"
        return os.path.join(self.annotation_folder, filename)
