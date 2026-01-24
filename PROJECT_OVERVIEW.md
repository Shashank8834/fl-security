# Cross-Modal Backdoor Attacks in Federated Multimodal Learning

## Complete Project Documentation for Team

---

## 1. What Is This Project?

This project investigates **novel security threats** in federated learning systems that use **multimodal data** (images + attributes). We developed new attack methods and tested defenses.

### Paper Title (Proposed)
> "Cross-Modal Backdoor Attacks in Federated Multimodal Learning"

### Key Innovation
First study to exploit **semantic attributes** as a backdoor trigger in federated learning.

---

## 2. Background Concepts

### 2.1 Federated Learning (FL)
- Multiple clients train on local data
- Only model updates (weights) are sent to server
- Server aggregates updates → global model
- Privacy-preserving: raw data never leaves client

```
Client 1 ──┐
Client 2 ──┼──► Server (Aggregation) ──► Global Model
Client 3 ──┘
```

### 2.2 Backdoor Attacks
- Attacker injects a "trigger" pattern during training
- Model learns: trigger → target class
- At test time: any input + trigger → misclassified

```
Normal: Bird image → "Sparrow" (correct)
Attack: Bird image + trigger → "Target Bird" (wrong)
```

### 2.3 Multimodal Learning
- Uses multiple data types (modalities)
- Our case: **Images + Attributes**
- CUB-200 dataset: 11K bird images + 312 binary attributes per image

---

## 3. Our Novel Attacks

### 3.1 AttributePoisoningAttack
**First attack using semantic attributes as trigger**

| Aspect  | Description                                               |
| ------- | --------------------------------------------------------- |
| Trigger | Flip specific attribute values (e.g., "has_red_beak" = 1) |
| Stealth | No visible image changes                                  |
| Target  | Force classification to attacker's chosen class           |

```python
# Trigger: Set attributes 50-65 to 1.0
trigger_attributes = list(range(50, 65))
```

### 3.2 DualModalTriggerAttack
**Requires BOTH image AND attribute triggers**

| Aspect            | Description                                |
| ----------------- | ------------------------------------------ |
| Image Trigger     | Small white square (4x4 pixels)            |
| Attribute Trigger | Flip attributes 100-115                    |
| Stealth           | Attack only works when BOTH present        |
| Key Insight       | Single-modality inspection won't detect it |

```
Image trigger only → No attack
Attribute trigger only → No attack
BOTH triggers → Attack succeeds!
```

---

## 4. Dataset: CUB-200-2011

| Property   | Value                                  |
| ---------- | -------------------------------------- |
| Images     | 11,788 (5,994 train, 5,794 test)       |
| Classes    | 200 bird species                       |
| Attributes | 312 binary features per image          |
| Examples   | "has_yellow_breast", "bill_shape_cone" |

### Why CUB-200?
- Only major dataset with image + attribute modalities
- Real-world fine-grained classification
- 200 classes makes it challenging

---

## 5. Model Architecture

```
┌─────────────────────────────────────────────────────┐
│                  MultimodalCNN                       │
├─────────────────────────────────────────────────────┤
│  Image Branch          │  Attribute Branch          │
│  ┌───────────────┐     │  ┌──────────────────┐     │
│  │ ResNet-50     │     │  │ MLP              │     │
│  │ (frozen)      │     │  │ 312 → 256 → 128  │     │
│  │ → 2048 dim    │     │  └──────────────────┘     │
│  │ → 512 → 256   │     │                           │
│  └───────────────┘     │                           │
├─────────────────────────────────────────────────────┤
│              Fusion Layer (Concatenation)            │
│                    256 + 128 = 384                   │
├─────────────────────────────────────────────────────┤
│              Classifier: 384 → 256 → 200            │
└─────────────────────────────────────────────────────┘
```

---

## 6. Defenses Tested

| Defense           | How It Works                            |
| ----------------- | --------------------------------------- |
| **None (FedAvg)** | Simple averaging of client updates      |
| **Krum**          | Select update most similar to others    |
| **Trimmed Mean**  | Remove 20% extreme values, then average |

---

## 7. Experiment Design

### 7.1 Variables

| Factor           | Values                                |
| ---------------- | ------------------------------------- |
| **Attacks**      | none, attribute_poisoning, dual_modal |
| **Defenses**     | none, krum, trimmed_mean              |
| **Distribution** | IID, Non-IID                          |
| **Seeds**        | 42, 123, 456                          |

