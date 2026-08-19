#!/usr/bin/env python3
"""Standalone ISO 17442 / ISO 7064 MOD 97-10 validator for LEI values.

Companion to shapes/gleif-lei-checksum-sparql.ttl for SHACL engines that
support only SHACL Core. Validates lexical form and check digits.

Usage:
    python3 lei_checksum.py LEI [LEI ...]        # check literal values
    python3 lei_checksum.py --ttl FILE [FILE...] # check every gleif-L1:LEI in Turtle files

Exit status is non-zero if any value fails. A self-test with known good and
bad vectors runs on every invocation and aborts if the validator itself is
broken.
"""

import re
import sys

LEI_LEXICAL = re.compile(r"^[A-Z0-9]{18}[0-9]{2}$")
LEI_PROPERTY = "https://www.gleif.org/ontology/L1/LEI"


def lei_lexical_ok(value: str) -> bool:
    return bool(LEI_LEXICAL.match(value))


def lei_checksum_ok(value: str) -> bool:
    """ISO 7064 MOD 97-10: map A=10..Z=35, read as decimal, remainder mod 97 == 1."""
    if not lei_lexical_ok(value):
        return False
    return int("".join(str(int(c, 36)) for c in value)) % 97 == 1


def lei_valid(value: str) -> bool:
    return lei_lexical_ok(value) and lei_checksum_ok(value)


# (value, expected_valid, note)
SELF_TEST_VECTORS = [
    ("506700GE1G29325QX363", True, "GLEIF's own LEI"),
    ("7H6GLXDRUGQFU57RNE97", True, "JPMorgan Chase Bank NA"),
    ("5493000MN7XN3BBKCE67", True, "AP Skadesforsikring, correct LEI"),
    ("5493O00MN7XN3BBKCE67", False, "letter O for zero, as filed in the EIOPA register"),
    ("7H6GLXDRUGQFU57R", False, "16-character truncation, as published by the FDIC"),
    ("00000000000000238096", False, "all-zeros prefix, as filed in SEC N-CEN"),
    ("00000000000000000000", False, "checksum 00 is impossible under MOD 97-10"),
    ("506700ge1g29325qx363", False, "lower case is not in the ISO 17442 alphabet"),
]


def self_test() -> None:
    for value, expected, note in SELF_TEST_VECTORS:
        got = lei_valid(value)
        assert got == expected, f"self-test failed on {value} ({note}): got {got}"


def extract_leis_from_ttl(path: str):
    try:
        from rdflib import Graph, URIRef
    except ImportError:
        sys.exit("rdflib is required for --ttl mode: pip install rdflib")
    g = Graph()
    g.parse(path, format="turtle")
    for subj, obj in g.subject_objects(URIRef(LEI_PROPERTY)):
        yield str(subj), str(obj)


def main(argv):
    self_test()
    failures = 0
    if argv and argv[0] == "--ttl":
        for path in argv[1:]:
            for subj, value in extract_leis_from_ttl(path):
                ok = lei_valid(value)
                failures += 0 if ok else 1
                print(f"{'PASS' if ok else 'FAIL'}  {value}  <{subj}>  ({path})")
    elif argv:
        for value in argv:
            ok = lei_valid(value)
            failures += 0 if ok else 1
            detail = "valid" if ok else (
                "malformed (must match ^[A-Z0-9]{18}[0-9]{2}$)"
                if not lei_lexical_ok(value) else "check digits fail ISO 7064 MOD 97-10"
            )
            print(f"{'PASS' if ok else 'FAIL'}  {value}  {detail}")
    else:
        print(__doc__)
        print("Self-test passed.")
        return 0
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
