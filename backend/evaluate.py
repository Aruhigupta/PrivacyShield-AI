"""Evaluate default General detection on the fixed, synthetic prompt set."""
import argparse
import json
import platform
import re
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter

from app.analyzer import PrivacyAnalyzer
from app.anonymize import restore, sanitize
from app.schemas import AnalyzeInput, SanitizeInput
from app.sessions import Session

DEFAULT_DATASET = Path(__file__).parent / "tests" / "evaluation.json"


def expected_spans(item: dict) -> set[tuple[str, int, int]]:
    found = set()
    for label in item["labels"]:
        matches = list(re.finditer(re.escape(label["value"]), item["text"]))
        span = matches[label.get("occurrence", 0)].span()
        found.add((label["entity"], *span))
    return found


def latency(values):
    results = sorted(values)
    return f"{median(results):.2f} ms median / {results[(95 * len(results) + 99) // 100 - 1]:.2f} ms p95"


def evaluate(dataset=DEFAULT_DATASET, *, held_out=False):
    cases = json.loads(dataset.read_text(encoding="utf-8"))
    started = perf_counter()
    analyzer = PrivacyAnalyzer()
    load_time = (perf_counter() - started) * 1000
    analyzer.analyze(AnalyzeInput(text="Warm-up prompt."))
    tp = fp = fn = exact = restored_cases = clean = 0
    analysis_times = []
    full_times = []
    errors = []
    for case in cases:
        text = case["text"]
        started = perf_counter()
        profile = case.get("profile", "general")
        detected = analyzer.analyze(AnalyzeInput(text=text, profile=profile)).detections
        analysis_times.append((perf_counter() - started) * 1000)
        truth = expected_spans(case)
        predicted = {(item.entity, item.start, item.end) for item in detected}
        missing, extra = truth - predicted, predicted - truth
        tp += len(predicted & truth)
        fp += len(extra)
        fn += len(missing)
        if missing or extra:
            def show(spans):
                if not spans:
                    return "—"
                values = []
                for entity, start, end in sorted(spans):
                    value = text[start:end].replace("\n", " ↵ ").replace("|", r"\|")
                    values.append(f"`{entity}: {value}`")
                return ", ".join(values)
            errors.append(f"| {case['id']} | {show(extra)} | {show(missing)} |")

        if detected:
            restored_cases += 1
            session = Session()
            sanitized = sanitize(SanitizeInput(text=text, profile=profile, reviews=detected), session)
            restored = restore(sanitized.text, session)
            exact += restored.text == text and restored.restored == len(detected) and not restored.warnings
            clean += all(item.value not in sanitized.text for item in detected)
        full_times.append((perf_counter() - started) * 1000)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    protocol = (
        "Labels and prompts were written after detector changes were frozen. No recognizer was tuned on this set."
        if held_out else
        "The dataset was used during development and is a regression benchmark."
    )
    return "\n".join([
        "# Synthetic evaluation",
        "",
        f"Executed on {platform.system()} {platform.release()} ({platform.machine()}), Python {platform.python_version()}, "
        f"Presidio Analyzer {version('presidio-analyzer')}, spaCy {version('spacy')} and en_core_web_sm {version('en-core-web-sm')}.",
        "",
        f"The fixed dataset has **{len(cases)} fictional prompts** and **{tp + fn} labeled occurrences**. "
        "Cases use their declared profiles or General at 0.40 confidence. Counts are micro-averaged on exact entity type and span. "
        "Every predicted occurrence is compared with the authored labels, including extra predictions on negative prompts. " + protocol,
        "",
        "| Metric | Measured result |",
        "| --- | --- |",
        f"| True positives | {tp} |",
        f"| False positives | {fp} |",
        f"| False negatives | {fn} |",
        f"| Precision | {precision:.2%} |",
        f"| Recall | {recall:.2%} |",
        f"| F1 | {f1:.2%} |",
        f"| Exact round-trip prompts with detections | {exact}/{restored_cases} ({exact / restored_cases:.2%}) |",
        f"| Prompts with every selected value absent after sanitization | {clean}/{restored_cases} ({clean / restored_cases:.2%}) |",
        f"| Scan latency after warm-up | {latency(analysis_times)} |",
        f"| Scan, sanitize and restore latency | {latency(full_times)} |",
        f"| Cold analyzer construction | {load_time:.0f} ms |",
        "",
        "Round-trip compares the full restored prompt with the original and verifies the count and warnings. It measures unchanged tokens. AI replies that modify or omit tokens cannot be reconstructed exactly. "
        "Timings measure application functions on one local machine and exclude browser transport. Synthetic scores do not estimate accuracy on real documents.",
        "",
        "## Exact-span disagreements",
        "",
        "| Prompt | False positives | False negatives |",
        "| --- | --- | --- |",
        *errors,
        "",
        "Run from the project root with " + (
            "`.\\.venv\\Scripts\\python.exe -X utf8 backend\\evaluate.py --dataset backend\\tests\\evaluation_holdout.json --held-out`."
            if held_out else "`.\\.venv\\Scripts\\python.exe -X utf8 backend\\evaluate.py`."
        ),
        "",
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="Read cases from this labeled JSON file.")
    parser.add_argument("--held-out", action="store_true", help="Describe a dataset that was kept separate from tuning.")
    parser.add_argument("--output", type=Path, help="Write the Markdown report to this file.")
    arguments = parser.parse_args()
    report = evaluate(arguments.dataset, held_out=arguments.held_out)
    if arguments.output:
        arguments.output.write_text(report, encoding="utf-8")
    else:
        print(report)

