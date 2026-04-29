#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# TiF public GitHub release folder preparation
# Author: Puyu Zhou project release helper
# Purpose:
#   Copy selected core scripts, configs, results, and figures
#   from the original research workspace into a clean GitHub
#   release folder.
# ============================================================

# --------- PLEASE EDIT THIS LINE ----------
SRC_ROOT="/media/data/ZHOU_PUYU/Archive/Trans/TiF"
# Example:
# SRC_ROOT="/media/data/ZHOU_PUYU/TiF_original"
# or:
# SRC_ROOT="/home/ps/_zhoupuyu/TiF"
# -----------------------------------------

DST_ROOT="/media/data/ZHOU_PUYU/TiF"

echo "[INFO] Source root: ${SRC_ROOT}"
echo "[INFO] Destination root: ${DST_ROOT}"

if [[ ! -d "${SRC_ROOT}" ]]; then
  echo "[ERROR] SRC_ROOT does not exist: ${SRC_ROOT}"
  echo "[ACTION] Please edit SRC_ROOT in this script before running."
  exit 1
fi

if [[ ! -d "${DST_ROOT}" ]]; then
  echo "[ERROR] DST_ROOT does not exist: ${DST_ROOT}"
  echo "[ACTION] Please create it first: mkdir -p ${DST_ROOT}"
  exit 1
fi

# Avoid accidentally using the same folder as source and destination.
SRC_REAL="$(realpath "${SRC_ROOT}")"
DST_REAL="$(realpath "${DST_ROOT}")"
if [[ "${SRC_REAL}" == "${DST_REAL}" ]]; then
  echo "[ERROR] SRC_ROOT and DST_ROOT are the same directory."
  echo "[ACTION] Use the original TiF workspace as SRC_ROOT, not the new public folder."
  exit 1
fi

# ------------------------------------------------------------------
# 1. Create clean public-release folder structure
# ------------------------------------------------------------------

mkdir -p "${DST_ROOT}"/{configs,scripts,reports,assets/figures,assets/tables,results/core_benchmark,results/external_nonfin_ebitda,results/external_fin_roaa,results/ablation,data/schema,data/sample,data/cohorts,src/tif,src/data,src/targets,src/baselines,src/utils,docs}

# ------------------------------------------------------------------
# 2. Copy config
# ------------------------------------------------------------------

if [[ -f "${SRC_ROOT}/configs/base.yaml" ]]; then
  cp "${SRC_ROOT}/configs/base.yaml" "${DST_ROOT}/configs/default.yaml"
  echo "[COPY] configs/base.yaml -> configs/default.yaml"
else
  echo "[WARN] Missing: configs/base.yaml"
fi

# ------------------------------------------------------------------
# 3. Copy and rename core experiment scripts
# ------------------------------------------------------------------
# New professional names:
#   train_tif.py              : main TiF experiment entry
#   train_tif_bounded.py      : bounded target setting used in accepted paper
#   train_tif_log_target.py   : log-target historical variant, kept as optional
#   train_ridge_baseline.py   : ridge baseline
#   build_cohorts.py          : cohort construction
#   build_timescale_tables.py : annual/quarter/month table preparation
#   target_utils.py           : target processing utils
#   paths.py                  : path utils

copy_if_exists() {
  local src="$1"
  local dst="$2"
  if [[ -f "${src}" ]]; then
    mkdir -p "$(dirname "${dst}")"
    cp "${src}" "${dst}"
    echo "[COPY] ${src#${SRC_ROOT}/} -> ${dst#${DST_ROOT}/}"
  else
    echo "[WARN] Missing: ${src#${SRC_ROOT}/}"
  fi
}

copy_if_exists "${SRC_ROOT}/src/run_experiment.py" \
               "${DST_ROOT}/src/train_tif.py"

copy_if_exists "${SRC_ROOT}/src/run_experiment_annual_bounded.py" \
               "${DST_ROOT}/src/train_tif_bounded.py"

copy_if_exists "${SRC_ROOT}/src/run_experiment_logy.py" \
               "${DST_ROOT}/src/train_tif_log_target.py"

copy_if_exists "${SRC_ROOT}/src/baselines/run_ridge_annual.py" \
               "${DST_ROOT}/src/baselines/train_ridge_baseline.py"

copy_if_exists "${SRC_ROOT}/src/data/build_cohort_clean.py" \
               "${DST_ROOT}/src/data/build_cohorts.py"

copy_if_exists "${SRC_ROOT}/src/data/make_pkls_abs_time.py" \
               "${DST_ROOT}/src/data/build_timescale_tables.py"

copy_if_exists "${SRC_ROOT}/src/targets/__init__.py" \
               "${DST_ROOT}/src/targets/__init__.py"

