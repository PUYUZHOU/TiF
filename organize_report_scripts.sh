#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# Organize TiF report/diagnostic scripts for public GitHub release
# Destination:
#   /media/data/ZHOU_PUYU/TiF/scripts
# ============================================================

SRC_ZIP="/media/data/ZHOU_PUYU/Archive/Trans/TiF/reports.zip"
DST_ROOT="/media/data/ZHOU_PUYU/TiF"
DST_SCRIPTS="${DST_ROOT}/scripts"

echo "[INFO] Source zip: ${SRC_ZIP}"
echo "[INFO] Destination scripts dir: ${DST_SCRIPTS}"

if [[ ! -f "${SRC_ZIP}" ]]; then
  echo "[ERROR] Cannot find reports.zip: ${SRC_ZIP}"
  echo "[ACTION] Please edit SRC_ZIP in this script."
  exit 1
fi

if [[ ! -d "${DST_ROOT}" ]]; then
  echo "[ERROR] Destination root does not exist: ${DST_ROOT}"
  exit 1
fi

mkdir -p "${DST_SCRIPTS}"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

echo "[INFO] Unzipping..."
unzip -q "${SRC_ZIP}" -d "${TMP_DIR}"

SRC_REPORTS="${TMP_DIR}/reports"
if [[ ! -d "${SRC_REPORTS}" ]]; then
  echo "[ERROR] reports/ directory not found inside zip."
  exit 1
fi

copy_script() {
  local old_name="$1"
  local new_name="$2"

  if [[ -f "${SRC_REPORTS}/${old_name}" ]]; then
    cp "${SRC_REPORTS}/${old_name}" "${DST_SCRIPTS}/${new_name}"
    chmod 644 "${DST_SCRIPTS}/${new_name}"
    echo "[COPY] ${old_name} -> scripts/${new_name}"
  else
    echo "[WARN] Missing in zip: ${old_name}"
  fi
}

# -------------------------------
# Core public scripts
# -------------------------------

copy_script "make_data_inventory_report.py" "build_data_inventory.py"
copy_script "make_targets_cohort.py" "build_cohort_roster.py"
copy_script "check_alignment.py" "check_temporal_alignment.py"
copy_script "diagnose_target.py" "diagnose_targets.py"
copy_script "make_results_assets.py" "generate_results_assets.py"
copy_script "make_exp_report.py" "generate_experiment_report.py"

# -------------------------------
# Useful but secondary scripts
# -------------------------------

copy_script "make_all_in_one.py" "generate_supplement_report.py"
copy_script "make_explore_report.py" "generate_eda_report.py"

# -------------------------------
# Remove accidental macOS metadata
# -------------------------------

find "${DST_SCRIPTS}" -name "._*" -delete
find "${DST_SCRIPTS}" -name "__MACOSX" -type d -prune -exec rm -rf {} +

# -------------------------------
# Create scripts inventory
# -------------------------------

cat > "${DST_SCRIPTS}/SCRIPT_INDEX.md" <<'EOF'
# TiF Public Scripts Index

This folder contains cleaned, renamed entry-point scripts for reproducing diagnostics, cohort construction, result summaries, and publication figures.

## Core scripts

| Script | Purpose |
|---|---|
| `build_data_inventory.py` | Inspect annual / quarterly / monthly tables and export column inventory, company inventory, and target coverage diagnostics. |
| `build_cohort_roster.py` | Build candidate company cohorts and summarize target availability under screening rules. |
| `check_temporal_alignment.py` | Verify annual / quarterly / monthly alignment for a selected company. |
| `diagnose_targets.py` | Diagnose target time series, validation-window variance, clipping fraction, and target distributions. |
| `generate_results_assets.py` | Generate result figures and LaTeX/CSV tables from metrics files. |
| `generate_experiment_report.py` | Generate per-experiment PDF reports from metrics and training histories. |

## Secondary scripts

| Script | Purpose |
|---|---|
| `generate_supplement_report.py` | Merge cohort summaries, diagnostics, and experiment reports into a supplementary PDF. |
| `generate_eda_report.py` | Generate exploratory data analysis reports for the raw annual / quarterly / monthly tables. |

## Notes

The raw WRDS/Compustat data are not redistributed in this repository. These scripts assume users have access to licensed data and configure paths in `configs/default.yaml`.
EOF

# -------------------------------
# Print final state
# -------------------------------

echo
echo "[DONE] Organized public scripts:"
find "${DST_SCRIPTS}" -maxdepth 1 -type f | sed "s#${DST_ROOT}/##" | sort

echo
echo "[NEXT] Inspect:"
echo "       ${DST_SCRIPTS}/SCRIPT_INDEX.md"