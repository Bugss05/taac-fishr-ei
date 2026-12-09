# Literature search record

Date: 9 December 2026.

## arXiv API

Each query was joined with `AND (cat:cs.LG OR cat:stat.ML OR cat:cs.CV OR cat:cs.AI OR cat:cs.CL)`.

| Query | Records |
|---|---|
| `abs:"environment inference" AND abs:invariant` | 3 |
| `(abs:"without environment labels" OR abs:"without environment partition" OR abs:"without domain labels" OR abs:"annotation-free environments" OR abs:"without environment annotations") AND (abs:invariant OR abs:"out-of-distribution" OR abs:"domain generalization")` | 8 |
| `(abs:"group inference" OR abs:"without group annotations" OR abs:"without group labels" OR abs:"without group annotation") AND abs:spurious` | 6 |
| `abs:gradient AND (abs:"infer environments" OR abs:"environment inference" OR abs:"group inference") AND (abs:spurious OR abs:invariant OR abs:robust)` | 1 |
| `abs:"label noise" AND abs:spurious AND (abs:"worst-group" OR abs:"group robustness" OR abs:"invariant learning")` | 4 |

22 unique records:

- arXiv 2010.07249 (2020): Environment Inference for Invariant Learning
- arXiv 2108.06685 (2021): Vector-Decomposed Disentanglement for Domain-Invariant Object Detection
- arXiv 2203.05818 (2022): ZIN: When and How to Learn Invariance Without Environment Partition?
- arXiv 2207.12876 (2022): Repeated Environment Inference for Invariant Learning
- arXiv 2208.12625 (2022): Take One Gram of Neural Features, Get Enhanced Group Robustness
- arXiv 2209.15451 (2022): Semi-Supervised Domain Generalization for Cardiac Magnetic Resonance Image Segmentation with High Quality Pseudo Labels
- arXiv 2306.11074 (2023): Simple and Fast Group Robustness by Automatic Feature Reweighting
- arXiv 2306.11957 (2023): Challenges and Opportunities in Improving Worst-Group Generalization in Presence of Spurious Features
- arXiv 2311.14255 (2023): Out-of-Distribution Generalized Dynamic Graph Neural Network with Disentangled Intervention and Invariance Promotion
- arXiv 2404.13815 (2024): Improving Group Robustness on Spurious Correlation Requires Preciser Group Inference
- arXiv 2406.05616 (2024): Domain Agnostic Conditional Invariant Predictions for Domain Generalization
- arXiv 2406.09561 (2024): Label Noise Robustness for Domain-Agnostic Fair Corrections via Nearest Neighbors Label Spreading
- arXiv 2411.01045 (2024): Fighting Spurious Correlations in Text Classification via a Causal Learning Perspective
- arXiv 2503.20897 (2025): Domain-Agnostic Feature Modulation for Semi-Supervised Domain Generalization
- arXiv 2508.18933 (2025): VISION: Robust and Interpretable Code Vulnerability Detection Leveraging Counterfactual Augmentation
- arXiv 2511.01296 (2025): LSHFed: Robust and Communication-Efficient Federated Learning with Locally-Sensitive Hashing Gradient Mapping
- arXiv 2607.04851 (2026): SleepBand: Single-Source Domain Generalization for Sleep Staging via Physiologically Structured Spectral Modeling
- arXiv 2608.05419 (2026): Perturbation Sensitivity at Convergence: A Simple Signal for Identifying Spuriously Correlated Samples
- arXiv 2610.01028 (2026): Optimal Transport Reweighting for Robust Learning under Spurious Correlations and Label Noise
- arXiv 2611.17107 (2026): Disentangling Spurious Correlations: How IRM Handles Diverse Shortcuts in Text Classification
- arXiv 2611.25834 (2026): Rank2Replace: VLM-Ranked Slot Replacement for Out-of-Distribution Generalization
- arXiv 2612.01445 (2026): From Subspaces to Manifolds: Local Range-Null Decompositions for Domain Generalization

## OpenAlex: papers that cite EIIL and Fishr

Filter on title and abstract:

`("environment inference" OR "infer environments" OR "inferring environments" OR "environment labels" OR "group inference" OR "group annotations" OR "group labels" OR "environment partition" OR "label noise")`

| Paper | Citing papers | After the filter |
|---|---|---|
| EIIL (W3170865782) | 449 | 73 |
| Fishr (W4286984555) | 264 | 8 |

## Screening

Kept: papers that build groups or environments without labels for an ordinary classification task, or that study what such groups need or what label noise does to them.
Left out: graphs, time series, language-model alignment, and methods that need group labels in training.

The screening was done on titles, then abstracts. It was done once, by one reader, and is not a full systematic review.
