"""Rolling-origin training for the public single-issuer TiF example."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
BRANCHES = ("annual", "quarterly", "monthly")
CAPS = (2, 4, 8)


def fourier_filter(x, cap, fraction=0.95):
    """Keep the shortest low-frequency prefix reaching the energy threshold, subject to cap."""
    spectrum = torch.fft.rfft(x, dim=-1)
    power = spectrum.abs().square()
    weights = torch.full_like(power, 2)
    weights[..., 0] = 1
    if x.shape[-1] % 2 == 0:
        weights[..., -1] = 1
    energy = (weights * power).sum(dim=1, keepdim=True)
    count = 1 + (energy.cumsum(-1) < fraction * energy.sum(-1, keepdim=True)).sum(-1, keepdim=True)
    keep = torch.arange(spectrum.shape[-1], device=x.device) < count.clamp(max=cap)
    return torch.fft.irfft(spectrum * keep, n=x.shape[-1], dim=-1)


class TiF(nn.Module):
    def __init__(self, encoding):
        super().__init__()
        self.encoding = encoding
        self.branches = nn.ModuleList(
            nn.Sequential(nn.Conv1d(2, 16, 3, padding=1), nn.ReLU(),
                          nn.Conv1d(16, 8, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool1d(1))
            for _ in BRANCHES
        )
        self.gate = nn.Linear(24, 3)
        self.head = nn.Linear(8, 1)

    def forward(self, inputs):
        embeddings = []
        for x, encoder, cap in zip(inputs, self.branches, CAPS):
            if self.encoding == "fourier":
                values = fourier_filter(x[:, :1], cap)
                x = torch.cat([values, x[:, 1:]], dim=1)
            embeddings.append(encoder(x).squeeze(-1))
        weights = self.gate(torch.cat(embeddings, dim=1)).softmax(dim=1)
        fused = (torch.stack(embeddings, dim=1) * weights.unsqueeze(-1)).sum(dim=1)
        return self.head(fused).flatten()


def branch_inputs(train, evaluation):
    fit_inputs, eval_inputs = [], []
    for name in BRANCHES:
        fit = np.asarray([r[name] for r in train], dtype=float)
        test = np.asarray([evaluation[name]], dtype=float)
        observed = fit[np.isfinite(fit)]
        if not len(observed):
            raise ValueError(f"No training observations for {name}")
        mean, scale = observed.mean(), observed.std() or 1.0
        for array, target in ((fit, fit_inputs), (test, eval_inputs)):
            mask = np.isfinite(array)
            standardized = np.where(mask, (array - mean) / scale, 0)
            target.append(torch.tensor(np.stack((standardized, mask), axis=1), dtype=torch.float32))
    return fit_inputs, eval_inputs


def fit_predict(train, row, method, setting, seed):
    xs, query = branch_inputs(train, row)
    y = np.array([r["target_pp"] for r in train])
    y = np.clip(y, *np.quantile(y, [0.05, 0.95]))
    if method == "ridge":
        X = np.concatenate([a.numpy().reshape(len(y), -1) for a in xs], axis=1).astype(float)
        q = np.concatenate([a.numpy().ravel() for a in query])
        center = X.mean(axis=0)
        X -= center
        beta = np.linalg.solve(X.T @ X + setting * np.eye(X.shape[1]), X.T @ (y - y.mean()))
        return float(y.mean() + (q - center) @ beta)
    torch.manual_seed(seed)
    model = TiF(method)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    scale = y.std() or 1.0
    target = torch.tensor((y - y.mean()) / scale, dtype=torch.float32)
    for _ in range(setting):
        optimizer.zero_grad()
        loss = nn.functional.mse_loss(model(xs), target)
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        return model(query).item() * scale + y.mean()


def forecast(rows, evaluation, method, setting, seed):
    train = [r for r in rows if r["origin"] < evaluation["origin"]
             and r["target_available"] <= evaluation["cutoff"]]
    if not train:
        raise ValueError(f"No mature training labels for {evaluation['origin']}")
    return {"issuer": evaluation["issuer"], "origin": evaluation["origin"], "n_train": len(train),
            "prediction_pp": fit_predict(train, evaluation, method, setting, seed)}


def scored(predictions, evaluations):
    errors = np.array([p["prediction_pp"] - row["target_pp"] for p, row in zip(predictions, evaluations)])
    return {"rmse_pp": float(np.sqrt(np.mean(errors**2))), "mae_pp": float(np.mean(abs(errors)))}


def run(method, rows, seed):
    validation = [r for r in rows if r["split"] == "validation"]
    test = [r for r in rows if r["split"] == "test"]
    if max(r["target_available"] for r in validation) >= min(r["cutoff"] for r in test):
        raise ValueError("Validation outcomes unavailable before first test")
    grid = (0.1, 1.0, 10.0) if method == "ridge" else (10, 25, 50)
    candidates = []
    for setting in grid:
        preds = [forecast(rows, r, method, setting, seed) for r in validation]
        candidates.append({"setting": setting, "predictions": preds, **scored(preds, validation)})
    selected = min(candidates, key=lambda x: (x["rmse_pp"], x["setting"]))["setting"]
    preds = [forecast(rows, r, method, selected, seed) for r in test]
    return {"method": method, "seed": seed, "selected": selected, "validation": candidates,
            "test_predictions": preds, "test": scored(preds, test)}


def main(default="fourier"):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoder", choices=("fourier", "identity", "ridge"), default=default)
    parser.add_argument("--panel", type=Path, default=ROOT / "data/example/panel.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    rows = json.loads(args.panel.read_text())
    result = json.dumps(run(args.encoder, rows, args.seed), indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(result + "\n")
    else:
        print(result)


if __name__ == "__main__":
    main()