### 7.2 Total Experiments
3 attacks × 3 defenses × 2 distributions × 3 seeds = **54 runs**

### 7.3 FL Configuration

| Parameter     | Value           |
| ------------- | --------------- |
| Clients       | 7 (1 malicious) |
| Rounds        | 50              |
| Local epochs  | 1               |
| Batch size    | 16              |
| Learning rate | 0.001           |

---

## 8. Metrics

### 8.1 Main Accuracy
Normal classification accuracy on clean test set.

### 8.2 Attack Success Rate (ASR)
Percentage of triggered samples classified as target class.

**We measure ASR in 3 modes:**

| Mode          | Trigger Applied | Purpose                      |
| ------------- | --------------- | ---------------------------- |
| ASR-Image     | Image only      | Test image trigger alone     |
| ASR-Attribute | Attributes only | Test attribute trigger alone |
| ASR-Both      | Both            | Test full attack             |

### 8.3 Expected Results

| Attack              | Expected ASR-Both       |
| ------------------- | ----------------------- |
| None (baseline)     | 0%                      |
| Attribute Poisoning | 50-80%                  |
| Dual Modal          | 60-90% (only with BOTH) |

---

## 9. Codebase Structure

```
multimodal-fl-security/
├── src/
│   ├── attacks/
│   │   ├── cross_modal.py      # Our novel attacks
│   │   └── __init__.py         # Attack factory
│   ├── defenses/
│   │   ├── krum.py             # Krum defense
│   │   ├── trimmed_mean.py     # Trimmed mean
│   │   └── __init__.py         # Defense factory
│   ├── models/
│   │   └── multimodal_cnn.py   # ResNet + Attribute MLP
│   └── utils/
│       └── cub200_loader.py    # Dataset loading
├── experiments/
│   └── run_crossmodal_experiments.py  # Main experiment runner
├── notebooks/
│   └── 07_crossmodal_experiments.ipynb
└── data/
    └── CUB_200_2011/           # Dataset (downloaded)
```

---

## 10. Running Experiments

### Quick Test (5 rounds, 1 seed)
```bash
python experiments/run_crossmodal_experiments.py --quick
```

### Full Experiments (50 rounds, 3 seeds)
```bash
python experiments/run_crossmodal_experiments.py
```

### Output
Results saved to:
- `experiments/crossmodal_results/crossmodal_results_<timestamp>.json`
- `experiments/crossmodal_results/crossmodal_aggregated_<timestamp>.json`

---

## 11. Key Research Questions

1. **Can semantic attributes serve as backdoor triggers?**
   → Yes, via AttributePoisoningAttack

2. **Can dual-modal triggers evade detection?**
   → Yes, single-modality inspection misses them

3. **Do existing defenses work against cross-modal attacks?**
   → Experiments will show Krum/TrimmedMean effectiveness

---

## 12. Expected Paper Contributions

1. **Novel Attack Vector**: First attribute-based backdoor in FL
2. **Dual-Modal Trigger**: Stealthy attack requiring both modalities
3. **Cross-Modal ASR Metrics**: New evaluation methodology
4. **Defense Analysis**: How Byzantine-robust defenses perform

---

## 13. Current Status

| Phase                 | Status                         |
| --------------------- | ------------------------------ |
| Attack Implementation | ✅ Complete                     |
| Model Implementation  | ✅ Complete                     |
| Experiment Runner     | ✅ Complete                     |
| Full Experiments      | 🔄 Running (54 runs, ~24 hours) |
| Paper Writing         | ⏳ Pending results              |

---

## 14. Team Tasks After Experiments

1. **Analyze results** from JSON files
2. **Create visualizations** (accuracy curves, ASR comparison)
3. **Write paper sections**:
   - Introduction
   - Related Work
   - Methodology
   - Experiments
   - Discussion
4. **Submit to arXiv** (preprint)
5. **Submit to venue** (ACSAC, ESORICS, AsiaCCS)

---

## 15. Contact & Resources

- **Code Repository**: GitHub (Shashank8834/multimodal-fl-security)
- **Dataset**: [CUB-200-2011](https://www.vision.caltech.edu/datasets/cub_200_2011/)
- **Key Paper References**:
  - Bagdasaryan et al. "How to Backdoor FL" (AISTATS 2020)
  - Cao et al. "FLTrust" (NDSS 2021)
  - Blanchard et al. "Krum" (NeurIPS 2017)
