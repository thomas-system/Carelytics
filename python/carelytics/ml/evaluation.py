"""Model-evaluation helpers (same code as the notebook cell "Evaluation helpers")."""
import numpy as np
import pandas as pd
# Self-contained evaluation helpers (these used to live in the external `carelytics` package).
# Everything is written with plain numpy so the metric maths can be checked against scikit-learn in the next cell.
from types import SimpleNamespace
from scipy.stats import rankdata
from sklearn.metrics import roc_curve as _sk_roc_curve

ROC_COLORS = ['#4A2548', '#B5546C', '#C0894F', '#4F7F86', '#8F6A9E', '#896B86', '#B8862F', '#75446E']

def json_safe(obj):
    """Turn numpy / pandas values into plain Python so json.dumps works (NaN becomes null)."""
    if isinstance(obj, dict): return {str(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)): return [json_safe(v) for v in obj]
    if isinstance(obj, np.ndarray): return json_safe(obj.tolist())
    if isinstance(obj, pd.DataFrame): return json_safe(obj.to_dict(orient='records'))
    if isinstance(obj, pd.Series): return json_safe(obj.to_dict())
    if isinstance(obj, (np.integer,)): return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj); return None if not np.isfinite(v) else v
    if isinstance(obj, (np.bool_,)): return bool(obj)
    return obj

def _auc_binary(is_pos, score):
    """ROC-AUC as the probability that a random positive is ranked above a random negative (rank-sum form)."""
    is_pos = np.asarray(is_pos, dtype=bool); score = np.asarray(score, dtype=float)
    n_pos = int(is_pos.sum()); n_neg = int((~is_pos).sum())
    if n_pos == 0 or n_neg == 0: return float('nan')
    ranks = rankdata(score)                                  # average ranks handle ties exactly
    return float((ranks[is_pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))

def _curve(is_pos, score, max_points=400):
    fpr, tpr, _ = _sk_roc_curve(np.asarray(is_pos, dtype=int), np.asarray(score, dtype=float))
    if len(fpr) > max_points:                                  # keep files small without changing the shape
        keep = np.unique(np.linspace(0, len(fpr) - 1, max_points).astype(int)); fpr, tpr = fpr[keep], tpr[keep]
    return fpr.tolist(), tpr.tolist()

def classification_metrics(y_true, y_pred, scores=None, labels=None, class_order=None):
    """Accuracy, balanced accuracy, precision / recall / F1 (macro, micro, weighted), ROC-AUC, confusion matrix, ROC curves."""
    y_true = np.asarray(y_true); y_pred = np.asarray(y_pred)
    classes = list(class_order if class_order is not None else (labels if labels is not None else np.unique(np.concatenate([y_true, y_pred]))))
    names = [str(c) for c in classes]; k = len(classes); idx = {c: i for i, c in enumerate(classes)}
    ti = np.array([idx.get(v, -1) for v in y_true]); pi = np.array([idx.get(v, -1) for v in y_pred])
    ok = (ti >= 0) & (pi >= 0); ti, pi = ti[ok], pi[ok]; n = len(ti)
    cm = np.zeros((k, k), dtype=int); np.add.at(cm, (ti, pi), 1)
    support = cm.sum(1); predicted = cm.sum(0); tp = np.diag(cm).astype(float)
    prec = np.divide(tp, predicted, out=np.zeros(k), where=predicted > 0)
    rec = np.divide(tp, support, out=np.zeros(k), where=support > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros(k), where=(prec + rec) > 0)
    w = support / max(support.sum(), 1)
    acc = float(tp.sum() / max(n, 1)); present = support > 0
    m = dict(n_test=int(n), classes=names, n_classes=k, accuracy=acc,
             balanced_accuracy=float(rec[present].mean()) if present.any() else float('nan'),
             precision_macro=float(prec.mean()), precision_micro=acc, precision_weighted=float((prec * w).sum()),
             recall_macro=float(rec.mean()), recall_micro=acc, recall_weighted=float((rec * w).sum()),
             f1_macro=float(f1.mean()), f1_micro=acc, f1_weighted=float((f1 * w).sum()),
             imbalance_ratio=float(support[present].max() / support[present].min()) if present.any() else float('nan'),
             minority_share=float(support[present].min() / max(support.sum(), 1)) if present.any() else float('nan'),
             majority_share=float(support.max() / max(support.sum(), 1)))
    auc_ovr = np.full(k, np.nan); curves = {}; note = ''
    if scores is not None:
        S = np.asarray(scores, dtype=float)[ok]
        if S.ndim == 1:                                        # binary: the score is P(second class)
            S = np.column_stack([1 - S, S])
        for j in range(k):
            pos = ti == j
            if 0 < pos.sum() < n:
                auc_ovr[j] = _auc_binary(pos, S[:, j]); f, t = _curve(pos, S[:, j])
                curves[names[j]] = dict(fpr=f, tpr=t, auc=float(auc_ovr[j]), support=int(support[j]))
        valid = ~np.isnan(auc_ovr)
        if valid.any():
            m['roc_auc_macro'] = float(np.nanmean(auc_ovr)); m['roc_auc_weighted'] = float(np.nansum(auc_ovr * support) / support[valid].sum())
        else: m['roc_auc_macro'] = m['roc_auc_weighted'] = float('nan')
        m['roc_auc'] = m['roc_auc_macro']
        if (~valid).any(): note = f'{int((~valid).sum())} class(es) have no test examples (or only that class) and are left out of the AUC average.'
    else:
        m['roc_auc_macro'] = m['roc_auc_weighted'] = m['roc_auc'] = float('nan')
    m['roc_auc_note'] = note
    per = pd.DataFrame({'class': names, 'precision': prec, 'recall': rec, 'f1_score': f1, 'support': support.astype(int),
                        'predicted': predicted.astype(int), 'roc_auc_ovr': auc_ovr})
    return dict(metrics=m, confusion=pd.DataFrame(cm, index=names, columns=names), per_class=per, roc_curves=dict(per_class=curves))

def regression_metrics(y_true, y_pred):
    """MAE, MSE, RMSE, R-squared and percentage-error summaries (money scale)."""
    y = np.asarray(y_true, dtype=float); p = np.asarray(y_pred, dtype=float); e = p - y
    ss_res = float((e ** 2).sum()); ss_tot = float(((y - y.mean()) ** 2).sum())
    pos = y > 0; ape = np.abs(e[pos]) / y[pos] * 100
    return dict(n_test=int(len(y)), MAE=float(np.abs(e).mean()), MSE=float((e ** 2).mean()), RMSE=float(np.sqrt((e ** 2).mean())),
                R2=float(1 - ss_res / ss_tot) if ss_tot > 0 else float('nan'),
                median_abs_pct_error=float(np.median(ape)) if len(ape) else float('nan'),
                within_25pct=float((ape <= 25).mean() * 100) if len(ape) else float('nan'))

def evaluate_classifier(name, model, X_test, y_test, labels=None):
    """Score one fitted scikit-learn classifier on a test set (used by the verification cell)."""
    proba = model.predict_proba(X_test); classes = list(model.classes_)
    res = classification_metrics(y_test, model.predict(X_test), scores=proba, labels=classes, class_order=classes)
    return SimpleNamespace(name=name, metrics=res['metrics'], confusion=res['confusion'], per_class=res['per_class'], roc_curves=res['roc_curves'])
