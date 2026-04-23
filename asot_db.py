import sqlite3
import os

class ASOTDatabase:
    def __init__(self, db_path="asot.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT UNIQUE
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS nodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_id INTEGER,
                    parent_id INTEGER,
                    type TEXT,
                    is_named INTEGER,
                    child_index INTEGER,
                    content TEXT,
                    FOREIGN KEY (file_id) REFERENCES files(id),
                    FOREIGN KEY (parent_id) REFERENCES nodes(id)
                )
            """)

    def save_file_cst(self, path, root_node, full_source):
        path = os.path.abspath(path)
        with self._get_conn() as conn:
            conn.execute("DELETE FROM nodes WHERE file_id IN (SELECT id FROM files WHERE path = ?)", (path,))
            conn.execute("INSERT OR IGNORE INTO files (path) VALUES (?)", (path,))
            file_id = conn.execute("SELECT id FROM files WHERE path = ?", (path,)).fetchone()[0]

            def insert_node(node, parent_id, child_index):
                content = None
                if not node.children:
                    content = node.text.decode('utf8')

                cursor = conn.execute("""
                    INSERT INTO nodes (file_id, parent_id, type, is_named, child_index, content)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (file_id, parent_id, node.type, 1 if node.is_named else 0, child_index, content))
                
                node_id = cursor.lastrowid
                for i, child in enumerate(node.children):
                    insert_node(child, node_id, i)

            insert_node(root_node, None, 0)

    def load_file_cst(self, path):
        path = os.path.abspath(path)
        with self._get_conn() as conn:
            file_row = conn.execute("SELECT id FROM files WHERE path = ?", (path,)).fetchone()
            if not file_row: return None
            file_id = file_row[0]
            return self._robust_format(file_id, None, 0)

    def _robust_format(self, file_id, parent_id, indent_level):
        conn = self._get_conn()
        nodes = conn.execute("SELECT id, type, content FROM nodes WHERE file_id=? AND parent_id IS ? ORDER BY child_index", (file_id, parent_id)).fetchall()
        
        res = ""
        indent = "    " * indent_level
        
        for node_id, n_type, content in nodes:
            if n_type == "compound_statement":
                res += " {\n"
                inner_nodes = conn.execute("SELECT id, type FROM nodes WHERE parent_id = ? ORDER BY child_index", (node_id,)).fetchall()
                for i_id, i_type in inner_nodes:
                    if i_type not in ["{", "}"]:
                        res += self._robust_format(file_id, i_id, indent_level + 1)
                res += indent + "}\n"
            
            elif n_type in ["expression_statement", "return_statement"]:
                # Always start these on a new line with indentation
                res += indent + self._robust_format(file_id, node_id, indent_level) + "\n"
            
            elif n_type == "preproc_include":
                res += self._robust_format(file_id, node_id, indent_level) + "\n"
                
            elif n_type == "function_definition":
                res += "\n" + self._robust_format(file_id, node_id, indent_level)

            elif content:
                if n_type in ["{", "}"]:
                    continue
                res += content
                if n_type in ["primitive_type", "return", "#include"]:
                    res += " "
            
            else:
                res += self._robust_format(file_id, node_id, indent_level)
                
            if n_type == ",": res += " "
                
        return res
