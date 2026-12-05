#!/usr/bin/env python3
"""Generate the four release figures from the distributed CSV tables."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
COLORS = {"raw": "#356b8b", "matched_local": "#c17d3d", "global": "#775a9e",
          "combined_freq_raw_pred": "#397968"}
LABELS = {"raw": "Raw", "matched_local": "Locale", "global": "Globale",
          "combined_freq_raw_pred": "Ibrida"}


def load(root, name):
    with (root / "results" / (name + ".csv")).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "semibold", "axes.labelcolor": "#25313c",
                         "text.color": "#25313c", "svg.hashsalt": "text-to-kg-v1",
                         "svg.fonttype": "none", "figure.facecolor": "white"})


def save(fig, out, name):
    fig.savefig(out / (name + ".svg"), format="svg", bbox_inches="tight",
                metadata={"Date": None, "Creator": "text-to-kg / src/figures.py"})
    plt.close(fig)


def policies(root, out):
    rows = load(root, "policies")
    fig, ax = plt.subplots(figsize=(8.5, 5.3), layout="constrained")
    # Policy IDs are kept in the source table. Several points overlap: IDs identify them.
    grouped = {}
    for r in rows:
        x = 100 * int(r["reachable"]) / int(r["pairs"])
        y = 100 * int(r["common_P"]) / int(r["common_N"])
        verified = r["verification"] == "LEDGER_RECOMPUTED"
        grouped.setdefault((round(x, 1), round(y, 1)), []).append(r["id_cp04"])
        ax.scatter(x, y, s=48, marker="o" if verified else "s",
                   color="#356b8b" if verified else "#8d9297", zorder=3)
    # Labels manually offset only to avoid visual overlaps; data coordinates unchanged.
    offsets = {"1": (7, -13), "2": (7, -13), "3": (7, -3), "4": (7, -5),
               "5": (7, 5), "6": (7, -5), "7": (7, -5), "8": (-19, 9),
               "9": (-18, 8), "10": (7, -13), "11,12": (7, -13),
               "13": (7, 5), "14": (7, -8), "15": (7, -5), "16": (-18, -12),
               "17": (7, -5), "18": (7, 5), "19": (-18, 8), "20": (7, 5)}
    for (x, y), ids in grouped.items():
        label = ",".join(ids)
        ax.annotate(label, (x, y), xytext=offsets.get(label, (6, 5)),
                    textcoords="offset points", fontsize=9)
    ax.set(xlabel="Coppie di estremi raggiungibili (%)", ylabel="Occorrenze positive MiniCheck (%)",
           title="Connettività e supporto nelle 20 politiche", xlim=(58, 95), ylim=(53, 101))
    ax.grid(alpha=.22)
    ax.legend(handles=[Line2D([], [], marker="o", linestyle="none", color="#356b8b", label="8 con riscontro su ledger"),
                       Line2D([], [], marker="s", linestyle="none", color="#8d9297", label="12 da aggregati storici")],
              loc="lower left", frameon=False)
    save(fig, out, "policies")


def filtering(root, out):
    rows = {(r["vista"], r["filtro"]): r for r in load(root, "positive_filter")}
    keys = list(LABELS)
    fig, ax = plt.subplots(figsize=(8.5, 4.3), layout="constrained")
    for i, key in enumerate(keys):
        for j, kind in enumerate(("prima", "positive")):
            value = float(rows[key, kind]["R"])
            pos = i + (-.18 if j == 0 else .18)
            ax.bar(pos, value, width=.33, color=("#356b8b" if j == 0 else "#c17d3d"),
                   label=("Tutti gli archi" if j == 0 else "Solo archi con giudizio positivo") if i == 0 else None)
            ax.text(pos, value + 1.1, f"{value:.1f}", ha="center", fontsize=9)
    ax.set(xticks=range(len(keys)), xticklabels=[LABELS[k] for k in keys], ylim=(0, 110),
           ylabel="Raggiungibilità (%)", title="Sensibilità della connettività al filtro MiniCheck")
    ax.grid(axis="y", alpha=.22)
    ax.legend(frameon=False, loc="upper center", ncol=2)
    save(fig, out, "positive_filter")


def degree(root, out):
    rows = load(root, "degree_distribution")
    fig, ax = plt.subplots(figsize=(7.8, 4.6), layout="constrained")
    for key in ("raw", "matched_local", "global"):
        rr = sorted((r for r in rows if r["politica"] == key and int(r["grado"]) > 0), key=lambda r: int(r["grado"]))
        ax.step([int(r["grado"]) for r in rr], [float(r["quota_grado_almeno_x"]) for r in rr],
                where="pre", label=LABELS[key], color=COLORS[key], lw=1.8)
    ax.set(xscale="log", yscale="log", xlabel="Grado k (vicini distinti)", ylabel="Quota dei nodi con grado ≥ k",
           title="Distribuzione cumulativa del grado — corpus full")
    ax.grid(which="both", alpha=.18)
    ax.legend(frameon=False)
    save(fig, out, "degree_distribution")


def extraction(root, out):
    rr = {(r["condition"], r["stage"]): r for r in load(root, "paraphrase_coverage")}
    dd = load(root, "qa_vs_direct")
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 4.4), layout="constrained", sharey=True)
    for ax, labels, vals, denominator, title in [
        (a, ["Originale", "Variante A", "Variante B"],
         [[int(rr[c, s]["positive"]) for s in ("raw", "final")] for c in ("original", "A", "B")],
         163, "E2 · Riformulazioni"),
        (b, ["Con QA", "Diretta"], [[int(r["raw_positive"]), int(r["final_positive"])] for r in dd],
         148, "E4 · Estrazione appaiata")]:
        for i, values in enumerate(vals):
            for j, count in enumerate(values):
                x = i + (-.18 if j == 0 else .18)
                percent = 100 * count / denominator
                ax.bar(x, percent, width=.34, color=("#356b8b" if j == 0 else "#c17d3d"),
                       label=("Raw" if j == 0 else "Final") if i == 0 else None)
                ax.text(x, percent + 1, str(count), ha="center", fontsize=9)
        ax.set(xticks=range(len(labels)), xticklabels=labels, ylim=(0, 100), title=f"{title}\nN = {denominator} riferimenti")
        ax.grid(axis="y", alpha=.22)
        ax.legend(frameon=False, loc="upper right")
    a.set_ylabel("Riferimenti riconosciuti (%)")
    save(fig, out, "extraction")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    out = args.output or args.root / "figures"
    out.mkdir(parents=True, exist_ok=True)
    style()
    for plot in (policies, filtering, degree, extraction):
        plot(args.root, out)
    print(f"4 SVG generated in {out}")


if __name__ == "__main__":
    main()
