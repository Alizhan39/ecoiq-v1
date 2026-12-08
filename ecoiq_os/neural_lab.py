"""Offline CPU neural regression experiments; never publishes a model or score."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

import numpy as np

from ecoiq_os.scientific_lab import ResearchContext, array


@dataclass(frozen=True)
class TrainingConfig:
    seed: int = 42
    epochs: int = 100
    hidden: int = 16
    patience: int = 12
    learning_rate: float = 0.01

    def validate(self):
        for value, low, high in ((self.seed, 0, 2**32-1), (self.epochs, 1, 300),
                                 (self.hidden, 2, 64), (self.patience, 1, 50)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError("Invalid bounded training configuration")
        if isinstance(self.learning_rate, bool) or not 0.00001 <= self.learning_rate <= 0.1:
            raise ValueError("Invalid learning rate")


def train_regression(context: ResearchContext, *, features, targets, periods,
                     feature_names, target_unit, config=None):
    """Chronological train/validation/test split; single target, no imputation.

    Trusted caller must verify sources, observation periods, feature availability
    at prediction time and project permissions. Rows must already be time ordered.
    """
    context.validate()
    if config is None:
        config = TrainingConfig()
    config.validate()
    x, y = array(features, 2), array(targets, 1)
    n, d = x.shape
    if not 30 <= n <= 5000 or not 1 <= d <= 32 or len(y) != n:
        raise ValueError("Invalid dataset size")
    if len(feature_names) != d or any(not isinstance(v, str) or not v.strip() for v in feature_names):
        raise ValueError("Feature names required")
    if len(set(feature_names)) != d or not isinstance(target_unit, str) or not target_unit.strip():
        raise ValueError("Unique feature names and target unit required")
    # Integer periods (e.g. YYYYMM); no period may cross a split boundary.
    if len(periods) != n or any(type(p) is not int for p in periods):
        raise ValueError("Explicit integer periods required")
    if any(a > b for a,b in zip(periods, periods[1:])):
        raise ValueError("Periods must be chronological")
    unique = sorted(set(periods))
    if len(unique) < 5:
        raise ValueError("At least five distinct periods required")
    cut1, cut2 = unique[int(len(unique)*.6)], unique[int(len(unique)*.8)]
    a = sum(p < cut1 for p in periods)
    b = sum(p < cut2 for p in periods)
    if min(a,b-a,n-b) < 5:
        raise ValueError("At least five rows per split required")
    if np.max(np.abs(x)) > 1e15 or np.max(np.abs(y)) > 1e15:
        raise ValueError("Input magnitude exceeds numerical limits")
    mean, scale = x[:a].mean(axis=0), x[:a].std(axis=0)
    scale = np.where(scale < 1e-12, 1.0, scale)
    ym, ys = float(y[:a].mean()), float(y[:a].std())
    if ys < 1e-12:
        ys = 1.0
    xn, yn = (x-mean)/scale, (y-ym)/ys
    if not np.isfinite(xn).all() or not np.isfinite(yn).all() or np.max(np.abs(xn)) > 1e8 or np.max(np.abs(yn)) > 1e8:
        raise ValueError("Unstable normalisation")

    import torch
    from torch import nn

    # Offline only: fork_rng restores global CPU random state afterwards.
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(config.seed)
        xt = torch.tensor(xn, dtype=torch.float64, device="cpu")
        yt = torch.tensor(yn, dtype=torch.float64, device="cpu").reshape(-1,1)
        model = nn.Sequential(nn.Linear(d,config.hidden), nn.Tanh(), nn.Linear(config.hidden,1)).double()
        optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate)
        criterion = nn.MSELoss()
        best, best_state, stale, best_epoch = float("inf"), None, 0, 0
        for epoch in range(config.epochs):
            model.train()
            optimizer.zero_grad()
            loss = criterion(model(xt[:a]), yt[:a])
            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 10.0, error_if_nonfinite=True)
            optimizer.step()
            model.eval()
            with torch.no_grad():
                val = float(criterion(model(xt[a:b]), yt[a:b]))
            if not np.isfinite(val):
                raise ValueError("Non-finite validation loss")
            if val < best:
                best, stale, best_epoch = val, 0, epoch+1
                best_state = {k:v.detach().clone() for k,v in model.state_dict().items()}
            else:
                stale += 1
                if stale >= config.patience:
                    break
        model.load_state_dict(best_state)
        model.eval()
        with torch.no_grad():
            pred = model(xt[b:]).numpy().reshape(-1)*ys+ym

    def metrics(p):
        err = p-y[b:]
        mae, rmse = float(np.mean(np.abs(err))), float(np.sqrt(np.mean(err**2)))
        if not np.isfinite([mae,rmse]).all():
            raise ValueError("Non-finite evaluation")
        return {"mae":mae,"rmse":rmse}
    # A train-only mean and last observed training target are explicit baselines.
    observed = metrics(pred)
    mean_base = metrics(np.full(n-b,ym))
    last_base = metrics(np.full(n-b,y[a-1]))
    digest = hashlib.sha256(json.dumps(
        {"x":x.tolist(),"y":y.tolist(),"periods":list(periods),
         "features":list(feature_names),"unit":target_unit},
        sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()
    result = {
        "architecture":"MLP/tanh/single-target regression",
        "torch_version":str(torch.__version__), "device":"cpu",
        "dataset_sha256":digest, "seed":config.seed, "epochs_run":epoch+1,
        "best_epoch":best_epoch, "hidden":config.hidden,
        "learning_rate":config.learning_rate, "patience":config.patience,
        "split":{"train":a,"validation":b-a,"test":n-b,
                 "validation_start":cut1,"test_start":cut2},
        "feature_names":list(feature_names),"target_unit":target_unit,
        "test_metrics":observed,"train_mean_baseline":mean_base,
        "train_last_baseline":last_base,
        "beats_both_baselines":observed["mae"] < min(mean_base["mae"],last_base["mae"]),
        "normalisation":{"feature_mean":mean.tolist(),"feature_scale":scale.tolist(),
                         "target_mean":ym,"target_scale":ys},
        "model_parameters":{k:v.tolist() for k,v in best_state.items()},
        "validation_mse_normalised":best,
        "status":"EXPERIMENTAL_CANDIDATE_ONLY",
    }
    return context.report("pytorch_regression",result)
