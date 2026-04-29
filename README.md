# TiF: A Multi-Scale Data Fusion and Fourier Encoding Framework for Financial Risk Prediction

<p align="center">
  <img src="assets/tif_architecture.svg" width="760">
</p>

<p align="center">
  <b>Time-integrated Fourier (TiF)</b>: a lightweight multi-timescale framework for financial risk prediction.
</p>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#method">Method</a> •
  <a href="#repository-structure">Repository Structure</a> •
  <a href="#installation">Installation</a> •
  <a href="#data">Data</a> •
  <a href="#reproducibility">Reproducibility</a> •
  <a href="#citation">Citation</a>
</p>

---

## Overview

This repository contains the official implementation of **TiF**, a multi-scale data fusion and Fourier encoding framework for financial risk prediction.

Financial forecasting often involves heterogeneous information observed at different temporal resolutions, such as annual fundamentals, quarterly reports, and monthly security-level records. Modeling these sources separately can miss important cross-timescale dependencies. TiF addresses this issue by jointly encoding annual, quarterly, and monthly signals through a frequency-domain representation and fusing them with a compact neural architecture.

The framework is designed around three principles:

1. **Multi-timescale fusion**: annual, quarterly, and monthly branches are modeled jointly.
2. **Frequency-domain encoding**: each branch is transformed with Fourier encoding and energy-based truncation.
3. **Leakage-safe evaluation**: all preprocessing is re-fit at each rolling origin to avoid look-ahead leakage.

The raw financial data used in the paper are from WRDS/Compustat under institutional license and are therefore not redistributed in this repository. We provide code, schemas, cohort metadata, diagnostics, and reconstruction scripts for users with licensed access.

---

## News

- **[April 22, 2026]** 👻TiF has been accepted👻. The official citation will be updated after publication.
- **[2026]** Public release prepared for GitHub, including core scripts, reproducibility utilities, selected results, and figure assets.

---

## Method

TiF consists of three major components.

### 1. Multi-timescale inputs

For each company, TiF takes financial signals from three temporal branches:

- annual branch;
- quarterly branch;
- monthly branch.

Each branch is aligned to the rolling forecast origin, and only information available at or before the origin is used.

### 2. Fourier encoding with energy truncation

Each branch is standardized using training-window statistics and transformed along the time dimension using a discrete Fourier transform. The retained frequency bands are selected by cumulative spectral energy, with branch-specific caps.

This produces a compact representation that captures both low-frequency structural patterns and high-frequency fluctuations.

### 3. Lightweight branch encoders and cross-timescale fusion

Each encoded branch is passed through a compact 1D-CNN encoder. The branch embeddings are then combined using a learnable softmax gate, allowing the model to adaptively weight annual, quarterly, and monthly information.

<p align="center">
  <img src="assets/rolling_origin_protocol.svg" width="720">
</p>

The evaluation follows a rolling-origin expanding-window protocol: at each origin, models train on historical data, validate on the most recent validation window, and forecast the next annual target.

---

## Repository Structure

```text
TiF/
├── assets/
│   ├── tif_architecture.svg
│   ├── rolling_origin_protocol.svg
│   ├── figures/
│   └── tables/
├── configs/
│   └── default.yaml
├── data/
│   ├── cohorts/
│   ├── sample/
│   └── schema/
├── docs/
├── results/
│   ├── core_benchmark/
│   ├── external_nonfin_ebitda/
│   ├── external_fin_roaa/
│   └── ablation/
├── scripts/
│   ├── build_data_inventory.py
│   ├── build_cohort_roster.py
│   ├── check_temporal_alignment.py
│   ├── diagnose_targets.py
│   ├── generate_results_assets.py
│   ├── generate_experiment_report.py
│   ├── generate_supplement_report.py
│   └── generate_eda_report.py
├── src/
│   ├── train_tif.py
│   ├── train_tif_bounded.py
│   ├── train_tif_log_target.py
│   ├── baselines/
│   ├── data/
│   ├── targets/
│   └── utils/
├── requirements.txt
└── README.md
```

---

