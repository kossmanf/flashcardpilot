# Copyright (c) 2026 Fabian Kossmann.
# Source code authored by Fabian Kossmann and released under the MIT License.

import os

import fitz

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QFileDialog,
    QPushButton, QLabel, QHBoxLayout, QVBoxLayout,
    QSlider, QScrollArea, QComboBox, QButtonGroup,
    QGridLayout
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QImage, QPixmap

from .paths import DeckPaths, app_data_path, resource_path
from .storage import AnnotationStore, CardMetadataStore, StackRepository
from .widgets import CanvasFrame, DrawingArea


class FlashcardPilotApp(QMainWindow):
    """Main window that coordinates PDF viewing, navigation, and annotations."""

    def __init__(self):
        super().__init__()

        self.setWindowTitle("FlashcardPilot")
        icon_path = resource_path(os.path.join("ressources", "flashcardpilot.ico"))
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        self.resize(1500, 900)

        # Current deck state. These values are reset whenever a new PDF is loaded.
        self.pdf = None
        self.pdf_path = None
        self.deck_paths = None
        self.deck_name = None
        self.annotation_folder = None
        self.category_file = None
        self.priority_file = None
        self.metadata_store = None
        self.annotation_store = None
        self.card_count = 0
        self.card_categories = {}
        self.card_priorities = {}

        # Study state controls which card, side, mode, and filters are active.
        self.active_category_filter = "All"
        self.active_priority_filter = "All"
        self.current_card = 0
        self.revealed = False
        self.single_card_mode = False
        self.writing_mode = True
        self.current_canvas_card = None
        self.card_canvas_cache = {}
        self.zoom = 1.4

        # Saved stacks are copied PDFs that can be reopened from the toolbar.
        self.saved_stacks_folder = app_data_path(os.path.join("ressources", "flashCards"))
        self.stack_repository = StackRepository(self.saved_stacks_folder)
        self.saved_stack_paths = []

        self.pdf_label = QLabel("No PDF loaded")
        self.pdf_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        self.pdf_scroll = QScrollArea()
        self.pdf_scroll.setWidgetResizable(True)
        self.pdf_scroll.setWidget(self.pdf_label)

        self.drawing_area = DrawingArea()
        self.canvas_frame = CanvasFrame(self.drawing_area)

        self.status = QLabel("No PDF loaded")

        self.build_ui()

    def build_ui(self):
        """Create all widgets and connect their Qt signals."""
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        root_layout = QVBoxLayout(main_widget)

        toolbar = QHBoxLayout()

        btn_load = QPushButton("Load PDF")
        btn_prev = QPushButton("â† Previous")
        self.btn_reveal = QPushButton("Reveal")
        btn_next = QPushButton("Next â†’")
        btn_pen = QPushButton("Pen")
        btn_eraser = QPushButton("Eraser")
        btn_clear = QPushButton("Clear")
        btn_save_annotation = QPushButton("Save drawing")
        btn_load_annotation = QPushButton("Load drawing")

        self.stack_combo = QComboBox()
        self.stack_combo.addItem("Select saved stack")
        self.configure_combo(self.stack_combo, 220)
        self.stack_combo.currentTextChanged.connect(self.load_saved_stack)
        self.refresh_saved_stack_list()

        self.card_mode_combo = QComboBox()
        self.card_mode_combo.addItems([
            "Front/Back cards",
            "Single cards",
        ])
        self.configure_combo(self.card_mode_combo, 150)
        self.card_mode_combo.currentIndexChanged.connect(self.set_card_mode)

        self.study_mode_combo = QComboBox()
        self.study_mode_combo.addItems([
            "Writing mode",
            "Reading mode",
        ])
        self.configure_combo(self.study_mode_combo, 130)
        self.study_mode_combo.currentIndexChanged.connect(self.set_study_mode)

        btn_black = QPushButton("Black")
        btn_blue = QPushButton("Blue")
        btn_red = QPushButton("Red")
        btn_green = QPushButton("Green")
        btn_purple = QPushButton("Purple")

        btn_load.clicked.connect(self.load_pdf)
        btn_prev.clicked.connect(self.previous_card)
        self.btn_reveal.clicked.connect(self.reveal)
        btn_next.clicked.connect(self.next_card)

        btn_pen.setCheckable(True)
        btn_eraser.setCheckable(True)
        btn_pen.setChecked(True)
        btn_pen.clicked.connect(self.drawing_area.set_pen)
        btn_eraser.clicked.connect(self.drawing_area.set_eraser)
        btn_clear.clicked.connect(self.drawing_area.clear)
        btn_save_annotation.clicked.connect(self.save_annotation)
        btn_load_annotation.clicked.connect(self.load_current_annotation)

        self.category_combo = QComboBox()
        self.category_combo.addItems([
            "not assigned",
            "I know",
            "I don't know yet",
            "review again",
        ])
        self.configure_combo(self.category_combo, 140)
        self.category_combo.currentTextChanged.connect(self.set_card_category)

        self.priority_combo = QComboBox()
        self.priority_combo.addItems([
            "None",
            "High",
            "Medium",
            "Low",
        ])
        self.configure_combo(self.priority_combo, 95)
        self.priority_combo.currentTextChanged.connect(self.set_card_priority)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "All",
            "I know",
            "I don't know yet",
            "review again",
            "not assigned",
        ])
        self.configure_combo(self.filter_combo, 145)
        self.filter_combo.currentTextChanged.connect(self.apply_category_filter)

        self.priority_filter_combo = QComboBox()
        self.priority_filter_combo.addItems([
            "All",
            "None",
            "High",
            "Medium",
            "Low",
        ])
        self.configure_combo(self.priority_filter_combo, 95)
        self.priority_filter_combo.currentTextChanged.connect(self.apply_priority_filter)

        self.category_label = QLabel("Category: not assigned")
        self.category_label.setFixedWidth(155)
        self.priority_label = QLabel("Exam priority: None")
        self.priority_label.setFixedWidth(135)

        tool_group = QButtonGroup(self)
        tool_group.setExclusive(True)
        tool_group.addButton(btn_pen)
        tool_group.addButton(btn_eraser)

        btn_black.setCheckable(True)
        btn_blue.setCheckable(True)
        btn_red.setCheckable(True)
        btn_green.setCheckable(True)
        btn_purple.setCheckable(True)
        btn_black.setChecked(True)

        for color_button in (btn_black, btn_blue, btn_red, btn_green, btn_purple):
            color_button.setFixedSize(70, 28)

        btn_black.clicked.connect(lambda: self.drawing_area.set_color("black"))
        btn_blue.clicked.connect(lambda: self.drawing_area.set_color("blue"))
        btn_red.clicked.connect(lambda: self.drawing_area.set_color("red"))
        btn_green.clicked.connect(lambda: self.drawing_area.set_color("green"))
        btn_purple.clicked.connect(lambda: self.drawing_area.set_color("purple"))

        color_group = QButtonGroup(self)
        color_group.setExclusive(True)
        color_group.addButton(btn_black)
        color_group.addButton(btn_blue)
        color_group.addButton(btn_red)
        color_group.addButton(btn_green)
        color_group.addButton(btn_purple)

        btn_pen.setStyleSheet("QPushButton:checked { background-color: #cde8ff; }")
        btn_eraser.setStyleSheet("QPushButton:checked { background-color: #cde8ff; }")
        color_button_base_style = (
            "QPushButton { color: white; border: 2px solid transparent; } "
            "QPushButton:checked { border: 2px solid #ffd700; }"
        )
        btn_black.setStyleSheet(f"QPushButton {{ background-color: black; }} {color_button_base_style}")
        btn_blue.setStyleSheet(f"QPushButton {{ background-color: blue; }} {color_button_base_style}")
        btn_red.setStyleSheet(f"QPushButton {{ background-color: red; }} {color_button_base_style}")
        btn_green.setStyleSheet(f"QPushButton {{ background-color: green; }} {color_button_base_style}")
        btn_purple.setStyleSheet(f"QPushButton {{ background-color: purple; }} {color_button_base_style}")

        # The top toolbar handles deck loading and global study mode switches.
        file_layout = QHBoxLayout()
        file_layout.addWidget(btn_load)
        file_layout.addWidget(QLabel("Saved stacks"))
        self.stack_combo.setMinimumWidth(180)
        file_layout.addWidget(self.stack_combo)
        file_layout.addWidget(QLabel("Cards"))
        file_layout.addWidget(self.card_mode_combo)
        file_layout.addWidget(QLabel("Workspace"))
        file_layout.addWidget(self.study_mode_combo)

        nav_layout = QHBoxLayout()
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.addWidget(btn_prev)
        nav_layout.addWidget(self.btn_reveal)
        nav_layout.addWidget(btn_next)

        annotation_layout = QHBoxLayout()
        annotation_layout.setContentsMargins(0, 0, 0, 0)
        annotation_layout.addWidget(btn_pen)
        annotation_layout.addWidget(btn_eraser)

        drawing_action_layout = QHBoxLayout()
        drawing_action_layout.setContentsMargins(0, 0, 0, 0)
        drawing_action_layout.addWidget(btn_clear)
        drawing_action_layout.addWidget(btn_save_annotation)
        drawing_action_layout.addWidget(btn_load_annotation)

        color_layout = QHBoxLayout()
        color_layout.setContentsMargins(0, 0, 0, 0)
        color_layout.addWidget(btn_black)
        color_layout.addWidget(btn_blue)
        color_layout.addWidget(btn_red)
        color_layout.addWidget(btn_green)
        color_layout.addWidget(btn_purple)

        category_layout = QHBoxLayout()
        category_layout.setContentsMargins(0, 0, 0, 0)
        category_layout.addWidget(QLabel("Category"))
        category_layout.addWidget(self.category_combo)
        category_layout.addWidget(self.category_label)
        category_layout.addSpacing(20)
        category_layout.addWidget(QLabel("Category filter"))
        category_layout.addWidget(self.filter_combo)
        category_layout.addStretch(1)

        priority_layout = QHBoxLayout()
        priority_layout.setContentsMargins(0, 0, 0, 0)
        priority_layout.addWidget(QLabel("Exam priority"))
        priority_layout.addWidget(self.priority_combo)
        priority_layout.addWidget(self.priority_label)
        priority_layout.addSpacing(20)
        priority_layout.addWidget(QLabel("Priority filter"))
        priority_layout.addWidget(self.priority_filter_combo)
        priority_layout.addStretch(1)

        pen_slider = QSlider(Qt.Orientation.Horizontal)
        pen_slider.setMinimum(1)
        pen_slider.setMaximum(20)
        pen_slider.setValue(3)
        pen_slider.setMinimumWidth(180)
        pen_slider.valueChanged.connect(self.drawing_area.set_pen_width)

        eraser_slider = QSlider(Qt.Orientation.Horizontal)
        eraser_slider.setMinimum(5)
        eraser_slider.setMaximum(60)
        eraser_slider.setValue(25)
        eraser_slider.setMinimumWidth(180)
        eraser_slider.valueChanged.connect(self.drawing_area.set_eraser_width)

        drawing_tool_layout = QHBoxLayout()
        drawing_tool_layout.setContentsMargins(0, 0, 0, 0)
        drawing_tool_layout.addLayout(annotation_layout)
        drawing_tool_layout.addSpacing(10)
        drawing_tool_layout.addLayout(color_layout)
        drawing_tool_layout.addStretch(1)

        slider_layout = QHBoxLayout()
        slider_layout.setContentsMargins(0, 0, 0, 0)
        slider_layout.addWidget(QLabel("Pen width"))
        slider_layout.addWidget(pen_slider)
        slider_layout.addSpacing(20)
        slider_layout.addWidget(QLabel("Eraser size"))
        slider_layout.addWidget(eraser_slider)

        toolbar.addLayout(file_layout)
        toolbar.addStretch(1)

        self.card_control_spacer = QWidget()
        self.card_control_spacer.setFixedHeight(32)

        self.drawing_tool_panel = QWidget()
        self.drawing_tool_panel.setLayout(drawing_tool_layout)

        self.slider_panel = QWidget()
        self.slider_panel.setLayout(slider_layout)

        self.drawing_action_panel = QWidget()
        self.drawing_action_panel.setLayout(drawing_action_layout)

        self.drawing_widgets = [
            self.drawing_tool_panel,
            self.slider_panel,
            self.canvas_frame,
            self.drawing_action_panel,
        ]

        # The grid keeps the PDF and writing canvas side by side in writing mode.
        self.content_layout = QGridLayout()
        self.content_layout.addLayout(category_layout, 0, 0, Qt.AlignmentFlag.AlignLeft)
        self.content_layout.addWidget(self.drawing_tool_panel, 0, 1)
        self.content_layout.addLayout(priority_layout, 1, 0, Qt.AlignmentFlag.AlignLeft)
        self.content_layout.addWidget(self.card_control_spacer, 2, 0)
        self.content_layout.addWidget(self.slider_panel, 2, 1)
        self.content_layout.addWidget(self.pdf_scroll, 3, 0)
        self.content_layout.addWidget(self.canvas_frame, 3, 1)
        self.content_layout.addLayout(nav_layout, 4, 0)
        self.content_layout.addWidget(self.drawing_action_panel, 4, 1)
        self.content_layout.setColumnStretch(0, 1)
        self.content_layout.setColumnStretch(1, 1)
        self.content_layout.setRowStretch(3, 1)

        root_layout.addLayout(toolbar)
        root_layout.addLayout(self.content_layout)
        root_layout.addWidget(self.status)
        self.update_workspace_columns()
        self.update_pdf_alignment()

    def configure_combo(self, combo, width):
        combo.setFixedWidth(width)
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )

    def load_pdf(self):
        """Open a PDF picker and copy the selected deck into local storage."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load PDF",
            "",
            "PDF files (*.pdf)"
        )

        if not path:
            return

        copied_path = self.save_stack_copy(path)
        self.load_pdf_path(copied_path)
        self.refresh_saved_stack_list()

    def load_pdf_path(self, path):
        """Load a PDF from disk and initialize all per-deck stores."""
        self.save_cached_canvases()
        self.pdf_path = path
        self.deck_paths = DeckPaths.from_pdf_path(path)
        self.deck_name = self.deck_paths.deck_name
        self.annotation_folder = self.deck_paths.annotation_folder
        self.annotation_store = AnnotationStore(self.deck_paths)
        self.pdf = fitz.open(path)
        self.load_categories()
        self.current_card = 0
        self.revealed = False
        self.current_canvas_card = None
        self.card_canvas_cache = {}
        self.drawing_area.clear()
        self.show_page()

    def category_file_path(self):
        if self.deck_paths is None:
            return None
        return self.deck_paths.category_file_path(self.single_card_mode)

    def priority_file_path(self):
        if self.deck_paths is None:
            return None
        return self.deck_paths.priority_file_path(self.single_card_mode)

    def page_number_for_current_side(self):
        if self.single_card_mode:
            return self.current_card
        return self.current_card * 2 + (1 if self.revealed else 0)

    def canvas_cache_key(self, card_index=None):
        if card_index is None:
            card_index = self.current_card
        mode_name = DeckPaths.mode_name(self.single_card_mode)
        return mode_name, card_index

    def cache_current_canvas(self):
        """Keep unsaved drawing changes when switching pages or card modes."""
        if self.current_canvas_card is None:
            return
        self.card_canvas_cache[self.current_canvas_card] = self.drawing_area.image.copy()

    def save_cached_canvases(self):
        if self.pdf is None:
            return
        self.cache_current_canvas()
        for mode_name, card_index in list(self.card_canvas_cache):
            self.save_canvas_image(
                card_index,
                self.card_canvas_cache[(mode_name, card_index)],
                mode_name,
            )

    def show_page(self):
        """Render the current PDF page and load the matching annotation canvas."""
        if self.pdf is None:
            return

        self.cache_current_canvas()
        page_number = self.page_number_for_current_side()

        if page_number < 0 or page_number >= len(self.pdf):
            return

        # Block combo signals while syncing UI from stored metadata.
        current_category = self.card_categories.get(str(self.current_card), "not assigned")
        self.category_combo.blockSignals(True)
        self.category_combo.setCurrentText(current_category)
        self.category_combo.blockSignals(False)
        self.category_label.setText(f"Category: {current_category}")

        current_priority = self.card_priorities.get(str(self.current_card), "None")
        self.priority_combo.blockSignals(True)
        self.priority_combo.setCurrentText(current_priority)
        self.priority_combo.blockSignals(False)
        self.priority_label.setText(f"Exam priority: {current_priority}")

        page = self.pdf.load_page(page_number)
        pix = page.get_pixmap(matrix=fitz.Matrix(self.zoom, self.zoom))

        image = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888
        )

        pixmap = QPixmap.fromImage(image.copy())

        # Drawing annotations are keyed by logical card, not by visible side.
        self.drawing_area.resize_canvas(pixmap.width(), pixmap.height())
        cache_key = self.canvas_cache_key()
        if cache_key in self.card_canvas_cache:
            self.drawing_area.set_image(self.card_canvas_cache[cache_key])
        else:
            self.load_annotation(self.current_card)
        self.current_canvas_card = cache_key

        self.pdf_label.setPixmap(pixmap)
        self.pdf_label.resize(pixmap.size())

        if self.single_card_mode:
            self.btn_reveal.setText("Reveal")
            self.status.setText(
                f"Card {self.current_card + 1}/{self.card_count} | Page {page_number + 1}/{len(self.pdf)}"
            )
        else:
            side = "Back" if self.revealed else "Front"
            self.btn_reveal.setText("Show front" if self.revealed else "Reveal")
            self.status.setText(
                f"Card {self.current_card + 1} | {side} | Page {page_number + 1}/{len(self.pdf)}"
            )

    def reveal(self):
        if self.single_card_mode:
            return
        self.revealed = not self.revealed
        self.show_page()

    def card_count_for_pdf(self):
        if self.pdf is None:
            return 0
        if self.single_card_mode:
            return len(self.pdf)
        count = len(self.pdf) // 2
        if len(self.pdf) % 2 != 0:
            count += 1
        return count

    def set_card_mode(self, index):
        """Switch between front/back card pairs and one-page cards."""
        self.cache_current_canvas()
        self.save_cached_canvases()
        self.single_card_mode = index == 1
        self.btn_reveal.setVisible(not self.single_card_mode)
        self.revealed = False

        if self.pdf is None:
            return

        self.current_card = 0
        self.current_canvas_card = None
        self.load_categories()
        self.drawing_area.clear()
        self.show_page()

    def set_study_mode(self, index):
        """Toggle the writing workspace without losing unsaved canvas changes."""
        self.writing_mode = index == 0
        if not self.writing_mode:
            self.cache_current_canvas()
            self.save_cached_canvases()
        for widget in self.drawing_widgets:
            widget.setVisible(self.writing_mode)
        self.card_control_spacer.setVisible(self.writing_mode)
        self.update_workspace_columns()
        self.update_pdf_alignment()

        if self.pdf is not None:
            mode_name = "Writing mode" if self.writing_mode else "Reading mode"
            self.status.setText(f"{mode_name} active")

    def update_workspace_columns(self):
        if self.writing_mode:
            self.content_layout.setColumnStretch(0, 1)
            self.content_layout.setColumnStretch(1, 1)
        else:
            self.content_layout.setColumnStretch(0, 1)
            self.content_layout.setColumnStretch(1, 0)

    def update_pdf_alignment(self):
        if self.writing_mode:
            alignment = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop
        else:
            alignment = Qt.AlignmentFlag.AlignCenter
        self.pdf_label.setAlignment(alignment)
        self.pdf_scroll.setAlignment(alignment)

    def refresh_saved_stack_list(self):
        self.saved_stack_paths = self.stack_repository.list_pdf_paths()
        self.stack_combo.blockSignals(True)
        self.stack_combo.clear()
        self.stack_combo.addItem("Select saved stack")

        for path in self.saved_stack_paths:
            self.stack_combo.addItem(os.path.basename(path))

        self.stack_combo.blockSignals(False)

    def load_saved_stack(self, stack_name):
        if not stack_name or stack_name == "Select saved stack":
            return

        index = self.stack_combo.currentIndex()
        if index <= 0 or index - 1 >= len(self.saved_stack_paths):
            return

        path = self.saved_stack_paths[index - 1]
        if not os.path.exists(path):
            self.status.setText("Saved stack not found")
            self.refresh_saved_stack_list()
            return

        self.load_pdf_path(path)
        self.status.setText(f"Loaded saved stack: {os.path.basename(path)}")

    def save_stack_copy(self, path):
        target_path = self.stack_repository.copy_into_repository(path)
        self.status.setText(f"Saved stack to ressources/flashCards: {os.path.basename(target_path)}")
        return target_path

    def load_categories(self):
        if self.deck_paths is None:
            return
        self.card_count = self.card_count_for_pdf()
        self.metadata_store = CardMetadataStore(
            self.deck_paths,
            self.card_count,
            self.single_card_mode,
        )
        self.metadata_store.load()
        self.category_file = self.metadata_store.category_file
        self.priority_file = self.metadata_store.priority_file
        self.card_categories = self.metadata_store.categories
        self.card_priorities = self.metadata_store.priorities

    def save_categories(self):
        if self.metadata_store is None:
            return
        self.metadata_store.save_categories()

    def save_priorities(self):
        if self.metadata_store is None:
            return
        self.metadata_store.save_priorities()

    def card_matches_filter(self, card_index):
        if self.metadata_store is None:
            return False
        return self.metadata_store.matches_filter(
            card_index,
            self.active_category_filter,
            self.active_priority_filter,
        )

    def find_matching_card(self, start_index, forward=True):
        if self.pdf is None:
            return None
        step = 1 if forward else -1
        card_index = start_index + step
        while 0 <= card_index < self.card_count:
            if self.card_matches_filter(card_index):
                return card_index
            card_index += step
        return None

    def move_to_first_matching_card_if_needed(self):
        """Move to the first available card when filters hide the current one."""
        if self.pdf is None:
            return

        if self.card_matches_filter(self.current_card):
            return

        target = self.find_matching_card(-1, forward=True)
        if target is not None:
            self.current_card = target
            self.revealed = False

    def apply_category_filter(self, category):
        self.active_category_filter = category
        if self.pdf is None:
            return

        self.move_to_first_matching_card_if_needed()
        self.show_page()

    def apply_priority_filter(self, priority):
        self.active_priority_filter = priority
        if self.pdf is None:
            return

        self.move_to_first_matching_card_if_needed()
        self.show_page()

    def set_card_category(self, category):
        if self.pdf is None or self.metadata_store is None:
            return
        self.metadata_store.set_category(self.current_card, category)
        self.card_categories = self.metadata_store.categories
        self.category_label.setText(f"Category: {category}")
        self.status.setText(f"Card {self.current_card + 1}: category set to {category}")

    def set_card_priority(self, priority):
        if self.pdf is None or self.metadata_store is None:
            return
        self.metadata_store.set_priority(self.current_card, priority)
        self.card_priorities = self.metadata_store.priorities
        self.priority_label.setText(f"Exam priority: {priority}")
        self.status.setText(f"Card {self.current_card + 1}: exam priority set to {priority}")

    def annotation_file_path(self, card_index, mode_name=None):
        if self.annotation_store is None:
            return None
        if mode_name is None:
            mode_name = DeckPaths.mode_name(self.single_card_mode)
        return self.annotation_store.annotation_file_path(card_index, mode_name)

    def save_annotation(self):
        if self.pdf is None:
            return

        cache_key = self.canvas_cache_key()
        self.card_canvas_cache[cache_key] = self.drawing_area.image.copy()
        annotation_path = self.save_canvas_image(
            self.current_card,
            self.drawing_area.image,
            cache_key[0],
        )
        if annotation_path is None:
            return

        self.status.setText(f"Annotation saved for card {self.current_card + 1}")

    def save_canvas_image(self, card_index, image, mode_name):
        if self.annotation_store is None:
            return None
        return self.annotation_store.save_canvas_image(card_index, image, mode_name)

    def load_annotation(self, card_index):
        if self.annotation_store is None:
            self.drawing_area.clear()
            return

        pixmap = self.annotation_store.load_canvas_image(
            card_index,
            self.single_card_mode,
        )
        if pixmap is not None:
            self.drawing_area.set_image(pixmap)
            self.status.setText(f"Annotation loaded for card {card_index + 1}")
        else:
            self.drawing_area.clear()

    def load_current_annotation(self):
        """Reload the saved annotation for the current card from disk."""
        if self.pdf is None:
            return
        self.load_annotation(self.current_card)
        self.card_canvas_cache[self.canvas_cache_key()] = self.drawing_area.image.copy()

    def next_card(self):
        if self.pdf is None:
            return

        next_card = self.find_matching_card(self.current_card, forward=True)
        if next_card is not None:
            self.current_card = next_card
            self.revealed = False
            self.show_page()

    def previous_card(self):
        if self.pdf is None:
            return

        prev_card = self.find_matching_card(self.current_card, forward=False)
        if prev_card is not None:
            self.current_card = prev_card
            self.revealed = False
            self.show_page()

    def closeEvent(self, event):
        """Persist metadata and cached drawings before the window closes."""
        self.save_categories()
        self.save_priorities()
        self.save_cached_canvases()
        super().closeEvent(event)

