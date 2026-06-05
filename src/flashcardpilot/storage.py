# Copyright (c) 2026 Fabian Kossmann.
# Source code authored by Fabian Kossmann and released under the MIT License.

import io
import json
import os
import shutil

import fitz

from PyQt6.QtCore import QBuffer
from PyQt6.QtGui import QImage, QPixmap

from .paths import DeckPaths, safe_deck_name


class StackRepository:
    """Manage the local folder that stores copied PDF decks."""

    def __init__(self, folder: str):
        self.folder = folder
        os.makedirs(self.folder, exist_ok=True)

    def list_pdf_paths(self):
        """Return saved PDF decks in display order."""
        paths = []
        for filename in sorted(os.listdir(self.folder)):
            if filename.lower().endswith(".pdf"):
                paths.append(os.path.join(self.folder, filename))
        return paths

    def copy_into_repository(self, path: str) -> str:
        safe_name = safe_deck_name(path)
        target_path = os.path.join(self.folder, f"{safe_name}.pdf")

        if os.path.abspath(path) == os.path.abspath(target_path):
            return target_path

        # Preserve existing decks by adding a numeric suffix for duplicates.
        if os.path.exists(target_path):
            count = 1
            while True:
                alt_target = os.path.join(self.folder, f"{safe_name}_{count}.pdf")
                if not os.path.exists(alt_target):
                    target_path = alt_target
                    break
                count += 1

        shutil.copy2(path, target_path)
        return target_path


class CardMetadataStore:
    """Load, normalize, and persist per-card categories and priorities."""

    VALID_PRIORITIES = {"None", "High", "Medium", "Low"}

    def __init__(self, deck_paths: DeckPaths, card_count: int, single_card_mode: bool):
        self.deck_paths = deck_paths
        self.card_count = card_count
        self.single_card_mode = single_card_mode
        self.category_file = self.deck_paths.category_file_path(single_card_mode)
        self.priority_file = self.deck_paths.priority_file_path(single_card_mode)
        self.categories = {}
        self.priorities = {}

    def load(self):
        """Load both metadata files and immediately write normalized defaults."""
        self.categories = self.load_categories()
        self.priorities = self.load_priorities()
        self.save_categories()
        self.save_priorities()

    def load_categories(self):
        categories = self.read_json_dict(self.category_file)
        categories = {
            str(key): value
            for key, value in categories.items()
        }

        for card_index in range(self.card_count):
            categories.setdefault(str(card_index), "not assigned")

        return categories

    def load_priorities(self):
        priorities = self.read_json_dict(self.priority_file)
        priorities = {
            str(key): value
            for key, value in priorities.items()
            if value in self.VALID_PRIORITIES
        }

        for card_index in range(self.card_count):
            priorities.setdefault(str(card_index), "None")

        return priorities

    def read_json_dict(self, path: str):
        if not path or not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return {}
        return data if isinstance(data, dict) else {}

    def save_categories(self):
        self.write_json(self.category_file, self.categories)

    def save_priorities(self):
        self.write_json(self.priority_file, self.priorities)

    def write_json(self, path: str, data: dict):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def category_for(self, card_index: int) -> str:
        return self.categories.get(str(card_index), "not assigned")

    def priority_for(self, card_index: int) -> str:
        return self.priorities.get(str(card_index), "None")

    def set_category(self, card_index: int, category: str):
        self.categories[str(card_index)] = category
        self.save_categories()

    def set_priority(self, card_index: int, priority: str):
        self.priorities[str(card_index)] = priority
        self.save_priorities()

    def matches_filter(self, card_index: int, category_filter: str, priority_filter: str) -> bool:
        category_matches = (
            category_filter == "All"
            or self.category_for(card_index) == category_filter
        )
        priority_matches = (
            priority_filter == "All"
            or self.priority_for(card_index) == priority_filter
        )
        return category_matches and priority_matches


class AnnotationStore:
    """Save and load drawing canvases as one-page PDF annotation files."""

    def __init__(self, deck_paths: DeckPaths):
        self.deck_paths = deck_paths

    def annotation_file_path(self, card_index: int, mode_name: str) -> str:
        return self.deck_paths.annotation_file_path(card_index, mode_name)

    def save_canvas_image(self, card_index: int, image: QPixmap, mode_name: str):
        annotation_path = self.annotation_file_path(card_index, mode_name)

        # PyMuPDF inserts image streams, so the QPixmap is first encoded as PNG.
        buffer = QBuffer()
        buffer.open(QBuffer.OpenModeFlag.WriteOnly)
        image.save(buffer, "PNG")
        png_bytes = bytes(buffer.data())
        buffer.close()

        doc = fitz.open()
        rect = fitz.Rect(0, 0, image.width(), image.height())
        page = doc.new_page(width=rect.width, height=rect.height)
        page.insert_image(rect, stream=io.BytesIO(png_bytes))
        temp_path = f"{annotation_path}.tmp.pdf"
        if os.path.exists(temp_path):
            os.remove(temp_path)
        # Save atomically to avoid leaving a half-written annotation file.
        doc.save(temp_path)
        doc.close()
        os.replace(temp_path, annotation_path)
        return annotation_path

    def load_canvas_image(self, card_index: int, single_card_mode: bool):
        mode_name = DeckPaths.mode_name(single_card_mode)
        annotation_path = self.annotation_file_path(card_index, mode_name)
        if not os.path.exists(annotation_path):
            return None

        doc = fitz.open(annotation_path)
        page = doc.load_page(0)
        pix = page.get_pixmap()
        image = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888,
        )
        pixmap = QPixmap.fromImage(image.copy())
        doc.close()
        return pixmap

