#!/usr/bin/env python3
"""Check the released tables; optionally replay the archived DUB occurrence ledger."""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def integer(row, key):
    return int(row[key])


def pairs(n):
    return n * (n - 1) // 2


class Checks:
    def __init__(self):
        self.count = 0

    def equal(self, actual, expected, context=""):
        if actual != expected:
            raise ValueError(f"{context}: {actual!r} != {expected!r}")
        self.count += 1

    def near(self, actual, expected, context=""):
        self.equal(math.isclose(float(actual), float(expected), rel_tol=1e-10,
                                abs_tol=1e-10), True, context)

    def valid(self, condition, context=""):
        self.equal(bool(condition), True, context)

    def index(self, rows, *keys):
        result = {tuple(row[key] for key in keys): row for row in rows}
        self.equal(len(result), len(rows), f"unique key: {keys}")
        return result


def verify_tables(root: Path, check: Checks):
    def table(name):
        return load(root / "results" / (name + ".csv"))

    eq, near, valid, n = check.equal, check.near, check.valid, integer
    agg = check.index(table("graph_metrics"), "vista", "universo")
    eq(len(agg), 16)
    for r in agg.values():
        valid(0 <= n(r, "P") <= n(r, "mantenute") <= n(r, "N"))
        valid(1 <= n(r, "WCC") <= n(r, "nodi"))
        valid(1 <= n(r, "LCC") <= n(r, "nodi"))
        valid(n(r, "triple_distinte") <= n(r, "mantenute"))
    pol = check.index(table("policies"), "policy")
    eq(len(pol), 20)
    eq({n(r, "id_cp04") for r in pol.values()}, set(range(1, 21)))
    denominator = pairs(8106)
    for (key,), r in pol.items():
        for field, value in [("full_N", 4126), ("common_N", 4053),
                             ("endpoints", 8106), ("pairs", denominator),
                             ("cross_pairs", 31541708)]:
            eq(n(r, field), value, key)
        valid(0 <= n(r, "reachable") <= n(r, "pairs"), key)
        valid(0 <= n(r, "cross_reachable") <= n(r, "cross_pairs") <= n(r, "pairs"), key)
        valid(n(r, "cross_reachable") <= n(r, "reachable"), key)
        valid(0 <= n(r, "full_P") <= n(r, "full_N") - n(r, "full_drop"), key)
        valid(0 <= n(r, "common_P") <= n(r, "common_N"), key)
        if (key, "full") in agg:
            eq(r["verification"], "LEDGER_RECOMPUTED")
            a, b = agg[key, "full"], agg[key, "common20"]
            eq(n(r, "full_drop"), n(a, "N") - n(a, "mantenute"))
            for field, source in [("full_P", "P"), ("full_WCC", "WCC"),
                                  ("full_nodes", "nodi"), ("full_triples", "triple_distinte")]:
                eq(n(r, field), n(a, source), key)
            eq(n(r, "common_P"), n(b, "P"), key)
            eq(n(r, "common_WCC"), n(b, "WCC"), key)
        else:
            eq(r["verification"], "HISTORICAL_AGGREGATE_CONCORDANCE")
    for r in table("joint_ablation"):
        eq(n(r, "coppie_prima"), n(pol[r["policy"],], "reachable"))
        eq(n(r, "perdita"), n(r, "coppie_prima") - n(r, "coppie_dopo"))
        near(r["delta_pp"], -100 * n(r, "perdita") / denominator)
    for r in table("positive_filter"):
        near(r["R"], 100 * n(r, "coppie") / denominator)
        if r["filtro"] == "prima":
            eq(n(r, "coppie"), n(pol[r["vista"],], "reachable"))
    fate = table("component_fates")
    eq(sum(n(r, "count") for r in fate), 477)
    eq({n(r, "N") for r in fate}, {477})
    for r in table("minicheck_external"):
        tp, tn, fp, fn = (n(r, k) for k in ("TP", "TN", "FP", "FN"))
        eq(tp + tn + fp + fn, n(r, "scored"))
        eq(n(r, "scored") + n(r, "unscored"), n(r, "N"))
        near(r["accuracy"], (tp + tn) / n(r, "scored"))
        near(r["balanced_accuracy"], (tp / (tp + fn) + tn / (tn + fp)) / 2)
        near(r["accuracy_lower"], (tp + tn) / n(r, "N"))
        near(r["accuracy_upper"], (tp + tn + n(r, "unscored")) / n(r, "N"))
        valid(0 <= float(r["AUROC"]) <= 1)
    for r in table("vitaminc_pairs"):
        eq(sum(n(r, k) for k in ("both_correct", "both_unsupported", "both_supported", "both_wrong")), n(r, "pairs"))
        near(r["both_correct_rate"], n(r, "both_correct") / n(r, "pairs"))
        near(r["score_order_rate"], n(r, "correct_score_order") / n(r, "pairs"))
    for r in table("combo"):
        tp, fp, fn = (n(r, k) for k in ("TP", "FP", "FN"))
        eq(n(r, "n"), 26656)
        eq(tp + fp, n(r, "pred_pairs"))
        eq(tp + fn, n(r, "gold_pairs"))
        near(r["pair_precision"], tp / (tp + fp))
        near(r["pair_recall"], tp / (tp + fn))
        near(r["pair_f1"], 2 * tp / (2 * tp + fp + fn))
    repairs = check.index(table("identity_repairs"), "policy", "step")
    eq(len(repairs), 8)
    for (key, step), r in repairs.items():
        eq(n(r, "N"), 4053)
        near(r["reachable_pct"], 100 * n(r, "reachable_pairs") / denominator)
        near(r["cross_reachable_pct"], 100 * n(r, "cross_reachable_pairs") / 31541708)
        eq(n(r, "triples"), n(repairs[key, "0"], "triples"))
        eq(n(r, "changed_occurrences"), [0, 1, 3, 5][int(step)])
    scopes = check.index(load(root / "data/corpus_scopes.csv"), "scope")
    eq(len(scopes), 2)
    for r in scopes.values():
        valid(n(r, "documents") <= n(r, "chunks"))
        valid(n(r, "words") <= n(r, "characters"))
    for scope, counts in [("E1_historical", (12, 39, 73951, 12098)),
                          ("DUB_full", (54, 135, 249815, 40824))]:
        for key, value in zip(("documents", "chunks", "characters", "words"), counts):
            eq(n(scopes[scope,], key), value)
    areas = load(root / "data/corpus_areas.csv")
    eq(len(areas), 4)
    for key in ("documents", "chunks", "words"):
        eq(sum(n(r, key) for r in areas), n(scopes["DUB_full",], key))
    provenance = load(root / "data/provenance.csv")
    listed = {r["file"] for r in provenance}
    actual = {p.relative_to(root).as_posix() for directory in ("data", "results")
              for p in (root / directory).glob("*.csv") if p.name != "provenance.csv"}
    eq(listed, actual, "provenance coverage")
    for r in provenance:
        valid(len(r["source_sha256"]) == 64 and
              all(c in "0123456789abcdef" for c in r["source_sha256"]), "source hash format")
        valid(bool(r["source_artifact"] and r["transformation"]), "provenance fields")
    documents = load(root / "data/corpus_documents.csv")
    eq(len(check.index(documents, "doc_id")), 54)
    for key in ("chunks", "characters", "words"):
        eq(sum(n(r, key) for r in documents), n(scopes["DUB_full",], key))
    eq(sum(n(r, "raw_occurrences") for r in documents), 4126)
    eq(sum(n(r, "chunks_with_raw") for r in documents), 135)
    degree = check.index(table("degree_distribution"), "politica", "grado")
    eq(len(degree), 128)
    for key in ("raw", "matched_local", "global"):
        rows = [r for (policy, _), r in degree.items() if policy == key]
        total = n(agg[key, "full"], "nodi")
        eq(sum(n(r, "nodi") for r in rows), total)
        for r in rows:
            eq(n(r, "denominatore_nodi"), total)
            valid(n(r, "grado") >= 0 and n(r, "nodi") > 0)
            near(r["quota_grado_almeno_x"], sum(n(x, "nodi") for x in rows if n(x, "grado") >= n(r, "grado")) / total)

    repeat = check.index(table("repeatability"), "chunk_id", "stage")
    eq(len(repeat), 117)
    for r in repeat.values():
        eq(n(r, "pairs"), pairs(n(r, "repetitions")))
        eq(n(r, "equal_pairs"), n(r, "pairs"))
        near(r["mean_exact_jaccard"], 1)
    eq(sum(n(r, "pairs") for r in repeat.values()), 3276)
    match = check.index(table("paraphrase_matching"), "chunk", "stage", "condition")
    eq(len(match), 48)
    eq(sum(n(r, "candidates") for r in match.values()), 10005)
    eq(sum(n(r, "untested") for r in match.values()), 34857)
    for r in match.values():
        a, b, m, e = (n(r, k) for k in ("baseline_n", "variant_n", "matches", "exact"))
        valid(0 <= e <= m <= min(a, b))
        near(r["J_sem"], m / (a + b - m))
        near(r["J_exact"], e / (a + b - e))
        near(r["F1_sem"], 2 * m / (a + b))
    coverage = check.index(table("paraphrase_coverage"), "condition", "stage")
    eq(len(coverage), 6)
    for r in coverage.values():
        eq(n(r, "N"), 163)
        valid(0 <= n(r, "positive") <= n(r, "N"))
    for r in table("qa_vs_direct"):
        eq(n(r, "raw_tokens") + n(r, "resolution_tokens"), n(r, "total_tokens"))
        eq(n(r, "reference_facts"), 148)
        valid(0 <= n(r, "raw_positive") <= n(r, "reference_facts"))
        valid(0 <= n(r, "final_positive") <= n(r, "reference_facts"))
    controls = check.index(table("controls"), "version", "gold_class")
    for version in ("v1", "v2"):
        all_row = controls[version, "ALL"]
        categories = [r for (v, k), r in controls.items() if v == version and k != "ALL"]
        for key in ("N", "scored", "TP", "TN", "FP", "FN"):
            eq(sum(n(r, key) for r in categories), n(all_row, key))
        for r in [all_row, *categories]:
            eq(sum(n(r, k) for k in ("TP", "TN", "FP", "FN")), n(r, "scored"))
            valid(0 <= n(r, "scored") <= n(r, "N"))
    transitions = check.index(table("support_transitions"), "policy", "raw_prediction", "policy_prediction")
    eq(len(transitions), 32)
    for (key, universe), r in agg.items():
        if universe != "common20":
            continue
        rs = [v for (k, _, _), v in transitions.items() if k == key]
        eq(sum(n(v, "count") for v in rs), n(r, "N"))
        eq(sum(n(v, "count") for v in rs if v["policy_prediction"] == "1"), n(r, "P"))
        eq(sum(n(v, "count") for v in rs if v["raw_prediction"] == "1"), n(agg["raw", "common20"], "P"))
    human = table("human_review")
    for r in human:
        eq(n(r, "automatic_positive") + n(r, "automatic_negative"), n(r, "total"))
    eq(sum(n(r, "total") for r in human), 60)
    eq(sum(n(r, "automatic_positive") for r in human), 40)
    for r in table("verbalization"):
        valid(0 <= n(r, "recognized_positive") <= n(r, "expected_positive"))
        valid(0 <= n(r, "accepted_negative") <= n(r, "expected_negative"))


