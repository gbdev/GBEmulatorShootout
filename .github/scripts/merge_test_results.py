"""Merge one test's CI artifacts into a checkout of the published report."""

import json
from pathlib import Path


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(json.dumps(data, indent="  "), encoding="utf-8")


def merge_test_results(artifacts, pages):
    # main.py writes the selected test and the emulator catalog before this step.
    test, = read_json(Path("tests.json"))
    name = test["name"]
    catalog = read_json(Path("emulators.json"))
    emulators_path = pages / "emulators.json"
    published_emulators = read_json(emulators_path)
    new_emulators = {}
    filenames = {spec["file"]: emulator for emulator, spec in catalog.items()}

    for artifact in artifacts.glob("*.json"):
        emulator = filenames[artifact.name]
        incoming = read_json(artifact)
        if set(incoming["tests"]) != {name}:
            raise ValueError(f"{artifact.name} must contain only the selected test {name!r}")

        # The file-level date belongs to the last full suite, if one has run.
        incoming["tests"][name]["date"] = incoming.pop("date")
        destination = pages / artifact.name
        if destination.exists():
            published = read_json(destination)
            published["tests"][name] = incoming["tests"][name]
            write_json(destination, published)
        else:
            write_json(destination, incoming)
        if emulator not in published_emulators:
            new_emulators[emulator] = catalog[emulator]

    if new_emulators:
        published_emulators.update(new_emulators)
        write_json(emulators_path, published_emulators)

    tests_path = pages / "tests.json"
    tests = read_json(tests_path)
    for index, existing in enumerate(tests):
        if existing["name"] == name:
            if existing != test:
                tests[index] = test
                write_json(tests_path, tests)
            break
    else:
        write_json(tests_path, tests + [test])


if __name__ == "__main__":
    merge_test_results(Path("artifacts"), Path("pages"))
