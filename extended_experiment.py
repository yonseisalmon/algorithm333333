import argparse
import csv
import random
import statistics
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter


ROOT = Path(__file__).resolve().parent
TEXT_PATH = ROOT / "war_and_peace.txt"
OUTPUT_ROOT = ROOT / "extended_results"
TRIALS = 3
SEED = 333333
ALGORITHM_COLORS = {
    "Naive": "tab:blue",
    "KMP": "tab:orange",
    "Boyer-Moore": "tab:green",
}
ALGORITHM_NAMES = tuple(ALGORITHM_COLORS)
COMMON_FIELDS = [
    "experiment",
    "condition",
    "pattern",
    "pattern_length",
    "text_length",
    "algorithm",
    "trial",
    "execution_time_ms",
    "character_comparisons",
    "matches",
    "mean_execution_time_ms",
    "execution_time_stddev_ms",
    "min_execution_time_ms",
    "max_execution_time_ms",
    "mean_character_comparisons",
    "character_comparisons_stddev",
    "min_character_comparisons",
    "max_character_comparisons",
    "occurrences_in_source",
    "pattern_length_group",
    "result_type",
]


# Search algorithms mirror main.py, including its body-to-pattern comparison counts.
def naive_search(text, pattern):
    n = len(text)
    m = len(pattern)
    comparisons = 0
    positions = []

    for i in range(n - m + 1):
        j = 0
        while j < m:
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            positions.append(i)
    return positions, comparisons


def compute_lps(pattern):
    m = len(pattern)
    lps = [0] * m
    length = 0
    i = 1
    while i < m:
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
    return lps


def kmp_search(text, pattern):
    n = len(text)
    m = len(pattern)
    lps = compute_lps(pattern)
    i = 0
    j = 0
    comparisons = 0
    positions = []
    while i < n:
        comparisons += 1
        if text[i] == pattern[j]:
            i += 1
            j += 1
            if j == m:
                positions.append(i - j)
                j = lps[j - 1]
        elif j != 0:
            j = lps[j - 1]
        else:
            i += 1
    return positions, comparisons


def compute_good_suffix(pattern):
    m = len(pattern)
    shift = [0] * (m + 1)
    border = [0] * (m + 1)
    i = m
    j = m + 1
    border[i] = j
    while i > 0:
        while j <= m and pattern[i - 1] != pattern[j - 1]:
            if shift[j] == 0:
                shift[j] = j - i
            j = border[j]
        i -= 1
        j -= 1
        border[i] = j
    j = border[0]
    for i in range(m + 1):
        if shift[i] == 0:
            shift[i] = j
        if i == j:
            j = border[j]
    return shift


def boyer_moore_variant(text, pattern, mode, collect_moves=False):
    n = len(text)
    m = len(pattern)
    bad_char = None
    good_suffix = None
    if mode != "Good Suffix only":
        bad_char = {character: index for index, character in enumerate(pattern)}
    if mode != "Bad Character only":
        good_suffix = compute_good_suffix(pattern)
    positions = []
    comparisons = 0
    shift_counts = Counter() if collect_moves else None
    bad_larger = 0
    good_larger = 0
    equal_shifts = 0
    s = 0

    while s <= n - m:
        j = m - 1
        while j >= 0:
            comparisons += 1
            if pattern[j] != text[s + j]:
                break
            j -= 1

        if j < 0:
            positions.append(s)
            # A one-character shift for Bad Character only preserves overlaps.
            shift = 1 if mode == "Bad Character only" else good_suffix[0]
        else:
            if mode == "Bad Character only":
                shift = max(1, j - bad_char.get(text[s + j], -1))
            elif mode == "Good Suffix only":
                shift = max(1, good_suffix[j + 1])
            else:
                bad_shift = max(1, j - bad_char.get(text[s + j], -1))
                good_shift = max(1, good_suffix[j + 1])
                shift = max(bad_shift, good_shift)
                if collect_moves:
                    if bad_shift > good_shift:
                        bad_larger += 1
                    elif good_shift > bad_shift:
                        good_larger += 1
                    else:
                        equal_shifts += 1

        if collect_moves:
            shift_counts[shift] += 1
        s += shift

    if not collect_moves:
        return positions, comparisons, None

    metrics = {
        "shift_counts": shift_counts,
        "bad_character_larger": bad_larger,
        "good_suffix_larger": good_larger,
        "equal_rule_shifts": equal_shifts,
        "total_shifts": sum(shift_counts.values()),
        "total_shift_distance": sum(
            distance * count for distance, count in shift_counts.items()
        ),
    }
    return positions, comparisons, metrics


