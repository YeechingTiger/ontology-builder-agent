# ontology-builder-mcp/tests/test_reasoner.py
import shutil
import subprocess
from unittest.mock import patch
import pytest
from engine.store import OntologyStore
from engine.reasoner import ReasonerEngine


def _java_available():
    """Return True only if Java is actually runnable (not just a macOS stub)."""
    if not shutil.which("java"):
        return False
    try:
        result = subprocess.run(
            ["java", "-version"], capture_output=True, timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


_JAVA_AVAILABLE = _java_available()


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


@pytest.fixture
def reasoner(temp_onto):
    return ReasonerEngine(temp_onto)


@pytest.mark.skipif(not _JAVA_AVAILABLE, reason="Java required for HermiT")
def test_consistent_ontology(store, reasoner):
    """A simple hierarchy should be consistent."""
    store.create_class(label="Exposure", definition="Any exposure")
    store.create_class(label="AirExposure", definition="Air exposure",
                       parent_iri=store.onto["Exposure"].iri)

    result = reasoner.run(infer_property_values=True)
    assert result["consistent"] is True
    assert isinstance(result["unsatisfiable_classes"], list)
    assert isinstance(result["inferred_subsumptions"], list)


@pytest.mark.skipif(not _JAVA_AVAILABLE, reason="Java required for HermiT")
def test_reasoner_returns_unsatisfiable_on_contradiction(store, reasoner):
    """An ontology with contradictory axioms should report unsatisfiable classes."""
    from engine.axiom import AxiomEngine
    from owlready2 import Nothing

    axiom = AxiomEngine(store.onto, store)

    a_iri = store.create_class(label="ClassA", definition="A")
    b_iri = store.create_class(label="ClassB", definition="B")

    # Make ClassA disjoint with ClassB
    axiom.add_disjoint([a_iri, b_iri])

    # Now create a class that is subclass of BOTH A and B — contradiction
    with store.onto:
        cls_a = store.onto["ClassA"]
        cls_b = store.onto["ClassB"]
        contradictory = type("Impossible", (cls_a, cls_b), {"namespace": store.onto})

    result = reasoner.run(infer_property_values=False)
    # Either inconsistent or has unsatisfiable classes
    assert result["consistent"] is False or len(result["unsatisfiable_classes"]) > 0


def test_reasoner_without_java_graceful(temp_onto):
    """When Java is not available, the reasoner should return a graceful error."""
    engine = ReasonerEngine(temp_onto)

    with patch("engine.reasoner.shutil.which", return_value=None):
        result = engine.run()

    assert result["consistent"] is None
    assert "error" in result
    assert "Java" in result["error"] or "java" in result["error"]
