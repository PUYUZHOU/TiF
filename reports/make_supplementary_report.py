#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_all_in_one.py
把若干 CSV/JSON 指标与现有诊断 PDF 合并成一份“可发送”的总报告 PDF。

功能：
1) 读取 cohort CSV（非金融/金融） -> 生成表格页（可跨页）
2) 读取 Ridge/深度头 metrics.json -> 生成摘要表（自动提取 best val_rmse、best epoch、last train_rmse 等，尽量鲁棒）
3) 将已有诊断/实验 PDF 拼接到末尾
4) 所有文件“存在则收录、缺失就跳过并在封面说明”

依赖：reportlab, PyPDF2, matplotlib（一般环境已有）
如缺：pip install reportlab PyPDF2 matplotlib
"""

from __future__ import annotations
import os, json, argparse, datetime, math, tempfile
from pathlib import Path

import pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Spacer, Image
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from PyPDF2 import PdfMerger

# ------------------------- 默认路径（与你当前目录一致） -------------------------
DEFAULTS = {
    "cohort_nonfin_csv": "data/cohort_nonfin_ebitda.csv",
    "diag_nonfin_pdf":   "reports/diagnose_nonfin_ebitda.pdf",
    "ridge_nonfin_json": "experiments/exp_ridge_annual_nonfin_ebitda/ridge_metrics.json",
    "deep_nonfin_json":  "experiments/exp_annual_bounded_nonfin_ebitda/metrics.json",

    "cohort_fin_csv":    "data/cohort_fin_roaa.csv",
    "diag_fin_pdf":      "reports/diagnose_fin_roaa.pdf",
    "ridge_fin_json":    "experiments/exp_ridge_annual_fin_roaa/ridge_metrics.json",
    "deep_fin_json":     "experiments/exp_annual_bounded_fin_roaa/metrics.json",
}

# ------------------------------ 小工具 ------------------------------
def _exists(p: str | Path) -> bool:
    return p and Path(p).is_file()

def _safe_read_csv(path: str | Path) -> pd.DataFrame | None:
    try:
        return pd.read_csv(path)
    except Exception:
        return None

def _safe_read_json(path: str | Path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def _nice_num(x) -> str:
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "NA"
    try:
        if abs(float(x)) >= 1000:
            return f"{float(x):.1f}"
        return f"{float(x):.4f}"
    except Exception:
        return str(x)

def _best_val_rmse(hist: dict) -> tuple[float|None, int|None]:
    """
    尝试从公司 history 里找最佳 val_rmse 及其 epoch
    兼容 keys: 'val_rmse' 或 'val_loss'（取最小）
    """
    for k in ("val_rmse", "val_loss"):
        if k in hist and isinstance(hist[k], list) and len(hist[k]) > 0:
            arr = [v for v in hist[k]]
            clean = [(i, v) for i, v in enumerate(arr, start=1)
                     if v is not None and not (isinstance(v, float) and math.isnan(v))]
            if clean:
                ep, val = min(clean, key=lambda t: t[1])
                return float(val), int(ep)
    return None, None

def _last(arr):
    if not isinstance(arr, list) or len(arr) == 0:
        return None
    v = arr[-1]
    try:
        return float(v)
    except Exception:
        return v

def _ensure_cols(df: pd.DataFrame, wanted: list[str]) -> pd.DataFrame:
    miss = [c for c in wanted if c not in df.columns]
    for c in miss:
        df[c] = ""
    return df[wanted]

# ------------------------------ 报告生成（ReportLab） ------------------------------
def _section_title(text: str, styles):
    return Paragraph(f"<b>{text}</b>", styles["Heading2"])

def _normal(text: str, styles):
    return Paragraph(text, styles["BodyText"])

def _table_from_df(df: pd.DataFrame, max_rows_per_page=40) -> list:
    """
    将 DataFrame 分块渲染为多个 Table（自动分页），返回 flowables 列表
    """
    flows = []
    data = [list(df.columns)] + df.astype(object).values.tolist()
    # 分块（保留表头）
    chunk = [data[0]]
    for i, row in enumerate(data[1:], start=1):
        chunk.append(row)
        if (i % max_rows_per_page == 0) and (i < len(data) - 1):
            flows.extend(_build_one_table(chunk))
            flows.append(PageBreak())
            chunk = [data[0]]
    flows.extend(_build_one_table(chunk))
    return flows

def _build_one_table(rows):
    if len(rows) <= 1:  # 只有表头或空
        return []
    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("GRID", (0,0), (-1,-1), 0.25, colors.grey),
        ("FONTSIZE", (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.whitesmoke, colors.white]),
    ]))
    return [t, Spacer(1, 0.3*cm)]

def _make_summary_pdf(tmp_summary_pdf: Path,
                      paths: dict,
                      also_merge: list[str] | None = None):
    doc = SimpleDocTemplate(str(tmp_summary_pdf), pagesize=A4,
                            leftMargin=1.6*cm, rightMargin=1.6*cm,
                            topMargin=1.4*cm, bottomMargin=1.4*cm)
    styles = getSampleStyleSheet()
    flows = []

    # ---------------- 封面 ----------------
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    flows.append(Paragraph("<b>All-in-one Experiment Bundle</b>", styles["Title"]))
    flows.append(Spacer(1, 0.4*cm))
    flows.append(_normal(f"Generated at: {now}", styles))
    flows.append(Spacer(1, 0.2*cm))

    included = []
    missing  = []
    for k, p in paths.items():
        if _exists(p): included.append((k, p))
        else:          missing.append((k, p))

    flows.append(_section_title("Included files", styles))
    if included:
        df_in = pd.DataFrame(included, columns=["key", "path"])
        flows.extend(_table_from_df(df_in, max_rows_per_page=40))
    else:
        flows.append(_normal("None", styles))
    flows.append(Spacer(1, 0.2*cm))

    flows.append(_section_title("Missing files (skipped)", styles))
    if missing:
        df_mi = pd.DataFrame(missing, columns=["key", "path"])
        flows.extend(_table_from_df(df_mi, max_rows_per_page=40))
    else:
        flows.append(_normal("None", styles))
    flows.append(PageBreak())

    # -------------- Cohort: Non-fin --------------
    if _exists(paths["cohort_nonfin_csv"]):
        df = _safe_read_csv(paths["cohort_nonfin_csv"])
        flows.append(_section_title("Cohort (Non-fin, EBITDA Margin)", styles))
        if df is not None and len(df) > 0:
            keep_cols = ["conm_label", "conm", "sic", "n_years", "val_std", "clip_frac"]
            df2 = _ensure_cols(df.copy(), keep_cols)
            flows.extend(_table_from_df(df2, max_rows_per_page=36))
        else:
            flows.append(_normal("Failed to read or empty CSV.", styles))
        flows.append(PageBreak())

    # -------------- Cohort: Fin --------------
    if _exists(paths["cohort_fin_csv"]):
        df = _safe_read_csv(paths["cohort_fin_csv"])
        flows.append(_section_title("Cohort (Financials, ROAA)", styles))
        if df is not None and len(df) > 0:
            keep_cols = ["conm_label", "conm", "sic", "n_years", "val_std", "clip_frac"]
            df2 = _ensure_cols(df.copy(), keep_cols)
            flows.extend(_table_from_df(df2, max_rows_per_page=36))
        else:
            flows.append(_normal("Failed to read or empty CSV.", styles))
        flows.append(PageBreak())

    # -------------- Ridge summaries --------------
    def ridge_block(title, json_path):
        flows.append(_section_title(title, styles))
        J = _safe_read_json(json_path)
        if not J:
            flows.append(_normal("Missing or unreadable JSON.", styles))
            flows.append(PageBreak()); return

        rows=[]
        # 兼容不同结构：尽量从 dict/list 里抽 company & val_rmse/val_r2/train_rmse
        if isinstance(J, dict):
            # 可能 {company_id: {...}} 或 {"metrics":[...] }
            if "metrics" in J and isinstance(J["metrics"], list):
                for item in J["metrics"]:
                    cid = item.get("company", item.get("label", "NA"))
                    rows.append([cid, _nice_num(item.get("val_rmse")), _nice_num(item.get("val_r2")), _nice_num(item.get("train_rmse"))])
            else:
                for cid, item in J.items():
                    if isinstance(item, dict):
                        rows.append([cid, _nice_num(item.get("val_rmse")), _nice_num(item.get("val_r2")), _nice_num(item.get("train_rmse"))])
        elif isinstance(J, list):
            for item in J:
                if isinstance(item, dict):
                    cid = item.get("company", item.get("label", "NA"))
                    rows.append([cid, _nice_num(item.get("val_rmse")), _nice_num(item.get("val_r2")), _nice_num(item.get("train_rmse"))])

        if rows:
            df = pd.DataFrame(rows, columns=["company", "val_RMSE", "val_R2", "train_RMSE"])
            flows.extend(_table_from_df(df, max_rows_per_page=40))
        else:
            # 兜底：原样 pretty print JSON（截断为表）
            df = pd.DataFrame([{"json": json.dumps(J, ensure_ascii=False)[:1200] + "..."}])
            flows.extend(_table_from_df(df, max_rows_per_page=40))
        flows.append(PageBreak())

    if _exists(paths["ridge_nonfin_json"]):
        ridge_block("Ridge Summary (Non-fin, EBITDA Margin)", paths["ridge_nonfin_json"])
    if _exists(paths["ridge_fin_json"]):
        ridge_block("Ridge Summary (Financials, ROAA)", paths["ridge_fin_json"])

    # -------------- Deep-head summaries --------------
    def deep_block(title, json_path):
        flows.append(_section_title(title, styles))
        J = _safe_read_json(json_path)
        if not J:
            flows.append(_normal("Missing or unreadable JSON.", styles))
            flows.append(PageBreak()); return

        rows=[]
        # 预期结构：{"companies": {name: {train_rmse:[], val_rmse:[], ...}}}
        companies = None
        if isinstance(J, dict):
            companies = J.get("companies") or J.get("history") or J.get("results")
        if isinstance(companies, dict):
            for name, hist in companies.items():
                if not isinstance(hist, dict):
                    continue
                best_val, best_ep = _best_val_rmse(hist)
                last_tr = _last(hist.get("train_rmse", []))
                last_tl = _last(hist.get("train_loss", []))
                rows.append([name, _nice_num(best_val), best_ep or "NA", _nice_num(last_tr), _nice_num(last_tl)])
        if rows:
            df = pd.DataFrame(rows, columns=["company", "best_val_RMSE", "best_epoch", "last_train_RMSE", "last_train_loss"])
            flows.extend(_table_from_df(df, max_rows_per_page=36))
        else:
            df = pd.DataFrame([{"json": json.dumps(J, ensure_ascii=False)[:1200] + "..."}])
            flows.extend(_table_from_df(df, max_rows_per_page=40))
        flows.append(PageBreak())

    if _exists(paths["deep_nonfin_json"]):
        deep_block("Deep-head Summary (Non-fin, EBITDA Margin)", paths["deep_nonfin_json"])
    if _exists(paths["deep_fin_json"]):
        deep_block("Deep-head Summary (Financials, ROAA)", paths["deep_fin_json"])

    # -------------- 可选：插入你额外指定的图片（例如曲线图 png）--------------
    # if False and _exists("some_plot.png"):
    #     flows.append(Image("some_plot.png", width=16*cm, height=8*cm))
    #     flows.append(PageBreak())

    # 生成 summary pdf
    doc.build(flows)

# ------------------------------ 主入口：合并现有 PDF ------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort-nonfin", default=DEFAULTS["cohort_nonfin_csv"])
    ap.add_argument("--diag-nonfin",   default=DEFAULTS["diag_nonfin_pdf"])
    ap.add_argument("--ridge-nonfin",  default=DEFAULTS["ridge_nonfin_json"])
    ap.add_argument("--deep-nonfin",   default=DEFAULTS["deep_nonfin_json"])

    ap.add_argument("--cohort-fin",    default=DEFAULTS["cohort_fin_csv"])
    ap.add_argument("--diag-fin",      default=DEFAULTS["diag_fin_pdf"])
    ap.add_argument("--ridge-fin",     default=DEFAULTS["ridge_fin_json"])
    ap.add_argument("--deep-fin",      default=DEFAULTS["deep_fin_json"])

    ap.add_argument("--extra-pdfs", nargs="*", default=[],
                    help="另外想并入的 PDF（可多个）")
    ap.add_argument("--out", default="reports/all_in_one_bundle.pdf")
    args = ap.parse_args()

    paths = {
        "cohort_nonfin_csv": args.cohort_nonfin,
        "diag_nonfin_pdf":   args.diag_nonfin,
        "ridge_nonfin_json": args.ridge_nonfin,
        "deep_nonfin_json":  args.deep_nonfin,

        "cohort_fin_csv":    args.cohort_fin,
        "diag_fin_pdf":      args.diag_fin,
        "ridge_fin_json":    args.ridge_fin,
        "deep_fin_json":     args.deep_fin,
    }

    # 先生成 summary.pdf
    with tempfile.TemporaryDirectory() as tmpd:
        tmp_summary = Path(tmpd) / "summary.pdf"
        _make_summary_pdf(tmp_summary, paths)

        merger = PdfMerger()
        merger.append(str(tmp_summary))

        # 追加诊断/其它 PDF（存在则并）
        for key in ("diag_nonfin_pdf", "diag_fin_pdf"):
            p = paths[key]
            if _exists(p):
                merger.append(p)
        for p in args.extra_pdfs:
            if _exists(p):
                merger.append(p)

        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        with open(outp, "wb") as f:
            merger.write(f)
        merger.close()

    print(f"[TiF][BUNDLE] Wrote: {args.out}")

if __name__ == "__main__":
    main()