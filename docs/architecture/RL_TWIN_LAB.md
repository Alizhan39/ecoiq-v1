# Phase 8: Gymnasium and Stable-Baselines3

Offline CPU PPO experiment on a single-item inventory model. Observations are
normalised stock, remaining water and time. Actions request integer production.
An explicit action shield clips requests to stock capacity, production capacity
and remaining water. The reward is negative declared economic costs, not a
Mizan or Maqasid score. Shortage is reported, not a hard service-level limit.
No live actuator, external service, database write, model export or policy promotion.

Demand is independent discrete uniform within declared bounds. The experiment
compares PPO with a simple base-stock policy and zero production on identical
held-out demand seeds. This is not proof of global optimality, robust performance,
causal effect or real-world benefit. All candidate-level Mizan constraints must
be independently checked; only the modelled stock and water bounds are enforced.
The existing kernel gate is mandatory before training. Inputs require sources,
and caller verifies units, calibration, project permissions and evidence.

Run in isolated Python 3.11:
    pip install torch==2.14.1+cpu --index-url https://download.pytorch.org/whl/cpu
    pip install -r requirements-rl-twin-lab.txt
    python -m unittest ecoiq_os.test_rl_twin_lab -v

Use train_inventory_policy(context, spec=InventorySpec(...)).
Training is bounded at 16384 steps, evaluation at 30 episodes per strategy,
and horizon at 100 periods. No production deployment or real Samruk-Kazyna data.
Broader digital twin integration, multi-resource constraints, independent
validation and secure policy registry remain future work.