## Installation

We recommend creating a clean Python environment.

```bash
conda create -n tif python=3.10 -y
conda activate tif
pip install -r requirements.txt
```

The public release is designed to run with standard scientific Python packages, including PyTorch, NumPy, pandas, scikit-learn, matplotlib, and common gradient boosting libraries used by the baseline experiments.

---

## Data

### Data source

The experiments use WRDS/Compustat data, including:

- annual fundamentals;
- quarterly fundamentals;
- monthly security-level records.

These data are governed by institutional license restrictions and are **not publicly redistributed** in this repository.

### Publicly included data-related files

This repository may include:

```text
data/schema/
data/sample/
data/cohorts/
assets/tables/
```

These files are intended to document expected input formats, cohort construction, and target diagnostics. They do not replace the licensed WRDS/Compustat source data.

### Reconstructing data from licensed WRDS pulls

Users with institutional WRDS/Compustat access can reconstruct the required tables by following the scripts in:

```text
src/data/
scripts/build_data_inventory.py
scripts/build_cohort_roster.py
scripts/check_temporal_alignment.py
scripts/diagnose_targets.py
```

The expected workflow is:

1. prepare annual, quarterly, and monthly Compustat tables;
2. configure paths in `configs/default.yaml`;
3. build aligned time-scale tables;
4. construct cohorts and target diagnostics;
5. run TiF and baseline experiments.

---

## Reproducibility

### Core TiF training

```bash
python src/train_tif_bounded.py --config configs/default.yaml
```

### Baseline training

```bash
python src/baselines/train_ridge_baseline.py --config configs/default.yaml
```

### Data diagnostics

```bash
python scripts/build_data_inventory.py
python scripts/build_cohort_roster.py
python scripts/check_temporal_alignment.py
python scripts/diagnose_targets.py
```

### Result assets

```bash
python scripts/generate_results_assets.py
python scripts/generate_experiment_report.py
```

Because the raw WRDS/Compustat data are not included, full reproduction requires users to provide licensed data in the expected format. The released results and diagnostics are included to support verification of the reported experimental pipeline.

---

## Results

TiF is evaluated under a standardized rolling-origin expanding-window protocol.

### Core technology benchmark

The core benchmark includes representative technology firms and evaluates annual targets using annual, quarterly, and monthly signals.

Results are stored under:

```text
results/core_benchmark/
assets/tables/
assets/figures/
```

### External validation

Two external validation settings are included:

```text
results/external_nonfin_ebitda/
results/external_fin_roaa/
```

The non-financial cohort uses EBITDA margin as the target, while the financial-sector cohort uses ROAA.

### Ablation study

The ablation experiments evaluate the contribution of the monthly branch, quarterly branch, annual PCA-related features, and frequency-domain representation.

```text
results/ablation/
```

---

## Key Features

- Leakage-safe rolling-origin expanding-window evaluation.
- Multi-timescale annual / quarterly / monthly fusion.
- Fourier encoding with energy-based truncation.
- Lightweight 1D-CNN branch encoders.
- Learnable cross-timescale gating.
- Matched preprocessing and validation protocol across models.
- Cohort construction, diagnostics, and reporting utilities.

---

## Citation

The official citation will be updated after publication. For now, please cite the accepted manuscript as:

```bibtex
@article{zhang2026tif,
  title   = {TiF: A Multi-Scale Data Fusion and Fourier Encoding Framework for Financial Risk Prediction},
  author  = {Zhang, Haomin and Zhou, Puyu},
  journal = {To appear},
  year    = {2026},
  note    = {Accepted manuscript. Official citation will be updated after publication.}
}
```

---

## License

The code in this repository is released for academic and research use. Please see `LICENSE` for details.

The WRDS/Compustat data used in the study are subject to institutional licensing and are not redistributed here.

---

## Acknowledgements

We thank the reviewers and editors for their constructive feedback. We also acknowledge WRDS/Compustat as the licensed data source used in the study.

---

## Contact

For questions, please contact:

**Puyu Zhou**  
Email: `puyuzhou@outlook.com`