copy_if_exists "${SRC_ROOT}/src/targets/target_utils.py" \
               "${DST_ROOT}/src/targets/target_utils.py"

copy_if_exists "${SRC_ROOT}/src/utils/paths.py" \
               "${DST_ROOT}/src/utils/paths.py"

copy_if_exists "${SRC_ROOT}/src/tools/get_labels.py" \
               "${DST_ROOT}/src/data/extract_labels.py"

# ------------------------------------------------------------------
# 4. Copy report / figure generation scripts with cleaner names
# ------------------------------------------------------------------

copy_if_exists "${SRC_ROOT}/reports/make_results_assets.py" \
               "${DST_ROOT}/reports/make_figures.py"

copy_if_exists "${SRC_ROOT}/reports/make_exp_report.py" \
               "${DST_ROOT}/reports/make_experiment_report.py"

copy_if_exists "${SRC_ROOT}/reports/make_all_in_one.py" \
               "${DST_ROOT}/reports/make_supplementary_report.py"

# Optional diagnostic scripts
copy_if_exists "${SRC_ROOT}/reports/diagnose_target.py" \
               "${DST_ROOT}/reports/diagnose_targets.py"

copy_if_exists "${SRC_ROOT}/reports/check_alignment.py" \
               "${DST_ROOT}/reports/check_temporal_alignment.py"

# ------------------------------------------------------------------
# 5. Copy public visual assets
# ------------------------------------------------------------------

copy_if_exists "${SRC_ROOT}/rolling_protocol.svg" \
               "${DST_ROOT}/assets/rolling_origin_protocol.svg"

copy_if_exists "${SRC_ROOT}/tif_arch.svg" \
               "${DST_ROOT}/assets/tif_architecture.svg"

# Copy likely useful report PDFs as temporary assets.
# Later we can convert selected pages/figures to PNG for README.
for f in \
  "${SRC_ROOT}/reports/TiF_all_in_one_latest.pdf" \
  "${SRC_ROOT}/reports/TiF_all_in_one.pdf" \
  "${SRC_ROOT}/reports/cohort_report.pdf" \
  "${SRC_ROOT}/reports/data_inventory_report.pdf" \
  "${SRC_ROOT}/reports/target_diagnose_ebitda_margin.pdf" \
  "${SRC_ROOT}/reports/diagnose_nonfin_ebitda.pdf" \
  "${SRC_ROOT}/reports/diagnose_fin_roaa.pdf"
do
  if [[ -f "${f}" ]]; then
    cp "${f}" "${DST_ROOT}/assets/figures/$(basename "${f}")"
    echo "[COPY] ${f#${SRC_ROOT}/} -> assets/figures/$(basename "${f}")"
  fi
done

# Copy CSV tables useful for later README / paper assets.
for f in \
  "${SRC_ROOT}/reports/alignment_detail.csv" \
  "${SRC_ROOT}/reports/cohort_companies.csv" \
  "${SRC_ROOT}/reports/company_inventory.csv" \
  "${SRC_ROOT}/reports/target_diagnose.csv" \
  "${SRC_ROOT}/reports/targets_nonnull_summary.csv" \
  "${SRC_ROOT}/reports/targets_presence.csv" \
  "${SRC_ROOT}/reports/valid_counts.csv" \
  "${SRC_ROOT}/reports/columns_annual.csv" \
  "${SRC_ROOT}/reports/columns_quarterly.csv" \
  "${SRC_ROOT}/reports/columns_monthly.csv"
do
  if [[ -f "${f}" ]]; then
    cp "${f}" "${DST_ROOT}/assets/tables/$(basename "${f}")"
    echo "[COPY] ${f#${SRC_ROOT}/} -> assets/tables/$(basename "${f}")"
  fi
done

# ------------------------------------------------------------------
# 6. Copy final / candidate result files only
# ------------------------------------------------------------------
# These are renamed to stable public names.
# We intentionally do NOT copy all historical experiments.

copy_if_exists "${SRC_ROOT}/experiments/exp_TiF_baseline_L34163_22469_41041/metrics.json" \
               "${DST_ROOT}/results/core_benchmark/tif_metrics.json"

copy_if_exists "${SRC_ROOT}/experiments/exp_TiF_baseline/metrics.json" \
               "${DST_ROOT}/results/core_benchmark/tif_metrics_legacy.json"

copy_if_exists "${SRC_ROOT}/experiments/exp_annual_bounded_nonfin_ebitda/metrics.json" \
               "${DST_ROOT}/results/external_nonfin_ebitda/tif_metrics.json"

