# FlashcardPilot

A desktop flashcard review app built with PyQt6 and Python. Load PDF decks, annotate pages with ink, rate how well you know each card, mark exam priority, and save per-deck annotations and metadata.

## Features

- Load a PDF deck and browse cards page-by-page
- Study PDFs as front/back card pairs or as single-page cards
- Draw annotations on each card with pen and eraser tools
- Save/load deck-specific handwritten annotations automatically
- Assign learning categories to cards and filter by category
- Set an exam priority for each card and filter by priority
- Switch between writing mode and reading mode
- Uses deck-specific storage for annotations, categories, and priorities
- Branded icon support with a custom `ressources/flashcardpilot.ico`

## Learning workflow

FlashcardPilot stores two study labels for every card:

- `Category` describes how well you know the card:
  - `I know`
  - `I don't know yet`
  - `review again`
  - `not assigned`
- `Exam priority` describes how important the card is for exam preparation:
  - `High`
  - `Medium`
  - `Low`
  - `None`

You can combine both filters while studying. For example, you can show only cards marked `I don't know yet` with `High` exam priority to focus on the most important weak spots first.

FlashcardPilot has two workspace modes:

- `Writing mode` shows the PDF card on the left and a writing canvas on the right. Use it to take handwritten notes or solve the card before revealing/checking it.
- `Reading mode` hides the writing canvas and centers the PDF card, so you can focus on reading and reviewing the card only.

The card mode also affects storage:

- `Front/Back cards` treats two PDF pages as one flashcard.
- `Single cards` treats each PDF page as one card.

## Files

- `run.py` - local launcher for the application
- `src/flashcardpilot/app.py` - main PyQt window and UI workflow
- `src/flashcardpilot/widgets.py` - drawing canvas widgets
- `src/flashcardpilot/storage.py` - saved stacks, metadata, and annotations
- `src/flashcardpilot/paths.py` - resource and deck path helpers
- `ressources/flashcardpilot.ico` - application icon used for the PyInstaller build
- `ressources/flashcardpilot_logo.svg` - logo source file
- `ressources/flashCards/` - saved PDF decks and annotations
- `flashcardpilot.spec` - PyInstaller build spec file
- `LICENSE` - MIT license for the project
- `dist/flashcardpilot.exe` - packaged standalone executable

## Requirements

- Python 3.10
- PyQt6
- PyMuPDF (`fitz`)

## Install dependencies

```powershell
python -m pip install PyQt6 PyMuPDF
```

## Run locally

```powershell
python run.py
```

You can also run the package directly when `src` is on the Python path:

```powershell
$env:PYTHONPATH = "src"
python -m flashcardpilot
```

## Build standalone executable

```powershell
python -m PyInstaller --clean --onefile --windowed --icon ressources/flashcardpilot.ico --add-data "ressources;ressources" run.py
```

Or use the checked-in spec file:

```powershell
python -m PyInstaller --clean flashcardpilot.spec
```

The built executable will be available in the `dist` folder.

## Notes

- Deck-specific annotations are stored based on the loaded PDF deck name.
- Category assignments and exam priorities are persisted across app sessions.
- Saved decks and their annotations are stored in `ressources/flashCards/`.
- If you want to refresh the build, delete the `build` and `dist` folders before running PyInstaller again.

## Author and License

FlashcardPilot was created by Fabian Kossmann.

The project is released under the MIT License. See `LICENSE` for the full license text.
