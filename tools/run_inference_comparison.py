#!/usr/bin/env python3
"""Compare SHACL results on the asserted graph against inference-closed graphs.

Issue #218 argues that OWL restrictions cannot express the referential
constraints GLEIF data needs, because open-world semantics never reports a
missing referent. A natural objection is that materialising the inferences
would resolve the findings. This script tests that objection directly.

Three configurations, all with the same shapes:

  1. asserted sample + ontology, no reasoning
  2. the same, plus L1inferences.ttl and L2inferences.ttl loaded, no reasoning
  3. the same, with OWL-RL reasoning enabled

If materialisation repaired the findings, run 3 would report fewer violations
than run 1. Run it and see.
"""

from pathlib import Path

from pyshacl import validate
from rdflib import Graph

ROOT = Path(__file__).resolve().parent.parent
ONT_DIR = ROOT / "ontology"
SAMPLE = ONT_DIR / "sample"

SHAPE_FILES = [
    ROOT / "shapes" / "gleif-lei-core-shapes.ttl",
    ROOT / "shapes" / "gleif-lei-checksum-sparql.ttl",
]

# DataWithInferences.ttl is an owl:Ontology stub carrying only owl:imports and
# no instance data, so validating it standalone is vacuous. It is excluded.
STUB = "DataWithInferences.ttl"


def build(include_inference_files: bool) -> Graph:
    g = Graph()
    for f in sorted(SAMPLE.glob("*.ttl")):
        if f.name == STUB:
            continue
        g.parse(f, format="turtle")
    for f in sorted(ONT_DIR.glob("*.ttl")):
        if include_inference_files or "inference" not in f.name.lower():
            g.parse(f, format="turtle")
    return g


def main() -> None:
    shapes = Graph()
    for f in SHAPE_FILES:
        shapes.parse(f, format="turtle")

    configs = [
        ("asserted sample + ontology, no reasoning", False, "none"),
        ("plus L1/L2inferences.ttl loaded, no reasoning", True, "none"),
        ("plus OWL-RL reasoning", True, "owlrl"),
    ]

    for label, with_inference_files, mode in configs:
        data = build(with_inference_files)
        conforms, _, text = validate(
            data,
            shacl_graph=shapes,
            inference=mode,
            advanced=True,
        )
        violations = text.count("Constraint Violation")
        print(
            f"{label}\n"
            f"    triples={len(data)}  conforms={conforms}  "
            f"violations={violations}\n"
        )


if __name__ == "__main__":
    main()
