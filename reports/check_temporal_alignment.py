#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_alignment.py  (PKL 版，对齐核验)
- 从 *_pkl 读取（已经统一为绝对年 time，并包含 year/quarter/month）
- 输入公司 label，输出最近 N 年每年的年/季/月行数核验表
"""
import os, yaml, argparse, numpy as np, pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/base.yaml")
    ap.add_argument("--company", type=int, required=True)
    ap.add_argument("--years", type=int, default=12)
    ap.add_argument("--outcsv", default="reports/alignment_detail.csv")
    ap.add_argument("--outpdf", default="reports/alignment_detail.pdf")
    return ap.parse_args()

def main():
    args = parse_args()
    cfg = yaml.safe_load(open(args.config,"r",encoding="utf-8"))
    A = pd.read_pickle(cfg["data"]["annual_pkl"])
    Q = pd.read_pickle(cfg["data"]["quarterly_pkl"])
    M = pd.read_pickle(cfg["data"]["monthly_pkl"])

    adf = A[A["conm_label"]==args.company].copy()
    qdf = Q[Q["conm_label"]==args.company].copy()
    mdf = M[M["conm_label"]==args.company].copy()

    # 年份取整（优先 year 列，后备 floor(time)）
    for df in (adf,qdf,mdf):
        if "year" not in df.columns or df["year"].isna().all():
            df["year"] = np.floor(df["time"]).astype("Int64")

    adf = adf.sort_values(["year","time"])
    qdf = qdf.sort_values(["year","time"])
    mdf = mdf.sort_values(["year","time"])

    years = adf["year"].dropna().unique().astype(int)
    if len(years) == 0:
        raise SystemExit(f"No annual years for company {args.company}")
    years = years[-args.years:] if len(years)>args.years else years

    rows=[]
    for y in years:
        qa = qdf[qdf["year"]==y]
        mm = mdf[mdf["year"]==y]
        q_cnt = int(qa.shape[0])
        m_cnt = int(mm.shape[0])
        q_set = sorted([int(x) for x in qa.get("quarter", pd.Series(dtype=float)).dropna().unique()])[:10]
        m_set = sorted([int(x) for x in mm.get("month", pd.Series(dtype=float)).dropna().unique()])[:12]
        rows.append({
            "company": args.company,
            "year": int(y),
            "annual_rows": int((adf["year"]==y).sum()),
            "quarterly_rows": q_cnt,
            "quarter_set": ",".join(str(k) for k in q_set),
            "monthly_rows": m_cnt,
            "month_set": ",".join(str(k) for k in m_set)
        })
    out = pd.DataFrame(rows)

    os.makedirs("reports", exist_ok=True)
    out.to_csv(args.outcsv, index=False)
    with PdfPages(args.outpdf) as pdf:
        fig = plt.figure(figsize=(10.5, 5.8)); plt.axis("off")
        plt.text(0.5,0.92,f"Alignment Check — company {args.company}", ha="center", va="center", fontsize=14, weight="bold")
        plt.table(cellText=out.values, colLabels=out.columns, loc="center")
        plt.tight_layout(); pdf.savefig(fig); plt.close(fig)
    print(f"[TiF] wrote: {args.outcsv}, {args.outpdf}")

if __name__ == "__main__":
    main()