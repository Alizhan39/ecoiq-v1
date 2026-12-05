# Phase 2: PyTorch neural research (experimental)

The existing EcoIQ OS gate and Scientific Lab ResearchContext are reused.
No production model, API, scoring write, database migration or automatic deployment.
The first implementation is a small CPU MLP for single-target numerical regression.
It uses chronological disjoint periods, training-only scaling, early stopping on
validation and held-out test metrics against two simple training-only baselines.
Weights are returned as numerical lists, never loaded from arbitrary pickle files.
Dataset digest supports reproducibility but does not verify source provenance.
Caller must validate evidence, units, feature availability, split appropriateness,
permissions and observation identity. Do not use the test set for model selection.

Run on an isolated research worker:
    pip install -r requirements-neural-lab.txt
    python -m unittest ecoiq_os.test_neural_lab -v

Use train_regression(context, features=..., targets=..., periods=...,
feature_names=..., target_unit=..., config=TrainingConfig()).

Potential targets: energy demand, water consumption, downtime and logistics
volumes. No real Samruk-Kazyna model has been trained. A small synthetic test is
not industrial validation. Temporal backtesting, drift monitoring, uncertainty,
classification and recurrent models are separate future work. No production
promotion without independent review and measured performance.
