import kuzu
import os
import shutil

class ASOTDatabase:
    def __init__(self, db_path="asot_graph"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        try:
            self.db = kuzu.Database(self.db_path)
            self.conn = kuzu.Connection(self.db)
        except RuntimeError as e:
            if "lock" in str(e).lower():
                print(f"Database is locked. Cleaning up {self.db_path}...")
                lock_file = os.path.join(self.db_path, ".lock")
                if os.path.exists(lock_file):
                    os.remove(lock_file)
                self.db = kuzu.Database(self.db_path)
                self.conn = kuzu.Connection(self.db)
            else:
                raise e
        
        # Define Schema
        try:
            self.conn.execute("CREATE NODE TABLE File(path STRING, PRIMARY KEY (path))")
            self.conn.execute("CREATE NODE TABLE ASTNode(id INT64, type STRING, content STRING, is_named BOOLEAN, PRIMARY KEY (id))")
            self.conn.execute("CREATE REL TABLE HAS_ROOT(FROM File TO ASTNode)")
            self.conn.execute("CREATE REL TABLE CHILD_OF(FROM ASTNode TO ASTNode, index INT64)")
        except Exception:
            # Tables already exist
            pass

    def close(self):
        """Explicitly close the database connection."""
        if hasattr(self, 'conn'):
            del self.conn
        if hasattr(self, 'db'):
            del self.db

    def __del__(self):
        self.close()

    def save_file_cst(self, path, root_node, full_source):
        path = os.path.abspath(path)
        
        # Clear existing data for this file
        # In a graph, we need to delete the nodes and their relationships
        # For simplicity in this prototype, we'll delete nodes associated with the file
        self.conn.execute(f"MATCH (f:File {{path: '{path}'}})-[:HAS_ROOT]->(r:ASTNode)-[:CHILD_OF*0..]->(c:ASTNode) DETACH DELETE c")
        self.conn.execute(f"MATCH (f:File {{path: '{path}'}}) DELETE f")
        
        # Create the file node
        self.conn.execute(f"CREATE (:File {{path: '{path}'}})")

        node_id_counter = 0

        def insert_node(node, parent_id=None, index=0):
            nonlocal node_id_counter
            current_id = node_id_counter
            node_id_counter += 1
            
            content = node.text.decode('utf8').replace("'", "''") if not node.children else ""
            n_type = node.type
            is_named = "true" if node.is_named else "false"
            
            # Create ASTNode
            self.conn.execute(f"CREATE (:ASTNode {{id: {current_id}, type: '{n_type}', content: '{content}', is_named: {is_named}}})")
            
            if parent_id is None:
                # Root relationship
                self.conn.execute(f"MATCH (f:File {{path: '{path}'}}), (n:ASTNode {{id: {current_id}}}) CREATE (f)-[:HAS_ROOT]->(n)")
            else:
                # Child relationship
                self.conn.execute(f"MATCH (p:ASTNode {{id: {parent_id}}}), (c:ASTNode {{id: {current_id}}}) CREATE (p)-[:CHILD_OF {{index: {index}}}]->(c)")

            for i, child in enumerate(node.children):
                insert_node(child, current_id, i)

        insert_node(root_node)

    def load_file_cst(self, path):
        path = os.path.abspath(path)
        # Check if file exists in graph
        res = self.conn.execute(f"MATCH (f:File {{path: '{path}'}}) RETURN f.path")
        if not res.has_next():
            return None
            
        return self._robust_format(path, None, 0)

    def _robust_format(self, path, parent_id, indent_level):
        if parent_id is None:
            query = f"MATCH (f:File {{path: '{path}'}})-[:HAS_ROOT]->(r:ASTNode) RETURN r.id, r.type, r.content"
        else:
            query = f"MATCH (p:ASTNode {{id: {parent_id}}})-[rel:CHILD_OF]->(c:ASTNode) RETURN c.id, c.type, c.content ORDER BY rel.index"
            
        nodes = self.conn.execute(query)
        
        res = ""
        indent = "    " * indent_level
        
        # We need to fetch all results to iterate
        node_list = []
        while nodes.has_next():
            node_list.append(nodes.get_next())
            
        for n_id, n_type, content in node_list:
            if n_type == "compound_statement":
                res += " {\n"
                # Sub-query for children
                inner_q = f"MATCH (p:ASTNode {{id: {n_id}}})-[rel:CHILD_OF]->(c:ASTNode) RETURN c.id, c.type ORDER BY rel.index"
                inners = self.conn.execute(inner_q)
                while inners.has_next():
                    i_id, i_type = inners.get_next()
                    if i_type not in ["{", "}"]:
                        res += self._robust_format(path, i_id, indent_level + 1)
                res += indent + "}\n"
            
            elif n_type == "comment":
                res += indent + content + "\n"
            
            elif n_type in ["expression_statement", "return_statement"]:
                res += indent + self._robust_format(path, n_id, indent_level) + "\n"
            
            elif n_type == "preproc_include":
                res += self._robust_format(path, n_id, indent_level) + "\n"
                
            elif n_type == "function_definition":
                res += "\n" + self._robust_format(path, n_id, indent_level)

            elif content:
                if n_type in ["{", "}"]:
                    continue
                res += content
                if n_type in ["primitive_type", "return", "#include"]:
                    res += " "
            
            else:
                res += self._robust_format(path, n_id, indent_level)
                
            if n_type == ",": res += " "
                
        return res
