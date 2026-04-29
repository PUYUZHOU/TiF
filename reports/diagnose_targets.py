#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
目标诊断：画指定公司的目标时间序列与分布，输出 PDF。
使用 compute_target()，支持 ebitda_margin / oibdp_margin / roaa / 任意存在列。
"""
from __future__ import annotations
import os, sys, io, yaml, argparse
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.abspath(os.path.dirname(__file__))   # .../reports
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path: sys.path.insert(0, ROOT)

from src.targets.target_utils import compute_target

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/base.yaml")
    ap.add_argument("--target", default="ebitda_margin")
    ap.add_argument("--companies", nargs="+", type=int, default=[])
    ap.add_argument("--val-years", type=int, default=3)
    ap.add_argument("--winsor", type=str, default="0.01,0.99")
    ap.add_argument("--bound", type=str, default="2.0")
    ap.add_argument("--out-pdf", default="reports/diagnose_target.pdf")
    args = ap.parse_args()

    def parse_winsor(s: str):
        parts = [float(x) for x in s.split(",")]
        return (parts[0], parts[1])
    def parse_bound(s: str):
        ps = [p.strip() for p in s.split(",")]
        if len(ps)==1:
            v = float(ps[0]); return (-abs(v), abs(v))
        return (float(ps[0]), float(ps[1]))

    cfg = yaml.safe_load(open(args.config,"r",encoding="utf-8"))
    A = pd.read_pickle(cfg["data"]["annual_pkl"]).copy()

    wins = parse_winsor(args.winsor)
    bnd  = parse_bound(args.bound)

    os.makedirs(os.path.dirname(args.out_pdf), exist_ok=True)
    with PdfPages(args.out_pdf) as pdf:
        recs = []
        for lb in args.companies:
            adf = A[A["conm_label"]==lb].sort_values("time").copy()
            y, stats = compute_target(adf, kind=args.target, winsor=wins, hard_clip=bnd)
            years = np.floor(adf["time"]).astype("Int64") if "time" in adf.columns else pd.Series([pd.NA]*len(adf))
            valid = (~y.isna()) & (~years.isna())
            idx = np.where(valid.values)[0]
            vidx = idx[-args.val_years:] if len(idx)>=args.val_years else idx
            val_std = float(np.nanstd(y.iloc[vidx])) if len(vidx)>0 else np.nan
            clip_frac = float(np.mean((y.values<=bnd[0]) | (y.values>=bnd[1])))

            # 画图
            fig, ax = plt.subplots(figsize=(6,3))
            ax.plot(adf["time"], y, marker="o", linewidth=1)
            ax.set_title(f"{str(adf['conm'].iloc[0])} (label {lb})  time series")
            ax.set_xlabel("time (year.fraction)")
            ax.set_ylabel(args.target)
            pdf.savefig(fig); plt.close(fig)

            fig, ax = plt.subplots(figsize=(6,3))
            ax.hist(y.dropna().values, bins=32)
            ax.set_title("distribution")
            ax.set_xlabel(args.target)
            meta = f"valid_years={len(idx)}\nval_years={len(vidx)}\nval_std={val_std:.4f if not np.isnan(val_std) else 'nan'}\nclip_frac={clip_frac:.4f}\nwinsor[{stats['winsor_lo']:.4g},{stats['winsor_hi']:.4g}] clip[{bnd[0]},{bnd[1]}]"
            ax.text(0.98, 0.98, meta, transform=ax.transAxes, ha="right", va="top", fontsize=8)
            pdf.savefig(fig); plt.close(fig)

            recs.append({"label": int(lb), "valid_years": int(len(idx)), "val_std": float(val_std), "clip_frac": float(clip_frac)})
    # 同步导出 CSV
    pd.DataFrame(recs).to_csv("reports/target_diagnose.csv", index=False)
    print(f"[TiF][DIAG] wrote: {args.out_pdf}  and  reports/target_diagnose.csv")

if __name__ == "__main__":
    main()