"""Validate the U200 300 MHz summary and render three standalone SVGs."""
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "results/board/U200_results.csv"
OUT = ROOT / "board_figures"
MODES = ["Mixed", "Read only", "Write only"]
CASES = [(256, 256), (256, 65536), (512, 512), (512, 65536)]
COLORS = ["#3454ad", "#007b74", "#ac4e12"]


def load(path):
    data = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            b, s, m, r, w, n = (int(row[k]) for k in (
                "burstBytes", "strideBytes", "mode", "readCycles",
                "writeCycles", "readTransactions"))
            key = b, s, m
            if key in data or (b, s) not in CASES or m not in range(3):
                raise ValueError(f"Duplicate or unexpected case {key}")
            if (row["done"], row["failed"]) != ("1", "0"):
                raise ValueError(f"Failed or incomplete run {key}")
            if min(r, w) < 0 or (r > 0, w > 0) != (m != 2, m != 1) or (m == 0 and r != w):
                raise ValueError(f"Invalid cycle counters {key}")
            if n != (512 if r else 0):
                raise ValueError(f"Invalid read count {key}")
            rate = 512 * b * (2 if m == 0 else 1) * 0.3 / max(r, w)
            if not math.isclose(rate, float(row["GBps300MHz"]), abs_tol=0.000051):
                raise ValueError(f"Bandwidth mismatch {key}")
            first, last = int(row["readLatencySum"]), int(row["readServiceSum"])
            if not 0 <= first <= last:
                raise ValueError(f"Invalid latency sums {key}")
            if n:
                for field, total in (("firstNs", first), ("lastNs", last)):
                    if not math.isclose(float(row[field]), total / n / 0.3, abs_tol=0.00051):
                        raise ValueError(f"Latency mismatch {key} {field}")
            elif first or last or row["firstNs"] or row["lastNs"]:
                raise ValueError(f"Unexpected write-only latency {key}")
            data[key] = row
    if len(data) != 12:
        raise ValueError("Expected 12 distinct configurations")
    return data


def chart(name, title, unit, labels, series, limit):
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 560" role="img"><title>{title}</title>',
           '<rect width="1000" height="560" fill="#f8fafc"/>',
           '<g font-family="Arial,sans-serif" fill="#172944">']

    def label(x, y, text, size=16, anchor="start", weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{text}</text>')

    label(36, 37, "ALVEO U200   /   DDR4     •     RCB     •     300 MHz", 15, weight=700)
    label(36, 82, title, 31, weight=700)
    label(36, 126, unit, 17)
    for j, (legend, _) in enumerate(series):
        x = 400 + 188*j
        svg.append(f'<rect x="{x}" y="112" width="15" height="15" fill="{COLORS[j]}"/>')
        label(x+23, 126, legend)
    for tick in range(6):
        y = 448 - 56*tick
        svg.append(f'<path d="M85 {y}H970" stroke="#cbd5e1"/>')
        label(70, y+5, int(limit*tick/5), anchor="end")
    for i, category in enumerate(labels):
        center = 85 + (i+0.5)*885/len(labels)
        label(center, 482, category, 16, "middle", 700)
        for j, (_, values) in enumerate(series):
            x = center + (j-(len(series)-1)/2)*64
            v = values[i]
            h = 280*v/limit
            svg.append(f'<rect x="{x-25}" y="{448-h}" width="50" height="{h}" rx="3" fill="{COLORS[j]}"/>')
            label(x, 438-h, f"{v:.2f}", 15, "middle", 700)
    label(500, 529, "Burst / stride (bytes)" if name != "stride" else "Burst size (bytes)", 16, "middle")
    (OUT / (name+".svg")).write_text("\n".join(svg+["</g></svg>"]), encoding="utf-8")


if __name__ == "__main__":
    data = load(SOURCE)
    OUT.mkdir(exist_ok=True)
    labels = [f"{b} / {s:,}" for b, s in CASES]

    def values(mode, field):
        return [float(data[b, s, mode][field]) for b, s in CASES]

    chart("throughput", "Bandwidth by traffic mode", "GB/s", labels,
          [(mode, values(i, "GBps300MHz")) for i, mode in enumerate(MODES)], 20)
    mixed = values(0, "GBps300MHz")
    chart("stride", "Mixed traffic: effect of stride", "GB/s", ["256", "512"],
          [("Stride = burst", mixed[::2]), ("Stride = 64 KiB", mixed[1::2])], 20)
    chart("latency", "Read-only latency per AXI burst", "Mean latency (ns)", labels,
          [("First beat", values(1, "firstNs")), ("Last beat", values(1, "lastNs"))], 200)
    print("Validated 12 cases. Wrote three SVGs to", OUT)
