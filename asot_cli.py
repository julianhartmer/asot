import sys
import os
import tree_sitter_c as tsc
from tree_sitter import Language, Parser
from asot_db import ASOTDatabase
import subprocess
import time
import tempfile

C_LANGUAGE = Language(tsc.language())
parser = Parser(C_LANGUAGE)
db = ASOTDatabase()

def has_errors(node):
    if node.is_error or node.is_missing:
        return True
    for child in node.children:
        if has_errors(child):
            return True
    return False

def format_file(path):
    """Try to format the file using clang-format."""
    try:
        subprocess.run(["clang-format", "-i", path], check=True, capture_output=True)
        print(f"Applied clang-format to {path}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

def cmd_import(path):
    path = os.path.abspath(path)
    if not os.path.exists(path):
        print(f"File {path} not found.")
        return
    with open(path, "rb") as f:
        source = f.read()
    tree = parser.parse(source)
    if has_errors(tree.root_node):
        print(f"Error parsing {path}. AST not saved.")
        return
    db.save_file_cst(path, tree.root_node, source)
    print(f"Imported {path} into ASOT database.")

def cmd_open(path):
    path = os.path.abspath(path)
    content = db.load_file_cst(path)
    if content is None:
        print(f"{path} not found in ASOT database.")
        return
    with open(path, "w") as f:
        f.write(content)
    format_file(path)
    print(f"Generated and formatted {path} from ASOT database.")

def cmd_save(path):
    path = os.path.abspath(path)
    if not os.path.exists(path):
        print(f"File {path} not found.")
        return
    with open(path, "rb") as f:
        source = f.read()
    tree = parser.parse(source)
    if has_errors(tree.root_node):
        print(f"Syntax error in {path}. AST not updated.")
        return
    db.save_file_cst(path, tree.root_node, source)
    print(f"Saved changes from {path} to ASOT database.")

def cmd_visualize_from_source(source, output_dot="tree.dot"):
    tree = parser.parse(source)
    dot_lines = ["digraph AST {", '  node [fontname="Courier", shape=box];']
    def walk(node, parent_id=None):
        node_id = id(node)
        node_type = node.type
        node_text = ""
        if not node.children:
            node_text = f"\n' {node.text.decode('utf8')} '"
        full_label = f"{node_type}{node_text}"
        escaped_label = full_label.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        color = "lightblue" if node.is_named else "lightgrey"
        if node.is_error or node.is_missing: color = "red"
        dot_lines.append(f'  {node_id} [label="{escaped_label}", fillcolor="{color}", style=filled];')
        if parent_id: dot_lines.append(f"  {parent_id} -> {node_id};")
        for child in node.children: walk(child, node_id)
    walk(tree.root_node)
    dot_lines.append("}")
    with open(output_dot, "w") as f:
        f.write("\n".join(dot_lines))

def cmd_visualize(path, output_dot="tree.dot"):
    path = os.path.abspath(path)
    if not os.path.exists(path):
        content = db.load_file_cst(path)
        if content is None:
            print(f"{path} not found on disk or in DB.")
            return
        source = content.encode('utf8')
    else:
        with open(path, "rb") as f:
            source = f.read()
    cmd_visualize_from_source(source, output_dot)
    print(f"DOT file generated: {output_dot}")

def cmd_edit(path):
    path = os.path.abspath(path)
    content = db.load_file_cst(path)
    if content is None:
        print(f"{path} not found in DB. Try importing it first.")
        return
    editor = os.environ.get('EDITOR', 'nano')
    suffix = os.path.splitext(path)[1]
    with tempfile.NamedTemporaryFile(suffix=suffix, mode='w', delete=False) as tf:
        tf.write(content)
        temp_path = tf.name
    format_file(temp_path)
    try:
        while True:
            print(f"Opening temporary buffer for {path} in {editor}...")
            subprocess.run([editor, temp_path])
            with open(temp_path, "rb") as f:
                source = f.read()
            tree = parser.parse(source)
            if not has_errors(tree.root_node):
                db.save_file_cst(path, tree.root_node, source)
                print(f"Successfully saved {path} to ASOT database.")
                break
            else:
                print("\n!!! SYNTAX ERROR DETECTED !!!")
                print("ASOT database was NOT updated.")
                cmd_visualize_from_source(source, output_dot="error_tree.dot")
                subprocess.run(["dot", "-Tpng", "error_tree.dot", "-o", "error_tree.png"])
                choice = input("Would you like to (e)dit again or (q)uit? [e/q]: ").lower()
                if choice != 'e': break
    finally:
        if os.path.exists(temp_path): os.remove(temp_path)

def main():
    if len(sys.argv) < 3:
        print("Usage: python asot_cli.py [import|open|save|visualize|edit] <file>")
        return
    cmd = sys.argv[1]
    path = sys.argv[2]
    if cmd == "import": cmd_import(path)
    elif cmd == "open": cmd_open(path)
    elif cmd == "save": cmd_save(path)
    elif cmd == "visualize": cmd_visualize(path)
    elif cmd == "edit": cmd_edit(path)
    else: print(f"Unknown command: {cmd}")

if __name__ == "__main__":
    main()