def boyer_moore_search(text, pattern):
    positions, comparisons, _ = boyer_moore_variant(
        text, pattern, "Both rules"
    )
    return positions, comparisons


def expected_positions(text, pattern):
    positions = []
    start = 0
    while True:
        index = text.find(pattern, start)
        if index < 0:
            return positions
        positions.append(index)
        start = index + 1


def stats(values):
    return {
        "mean": statistics.mean(values),
        "stddev": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
    }


def measure_condition(
    experiment,
    condition,
    text,
    pattern,
    algorithms,
    rng,
    occurrences_in_source="",
    pattern_length_group="",
):
    expected = expected_positions(text, pattern)
    raw_rows = []
    collected = {name: {"times": [], "comparisons": []} for name in algorithms}

    for trial in range(1, TRIALS + 1):
        order = list(algorithms.items())
        rng.shuffle(order)
        for name, search in order:
            start = time.perf_counter()
            positions, comparisons = search(text, pattern)
            elapsed_ms = (time.perf_counter() - start) * 1000
            if positions != expected:
                raise AssertionError(
                    f"{experiment} {condition}: {name} differs from str.find()"
                )
            collected[name]["times"].append(elapsed_ms)
            collected[name]["comparisons"].append(comparisons)
            raw_rows.append({
                "experiment": experiment,
                "condition": condition,
                "pattern": pattern,
                "pattern_length": len(pattern),
                "text_length": len(text),
                "algorithm": name,
                "trial": trial,
                "execution_time_ms": elapsed_ms,
                "character_comparisons": comparisons,
                "matches": len(positions),
                "occurrences_in_source": occurrences_in_source,
                "pattern_length_group": pattern_length_group,
            })

    summary_rows = []
    for name in algorithms:
        timings = stats(collected[name]["times"])
        comparisons = stats(collected[name]["comparisons"])
        summary_rows.append({
            "experiment": experiment,
            "condition": condition,
            "pattern": pattern,
            "pattern_length": len(pattern),
            "text_length": len(text),
            "algorithm": name,
            "trial": "average",
            "matches": len(expected),
            "mean_execution_time_ms": timings["mean"],
            "execution_time_stddev_ms": timings["stddev"],
            "min_execution_time_ms": timings["min"],
            "max_execution_time_ms": timings["max"],
            "mean_character_comparisons": comparisons["mean"],
            "character_comparisons_stddev": comparisons["stddev"],
            "min_character_comparisons": comparisons["min"],
            "max_character_comparisons": comparisons["max"],
            "occurrences_in_source": occurrences_in_source,
            "pattern_length_group": pattern_length_group,
            "result_type": "pattern_average",
        })
    return raw_rows, summary_rows


