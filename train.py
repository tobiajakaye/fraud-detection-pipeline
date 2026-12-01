"""Fraud detection: baseline vs gradient boosting, time-based split, cost-based threshold.
Usage: python train.py features.csv
Outputs: results.json, pr_curve.png, threshold_cost.png
"""
import sys, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.metrics import (precision_recall_curve, average_precision_score,
                             precision_score, recall_score, f1_score, confusion_matrix)

# ---- Business assumptions (state these in the interview; change if you like) ----
COST_REVIEW = 100.0      # $ analyst cost per false alert (assumption - justify it; try 25-500 and see how the threshold moves)
# cost of a missed fraud = the transaction amount (money lost)

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "features.csv")
df = pd.get_dummies(df, columns=["type"], drop_first=True)
df["log_amount"] = np.log1p(df["amount"])
y = df.pop("is_fraud").values
amount = df["amount"].values
X = df.drop(columns=["amount"])

# ---- Time-based split 60/20/20 on `step` (avoids leakage; mimics production) ----
q60, q80 = np.quantile(df["step"], [0.6, 0.8])
tr, va, te = (df["step"] <= q60).values, ((df["step"] > q60) & (df["step"] <= q80)).values, (df["step"] > q80).values
X = X.drop(columns=["step"])
print(f"train {tr.sum():,} | val {va.sum():,} | test {te.sum():,} | fraud rate {y.mean():.4%}")

models = {
    "logreg_L2": make_pipeline(StandardScaler(), LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000)),
    "grad_boost": HistGradientBoostingClassifier(max_depth=6, learning_rate=0.1, l2_regularization=1.0,
                                                 max_iter=200, random_state=42),
}

def fit(name, m):
    if name == "grad_boost":
        m.fit(X[tr], y[tr], sample_weight=compute_sample_weight("balanced", y[tr]))
    else:
        m.fit(X[tr], y[tr])
    return m

def metrics(y_true, p, thr):
    pred = (p >= thr).astype(int)
    return dict(threshold=float(thr), precision=precision_score(y_true, pred, zero_division=0),
                recall=recall_score(y_true, pred), f1=f1_score(y_true, pred),
                pr_auc=average_precision_score(y_true, p), confusion=confusion_matrix(y_true, pred).tolist())

results, probs = {}, {}
skf = StratifiedKFold(5, shuffle=True, random_state=42)
for name, m in models.items():
    # 5-fold CV on the training window only (overfitting check, Q12)
    cv_f1 = cross_val_score(m, X[tr], y[tr], cv=skf, scoring="average_precision").mean() if name == "logreg_L2" else None
    m = fit(name, m)
    p_tr, p_va, p_te = (m.predict_proba(X[s])[:, 1] for s in (tr, va, te))
    probs[name] = p_te

    # Threshold tuned on VALIDATION by total $ cost = missed fraud $ + review cost per alert
    grid = np.unique(np.quantile(p_va, np.linspace(0.5, 0.9999, 400)))
    costs = [(((p_va < t) & (y[va] == 1)) * amount[va]).sum() + COST_REVIEW * (p_va >= t).sum() for t in grid]
    t_best = grid[int(np.argmin(costs))]
    # Best-F1 threshold for comparison
    pr, rc, th = precision_recall_curve(y[va], p_va)
    f1s = 2 * pr * rc / np.maximum(pr + rc, 1e-12); t_f1 = th[np.argmax(f1s[:-1])]

    results[name] = dict(
        cv_pr_auc_train=cv_f1,
        train_pr_auc=average_precision_score(y[tr], p_tr),   # train vs test gap = overfitting
        test_default_0_5=metrics(y[te], p_te, 0.5),
        test_best_f1_thr=metrics(y[te], p_te, t_f1),
        test_cost_thr=metrics(y[te], p_te, t_best),
        test_dollars_missed_at_cost_thr=float((((p_te < t_best) & (y[te] == 1)) * amount[te]).sum()),
    )
    plt.figure(); plt.plot(grid, costs); plt.xlabel("threshold"); plt.ylabel("validation $ cost")
    plt.title(f"{name}: cost vs threshold"); plt.savefig(f"threshold_cost_{name}.png", dpi=120); plt.close()

plt.figure()
for name, p in probs.items():
    pr, rc, _ = precision_recall_curve(y[te], p); plt.plot(rc, pr, label=f"{name} (AP={average_precision_score(y[te], p):.3f})")
plt.xlabel("recall"); plt.ylabel("precision"); plt.legend(); plt.title("Test precision-recall"); plt.savefig("pr_curve.png", dpi=120)

json.dump(results, open("results.json", "w"), indent=2, default=float)
for k, v in results.items():
    d = v["test_cost_thr"]; print(f"{k}: test F1@0.5={v['test_default_0_5']['f1']:.3f} | F1@cost-thr={d['f1']:.3f} "
          f"P={d['precision']:.3f} R={d['recall']:.3f} PR-AUC={d['pr_auc']:.3f} (train PR-AUC {v['train_pr_auc']:.3f})")
