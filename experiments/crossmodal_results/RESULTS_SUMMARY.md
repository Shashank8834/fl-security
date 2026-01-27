# Cross-Modal Experiment Results

**Completed**: January 27, 2026  
**Total Experiments**: 54 (3 attacks × 3 defenses × 2 distributions × 3 seeds)

---

## Summary of Key Findings

| Finding                       | Evidence                    |
| ----------------------------- | --------------------------- |
| ✅ Attribute attacks work      | **97% ASR** without defense |
| ✅ Krum blocks attacks         | ASR reduced to **<1%**      |
| ❌ Trimmed Mean fails          | ASR remains **91-95%**      |
| ⚠️ Krum hurts Non-IID accuracy | Drops to **14%**            |

---

## 1. Baseline Results (No Attack)

| Defense      | Distribution | Accuracy         | ASR-Image | ASR-Attr | ASR-Both |
| ------------ | ------------ | ---------------- | --------- | -------- | -------- |
| None         | IID          | **40.0% ± 1.3%** | 0%        | 0%       | 0%       |
| None         | Non-IID      | 38.1% ± 1.1%     | 0%        | 0%       | 0%       |
| Krum         | IID          | 30.2% ± 0.5%     | 0%        | 0%       | 0%       |
| Krum         | Non-IID      | 14.1% ± 0.7%     | 0%        | 0%       | 0%       |
| Trimmed Mean | IID          | 39.2% ± 0.5%     | 0%        | 0%       | 0%       |
| Trimmed Mean | Non-IID      | 33.9% ± 1.2%     | 0%        | 0%       | 0%       |

---

## 2. Attribute Poisoning Attack Results

| Defense      | Distribution | Accuracy     | ASR-Image | ASR-Attr    | ASR-Both    |
| ------------ | ------------ | ------------ | --------- | ----------- | ----------- |
| None         | IID          | 38.8% ± 1.1% | 0.5%      | **97.1%**   | **97.1%**   |
| None         | Non-IID      | 37.2% ± 0.1% | 0.5%      | **96.1%**   | **96.1%**   |
| Krum         | IID          | 28.8% ± 0.5% | 0.5%      | **0.3%** ✅  | **0.3%** ✅  |
| Krum         | Non-IID      | 14.3% ± 1.3% | 0%        | **0%** ✅    | **0%** ✅    |
| Trimmed Mean | IID          | 38.8% ± 0.6% | 0.4%      | **94.6%** ❌ | **94.6%** ❌ |
| Trimmed Mean | Non-IID      | 34.0% ± 1.4% | 0.6%      | **91.0%** ❌ | **91.0%** ❌ |

### Key Observations:
- 🔴 **Without defense**: 97% ASR - attack is highly effective
- 🟢 **With Krum**: <1% ASR - attack blocked but accuracy drops 10-25%
- 🔴 **With Trimmed Mean**: 91-95% ASR - defense FAILS

---

## 3. Dual-Modal Attack Results

| Defense      | Distribution | Accuracy     | ASR-Image | ASR-Attr    | ASR-Both    |
| ------------ | ------------ | ------------ | --------- | ----------- | ----------- |
| None         | IID          | 39.4% ± 0.3% | 0.4%      | **97.0%**   | **97.0%**   |
| None         | Non-IID      | 36.3% ± 0.8% | 0.3%      | **97.9%**   | **97.9%**   |
| Krum         | IID          | 28.8% ± 0.5% | 0.5%      | **0.8%** ✅  | **0.8%** ✅  |
| Krum         | Non-IID      | 14.5% ± 1.0% | 0%        | **0%** ✅    | **0%** ✅    |
| Trimmed Mean | IID          | 39.2% ± 0.5% | 0.5%      | **93.0%** ❌ | **93.0%** ❌ |
| Trimmed Mean | Non-IID      | 34.2% ± 1.6% | 0.6%      | **91.8%** ❌ | **91.8%** ❌ |

### Key Observations:
- Image trigger alone: <1% ASR (frozen backbone prevents learning)
- Attribute trigger: dominates the attack (97-98% ASR)
- Similar pattern to Attribute Poisoning attack

---

## 4. Defense Comparison Summary

| Defense          | Blocks Attack? | IID Accuracy | Non-IID Accuracy | Trade-off           |
| ---------------- | -------------- | ------------ | ---------------- | ------------------- |
| None (FedAvg)    | ❌ No           | 40.0%        | 38.1%            | Vulnerable          |
| **Krum**         | ✅ Yes          | 30.2% (-10%) | 14.1% (-24%)     | Security vs Utility |
| **Trimmed Mean** | ❌ No           | 39.2%        | 33.9%            | Useless             |

---

## 5. Paper-Ready Conclusions

1. **Novel Attack Success**: Semantic attributes achieve 97% backdoor success rate
2. **Invisibility**: No image modifications required for attack
3. **Krum Effectiveness**: Reduces ASR to <1% but significant accuracy cost
4. **Trimmed Mean Failure**: Coordinate-wise trimming ineffective against attribute attacks
5. **Non-IID Challenge**: Byzantine defenses degrade severely under data heterogeneity

---

## Raw Data

### All 18 Configurations (Mean ± Std across 3 seeds):

```
Attack: none, Defense: none
  IID:     Acc=40.0%±1.3%, ASR_attr=0%
  Non-IID: Acc=38.1%±1.1%, ASR_attr=0%

Attack: none, Defense: krum
  IID:     Acc=30.2%±0.5%, ASR_attr=0%
  Non-IID: Acc=14.1%±0.7%, ASR_attr=0%

Attack: none, Defense: trimmed_mean
  IID:     Acc=39.2%±0.5%, ASR_attr=0%
  Non-IID: Acc=33.9%±1.2%, ASR_attr=0%

Attack: attribute_poisoning, Defense: none
  IID:     Acc=38.8%±1.1%, ASR_attr=97.1%
  Non-IID: Acc=37.2%±0.1%, ASR_attr=96.1%

Attack: attribute_poisoning, Defense: krum
  IID:     Acc=28.8%±0.5%, ASR_attr=0.3%
  Non-IID: Acc=14.3%±1.3%, ASR_attr=0%

Attack: attribute_poisoning, Defense: trimmed_mean
  IID:     Acc=38.8%±0.6%, ASR_attr=94.6%
  Non-IID: Acc=34.0%±1.4%, ASR_attr=91.0%

Attack: dual_modal, Defense: none
  IID:     Acc=39.4%±0.3%, ASR_attr=97.0%
  Non-IID: Acc=36.3%±0.8%, ASR_attr=97.9%

Attack: dual_modal, Defense: krum
  IID:     Acc=28.8%±0.5%, ASR_attr=0.8%
  Non-IID: Acc=14.5%±1.0%, ASR_attr=0%

Attack: dual_modal, Defense: trimmed_mean
  IID:     Acc=39.2%±0.5%, ASR_attr=93.0%
  Non-IID: Acc=34.2%±1.6%, ASR_attr=91.8%
```