def write_csv(path, rows):
    fields = COMMON_FIELDS + [
        "source_corpus",
        "source_occurrences",
        "movement_distance",
        "movement_count",
        "movement_ratio",
        "pattern_shifts",
        "mean_movement_distance",
        "bad_character_larger",
        "good_suffix_larger",
        "equal_rule_shifts",
        "bad_character_larger_ratio",
        "good_suffix_larger_ratio",
        "equal_rule_shifts_ratio",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def create_run_directory():
    OUTPUT_ROOT.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = 1
    while True:
        candidate = OUTPUT_ROOT / f"run_{stamp}_{suffix:02d}"
        try:
            candidate.mkdir()
            return candidate
        except FileExistsError:
            suffix += 1


def set_plain_axis(axis, which):
    formatter = ScalarFormatter(useOffset=False)
    formatter.set_scientific(False)
    getattr(axis, f"{which}axis").set_major_formatter(formatter)


def save_line_chart(path, x_values, series, title, xlabel, ylabel, time_chart=False):
    figure, axis = plt.subplots(figsize=(10, 6))
    for name, values in series.items():
        means, deviations = values
        kwargs = {"color": ALGORITHM_COLORS.get(name, None), "marker": "o", "label": name}
        if time_chart:
            axis.errorbar(
                x_values,
                means,
                yerr=deviations,
                capsize=4,
                linewidth=1.8,
                **kwargs,
            )
        else:
            axis.plot(x_values, means, linewidth=1.8, **kwargs)
    axis.set_title(title)
    axis.set_xlabel(xlabel)
    axis.set_ylabel(ylabel)
    if all(isinstance(value, (int, float)) for value in x_values):
        set_plain_axis(axis, "x")
    set_plain_axis(axis, "y")
    axis.legend()
    axis.grid(True, alpha=0.25)
    figure.tight_layout()
    figure.savefig(path, dpi=300)
    plt.close(figure)


def save_grouped_bars(path, labels, series, title, ylabel, time_chart=False, colors=None):
    figure, axis = plt.subplots(figsize=(11, 6))
    width = 0.8 / len(series)
    x_positions = list(range(len(labels)))
    for index, (name, values) in enumerate(series.items()):
        means, deviations = values
        offsets = [x + (index - (len(series) - 1) / 2) * width for x in x_positions]
        axis.bar(
            offsets,
            means,
            width,
            label=name,
            color=(colors or {}).get(name, ALGORITHM_COLORS.get(name)),
            yerr=deviations if time_chart else None,
            capsize=3 if time_chart else None,
        )
    axis.set_xticks(x_positions, labels)
    axis.set_ylabel(ylabel)
    axis.set_title(title)
    set_plain_axis(axis, "y")
    axis.legend()
    axis.grid(True, axis="y", alpha=0.25)
    figure.tight_layout()
    figure.savefig(path, dpi=300)
    plt.close(figure)


def append_progress(experiment, completed, total):
    percentage = completed * 100 / total if total else 100
    print(f"Experiment {experiment}/6 progress: {completed}/{total} ({percentage:.1f}%)", flush=True)


def run_experiment_2(text, output):
    print("\nExperiment 2/6: pattern length", flush=True)
    rng = random.Random(SEED + 2)
    lengths = [1, 3, 6, 12, 24, 48, 96]
    patterns_by_length = {}
    raw_rows = []
    summary_rows = []
    for length in lengths:
        candidates = set()
        while len(candidates) < 5:
            start = rng.randrange(0, len(text) - length + 1)
            candidates.add(text[start:start + length])
        selected = sorted(candidates)
        patterns_by_length[length] = selected
        length_trials = []
        for pattern_index, pattern in enumerate(selected, start=1):
            occurrence_count = len(expected_positions(text, pattern))
            raw, summaries = measure_condition(
                2,
                f"length_{length}_pattern_{pattern_index}",
                text,
                pattern,
                {
                    "Naive": naive_search,
                    "KMP": kmp_search,
                    "Boyer-Moore": boyer_moore_search,
                },
                rng,
                occurrences_in_source=occurrence_count,
                pattern_length_group=length,
            )
            raw_rows.extend(raw)
            length_trials.extend(raw)
            summary_rows.extend(summaries)
        for name in ALGORITHM_NAMES:
            measurements = [
                row for row in length_trials if row["algorithm"] == name
            ]
            timing_stats = stats(
                [row["execution_time_ms"] for row in measurements]
            )
            comparison_stats = stats(
                [row["character_comparisons"] for row in measurements]
            )
            summary_rows.append({
                "experiment": 2,
                "condition": f"length_{length}_five_pattern_average",
                "pattern": " | ".join(selected),
                "pattern_length": length,
                "text_length": len(text),
                "algorithm": name,
                "trial": "average",
                "matches": "",
                "mean_execution_time_ms": timing_stats["mean"],
                "execution_time_stddev_ms": timing_stats["stddev"],
                "min_execution_time_ms": timing_stats["min"],
                "max_execution_time_ms": timing_stats["max"],
                "mean_character_comparisons": comparison_stats["mean"],
                "character_comparisons_stddev": comparison_stats["stddev"],
                "min_character_comparisons": comparison_stats["min"],
                "max_character_comparisons": comparison_stats["max"],
                "occurrences_in_source": "per pattern in trials CSV",
                "pattern_length_group": length,
                "result_type": "five_pattern_average",
            })
        append_progress(2, len(patterns_by_length), len(lengths))

    write_csv(output / "experiment_2_trials.csv", raw_rows)
    write_csv(output / "experiment_2_summary.csv", summary_rows)
    length_summaries = [
        row for row in summary_rows if row["result_type"] == "five_pattern_average"
    ]
    for metric, ylabel, filename, time_chart in [
        ("mean_execution_time_ms", "Mean execution time (ms)", "experiment_2_time.png", True),
        ("mean_character_comparisons", "Mean character comparisons", "experiment_2_comparisons.png", False),
    ]:
        series = {}
        for name in ALGORITHM_NAMES:
            matching = sorted(
                (row for row in length_summaries if row["algorithm"] == name),
                key=lambda row: row["pattern_length"],
            )
            series[name] = (
                [row[metric] for row in matching],
                [row["execution_time_stddev_ms"] for row in matching]
                if time_chart else [0] * len(matching),
            )
        save_line_chart(
            output / filename,
            lengths,
            series,
            f"Experiment 2: {ylabel} by pattern length",
            "Pattern length (characters)",
            ylabel,
            time_chart,
        )
    print("Selected patterns:", patterns_by_length, flush=True)


def run_experiment_3(output):
    print("\nExperiment 3/6: repeated text", flush=True)
    cases = [
        ("a_x_abcdef", "a" * 1_000_000, "abcdef"),
        ("a_x_aaaaab", "a" * 1_000_000, "aaaaab"),
        ("a_x_aaaaaa", "a" * 1_000_000, "aaaaaa"),
        ("ab_x_ababac", "ab" * 500_000, "ababac"),
        ("ab_x_ababab", "ab" * 500_000, "ababab"),
    ]
    rng = random.Random(SEED + 3)
    raw_rows = []
    summary_rows = []
    for index, (condition, text, pattern) in enumerate(cases, start=1):
        raw, summaries = measure_condition(
            3,
            condition,
            text,
            pattern,
            {
                "Naive": naive_search,
                "KMP": kmp_search,
                "Boyer-Moore": boyer_moore_search,
            },
            rng,
        )
        raw_rows.extend(raw)
        summary_rows.extend(summaries)
        append_progress(3, index, len(cases))
    write_csv(output / "experiment_3_trials.csv", raw_rows)
    write_csv(output / "experiment_3_summary.csv", summary_rows)
    conditions = [case[0] for case in cases]
    for metric, ylabel, filename, timed in [
        ("mean_execution_time_ms", "Mean execution time (ms)", "experiment_3_time.png", True),
        ("mean_character_comparisons", "Mean character comparisons", "experiment_3_comparisons.png", False),
    ]:
        series = {}
        for name in ALGORITHM_NAMES:
            rows = [row for row in summary_rows if row["algorithm"] == name]
            series[name] = (
                [next(row[metric] for row in rows if row["condition"] == condition) for condition in conditions],
                [next(row["execution_time_stddev_ms"] for row in rows if row["condition"] == condition) for condition in conditions]
                if timed else [0] * len(conditions),
            )
        save_grouped_bars(
            output / filename,
            conditions,
            series,
            f"Experiment 3: {ylabel}",
            ylabel,
            timed,
        )


def run_experiment_4(text, output):
    print("\nExperiment 4/6: changed character position", flush=True)
    cases = [
        ("Original", "battle"),
        ("Position 1", "xattle"),
        ("Position 2", "bxttle"),
        ("Position 3", "baxtle"),
        ("Position 4", "batxle"),
        ("Position 5", "battxe"),
        ("Position 6", "battlx"),
    ]
    corpora = [
        ("book", text),
        ("repeated_battle", "battle" * 100_000),
    ]
    rng = random.Random(SEED + 4)
    raw_rows = []
    summary_rows = []
    total = len(cases) * len(corpora)
    completed = 0
    for corpus, corpus_text in corpora:
        for condition, pattern in cases:
            count = len(expected_positions(corpus_text, pattern))
            raw, summaries = measure_condition(
                4,
                f"{corpus}_{condition.lower().replace(' ', '_')}",
                corpus_text,
                pattern,
                {
                    "Naive": naive_search,
                    "KMP": kmp_search,
                    "Boyer-Moore": boyer_moore_search,
                },
                rng,
                occurrences_in_source=count,
            )
            for row in raw + summaries:
                row["source_corpus"] = corpus
            raw_rows.extend(raw)
            summary_rows.extend(summaries)
            completed += 1
            append_progress(4, completed, total)
    write_csv(output / "experiment_4_trials.csv", raw_rows)
    write_csv(output / "experiment_4_summary.csv", summary_rows)
    for corpus, _ in corpora:
        corpus_rows = [row for row in summary_rows if row.get("source_corpus") == corpus]
        labels = [condition for condition, _ in cases]
        for metric, ylabel, filename, timed in [
            ("mean_execution_time_ms", "Mean execution time (ms)", f"experiment_4_{corpus}_time.png", True),
            ("mean_character_comparisons", "Mean character comparisons", f"experiment_4_{corpus}_comparisons.png", False),
        ]:
            series = {}
            for name in ALGORITHM_NAMES:
                rows = [row for row in corpus_rows if row["algorithm"] == name]
                ordered = [
                    next(row for row in rows if row["condition"] == f"{corpus}_{condition.lower().replace(' ', '_')}")
                    for condition, _ in cases
                ]
                series[name] = (
                    [row[metric] for row in ordered],
                    [row["execution_time_stddev_ms"] for row in ordered]
                    if timed else [0] * len(ordered),
                )
            save_line_chart(
                output / filename,
                labels,
                series,
                f"Experiment 4: {corpus} - {ylabel}",
                "Changed character position",
                ylabel,
                timed,
            )


def run_experiment_5(text, output):
    print("\nExperiment 5/6: text size", flush=True)
    percentages = [1, 5, 10, 25, 50, 75, 100]
    patterns = [("Existing", "battle"), ("Non-existing", "zxqvjk")]
    rng = random.Random(SEED + 5)
    raw_rows = []
    summary_rows = []
    total = len(percentages) * len(patterns)
    completed = 0
    for percentage in percentages:
        text_length = len(text) * percentage // 100
        sample = text[:text_length]
        for case, pattern in patterns:
            count = len(expected_positions(sample, pattern))
            raw, summaries = measure_condition(
                5,
                f"{percentage}%_{case.lower()}",
                sample,
                pattern,
                {
                    "Naive": naive_search,
                    "KMP": kmp_search,
                    "Boyer-Moore": boyer_moore_search,
                },
                rng,
                occurrences_in_source=count,
            )
            raw_rows.extend(raw)
            summary_rows.extend(summaries)
            completed += 1
            append_progress(5, completed, total)
    write_csv(output / "experiment_5_trials.csv", raw_rows)
    write_csv(output / "experiment_5_summary.csv", summary_rows)
    for case, pattern in patterns:
        rows_for_case = [
            row for row in summary_rows
            if row["pattern"] == pattern
        ]
        x_values = sorted({row["text_length"] for row in rows_for_case})
        for metric, ylabel, filename, timed in [
            ("mean_execution_time_ms", "Mean execution time (ms)", f"experiment_5_{case.lower()}_time.png", True),
            ("mean_character_comparisons", "Mean character comparisons", f"experiment_5_{case.lower()}_comparisons.png", False),
        ]:
            series = {}
            for name in ALGORITHM_NAMES:
                ordered = sorted(
                    (row for row in rows_for_case if row["algorithm"] == name),
                    key=lambda row: row["text_length"],
                )
                series[name] = (
                    [row[metric] for row in ordered],
                    [row["execution_time_stddev_ms"] for row in ordered]
                    if timed else [0] * len(ordered),
                )
            save_line_chart(
                output / filename,
                x_values,
                series,
                f"Experiment 5: {case} pattern '{pattern}' - {ylabel}",
                "Text length (characters)",
                ylabel,
                timed,
            )


def run_movement_analysis(text, pattern, condition):
    records = []
    summary = []
    for mode in ("Bad Character only", "Good Suffix only", "Both rules"):
        trial_metrics = []
        expected = expected_positions(text, pattern)
        for trial in range(1, TRIALS + 1):
            positions, comparisons, metrics = boyer_moore_variant(
                text, pattern, mode, collect_moves=True
            )
            if positions != expected:
                raise AssertionError(f"Experiment 6 {mode} differs from str.find()")
            trial_metrics.append(metrics)
            records.append({
                "experiment": 6,
                "condition": condition,
                "pattern": pattern,
                "pattern_length": len(pattern),
                "text_length": len(text),
                "algorithm": mode,
                "trial": trial,
                "character_comparisons": comparisons,
                "matches": len(positions),
                "pattern_shifts": metrics["total_shifts"],
                "mean_movement_distance": (
                    metrics["total_shift_distance"] / metrics["total_shifts"]
                    if metrics["total_shifts"] else 0
                ),
                "bad_character_larger": metrics["bad_character_larger"],
                "good_suffix_larger": metrics["good_suffix_larger"],
                "equal_rule_shifts": metrics["equal_rule_shifts"],
            })
            for distance in range(1, len(pattern) + 1):
                count = metrics["shift_counts"][distance]
                records.append({
                    "experiment": 6,
                    "condition": condition,
                    "pattern": pattern,
                    "pattern_length": len(pattern),
                    "text_length": len(text),
                    "algorithm": mode,
                    "trial": trial,
                    "movement_distance": distance,
                    "movement_count": count,
                    "movement_ratio": (
                        count / metrics["total_shifts"] if metrics["total_shifts"] else 0
                    ),
                    "matches": len(positions),
                })
        combined = Counter()
        for metrics in trial_metrics:
            combined.update(metrics["shift_counts"])
        total_shifts = sum(combined.values())
        summary.append({
            "experiment": 6,
            "condition": condition,
            "pattern": pattern,
            "pattern_length": len(pattern),
            "text_length": len(text),
            "algorithm": mode,
            "trial": "average",
            "matches": len(expected),
            "pattern_shifts": total_shifts / TRIALS,
            "mean_movement_distance": (
                sum(distance * count for distance, count in combined.items()) / total_shifts
                if total_shifts else 0
            ),
            "bad_character_larger": statistics.mean(
                metric["bad_character_larger"] for metric in trial_metrics
            ),
            "good_suffix_larger": statistics.mean(
                metric["good_suffix_larger"] for metric in trial_metrics
            ),
            "equal_rule_shifts": statistics.mean(
                metric["equal_rule_shifts"] for metric in trial_metrics
            ),
        })
        for distance in range(1, len(pattern) + 1):
            count = combined[distance]
            summary.append({
                "experiment": 6,
                "condition": condition,
                "pattern": pattern,
                "pattern_length": len(pattern),
                "text_length": len(text),
                "algorithm": mode,
                "trial": "average",
                "movement_distance": distance,
                "movement_count": count / TRIALS,
                "movement_ratio": count / total_shifts if total_shifts else 0,
                "matches": len(expected),
            })

    both_rows = [
        row for row in records
        if row["algorithm"] == "Both rules" and "bad_character_larger" in row
    ]
    contribution_totals = {
        key: sum(row[key] for row in both_rows)
        for key in ("bad_character_larger", "good_suffix_larger", "equal_rule_shifts")
    }
    return records, summary, contribution_totals


def run_experiment_6(text, output):
    print("\nExperiment 6/6: Boyer-Moore rules", flush=True)
    patterns = [("Existing", "battle"), ("Non-existing", "zxqvjk")]
    algorithms = {
        "Bad Character only": lambda body, pattern: boyer_moore_variant(
            body, pattern, "Bad Character only"
        )[:2],
        "Good Suffix only": lambda body, pattern: boyer_moore_variant(
            body, pattern, "Good Suffix only"
        )[:2],
        "Both rules": boyer_moore_search,
    }
    rng = random.Random(SEED + 6)
    raw_rows = []
    summary_rows = []
    movement_trials = []
    movement_summaries = []
    contributions = []
    for index, (case, pattern) in enumerate(patterns, start=1):
        raw, summaries = measure_condition(
            6, case, text, pattern, algorithms, rng,
            occurrences_in_source=len(expected_positions(text, pattern)),
        )
        raw_rows.extend(raw)
        summary_rows.extend(summaries)
        movement_raw, movement_summary, contribution = run_movement_analysis(
            text, pattern, case
        )
        movement_trials.extend(movement_raw)
        movement_summaries.extend(movement_summary)
        contributions.append({
            "experiment": 6,
            "condition": case,
            "pattern": pattern,
            "pattern_length": len(pattern),
            "text_length": len(text),
            **contribution,
        })
        append_progress(6, index, len(patterns))
    write_csv(output / "experiment_6_trials.csv", raw_rows)
    write_csv(output / "experiment_6_summary.csv", summary_rows)
    write_csv(output / "experiment_6_movement_trials.csv", movement_trials)
    write_csv(output / "experiment_6_movement_summary.csv", movement_summaries)
    write_csv(output / "experiment_6_rule_contributions.csv", contributions)

    labels = [f"{case}\n{pattern}" for case, pattern in patterns]
    colors = {
        "Bad Character only": "#66a61e",
        "Good Suffix only": "#1b9e77",
        "Both rules": "tab:green",
    }
    for metric, ylabel, filename, timed in [
        ("mean_execution_time_ms", "Mean execution time (ms)", "experiment_6_time.png", True),
        ("mean_character_comparisons", "Mean character comparisons", "experiment_6_comparisons.png", False),
    ]:
        series = {}
        for name in algorithms:
            rows = [row for row in summary_rows if row["algorithm"] == name]
            series[name] = (
                [next(row[metric] for row in rows if row["condition"] == case) for case, _ in patterns],
                [next(row["execution_time_stddev_ms"] for row in rows if row["condition"] == case) for case, _ in patterns]
                if timed else [0] * len(patterns),
            )
        save_grouped_bars(
            output / filename, labels, series,
            f"Experiment 6: {ylabel}", ylabel, timed, colors,
        )

    for case, pattern in patterns:
        rows = [
            row for row in movement_summaries
            if row["condition"] == case and "movement_distance" in row
        ]
        labels_by_distance = list(range(1, len(pattern) + 1))
        series = {}
        for name in algorithms:
            mode_rows = [row for row in rows if row["algorithm"] == name]
            series[name] = (
                [
                    next(row["movement_ratio"] for row in mode_rows if row["movement_distance"] == distance)
                    for distance in labels_by_distance
                ],
                [0] * len(labels_by_distance),
            )
        save_grouped_bars(
            output / f"experiment_6_{case.lower()}_movement_ratios.png",
            [str(value) for value in labels_by_distance],
            series,
            f"Experiment 6: {case} - movement distance ratios",
            "Share of shifts",
            colors=colors,
        )

    contribution_labels = ["Bad Character larger", "Good Suffix larger", "Equal"]
    contribution_series = {}
    for case, pattern in patterns:
        row = next(item for item in contributions if item["condition"] == case)
        counts = [
            row["bad_character_larger"],
            row["good_suffix_larger"],
            row["equal_rule_shifts"],
        ]
        total = sum(counts)
        contribution_series[f"{case} ({pattern})"] = (
            [count / total if total else 0 for count in counts],
            [0, 0, 0],
        )
    save_grouped_bars(
        output / "experiment_6_rule_contributions.png",
        contribution_labels,
        contribution_series,
        "Experiment 6: Which rule proposed the larger mismatch shift?",
        "Share of mismatches",
        colors={"Existing (battle)": "tab:blue", "Non-existing (zxqvjk)": "tab:orange"},
    )


def main():
    parser = argparse.ArgumentParser(
        description="Run reproducible supplementary string-search experiments."
    )
    parser.add_argument(
        "--experiment",
        choices=("all", "2", "3", "4", "5", "6"),
        default="all",
        help="Choose one supplementary experiment or run all (default: all).",
    )
    args = parser.parse_args()
    if not TEXT_PATH.is_file():
        raise FileNotFoundError(f"Text corpus not found: {TEXT_PATH}")
    text = TEXT_PATH.read_text(encoding="utf-8-sig")
    output = create_run_directory()
    print(f"Results directory: {output}", flush=True)

    selected = {
        "2": lambda: run_experiment_2(text, output),
        "3": lambda: run_experiment_3(output),
        "4": lambda: run_experiment_4(text, output),
        "5": lambda: run_experiment_5(text, output),
        "6": lambda: run_experiment_6(text, output),
    }
    experiments = list(selected) if args.experiment == "all" else [args.experiment]
    for experiment in experiments:
        selected[experiment]()
    print(f"\nExperiments completed. Results saved in: {output}", flush=True)


if __name__ == "__main__":
    main()