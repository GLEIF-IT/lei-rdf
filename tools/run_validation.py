#!/usr/bin/env python3
"""Run pySHACL over the draft shapes.

Three runs:
  1. Negative-control test data (tests/invalid-lei-testdata.ttl): asserts the
     shapes catch known-bad values and stay silent on the valid control.
  2. The lei-rdf repository's own sample data (union, excluding
     DataWithInferences.ttl): any violation here is a finding about the
     sample data or about closed-world gaps the OWL restrictions never
     enforced.
  3. DataWithInferences.ttl alone, to see whether materialised inferences
     change the picture.

The first run also enables meta-SHACL so the shape graphs themselves are
validated against SHACL-SHACL.
"""

import sys
from pathlib import Path

from rdflib import Graph
from pyshacl import validate

ROOT = Path(__file__).resolve().parent.parent
LEI_RDF = ROOT
ONT_DIR = LEI_RDF / "ontology"
SAMPLE = ONT_DIR / "sample"

SHAPE_FILES = [
    ROOT / "shapes" / "gleif-lei-core-shapes.ttl",
    ROOT / "shapes" / "gleif-lei-checksum-sparql.ttl",
]

ONT_FILES = [
    ONT_DIR / "Base.ttl",
    ONT_DIR / "L1.ttl",
    ONT_DIR / "EntityLegalForm.ttl",
    ONT_DIR / "RegistrationAuthority.ttl",
]

SAMPLE_FILES = [
    SAMPLE / "L1Data.ttl",
    SAMPLE / "RegistrationAuthorityData.ttl",
    SAMPLE / "EntityLegalFormData.ttl",
    SAMPLE / "L1GeoData.ttl",
]


def load(files):
    g = Graph()
    for f in files:
        g.parse(f, format="turtle")
    return g


def run(name, data_graph, shacl_graph, ont_graph, meta=False):
    conforms, results_graph, results_text = validate(
        data_graph,
        shacl_graph=shacl_graph,
        ont_graph=ont_graph,
        inference="none",
        meta_shacl=meta,
        advanced=True,
        js=False,
        debug=False,
    )
    n = len(list(results_graph.subjects(
        predicate=None, object=None))) if not conforms else 0
    print(f"\n{'=' * 70}\nRUN: {name}\nconforms: {conforms}\n{'=' * 70}")
    print(results_text)
    return conforms, results_text


def main():
    shapes = load(SHAPE_FILES)
    ont = load(ONT_FILES)

    out = []

    # Run 1: negative controls, with meta-SHACL on.
    test_data = load([ROOT / "tests" / "invalid-lei-testdata.ttl"])
    conforms1, text1 = run("negative-control test data (meta-SHACL on)",
                           test_data, shapes, ont, meta=True)
    out.append(("tests/invalid-lei-testdata.ttl", conforms1, text1))
    if conforms1:
        sys.exit("FATAL: negative-control data validated clean; shapes are vacuous.")
    for needle, why in [
        ("N1-truncated", "16-char truncation not caught"),
        ("N2-letter-O", "letter-O checksum failure not caught"),
        ("N3-impossible", "impossible LEI not caught"),
        ("N4-checkdigits-00", "00 check digits not caught"),
        ("E1-both-legal-forms", "issue #91 both-legal-forms case not caught"),
    ]:
        assert needle in text1, f"FATAL: {why}"
    assert "N5-valid-control" not in text1, "FATAL: false positive on valid control LEI"
    print("Negative-control assertions all passed "
          "(4 bad LEIs + issue #91 case caught, valid control clean).")

    # Run 2: the repo's own sample data.
    sample_data = load(SAMPLE_FILES)
    conforms2, text2 = run("lei-rdf sample data (L1 + RA + ELF + Geo)",
                           sample_data, shapes, ont)
    out.append(("ontology/sample union", conforms2, text2))

    # Run 3: the pre-materialised inference sample.
    dwi = load([SAMPLE / "DataWithInferences.ttl"])
    conforms3, text3 = run("DataWithInferences.ttl alone", dwi, shapes, ont)
    out.append(("ontology/sample/DataWithInferences.ttl", conforms3, text3))

    report = ROOT / "reports" / "pyshacl_sample_report.txt"
    report.parent.mkdir(exist_ok=True)
    with open(report, "w") as fh:
        for name, conforms, text in out:
            fh.write(f"{'=' * 70}\nDATA: {name}\nconforms: {conforms}\n{'=' * 70}\n")
            fh.write(text + "\n\n")
    print(f"\nFull report written to {report}")


if __name__ == "__main__":
    main()