def graph(records, ids, positive=False):
    """Undirected components over a fixed population of endpoint occurrences."""
    triples = [records[i]["spo_label_hashes"] for i in ids]
    endpoints = [x for s, _, o in triples for x in (s, o)]
    parent = {x: x for x in endpoints}
    size = {x: 1 for x in parent}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, (s, _, o) in zip(ids, triples):
        if positive and records[i]["prediction"] != 1:
            continue
        u, v = find(s), find(o)
        if u != v:
            if size[u] < size[v]:
                u, v = v, u
            parent[v] = u
            size[u] += size[v]
    component = {x: find(x) for x in parent}
    ends = [component[x] for x in endpoints]
    docs = [records[i]["doc_id"] for i in ids for _ in range(2)]
    reachable = sum(pairs(n) for n in Counter(ends).values())
    return dict(nodi=len(component), WCC=len(set(component.values())),
                LCC=max(Counter(component.values()).values(), default=0),
                triple_distinte=len({tuple(t) for t in triples}),
                reachable=reachable,
                cross_reachable=reachable - sum(pairs(n) for n in Counter(zip(ends, docs)).values()))


def replay_ledger(root, ledger, flags, check):
    """Requires private JSONL and original common20 flag CSV supplied by the caller."""
    by_policy = defaultdict(dict)
    with ledger.open(encoding="utf-8") as handle:
        for line in handle:
            r = json.loads(line)
            check.valid(r["raw_id"] not in by_policy[r["policy"]], "duplicate occurrence")
            by_policy[r["policy"]][r["raw_id"]] = r
    common = sorted(r["id"] for r in load(flags) if r["vista"] == "raw" and r["comune20"] == "1")
    check.equal(len(set(common)), 4053)
    expected = check.index(load(root / "results/graph_metrics.csv"), "vista", "universo")
    policies = check.index(load(root / "results/policies.csv"), "policy")
    filters = check.index(load(root / "results/positive_filter.csv"), "vista", "filtro")
    check.equal(set(by_policy), {k for k, _ in expected})
    for key, records in by_policy.items():
        check.equal(set(records), set(by_policy["raw"]))
        for universe, ids in (("full", sorted(i for i, r in records.items() if not r["drop"])), ("common20", common)):
            check.valid(all(not records[i]["drop"] for i in ids), key)
            m = graph(records, ids)
            r = expected[key, universe]
            for field in ("nodi", "WCC", "LCC", "triple_distinte"):
                check.equal(m[field], int(r[field]), f"{key}/{universe}/{field}")
            check.equal(len(ids), int(r["mantenute"]))
            check.equal(sum(records[i]["prediction"] == 1 for i in ids), int(r["P"]))
            if universe == "common20":
                for field in ("reachable", "cross_reachable"):
                    check.equal(m[field], int(policies[key,][field]), key)
                for kind in ("prima", "positive"):
                    if (key, kind) in filters:
                        f = filters[key, kind]
                        metrics = graph(records, ids, kind == "positive")
                        for a, b in (("nodi", "nodi"), ("WCC", "componenti"), ("LCC", "maggiore"), ("reachable", "coppie")):
                            check.equal(metrics[a], int(f[b]), f"{key}/{kind}/{a}")
    return len(by_policy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="directory containing data/ and results/")
    parser.add_argument("--ledger", type=Path, help="optional archived policy ledger JSONL (not included)")
    parser.add_argument("--common-flags", type=Path, help="optional archived occurrence CSV (not included)")
    args = parser.parse_args()
    if bool(args.ledger) != bool(args.common_flags):
        parser.error("--ledger and --common-flags must be supplied together")
    check = Checks()
    try:
        verify_tables(args.root, check)
        print(f"PASS: {check.count} table checks. No model calls; AUROC only checked for range.")
        if args.ledger:
            before = check.count
            count = replay_ledger(args.root, args.ledger, args.common_flags, check)
            print(f"PASS: ledger replay for {count} policies ({check.count - before} additional checks).")
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
