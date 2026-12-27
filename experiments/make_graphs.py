"""Draw every report graph from the CSV files in this folder.  python make_graphs.py"""
import csv
import pathlib
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).parent
BLUE, ORANGE, GREY = "#1f5fa8", "#d9822b", "#5f6b7a"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e3e6ea", "axes.axisbelow": True, "figure.dpi": 200})


def read(name):
    with open(HERE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def runs(rows, label, field):
    return [float(r[field]) for r in rows if r["label"] == label]


def line(ax, x, rows, labels, field, name, colour, marker="o"):
    """Mean of the repeated runs with min-max bars."""
    data = [runs(rows, l, field) for l in labels]
    mean = [st.fmean(d) for d in data]
    err = [[m - min(d) for m, d in zip(mean, data)], [max(d) - m for m, d in zip(mean, data)]]
    ax.errorbar(x, mean, yerr=err, color=colour, marker=marker, capsize=4, linewidth=2, label=name)
    return mean


def save(fig, name):
    fig.tight_layout()
    fig.savefig(HERE / name)
    plt.close(fig)


def load():
    rows, x = read("load_summary.csv"), [1, 5, 10, 20]
    labels = [f"clients_{n}" for n in x]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3))
    line(a, x, rows, labels, "mean_ms", "Mean", BLUE)
    line(a, x, rows, labels, "p95_ms", "95th percentile", ORANGE, "s")
    a.set(xlabel="Concurrent clients", ylabel="Application RTT (ms)", xticks=x, ylim=0)
    a.legend(frameon=False)
    line(b, x, rows, labels, "replies_per_s", "Replies", BLUE)
    b.set(xlabel="Concurrent clients", ylabel="Throughput (replies/s)", xticks=x, ylim=0)
    save(fig, "fig_load.png")


def loss():
    rows, raw, x = read("loss_summary.csv"), read("loss_raw.csv"), [0, 5, 10]
    labels = [f"loss_{p}" for p in x]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3))
    line(a, x, rows, labels, "mean_ms", "Mean", BLUE)
    line(a, x, rows, labels, "p95_ms", "95th percentile", ORANGE, "s")
    a.set(xlabel="Loss in each direction (%)", ylabel="Application RTT (ms)", xticks=x, ylim=0)
    a.legend(frameon=False)
    for l, colour, p in zip(labels, (GREY, BLUE, ORANGE), x):
        v = sorted(float(r["rtt_ms"]) for r in raw if r["label"] == l and r["status"] == "ok")
        b.step(v, [(i + 1) / len(v) for i in range(len(v))], where="post", color=colour, label=f"{p}% loss", linewidth=2)
    b.set(xscale="log", xlabel="Application RTT (ms, log scale)", ylabel="Fraction of replies", ylim=(0, 1.02))
    b.legend(frameon=False, loc="lower right")
    save(fig, "fig_loss.png")


def delay():
    rows, x = read("delay_summary.csv"), [0, 50, 100]
    labels = [f"delay_{d}" for d in x]
    fig, ax = plt.subplots(figsize=(4.6, 3))
    base = line(ax, x, rows, labels, "mean_ms", "Measured mean", BLUE)[0]
    ax.plot(x, [base + d for d in x], "--", color=GREY, label="Baseline + added delay")
    ax.set(xlabel="Added one-way delay (ms)", ylabel="Application RTT (ms)", xticks=x, ylim=0)
    ax.legend(frameon=False)
    save(fig, "fig_delay.png")


def tls():
    rows = read("tls_summary.csv")
    fig, ax = plt.subplots(figsize=(4.6, 3))
    for off, mode, colour, name in ((-0.18, "plain", BLUE, "TCP"), (0.18, "tls", ORANGE, "TCP + TLS 1.3")):
        for i, d in enumerate((0, 50)):
            v = runs(rows, f"{mode}_{d}ms", "connect_ms")
            m = st.fmean(v)
            ax.bar(i + off, m, 0.34, color=colour, label=name if i == 0 else None,
                   yerr=[[m - min(v)], [max(v) - m]], capsize=4)
            ax.text(i + off, max(v) + 3, f"{m:.0f}", ha="center")
    ax.set(xticks=[0, 1], xticklabels=["No added delay", "50 ms added delay"], ylabel="Connection time (ms)")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "fig_tls.png")


if __name__ == "__main__":
    for draw in (load, loss, delay, tls):
        draw()
        print("drew", draw.__name__)
