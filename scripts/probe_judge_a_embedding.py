"""Judge-A embedding probe: can cosine/PCA similarity separate the two partial claims?

Read-only probe over the 35-claim judge-A packet and the user's 33/2 labels.
It does NOT call any LLM/API and does NOT modify the packet or labels.

Model: sentence-transformers/all-MiniLM-L6-v2 via transformers (mean pooling).
Outputs: embedding_probe.json / embedding_probe.md / embedding_probe.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402
from sklearn.decomposition import PCA  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import cohen_kappa_score, roc_auc_score  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from transformers import AutoModel, AutoTokenizer  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKET = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "judge_A.json"
DEFAULT_LABELS = (
    REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "p3c" / "labels_user.json"
)
DEFAULT_OUT = (
    REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "p3c" / "embedding_probe"
)
DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_MODEL_DIR = None


def load_items(packet_path: Path, labels_path: Path) -> list[dict]:
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    labels = json.loads(labels_path.read_text(encoding="utf-8"))["labels"]
    items: list[dict] = []
    for claim in packet["claims"]:
        cid = claim["claim_id"]
        if cid not in labels:
            raise SystemExit(f"missing label for {cid}")
        items.append(
            {
                "claim_id": cid,
                "task_id": claim.get("task_id", ""),
                "claim_text": claim["claim_text"],
                "evidence_text": claim["evidence_text"],
                "source_excerpt": claim.get("source_excerpt", ""),
                "source_title": claim.get("source_title", ""),
                "label": labels[cid],
            }
        )
    return items


@torch.no_grad()
def encode(
    texts: list[str],
    tokenizer: AutoTokenizer,
    model: AutoModel,
    *,
    max_length: int = 256,
    batch_size: int = 16,
) -> np.ndarray:
    model.eval()
    chunks: list[np.ndarray] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        enc = tokenizer(
            batch,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        )
        out = model(**enc)
        last = out.last_hidden_state
        mask = enc["attention_mask"].unsqueeze(-1).float()
        summed = (last * mask).sum(dim=1)
        counts = mask.sum(dim=1).clamp(min=1e-9)
        emb = summed / counts
        emb = torch.nn.functional.normalize(emb, p=2, dim=1)
        chunks.append(emb.cpu().numpy())
    return np.vstack(chunks)


def threshold_candidates(score: np.ndarray) -> np.ndarray:
    values = np.unique(np.round(score, 9))
    if len(values) == 1:
        return np.array([values[0] - 1e-9, values[0] + 1e-9])
    mids = (values[:-1] + values[1:]) / 2.0
    return np.concatenate(([values[0] - 1e-9], mids, [values[-1] + 1e-9]))


def best_threshold(y: np.ndarray, score: np.ndarray) -> tuple[float, float]:
    """Score is higher => more partial-like. Returns (threshold, kappa)."""
    best_t = float(score.max() + 1e-9)
    best_k = -2.0
    for t in threshold_candidates(score):
        pred = (score >= t).astype(int)
        if len(np.unique(pred)) < 2:
            k = 0.0
        else:
            k = float(cohen_kappa_score(y, pred))
        if k > best_k:
            best_k = k
            best_t = float(t)
    return best_t, best_k


def metrics(name: str, y: np.ndarray, score: np.ndarray, direction: str) -> dict:
    auc = float(roc_auc_score(y, score)) if len(np.unique(y)) == 2 else None
    t, k = best_threshold(y, score)
    pred = (score >= t).astype(int)
    # LOO threshold: choose t on the other 34, predict the held-out one.
    loo_pred = np.zeros_like(y)
    for i in range(len(y)):
        train = np.ones(len(y), dtype=bool)
        train[i] = False
        if len(np.unique(y[train])) < 2:
            loo_pred[i] = 0
            continue
        t_i, _ = best_threshold(y[train], score[train])
        loo_pred[i] = int(score[i] >= t_i)
    loo_k = (
        float(cohen_kappa_score(y, loo_pred))
        if len(np.unique(loo_pred)) >= 2
        else 0.0
    )
    return {
        "name": name,
        "direction": direction,
        "auc": None if auc is None else round(auc, 4),
        "best_threshold": round(t, 6),
        "best_kappa_in_sample": round(k, 4),
        "pred_partial_in_sample": int(pred.sum()),
        "loo_kappa": round(loo_k, 4),
        "loo_pred_partial": int(loo_pred.sum()),
    }


def logistic_loo(features: np.ndarray, y: np.ndarray) -> np.ndarray:
    proba = np.zeros(len(y), dtype=float)
    for i in range(len(y)):
        train = np.ones(len(y), dtype=bool)
        train[i] = False
        if len(np.unique(y[train])) < 2:
            proba[i] = float(y[train].mean()) if len(y[train]) else 0.5
            continue
        clf = make_pipeline(
            StandardScaler(),
            LogisticRegression(
                class_weight="balanced",
                max_iter=2000,
                solver="liblinear",
                random_state=0,
            ),
        )
        clf.fit(features[train], y[train])
        proba[i] = float(clf.predict_proba(features[i : i + 1])[0, 1])
    return proba


def logistic_loto(features: np.ndarray, y: np.ndarray, groups: list[str]) -> np.ndarray:
    proba = np.zeros(len(y), dtype=float)
    groups_arr = np.array(groups)
    for group in sorted(set(groups)):
        test = groups_arr == group
        train = ~test
        if len(np.unique(y[train])) < 2:
            proba[test] = float(y[train].mean()) if len(y[train]) else 0.5
            continue
        clf = make_pipeline(
            StandardScaler(),
            LogisticRegression(
                class_weight="balanced",
                max_iter=2000,
                solver="liblinear",
                random_state=0,
            ),
        )
        clf.fit(features[train], y[train])
        proba[test] = clf.predict_proba(features[test])[:, 1]
    return proba


def percentile_rank(score: np.ndarray, value: float) -> dict:
    n = len(score)
    rank_low = int((score < value).sum()) + 1  # 1 = lowest
    rank_high = int((score > value).sum()) + 1  # 1 = highest
    return {"rank_low": rank_low, "rank_high": rank_high, "n": n}


def render_md(result: dict) -> str:
    rows = result["claims"]
    lines = [
        "# Judge-A embedding probe",
        "",
        f"- model: `{result['model']}` ({result['dimension']}d, mean pooling)",
        f"- n: **{result['n']}** (supported {result['label_dist'].get('supported', 0)} / partial {result['label_dist'].get('partial', 0)})",
        f"- packet: `{result['packet']}`",
        f"- labels: `{result['labels']}`",
        "",
        "## 1. Two partial claims vs the rest",
        "",
        "| claim | cos(claim,evidence) | cos(claim,excerpt) | cos(evidence,excerpt) | PCA-5 distance |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        if row["label"] == "partial":
            lines.append(
                f"| `{row['claim_id']}` | {row['cos_ce']:.4f} | {row['cos_cx']:.4f} | "
                f"{row['cos_ex']:.4f} | {row['pca5_dist']:.4f} |"
            )
    supported = [r for r in rows if r["label"] == "supported"]
    lines.extend(
        [
            "",
            "| supported median | "
            f"{np.median([r['cos_ce'] for r in supported]):.4f} | "
            f"{np.median([r['cos_cx'] for r in supported]):.4f} | "
            f"{np.median([r['cos_ex'] for r in supported]):.4f} | "
            f"{np.median([r['pca5_dist'] for r in supported]):.4f} |",
            "",
            "## 2. Separability metrics",
            "",
            "| score | direction | AUC | best in-sample kappa | LOO kappa | predicted partial (in-sample) |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for m in result["metrics"]:
        auc = "n/a" if m["auc"] is None else f"{m['auc']:.4f}"
        loo = "n/a" if m["loo_kappa"] is None else f"{m['loo_kappa']:.4f}"
        lines.append(
            f"| {m['name']} | {m['direction']} | {auc} | {m['best_kappa_in_sample']:.4f} | "
            f"{loo} | {m['pred_partial_in_sample']} |"
        )
    lines.extend(
        [
            "",
            "## 3. PCA explained variance",
            "",
            "| component | explained | cumulative |",
            "|---|---:|---:|",
        ]
    )
    cum = 0.0
    for i, ratio in enumerate(result["pca"]["explained"], start=1):
        cum += ratio
        lines.append(f"| PC{i} | {ratio:.4f} | {cum:.4f} |")
    lines.extend(
        [
            "",
            "## 4. Notes",
            "",
            "- `cos` is a continuous similarity; it is **not** a kappa. Kappa is computed only after thresholding.",
            "- `best in-sample kappa` is optimistic: the threshold is chosen on the same 35 labels.",
            "- `LOO kappa` chooses the threshold on the other 34 and predicts the held-out one; with only 2 partials it is still unstable.",
            "- `PCA-5 distance` is the Euclidean distance between claim and evidence after PCA (5 components); it is a diagnostic, not a supervised support score.",
            "- The logistic probe uses `[cos_ce, cos_cx, cos_ex, pca5_dist]` with leave-one-out and leave-one-task-out; it is a feature-level baseline, not a new judge.",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args(argv)

    items = load_items(args.packet, args.labels)
    n = len(items)
    y = np.array([1 if it["label"] == "partial" else 0 for it in items])
    groups = [it["task_id"] for it in items]

    model_ref = str(args.model_dir) if args.model_dir and args.model_dir.exists() else args.model
    tokenizer = AutoTokenizer.from_pretrained(model_ref)
    model = AutoModel.from_pretrained(model_ref)
    dimension = int(model.config.hidden_size)

    claim_emb = encode(
        [it["claim_text"] for it in items],
        tokenizer,
        model,
        max_length=args.max_length,
        batch_size=args.batch_size,
    )
    evidence_emb = encode(
        [it["evidence_text"] for it in items],
        tokenizer,
        model,
        max_length=args.max_length,
        batch_size=args.batch_size,
    )
    excerpt_emb = encode(
        [it["source_excerpt"] for it in items],
        tokenizer,
        model,
        max_length=args.max_length,
        batch_size=args.batch_size,
    )

    cos_ce = (claim_emb * evidence_emb).sum(axis=1)
    cos_cx = (claim_emb * excerpt_emb).sum(axis=1)
    cos_ex = (evidence_emb * excerpt_emb).sum(axis=1)
    cos_cx_minus_ce = cos_cx - cos_ce

    # PCA on all sentence embeddings (claims + evidence + excerpts).
    stacked = np.vstack([claim_emb, evidence_emb, excerpt_emb])
    pca = PCA(n_components=min(10, stacked.shape[0], stacked.shape[1]), random_state=0)
    z = pca.fit_transform(stacked)
    z_claim = z[:n]
    z_evidence = z[n : 2 * n]
    pca_dists: dict[int, np.ndarray] = {}
    for k in (2, 5, 10):
        d = np.linalg.norm(z_claim[:, :k] - z_evidence[:, :k], axis=1)
        pca_dists[k] = d
    pca1_gap = np.abs(z_claim[:, 0] - z_evidence[:, 0])

    rows = []
    for i, it in enumerate(items):
        rows.append(
            {
                "claim_id": it["claim_id"],
                "task_id": it["task_id"],
                "label": it["label"],
                "cos_ce": round(float(cos_ce[i]), 4),
                "cos_cx": round(float(cos_cx[i]), 4),
                "cos_ex": round(float(cos_ex[i]), 4),
                "cos_cx_minus_ce": round(float(cos_cx_minus_ce[i]), 4),
                "pca1_gap": round(float(pca1_gap[i]), 4),
                "pca2_dist": round(float(pca_dists[2][i]), 4),
                "pca5_dist": round(float(pca_dists[5][i]), 4),
                "pca10_dist": round(float(pca_dists[10][i]), 4),
                "rank_cos_ce_low": percentile_rank(cos_ce, cos_ce[i]),
                "rank_cos_cx_low": percentile_rank(cos_cx, cos_cx[i]),
                "rank_cos_ex_low": percentile_rank(cos_ex, cos_ex[i]),
                "rank_pca5_dist_high": percentile_rank(-pca_dists[5], -pca_dists[5][i]),
            }
        )

    metric_list = [
        metrics("cos_ce (lower => partial)", y, -cos_ce, "lower is partial-like"),
        metrics("cos_cx (lower => partial)", y, -cos_cx, "lower is partial-like"),
        metrics("cos_ex (lower => partial)", y, -cos_ex, "lower is partial-like"),
        metrics(
            "cos_cx - cos_ce (higher => partial)",
            y,
            cos_cx_minus_ce,
            "claim is less like the cited sentence than the excerpt",
        ),
        metrics("pca5_dist (higher => partial)", y, pca_dists[5], "larger PCA distance"),
        metrics("pca10_dist (higher => partial)", y, pca_dists[10], "larger PCA distance"),
    ]

    # Supervised feature probe: 4 features, LOO and leave-one-task-out.
    features = np.column_stack([cos_ce, cos_cx, cos_ex, pca_dists[5]])
    proba_loo = logistic_loo(features, y)
    proba_loto = logistic_loto(features, y, groups)
    for name, proba in (("logistic LOO prob", proba_loo), ("logistic LOTO prob", proba_loto)):
        auc = float(roc_auc_score(y, proba)) if len(np.unique(y)) == 2 else None
        pred = (proba >= 0.5).astype(int)
        k = float(cohen_kappa_score(y, pred)) if len(np.unique(pred)) >= 2 else 0.0
        metric_list.append(
            {
                "name": name,
                "direction": "higher => partial",
                "auc": None if auc is None else round(auc, 4),
                "best_threshold": 0.5,
                "best_kappa_in_sample": round(k, 4),
                "pred_partial_in_sample": int(pred.sum()),
                "loo_kappa": None,
                "loo_pred_partial": None,
            }
        )

    result = {
        "schema": "p3c-judge-a-embedding-probe-v1",
        "model": args.model,
        "model_ref": model_ref,
        "dimension": dimension,
        "packet": str(args.packet),
        "labels": str(args.labels),
        "n": n,
        "label_dist": {
            "supported": int((y == 0).sum()),
            "partial": int((y == 1).sum()),
            "unsupported": 0,
            "unclear": 0,
        },
        "pca": {
            "explained": [round(float(x), 6) for x in pca.explained_variance_ratio_],
            "cumulative": round(float(pca.explained_variance_ratio_.sum()), 6),
        },
        "metrics": metric_list,
        "claims": rows,
        "probe_predictions": {
            "logistic_loo": [round(float(x), 4) for x in proba_loo],
            "logistic_loto": [round(float(x), 4) for x in proba_loto],
            "claim_ids": [it["claim_id"] for it in items],
        },
        "notes": [
            "cosine is not kappa; kappa is computed after thresholding.",
            "best_kappa_in_sample is optimistic; LOO kappa is reported for each single score.",
            "PCA distance is a diagnostic, not a supervised support score.",
            "logistic probes use [cos_ce, cos_cx, cos_ex, pca5_dist]; they are feature-level baselines, not a new judge.",
        ],
    }

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "embedding_probe.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.out / "embedding_probe.md").write_text(render_md(result), encoding="utf-8")
    with (args.out / "embedding_probe.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "claim_id",
                "task_id",
                "label",
                "cos_ce",
                "cos_cx",
                "cos_ex",
                "cos_cx_minus_ce",
                "pca1_gap",
                "pca2_dist",
                "pca5_dist",
                "pca10_dist",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in writer.fieldnames})

    print(json.dumps({"n": n, "label_dist": result["label_dist"], "metrics": metric_list}, ensure_ascii=False, indent=2))
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
