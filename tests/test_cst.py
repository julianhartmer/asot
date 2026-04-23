import os
import pytest
from asot_db import ASOTDatabase
from tree_sitter import Language, Parser
import tree_sitter_c as tsc

@pytest.fixture
def db():
    db_path = "test_asot.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    database = ASOTDatabase(db_path)
    yield database
    if os.path.exists(db_path):
        os.remove(db_path)

@pytest.fixture
def parser():
    C_LANGUAGE = Language(tsc.language())
    return Parser(C_LANGUAGE)

def test_round_trip(db, parser):
    source = b"#include <stdio.h>\nint main(){return 0;}"
    path = "test.c"
    
    tree = parser.parse(source)
    db.save_file_cst(path, tree.root_node, source)
    
    reconstructed = db.load_file_cst(path)
    
    assert "#include <stdio.h>" in reconstructed
    assert "int main()" in reconstructed
    assert "return 0;" in reconstructed

def test_missing_file(db):
    assert db.load_file_cst("nonexistent.c") is None

def test_overwrite_cst(db, parser):
    path = "test.c"
    
    # First save
    source1 = b"int a;"
    db.save_file_cst(path, parser.parse(source1).root_node, source1)
    
    # Second save (overwrite)
    source2 = b"int b;"
    db.save_file_cst(path, parser.parse(source2).root_node, source2)
    
    reconstructed = db.load_file_cst(path)
    assert "int b;" in reconstructed
    assert "int a;" not in reconstructed
