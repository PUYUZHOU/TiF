#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
汇总 TiF 结果，产出论文配图与表格（非金融 EBITDA；金融 ROAA）。
输入：cohort CSV + metrics.json
输出：
  pics/nonfin_bounded_curves.pdf
  pics/fin_roaa_curves.pdf
  tables/nonfin_summary.tex
  tables/fin_roaa_summary.tex
可选：
  pics/ablation_radar.pdf  （若提供 ablation 汇总 CSV/JSON）
"""
import os, json, math, argparse, textwrap
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def _ensure_dirs():
    Path("pics").mkdir(parents=True, exist_ok=True)
    Path("tables").mkdir(parents=True, exist_ok=True)

def _read_json(p):
    if not Path(p).exists(): return None
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def _safe_get(d, *keys, default=np.nan):
    cur = d
    for k in keys:
        if cur is None or k not in cur: return default
        cur = cur[k]
    return cur

def _summarize_company_metrics(metrics_json):
    """兼容不同字段命名：val_rmse_best / best_val_rmse / val_RMSE 等"""
    rows = []
    if not metrics_json: return pd.DataFrame(columns=["label","val_rmse","val_r2"])
    for k,v in metrics_json.items():
        # 公司 label
        try:
            label = int(k)
        except:
            label = k

        # 取最优验证 RMSE / R2（多字段兜底）
        cand_rmse = [
            _safe_get(v, "val_rmse_best"),
            _safe_get(v, "best_val_rmse"),
            _safe_get(v, "val_RMSE"),
            _safe_get(v, "val_rmse"),
        ]
        cand_r2 = [
            _safe_get(v, "val_r2_best"),
            _safe_get(v, "best_val_r2"),
            _safe_get(v, "val_R2"),
            _safe_get(v, "val_r2"),
        ]
        rmse = np.nanmin([x for x in cand_rmse if isinstance(x,(int,float)) or (isinstance(x,np.floating))])
        r2   = np.nanmax([x for x in cand_r2   if isinstance(x,(int,float)) or (isinstance(x,np.floating))])
        rows.append({"label":label, "val_rmse":rmse, "val_r2":r2, "raw":v})
    df = pd.DataFrame(rows)
    return df.sort_values("label")

def _plot_learning_curves(metrics_json, save_path, title="Learning curves (val RMSE)"):
    """画每家公司的 val_rmse 随 epoch 的曲线；若只存 best 值，则跳过曲线、仅散点。"""
    if not metrics_json:
        print(f"[WARN] no metrics for {save_path}")
        return
    # 选择最多 6 家（可根据 cohort 规模改）
    items = list(metrics_json.items())[:6]
    n = len(items)
    if n == 0: return
    cols = 3
    rows = math.ceil(n/cols)
    plt.figure(figsize=(4*cols, 3.0*rows), dpi=200)
    for i,(k,v) in enumerate(items,1):
        ax = plt.subplot(rows, cols, i)
        label = k
        hist = None
        # 尝试各种命名
        for cand in ["val_rmse_hist","val_RMSE_hist","history_val_rmse","val_history"]:
            if isinstance(v.get(cand), (list, tuple)): hist = v[cand]; break
        if hist is not None and len(hist)>0:
            ax.plot(range(1,len(hist)+1), hist, marker="o", linewidth=1)
            best = np.nanmin(hist)
            ax.set_title(f"company {label}  (best={best:.3g})", fontsize=10)
            ax.set_xlabel("epoch"); ax.set_ylabel("val RMSE")
            ax.grid(alpha=0.3)
        else:
            # 只有 best，画成点
            rmse = _safe_get(v,"val_rmse_best", default=np.nan)
            if not np.isnan(rmse):
                ax.scatter([1],[rmse])
                ax.set_ylim(0, rmse*1.2 if rmse>0 else 1.0)
            ax.set_title(f"company {label}  (best-only)", fontsize=10)
            ax.set_xlabel("epoch"); ax.set_ylabel("val RMSE")
            ax.grid(alpha=0.3)
    plt.suptitle(title, y=1.02, fontsize=12)
    plt.tight_layout()
    plt.savefig(save_path, bbox_inches="tight")
    plt.close()

def _write_summary_table(df_ridge, df_bounded, cohort_csv, out_tex, title):
    cohort = pd.read_csv(cohort_csv) if Path(cohort_csv).exists() else pd.DataFrame()
    n_cohort = len(cohort)
    def agg(df):
        if df is None or df.empty:
            return dict(n=0, r2_med=np.nan, r2_pos=np.nan, rmse_med=np.nan)
        r2 = df["val_r2"].astype(float)
        rm = df["val_rmse"].astype(float)
        return dict(
            n=len(df),
            r2_med=np.nanmedian(r2),
            r2_pos=float(np.mean(r2>0.0))*100.0,
            rmse_med=np.nanmedian(rm),
        )
    a = agg(df_ridge); b = agg(df_bounded)
    # 生成可 \input 的 tabular
    lines = []
    lines.append(r"\begin{table}[t]")
    lines.append(r"\centering")
    lines.append(r"\caption{" + title + r"}")
    lines.append(r"\label{tab:" + Path(out_tex).stem + r"}")
    lines.append(r"\begin{tabular}{lcccc}")
    lines.append(r"\toprule")
    lines.append(r"& \#companies & median $R^2$ & \%($R^2\!>\!0$) & median RMSE \\")
    lines.append(r"\midrule")
    lines.append(fr"Ridge & {a['n']} / {n_cohort} & {a['r2_med']:.3g} & {a['r2_pos']:.1f}\% & {a['rmse_med']:.3g} \\")
    lines.append(fr"TiF (bounded) & {b['n']} / {n_cohort} & {b['r2_med']:.3g} & {b['r2_pos']:.1f}\% & {b['rmse_med']:.3g} \\")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabular}")
    lines.append(r"\end{table}")
    Path(out_tex).write_text("\n".join(lines), encoding="utf-8")
    print(f"[WRITE] {out_tex}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort_nonfin", default="data/cohort_nonfin_ebitda.csv")
    ap.add_argument("--ridge_nonfin", default="experiments/exp_ridge_annual_nonfin_ebitda/ridge_metrics.json")
    ap.add_argument("--bounded_nonfin", default="experiments/exp_annual_bounded_nonfin_ebitda/metrics.json")
    ap.add_argument("--cohort_fin", default="data/cohort_fin_roaa.csv")
    ap.add_argument("--ridge_fin", default="experiments/exp_ridge_annual_fin_roaa/ridge_metrics.json")
    ap.add_argument("--bounded_fin", default="experiments/exp_annual_bounded_fin_roaa/metrics.json")
    args = ap.parse_args()

    _ensure_dirs()

    # 非金融
    ridge_nonfin_j = _read_json(args.ridge_nonfin)
    bound_nonfin_j = _read_json(args.bounded_nonfin)
    df_ridge_nonfin = _summarize_company_metrics(ridge_nonfin_j)
    df_bound_nonfin = _summarize_company_metrics(bound_nonfin_j)
    _plot_learning_curves(bound_nonfin_j, "pics/nonfin_bounded_curves.pdf", title="Non-finance (EBITDA margin) — bounded model")
    _write_summary_table(df_ridge_nonfin, df_bound_nonfin, args.cohort_nonfin,
                         "tables/nonfin_summary.tex",
                         "Non-finance cohort (EBITDA margin): rolling validation summary")

    # 金融
    ridge_fin_j = _read_json(args.ridge_fin)
    bound_fin_j = _read_json(args.bounded_fin)
    df_ridge_fin = _summarize_company_metrics(ridge_fin_j)
    df_bound_fin = _summarize_company_metrics(bound_fin_j)
    _plot_learning_curves(bound_fin_j, "pics/fin_roaa_curves.pdf", title="Finance (ROAA) — bounded model")
    _write_summary_table(df_ridge_fin, df_bound_fin, args.cohort_fin,
                         "tables/fin_roaa_summary.tex",
                         "Finance cohort (ROAA): rolling validation summary")

    print("[DONE] assets written to pics/ and tables/")

if __name__ == "__main__":
    main()