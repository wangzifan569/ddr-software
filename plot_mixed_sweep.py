import csv
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

base = Path(__file__).resolve().parent
with (base / "mixed_all_results.csv").open(newline="") as f:
    rows = list(csv.reader(f))

# 检查数值及吞吐量计算，时钟周期为3332 ps
for r in rows:
    b, n, cycles = int(r[2]), int(r[4]), int(r[6])
    read, write, total = map(float, r[7:10])
    overlap = int(r[10])
    assert n == 512 and cycles > 0
    assert 0 < overlap <= cycles
    expected = b * n * 1e6 / (cycles * 3332)
    for value in (read, write):
        assert math.isfinite(value)
        assert math.isclose(value, expected, rel_tol=1e-6)
    assert math.isclose(total, read + write, rel_tol=1e-6)

out = base / "mixed_figures"
out.mkdir(exist_ok=True)

styles = {
    "BRC":  dict(color="tab:blue", marker="^", linestyle="-."),
    "RBC":  dict(color="tab:green", marker="D", linestyle="--"),
    "RCB":  dict(color="black", marker="o", linestyle="-"),
    "RCBI": dict(color="tab:red", marker="s", linestyle=":"),
}
strides = [64 * 2**i for i in range(11)]

plots = [
    (9, "total", "Concurrent read + write: aggregate throughput"),
    (7, "read", "Read throughput during concurrent read/write"),
    (8, "write", "Write throughput during concurrent read/write"),
]

for col, name, title in plots:
    fig, axes = plt.subplots(
        2, 2, figsize=(12, 8), sharex=True, sharey=True
    )
    for ax, burst in zip(axes.flat, [64, 128, 256, 512]):
        for mapping, style in styles.items():
            points = sorted(
                (r for r in rows
                 if r[1] == mapping and int(r[2]) == burst),
                key=lambda r: int(r[3])
            )
            ax.plot(
                [int(r[3]) for r in points],
                [float(r[col]) / 1000 for r in points],
                label=mapping, linewidth=1.5,
                markersize=4, **style
            )
        ax.set_title(f"B = {burst} bytes")
        ax.set_xscale("log", base=2)
        ax.set_xticks(strides)
        ax.set_xticklabels(
            [str(s) for s in strides], rotation=45, ha="right"
        )
        ax.tick_params(axis="x", labelbottom=True)
        ax.set_xlabel("Stride (bytes)")
        ax.set_ylabel("Throughput (GB/s)")
        ax.set_ylim(bottom=0)
        ax.grid(True, alpha=0.3)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.suptitle(title + " | Vivado simulation", fontsize=14)
    fig.legend(handles, labels, loc="upper center",
               bbox_to_anchor=(0.5, 0.94), ncol=4)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    for ext in ["png", "pdf"]:
        fig.savefig(out / f"mixed_{name}_four_panels.{ext}",
                    dpi=300, bbox_inches="tight")
    plt.close(fig)

print("数值检查通过。图片已保存到：", out)
