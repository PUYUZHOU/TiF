#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_exp_report.py (robust)
- 兼容 val_* 为 None 的情形；封面页不再对 None 做浮点格式化
- 画图前对 (x,y) 做最小长度裁剪；若全空则显示 "No data"
- sMAPE 优先，没有则回退 MAPE；都没有则跳过该图
"""
import os, json, argparse
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

def _safe_list(x):
    if x is None: return []
    if isinstance(x, (list, tuple, np.ndarray)): return list(x)
    return []

def _strip_trailing_nones(v):
    v = _safe_list(v)
    while v and (v[-1] is None):
        v.pop()
    return v

def _align_xy(x, y):
    x = _safe_list(x)
    y = _safe_list(y)
    k = min(len(x), len(y))
    if k == 0: return None, None
    return x[:k], y[:k]

def _plot_pair(title, x, y1, label1, y2, label2, ylabel):
    fig = plt.figure(figsize=(10.5, 6.0))
    ax = plt.gca()
    ok = False
    if y1 is not None:
        xx, yy = _align_xy(x, y1)
        if xx is not None:
            ax.plot(xx, yy, label=label1); ok = True
    if y2 is not None:
        xx, yy = _align_xy(x, y2)
        if xx is not None:
            ax.plot(xx, yy, label=label2); ok = True
    ax.set_title(title, fontweight="bold")
    ax.set_xlabel("epoch"); ax.set_ylabel(ylabel)
    ax.grid(True, linestyle="--", alpha=0.4)
    if ok: ax.legend()
    else:  ax.text(0.5, 0.5, "No data", ha="center", va="center", fontsize=14, transform=ax.transAxes)
    plt.tight_layout()
    return fig

def _fmt_last(v):
    v2 = _strip_trailing_nones(v)
    if not v2: return "NA"
    x = v2[-1]
    return f"{x:.4f}" if isinstance(x, (int, float, np.floating)) else str(x)

def _company_pages(pdf, name, hist):
    epochs   = _safe_list(hist.get("epoch") or hist.get("epochs"))
    tr_loss  = _safe_list(hist.get("train_loss"))
    va_loss  = _safe_list(hist.get("val_loss"))
    tr_rmse  = _safe_list(hist.get("train_rmse"))
    va_rmse  = _safe_list(hist.get("val_rmse"))
    tr_r2    = _safe_list(hist.get("train_r2"))
    va_r2    = _safe_list(hist.get("val_r2"))

    tr_smape = hist.get("train_smape")
    va_smape = hist.get("val_smape")
    tr_mape  = hist.get("train_mape")
    va_mape  = hist.get("val_mape")
    y1 = tr_smape if tr_smape is not None else tr_mape
    y2 = va_smape if va_smape is not None else va_mape
    mlabel = "sMAPE" if tr_smape is not None or va_smape is not None else ("MAPE" if tr_mape is not None or va_mape is not None else None)

    # summary page
    fig = plt.figure(figsize=(10.5, 6.0)); plt.axis("off")
    title = f"{name} — Summary"
    lines = [
        f"last train_loss: {_fmt_last(tr_loss)}",
        f"last   val_loss: {_fmt_last(va_loss)}",
        f"last train_rmse: {_fmt_last(tr_rmse)}",
        f"last   val_rmse: {_fmt_last(va_rmse)}",
        f"last   train_r2: {_fmt_last(tr_r2)}",
        f"last     val_r2: {_fmt_last(va_r2)}",
    ]
    if mlabel:
        lines += [f"last train_{mlabel}: {_fmt_last(y1)}",
                  f"last   val_{mlabel}: {_fmt_last(y2)}"]
    plt.text(0.05, 0.95, title, fontsize=16, fontweight="bold", va="top")
    for i, line in enumerate(lines, 1):
        plt.text(0.07, 0.95 - 0.06*i, line, fontsize=12, va="top")
    plt.tight_layout(); pdf.savefig(fig); plt.close(fig)

    # curves
    pdf.savefig(_plot_pair(f"{name} — Loss", epochs, tr_loss, "train_loss", va_loss, "val_loss", "Loss")); plt.close()
    pdf.savefig(_plot_pair(f"{name} — RMSE", epochs, tr_rmse, "train_rmse", va_rmse, "val_rmse", "RMSE")); plt.close()
    pdf.savefig(_plot_pair(f"{name} — R²",   epochs, tr_r2,   "train_r2",   va_r2,   "val_r2",   "R²"));   plt.close()
    if mlabel:
        pdf.savefig(_plot_pair(f"{name} — {mlabel}", epochs, y1, f"train_{mlabel.lower()}",
                               y2, f"val_{mlabel.lower()}", mlabel)); plt.close()

def make_report(metrics_path, out_pdf, title):
    with open(metrics_path, "r") as f:
        metrics = json.load(f)

    os.makedirs(os.path.dirname(out_pdf), exist_ok=True)
    with PdfPages(out_pdf) as pdf:
        fig = plt.figure(figsize=(10.5, 6.0)); plt.axis("off")
        plt.text(0.5, 0.9, title, fontsize=18, fontweight="bold", ha="center")
        lines = [f"metrics: {metrics_path}",
                 f"companies: {', '.join(sorted(metrics.keys()))}" if isinstance(metrics, dict) else "companies: (empty)"]
        for i, line in enumerate(lines):
            plt.text(0.05, 0.8 - 0.07*i, line, fontsize=12)
        plt.tight_layout(); pdf.savefig(fig); plt.close(fig)

        if isinstance(metrics, dict):
            for name in sorted(metrics.keys()):
                _company_pages(pdf, name, metrics[name])

    print(f"[TiF][REPORT] Wrote: {out_pdf}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metrics", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="TiF Experiment Report")
    args = ap.parse_args()
    make_report(args.metrics, args.out, args.title)

if __name__ == "__main__":
    main()