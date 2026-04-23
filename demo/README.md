# ASOT Demo Guide

This demo walks you through the core concepts of **ASOT**: treating structure as the source of truth and using "projective editing."

## 1. Setup
Ensure your virtual environment is active and dependencies are installed:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

## 2. Import (Capture Structure)
Import the provided `sample.c` into the structural database.
```bash
python asot_cli.py import demo/sample.c
```
*Note: The original file is no longer needed after this; the structure is safe in `asot.db`.*

## 3. Projective Editing (The Power of SOT)
Open the file for editing. ASOT will generate a temporary buffer and format it using `clang-format`.
```bash
export EDITOR=nano # or vim, code --wait, etc.
python asot_cli.py edit demo/sample.c
```
**Try this:**
- Change the `printf` message.
- Mess up the indentation (e.g., put everything on one line).
- Save and exit.
- Run `edit` again—you'll see the code is perfectly formatted again! ASOT discarded your messy whitespace and projected a clean view from the tree.

## 4. Syntax Guard (Validation)
Try to save "broken" code.
- Run `python asot_cli.py edit demo/sample.c` again.
- Remove a semicolon `;` or a brace `{`.
- Save and exit.

**Result:** ASOT will detect the error, refuse to update the database, and generate an `error_tree.png`.

## 5. Visualize the Truth
See how the code is actually stored in the database.
```bash
python asot_cli.py visualize demo/sample.c
dot -Tpng tree.dot -o tree.png
```
Open `tree.png` to see the hierarchy of nodes that ASOT uses as its canonical representation.

---
*Back to [Main README](../README.md)*
