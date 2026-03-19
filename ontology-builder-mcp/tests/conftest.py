# ontology-builder-mcp/tests/conftest.py
import os
import tempfile
import pytest
import owlready2
from owlready2 import get_ontology


@pytest.fixture
def temp_onto():
    """Create a fresh temporary ontology for each test."""
    fd, db_path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    os.unlink(db_path)  # owlready2 will create it

    # Create a fresh World per test to avoid global state issues
    world = owlready2.World(filename=db_path)

    onto = world.get_ontology("http://spacescans.org/ontology/spaceo#")
    with onto:
        pass  # empty ontology

    yield onto

    world.close()
    if os.path.exists(db_path):
        os.unlink(db_path)
