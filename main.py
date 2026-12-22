"""Offline comparison of proposed metric contracts and dashboard expectations."""

import argparse
import json
import sys
from pathlib import Path

FIELDS = ("unit", "grain", "aggregation")


def obj(value, keys, name):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{name}: expected fields {', '.join(sorted(keys))}")
    return value


def nonblank(value, name):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{name}: expected nonblank trimmed string")
    return value


def rows(value, name):
    if not isinstance(value, list):
        raise ValueError(f"{name}: expected array")
    return value


def contract(value, name):
    obj(value, FIELDS, name)
    return {field: nonblank(value[field], f"{name}.{field}") for field in FIELDS}


def receipt(data):
    obj(data, ("proposal_revision", "metrics", "expected_consumers", "requirements"), "input")
    revision = nonblank(data["proposal_revision"], "proposal_revision")
    metrics = {}
    for row in rows(data["metrics"], "metrics"):
        obj(row, ("metric", "contract"), "metric")
        key = nonblank(row["metric"], "metric")
        if key in metrics:
            raise ValueError(f"duplicate metric: {key}")
        metrics[key] = contract(row["contract"], key)
    expected = set()
    for consumer in rows(data["expected_consumers"], "expected_consumers"):
        consumer = nonblank(consumer, "consumer")
        if consumer in expected:
            raise ValueError(f"duplicate expected consumer: {consumer}")
        expected.add(consumer)
    if not expected:
        raise ValueError("expected_consumers must be nonempty")

    seen = set()
    checked_consumers = set()
    results = []
    for row in rows(data["requirements"], "requirements"):
        obj(row, ("consumer", "metric", "contract"), "requirement")
        consumer = nonblank(row["consumer"], "consumer")
        metric = nonblank(row["metric"], "metric")
        required = contract(row["contract"], "required contract")
        if consumer not in expected:
            raise ValueError(f"unexpected consumer: {consumer}")
        key = (consumer, metric)
        if key in seen:
            raise ValueError(f"duplicate requirement: {consumer}/{metric}")
        seen.add(key)
        checked_consumers.add(consumer)
        proposed = metrics.get(metric)
        differences = (
            [{"field": field, "required": required[field], "proposed": proposed[field]}
             for field in FIELDS if required[field] != proposed[field]]
            if proposed is not None else []
        )
        status = "missing_metric" if proposed is None else "incompatible" if differences else "compatible"
        results.append({"consumer": consumer, "metric": metric, "status": status,
                        "differences": differences})
    for consumer in sorted(expected - checked_consumers):
        results.append({"consumer": consumer, "metric": None,
                        "status": "missing_requirements", "differences": []})
    results.sort(key=lambda row: (row["consumer"], row["metric"] or ""))
    counts = {status: sum(row["status"] == status for row in results)
              for status in ("compatible", "incompatible", "missing_metric", "missing_requirements")}
    impacted = sorted({row["consumer"] for row in results if row["status"] != "compatible"})
    return {
        "proposal_revision": revision,
        "decision": "HOLD" if impacted else "PASS",
        "counts": counts,
        "consumer_coverage": {"declared": len(expected), "with_requirements": len(checked_consumers)},
        "impacted_consumers": impacted,
        "results": results,
    }


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_keys)
        report = receipt(data)
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        print(json.dumps({"error": str(error)}, sort_keys=True))
        return 2
    print(json.dumps(report, sort_keys=True, indent=2))
    return int(report["decision"] == "HOLD")


if __name__ == "__main__":
    sys.exit(main())
