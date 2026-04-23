# ASOT: Abstract Syntax Tree as Source of Truth

**ASOT** (Abstract Syntax Tree as Source of Truth) is a prototype that explores storing C source code as a structured tree in a database rather than as plain text files. 

In this model, the **database is the absolute source of truth (SOT)**, and the `.c` files you see in your editor are merely temporary "projections" or views of that structural data.

## 🧠 The Concept

Most version control systems treat code as lines of ASCII text. ASOT asks: *What if the source of truth was the structure itself?*

- **Semantic Storage:** Code is stored as a tree of nodes (functions, statements, identifiers) in SQLite.
- **Structural Integrity:** You can only "commit" (save) to the database if the code is syntactically valid.
- **Projective Editing:** When you edit a file, ASOT generates a temporary text representation, formats it (via `clang-format`), and lets you work. On save, it re-parses and updates the structural tree, discarding original whitespace.
- **Visual Feedback:** If you introduce a syntax error, the system generates a Graphviz visualization highlighting exactly where the tree is broken.

## 🛠 Features

- ✅ **Source of Truth (SOT):** The database handles the structure; text is just a view.
- ✅ **Automatic Formatting:** Since whitespace isn't stored, the system projects a clean, standardized view every time.
- ✅ **Interactive Buffer Editing:** Edit code in your favorite `$EDITOR` via temporary buffers.
- ✅ **AST Visualization:** Generate DOT/PNG files to see the actual tree structure.
- ✅ **Syntax Guard:** Prevents corrupted code from ever entering the canonical database.

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- `clang-format` (for pretty projections)
- `graphviz` (for `visualize` command)

### Installation
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Usage

1. **Import a file into the structural DB:**
   ```bash
   python asot_cli.py import hello.c
   ```

2. **Edit the structural code (Interactive):**
   ```bash
   export EDITOR=vim
   python asot_cli.py edit hello.c
   ```

3. **Visualize the tree:**
   ```bash
   python asot_cli.py visualize hello.c
   dot -Tpng tree.dot -o tree.png
   ```

## 📂 Project Structure

- `asot_db.py`: The database engine. Handles SQLite schema and the structural formatter.
- `asot_cli.py`: The CLI orchestration layer. Handles temporary buffers and `tree-sitter` integration.
- `asot.db`: The SQLite database containing your structural source of truth.

---
*This is an experiment in alternative source representation.*
