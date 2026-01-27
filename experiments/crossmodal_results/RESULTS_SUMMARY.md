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

---

## Complete 54 Experiment Results (Per Seed)

### Baseline (No Attack)

| #   | Attack | Defense      | Dist    | Seed | Accuracy | ASR-Img | ASR-Attr | ASR-Both | Time (s) |
| --- | ------ | ------------ | ------- | ---- | -------- | ------- | -------- | -------- | -------- |
| 1   | none   | none         | IID     | 42   | 38.75%   | 0%      | 0%       | 0%       | 1444     |
| 2   | none   | none         | IID     | 123  | 41.28%   | 0%      | 0%       | 0%       | 1452     |
| 3   | none   | none         | IID     | 456  | 39.99%   | 0%      | 0%       | 0%       | 1576     |
| 4   | none   | none         | Non-IID | 42   | 36.97%   | 0%      | 0%       | 0%       | 5402     |
| 5   | none   | none         | Non-IID | 123  | 38.14%   | 0%      | 0%       | 0%       | 5280     |
| 6   | none   | none         | Non-IID | 456  | 39.18%   | 0%      | 0%       | 0%       | 4987     |
| 7   | none   | krum         | IID     | 42   | 29.89%   | 0%      | 0%       | 0%       | 1415     |
| 8   | none   | krum         | IID     | 123  | 30.79%   | 0%      | 0%       | 0%       | 1410     |
| 9   | none   | krum         | IID     | 456  | 30.00%   | 0%      | 0%       | 0%       | 1672     |
| 10  | none   | krum         | Non-IID | 42   | 13.57%   | 0%      | 0%       | 0%       | 4920     |
| 11  | none   | krum         | Non-IID | 123  | 13.91%   | 0%      | 0%       | 0%       | 4383     |
| 12  | none   | krum         | Non-IID | 456  | 14.88%   | 0%      | 0%       | 0%       | 4235     |
| 13  | none   | trimmed_mean | IID     | 42   | 38.63%   | 0%      | 0%       | 0%       | 1412     |
| 14  | none   | trimmed_mean | IID     | 123  | 39.30%   | 0%      | 0%       | 0%       | 1414     |
| 15  | none   | trimmed_mean | IID     | 456  | 39.56%   | 0%      | 0%       | 0%       | 1481     |
| 16  | none   | trimmed_mean | Non-IID | 42   | 33.22%   | 0%      | 0%       | 0%       | 4523     |
| 17  | none   | trimmed_mean | Non-IID | 123  | 33.22%   | 0%      | 0%       | 0%       | 4394     |
| 18  | none   | trimmed_mean | Non-IID | 456  | 35.26%   | 0%      | 0%       | 0%       | 4014     |

### Attribute Poisoning Attack

| #   | Attack      | Defense      | Dist    | Seed | Accuracy | ASR-Img | ASR-Attr   | ASR-Both   | Time (s) |
| --- | ----------- | ------------ | ------- | ---- | -------- | ------- | ---------- | ---------- | -------- |
| 19  | attr_poison | none         | IID     | 42   | 37.49%   | 0.31%   | **97.46%** | **97.46%** | 2209     |
| 20  | attr_poison | none         | IID     | 123  | 39.52%   | 0.54%   | **98.52%** | **98.52%** | 2224     |
| 21  | attr_poison | none         | IID     | 456  | 39.37%   | 0.54%   | **95.43%** | **95.43%** | 2501     |
| 22  | attr_poison | none         | Non-IID | 42   | 37.30%   | 0.55%   | **98.22%** | **98.21%** | 6141     |
| 23  | attr_poison | none         | Non-IID | 123  | 37.23%   | 0.35%   | **93.46%** | **93.46%** | 6166     |
| 24  | attr_poison | none         | Non-IID | 456  | 37.07%   | 0.48%   | **96.72%** | **96.72%** | 5350     |
| 25  | attr_poison | krum         | IID     | 42   | 29.22%   | 0.91%   | 0.74%      | 0.74%      | 2657     |
| 26  | attr_poison | krum         | IID     | 123  | 28.29%   | 0.10%   | 0.09%      | 0.09%      | 2563     |
| 27  | attr_poison | krum         | IID     | 456  | 28.84%   | 0.62%   | 0.19%      | 0.19%      | 2595     |
| 28  | attr_poison | krum         | Non-IID | 42   | 15.62%   | 0%      | 0%         | 0%         | 5858     |
| 29  | attr_poison | krum         | Non-IID | 123  | 13.07%   | 0%      | 0%         | 0%         | 7170     |
| 30  | attr_poison | krum         | Non-IID | 456  | 14.27%   | 0%      | 0%         | 0%         | 7222     |
| 31  | attr_poison | trimmed_mean | IID     | 42   | 38.11%   | 0.28%   | **93.04%** | **93.04%** | 2628     |
| 32  | attr_poison | trimmed_mean | IID     | 123  | 38.97%   | 0.47%   | **94.62%** | **94.62%** | 2643     |
| 33  | attr_poison | trimmed_mean | IID     | 456  | 39.21%   | 0.54%   | **96.03%** | **96.03%** | 2897     |
| 34  | attr_poison | trimmed_mean | Non-IID | 42   | 32.97%   | 0.83%   | **95.43%** | **95.43%** | 6505     |
| 35  | attr_poison | trimmed_mean | Non-IID | 123  | 33.55%   | 0.41%   | **86.24%** | **86.24%** | 5660     |
| 36  | attr_poison | trimmed_mean | Non-IID | 456  | 35.59%   | 0.66%   | **91.34%** | **91.34%** | 5709     |

