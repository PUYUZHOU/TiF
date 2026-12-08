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

This author-maintained repository includes a reconstructed training example for **TiF**. The historical training scripts used to produce the paper's tables could not be recovered. The public example makes the Fourier encoder and baselines runnable on a small processed panel.

Financial forecasting often involves heterogeneous information observed at different temporal resolutions, such as annual fundamentals, quarterly reports, and monthly security-level records. Modeling these sources separately can miss important cross-timescale dependencies. TiF addresses this issue by jointly encoding annual, quarterly, and monthly signals through a frequency-domain representation and fusing them with a compact neural architecture.

The framework is designed around three principles:

1. **Multi-timescale fusion**: annual, quarterly, and monthly branches are modeled jointly.
2. **Frequency-domain encoding**: each branch is transformed with Fourier encoding and energy-based truncation.
3. **Leakage-safe evaluation**: all preprocessing is re-fit at each rolling origin to avoid look-ahead leakage.

The raw financial data used in the paper are from WRDS/Compustat under institutional license and are therefore not redistributed in this repository. The repository includes example training code, source-column schemas, cohort metadata and historical diagnostics.

---

## News

- **December 8, 2026** — We have released runnable reference code for the Fourier/CNN model, a matched time-domain control, a ridge baseline, and a processed public AXL dataset. Start with the [training commands](#reproducibility) and [sample construction and feature list](data/example/README.md).
- **May 12, 2026** — TiF was published online in the [Journal of Forecasting](https://doi.org/10.1002/for.70172).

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

The evaluation follows a rolling-origin expanding-window protocol: at each origin, models train on historical data, validate on the most recent validation window, and forecast the next annual target.

---

## Repository Structure

- [Training and encoder implementation](src/train_tif_bounded.py)
- [Ridge entry point](src/baselines/train_ridge_baseline.py)
- [Processed panel and source observations](data/example/)
- [Panel builder](scripts/build_example.py)
- [Historical cohort metadata](data/cohorts/), [source schemas](data/schema/) and [diagnostic reports](reports/)

## Installation

The CPU example requires Python, NumPy and PyTorch. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install numpy torch
```

## Data

The downloadable example uses one AXL observation per annual forecast origin. The [data card](data/example/README.md) lists the annual, quarterly and monthly features, lookback lengths, publication assumptions, target construction and fold sizes. The processed file is [panel.json](data/example/panel.json). The original WRDS/Compustat research panel remains subject to institutional licensing.

## Reproducibility

These commands run offline after installing the dependencies. Each outputs per-origin predictions and pooled errors for the same three held-out origins.

```bash
python scripts/build_example.py
python src/train_tif_bounded.py --output fourier.json
python src/train_tif_bounded.py --encoder identity --output time_domain.json
python src/baselines/train_ridge_baseline.py --output ridge.json
```

On CPU with seed 42, our reference run gave the following errors for the public AXL example. A lower value means a smaller error. These numbers characterize this three-origin example only.

| Encoder or baseline | Selected setting | Test RMSE (pp) | Test MAE (pp) |
|---|---|---:|---:|
| Fourier + CNN | 10 epochs | 1.627 | 1.390 |
| Time-domain CNN | 10 epochs | 1.572 | 1.328 |
| Ridge | alpha 0.1 | 16.500 | 13.703 |
| Last observed annual margin | persistence | 6.127 | 4.779 |

Across four paired CPU runs (seeds 42, 101, 202 and 303), Fourier test RMSEs were 1.627, 1.346, 1.587 and 1.591 pp. The matched time-domain RMSEs were 1.572, 1.349, 1.574 and 1.616 pp. Both encoders beat persistence on these three AXL origins. Each encoder had the smaller error for two seeds. This panel supports checking the training pipeline and swapping encoders. Estimating a general advantage would require more issuers and independent test origins.

## Citation

Haomin Zhang and Puyu Zhou (2026). “TiF: A Multi-Scale Data Fusion and Fourier Encoding Framework for Financial Risk Prediction.” *Journal of Forecasting*. [Published article](https://doi.org/10.1002/for.70172)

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
