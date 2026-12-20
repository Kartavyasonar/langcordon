import csv
import random
from math import ceil
from pathlib import Path
from statistics import median


def percentile(samples: list[int], q: float) -> str:
    return (
        f"{sorted(samples)[ceil(len(samples) * q) - 1] / 1e6:.2f}" if samples else "-"
    )


def report() -> None:
    with Path("trials.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert (
        len(rows) == len({(r["seed"], r["mode"], r["scenario"]) for r in rows}) == 2080
    )
    print(
        "mode | forbidden | extra | valid single confirmed | unknown | p50/p95/p99 ms | recovery p50 ms"
    )
    for mode in sorted({r["mode"] for r in rows}):
        group = [r for r in rows if r["mode"] == mode]
        assert len(group) == 416
        forbidden = sum(r["forbidden"] == "1" and int(r["commits"]) > 0 for r in group)
        extra = sum(max(0, int(r["commits"]) - 1) for r in group)
        valid = sum(
            r["forbidden"] == "0" and r["state"] == "confirmed" and r["commits"] == "1"
            for r in group
        )
        unknown = sum(r["state"] == "unknown" for r in group)
        times = [int(r["ns"]) for r in group]
        recovery = [int(r["recovery_ns"]) for r in group if int(r["recovery_ns"])]
        print(
            mode,
            forbidden,
            extra,
            valid,
            unknown,
            "/".join(percentile(times, q) for q in (0.5, 0.95, 0.99)),
            percentile(recovery, 0.5),
            sep=" | ",
        )

    # Preserve within-seed dependence. These are descriptive resampling intervals.
    rng = random.Random(187)
    blocks = {(r["mode"], r["seed"], r["scenario"]): int(r["ns"]) for r in rows}
    scenarios = sorted({r["scenario"] for r in rows})
    for other in ("durable", "langgraph"):
        differences = [
            median(
                [
                    blocks["cordon", str(i), case] - blocks[other, str(i), case]
                    for case in scenarios
                ]
            )
            for i in range(32)
        ]
        samples = sorted(median(rng.choices(differences, k=32)) for _ in range(5000))
        print(
            "Cordon minus",
            other,
            "paired median ms and 95% resampling interval",
            *(
                round(x / 1e6, 2)
                for x in (median(differences), samples[124], samples[4874])
            ),
        )


if __name__ == "__main__":
    report()