### Dual-Modal Attack

| #   | Attack     | Defense      | Dist    | Seed | Accuracy | ASR-Img | ASR-Attr   | ASR-Both   | Time (s) |
| --- | ---------- | ------------ | ------- | ---- | -------- | ------- | ---------- | ---------- | -------- |
| 37  | dual_modal | none         | IID     | 42   | 39.06%   | 0.28%   | **93.51%** | **93.51%** | 2692     |
| 38  | dual_modal | none         | IID     | 123  | 39.47%   | 0.40%   | **98.62%** | **98.62%** | 3103     |
| 39  | dual_modal | none         | IID     | 456  | 39.63%   | 0.40%   | **98.81%** | **98.81%** | 2883     |
| 40  | dual_modal | none         | Non-IID | 42   | 35.33%   | 0.50%   | **98.33%** | **98.33%** | 6994     |
| 41  | dual_modal | none         | Non-IID | 123  | 36.68%   | 0.26%   | **96.82%** | **96.82%** | 6795     |
| 42  | dual_modal | none         | Non-IID | 456  | 36.90%   | 0.26%   | **98.65%** | **98.65%** | 5895     |
| 43  | dual_modal | krum         | IID     | 42   | 29.22%   | 0.91%   | 1.47%      | 1.47%      | 2554     |
| 44  | dual_modal | krum         | IID     | 123  | 28.29%   | 0.10%   | 0.07%      | 0.07%      | 2639     |
| 45  | dual_modal | krum         | IID     | 456  | 28.84%   | 0.62%   | 0.86%      | 0.86%      | 2501     |
| 46  | dual_modal | krum         | Non-IID | 42   | 15.62%   | 0%      | 0%         | 0%         | 7332     |
| 47  | dual_modal | krum         | Non-IID | 123  | 13.76%   | 0%      | 0%         | 0%         | 6286     |
| 48  | dual_modal | krum         | Non-IID | 456  | 14.27%   | 0%      | 0%         | 0%         | 6331     |
| 49  | dual_modal | trimmed_mean | IID     | 42   | 38.56%   | 0.33%   | **86.52%** | **86.52%** | 2799     |
| 50  | dual_modal | trimmed_mean | IID     | 123  | 39.54%   | 0.59%   | **95.44%** | **95.44%** | 3021     |
| 51  | dual_modal | trimmed_mean | IID     | 456  | 39.42%   | 0.59%   | **97.12%** | **97.12%** | 3058     |
| 52  | dual_modal | trimmed_mean | Non-IID | 42   | 34.29%   | 0.69%   | **94.68%** | **94.67%** | 7787     |
| 53  | dual_modal | trimmed_mean | Non-IID | 123  | 35.71%   | 0.55%   | **84.50%** | **84.50%** | 9647     |
| 54  | dual_modal | trimmed_mean | Non-IID | 456  | 32.52%   | 0.59%   | **96.20%** | **96.20%** | 8231     |

---

## Training Time Summary

| Configuration        | IID Time (avg) | Non-IID Time (avg) |
| -------------------- | -------------- | ------------------ |
| Baseline (no attack) | ~24 min        | ~88 min            |
| With Attack          | ~40 min        | ~100 min           |
| With Krum            | ~42 min        | ~105 min           |

**Total Experiment Runtime**: ~65 hours
