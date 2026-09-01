# SPDX-License-Identifier: Apache-2.0
"""Plot the reputation sweep results.

Example::

    uv run --extra harness python examples/reputation-evidence-sweep/plot_results.py
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from sweep import MALICIOUS_COUNT, predicted_detection

HERE = Path(__file__).parent
RESULTS_PATH = HERE / "results.csv"
OUTPUT_PATH = HERE / "detection_curve.png"
OBSERVED_COLOR = "#1769aa"
MODEL_COLOR = "#526174"


def _load_results(path: Path) -> tuple[list[int], list[float], list[float]]:
    by_round: dict[int, list[int]] = defaultdict(list)
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            by_round[int(row["rounds"])].append(int(row["detected"]))

    if not by_round:
        raise ValueError(f"no results found in {path}")

    rounds = sorted(by_round)
    mean_detected = [sum(by_round[level]) / len(by_round[level]) for level in rounds]
    all_detected = [
        sum(value == MALICIOUS_COUNT for value in by_round[level]) / len(by_round[level])
        for level in rounds
    ]
    return rounds, mean_detected, all_detected


def _style_axis(axis: Axes, rounds: list[int]) -> None:
    labels = [
        f"{level}\nDefault" if level == 5 else f"{level}\nChanged" if level == 15 else str(level)
        for level in rounds
    ]
    axis.set_facecolor("#fbfdff")
    axis.grid(axis="y", color="#dbe3ec", linewidth=0.8)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color("#94a3b8")
    axis.set_xticks(rounds, labels)
    axis.set_xlabel("Rounds")


def _plot_series(
    axis: Axes,
    rounds: list[int],
    observed: list[float],
    model: list[float],
) -> None:
    axis.plot(rounds, observed, color=OBSERVED_COLOR, marker="o", linewidth=2.4, label="Observed")
    axis.plot(
        rounds,
        model,
        color=MODEL_COLOR,
        marker="s",
        markersize=4.5,
        linewidth=1.8,
        linestyle="--",
        label="Model",
    )

    for level, fill in ((5, "white"), (15, OBSERVED_COLOR)):
        index = rounds.index(level)
        value = observed[index]
        axis.scatter(
            [level],
            [value],
            s=70,
            facecolor=fill,
            edgecolor=OBSERVED_COLOR,
            linewidth=2.2,
            zorder=5,
        )


def main() -> None:
    """Generate detection_curve.png from results.csv.

    Example::

        main()
    """
    rounds, mean_detected, all_detected = _load_results(RESULTS_PATH)
    model_mean = [predicted_detection(level)[0] * MALICIOUS_COUNT for level in rounds]
    model_all = [predicted_detection(level)[1] for level in rounds]

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10.5,
            "axes.titlesize": 12,
            "axes.labelsize": 10.5,
        }
    )
    figure, (average_axis, all_axis) = plt.subplots(1, 2, figsize=(12.6, 4.7), dpi=180)
    figure.patch.set_facecolor("white")

    for axis in (average_axis, all_axis):
        _style_axis(axis, rounds)

    _plot_series(average_axis, rounds, mean_detected, model_mean)
    average_axis.set_ylim(0, 4.2)
    average_axis.set_yticks([0, 1, 2, 3, 4])
    average_axis.set_ylabel("Agents")
    average_axis.set_title("Average warned (of 4)")

    _plot_series(all_axis, rounds, all_detected, model_all)
    all_axis.set_ylim(0, 1.0)
    all_axis.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], ["0%", "20%", "40%", "60%", "80%", "100%"])
    all_axis.set_title("All four warned")

    for axis, values, formatter in (
        (average_axis, mean_detected, lambda value: f"{value:.2f}"),
        (all_axis, all_detected, lambda value: f"{value:.0%}"),
    ):
        for level in (5, 15):
            index = rounds.index(level)
            value = values[index]
            axis.annotate(
                formatter(value),
                (level, value),
                xytext=(0, 12),
                textcoords="offset points",
                ha="center",
                color=OBSERVED_COLOR,
                fontsize=9,
            )

    handles, labels = average_axis.get_legend_handles_labels()
    figure.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.89), ncol=2, frameon=False
    )
    figure.suptitle("Reputation detection by rounds", fontsize=16, fontweight="bold", y=0.985)
    figure.subplots_adjust(top=0.72, bottom=0.18, left=0.075, right=0.985, wspace=0.25)
    figure.savefig(OUTPUT_PATH, bbox_inches="tight", facecolor="white")
    plt.close(figure)


if __name__ == "__main__":
    main()