copy_if_exists "${SRC_ROOT}/experiments/exp_annual_bounded_fin_roaa/metrics.json" \
               "${DST_ROOT}/results/external_fin_roaa/tif_metrics.json"

copy_if_exists "${SRC_ROOT}/experiments/exp_ridge_annual_nonfin_ebitda/ridge_metrics.json" \
               "${DST_ROOT}/results/external_nonfin_ebitda/ridge_metrics.json"

copy_if_exists "${SRC_ROOT}/experiments/exp_ridge_annual_fin_roaa/ridge_metrics.json" \
               "${DST_ROOT}/results/external_fin_roaa/ridge_metrics.json"

copy_if_exists "${SRC_ROOT}/experiments/exp_ridge_annual_margin_clean/ridge_metrics.json" \
               "${DST_ROOT}/results/core_benchmark/ridge_metrics.json"

# ------------------------------------------------------------------
# 7. Copy cohort metadata only.
#    Do NOT copy raw WRDS/Compustat tables by default.
# ------------------------------------------------------------------

for f in \
  "${SRC_ROOT}/data/cohort_companies.csv" \
  "${SRC_ROOT}/data/cohort_nonfin_ebitda.csv" \
  "${SRC_ROOT}/data/cohort_fin_roaa.csv" \
  "${SRC_ROOT}/data/label_encoder.csv"
do
  if [[ -f "${f}" ]]; then
    cp "${f}" "${DST_ROOT}/data/cohorts/$(basename "${f}")"
    echo "[COPY] ${f#${SRC_ROOT}/} -> data/cohorts/$(basename "${f}")"
  fi
done

if [[ -f "${SRC_ROOT}/reports/target_diagnose.csv" ]]; then
  cp "${SRC_ROOT}/reports/target_diagnose.csv" "${DST_ROOT}/data/cohorts/target_diagnose.csv"
  echo "[COPY] reports/target_diagnose.csv -> data/cohorts/target_diagnose.csv"
fi

# Create schema placeholders from column reports if available.
copy_if_exists "${SRC_ROOT}/reports/columns_annual.csv" \
               "${DST_ROOT}/data/schema/annual_columns.csv"

copy_if_exists "${SRC_ROOT}/reports/columns_quarterly.csv" \
               "${DST_ROOT}/data/schema/quarterly_columns.csv"

copy_if_exists "${SRC_ROOT}/reports/columns_monthly.csv" \
               "${DST_ROOT}/data/schema/monthly_columns.csv"

# ------------------------------------------------------------------
# 8. Create minimal package init files
# ------------------------------------------------------------------

touch "${DST_ROOT}/src/__init__.py"
touch "${DST_ROOT}/src/tif/__init__.py"
touch "${DST_ROOT}/src/data/__init__.py"
touch "${DST_ROOT}/src/baselines/__init__.py"
touch "${DST_ROOT}/src/utils/__init__.py"

# ------------------------------------------------------------------
# 9. Create basic environment placeholders
# ------------------------------------------------------------------

cat > "${DST_ROOT}/requirements.txt" <<'EOF'
numpy
pandas
scipy
scikit-learn
matplotlib
seaborn
pyyaml
tqdm
torch
statsmodels
xgboost
lightgbm
catboost
EOF

cat > "${DST_ROOT}/.gitignore" <<'EOF'
# Python
__pycache__/
*.py[cod]
*.so
.ipynb_checkpoints/

# OS
.DS_Store

# Logs and caches
*.log
.cache/
tmp/
temp/

# Large / licensed / generated data
data/raw/
data/interim/
data/processed/
*.pkl
*.pt
*.pth
*.ckpt

# Experiment outputs
experiments/
outputs/
runs/
wandb/

# Keep public metadata / schemas / samples
!data/schema/**
!data/sample/**
!data/cohorts/**
EOF

# ------------------------------------------------------------------
# 10. Generate release inventory
# ------------------------------------------------------------------

{
  echo "# TiF Public Release Inventory"
  echo
  echo "Generated at: $(date '+%Y-%m-%d %H:%M:%S')"
  echo
  echo "Source root: ${SRC_REAL}"
  echo
  echo "Destination root: ${DST_REAL}"
  echo
  echo "## Files"
  echo
  find "${DST_ROOT}" -type f | sed "s#${DST_ROOT}/##" | sort
} > "${DST_ROOT}/docs/release_inventory.md"

echo
echo "[DONE] TiF public release folder prepared at:"
echo "       ${DST_ROOT}"
echo
echo "[NEXT] Please inspect:"
echo "       ${DST_ROOT}/docs/release_inventory.md"
echo
echo "[NOTE] Raw WRDS/Compustat files were intentionally not copied."
echo "       Check cohort CSVs before public upload if they contain licensed values."