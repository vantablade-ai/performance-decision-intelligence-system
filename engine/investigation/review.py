"""Create a reviewer packet locally. The mapping stays with the study coordinator."""

import argparse
import json
from pathlib import Path
from secrets import SystemRandom, token_hex

from .evaluation import CASES, load_cases
from .history import digest

DIMENSIONS = (
    "plausibility",
    "objective_relevance",
    "alternatives",
    "counterevidence",
    "uncertainty",
    "further_testing",
    "added_value",
    "clarity",
)


def blind(directory):
    data = json.loads((directory / "summary.json").read_text())
    cases = load_cases(True) if data.get("dataset") == "challenge" else CASES
    if data["manifest"] != digest(cases):
        raise ValueError("manifest changed")
    mapping = {}
    cards = []
    failures = []
    for item in data["rows"]:
        case = item["case"]
        key = f"{case}-{item['arm']}-{item['trial']}.json"
        source = json.loads((directory / key).read_text())["run"]
        code = token_hex(6)
        mapping[code] = key
        if not source["report"]:
            failures.append(dict(code=code, state=item["state"]))
            continue
        r = source["report"]
        results = {t["result"]["id"]: t["result"] for t in source["trace"] if "result" in t}
        cards.append(
            dict(
                code=code,
                case=case,
                question=source["request"]["question"],
                objective=source["snapshot"]["objective"],
                facts=[results[k] for k in r["findings"]],
                interpretation={k: v for k, v in r.items() if k not in ("snapshot", "findings")},
                criteria=cases[case - 1]["review"],
                serious_error=None,
                comments="",
                scores=dict.fromkeys(DIMENSIONS),
            )
        )
    SystemRandom().shuffle(cards)
    with (directory / "coordinator-key.json").open("x") as f:
        json.dump(dict(mapping=mapping, failures=failures), f, indent=2)
    with (directory / "review.json").open("x") as f:
        json.dump(cards, f, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    blind(parser.parse_args().directory)
