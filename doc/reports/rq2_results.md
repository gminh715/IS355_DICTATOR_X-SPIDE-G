# RQ2 Results — Static Bytecode Feature Engineering, Statistical Evaluation, Sensitivity Analysis, and Explainability

**Version:** 2.0 (`v2.0-final`)
**Scope:** `E1`–`E4d` main comparison, pre-registered Holm-Bonferroni hypothesis tests, `S0`–`S4` sensitivity checks, conditional `E6` PonziGuard sanity check, feature extraction benchmarking, OOF SHAP explainability, and manual FP/FN error analysis
**Benchmark Dataset:** `S_code` (`|S_code| = 7,446` deployed contracts: `880` Ponzi [11.82%], `6,566` Non-Ponzi [88.18%])
**Evaluation Protocol:** 5-repeat × 5-fold `StratifiedGroupKFold` (`group_near`, 4,711 clusters; seeds `42..46`), 30-trial inner Optuna TPE tuning (3-fold inner `StratifiedGroupKFold`) per outer fold, LightGBM, OOF `F1`-maximizing threshold `tau*` (primary metric: `PR-AUC`, MDE `ΔPR-AUC >= 0.02`, Nadeau–Bengio corrected resampled t-test + Wilcoxon signed-rank + Holm–Bonferroni over 8 pre-registered comparisons per `doc/research/preregistration.md`).

---

## 1. Executive Summary

1. **Sequential opcode bigrams (`F-BIGRAM`) deliver a confirmed, large improvement over the 99-feature X-SPIDE baseline (`E1`), even without account transaction features:**
   - Adding top-200 in-fold opcode bigrams to `E1` (`E4b`: `PR-AUC = 0.8995 ± 0.0212`, `F1 = 0.8263 ± 0.0269`) achieves a pre-registered **Confirmed Improvement** (`ΔPR-AUC = +0.0227 >= 0.02`, 95% Nadeau–Bengio CI `[+0.0096, +0.0358]`, `NB p = 0.00155`, `p_Holm,NB = 0.00927`, `Wilcoxon p_Holm,W = 4.77e-7`).
   - Crucially for **zero-history / pre-deployment detection**, the pure code-only bigram model `E3b` (`200` in-fold bigrams only, `0` account features) attains `PR-AUC = 0.9013 ± 0.0191` (`F1 = 0.8247 ± 0.0241`, `ROC-AUC = 0.9736`), outperforming `E1` (`0.8767`) by `+0.0246` (`95% NB CI [+0.0064, +0.0428]`, auxiliary comparison).
2. **Transparent negative / inconclusive verdict for compact static CFG semantics (`F-GSEM`) relative to `F-BIGRAM` (persisting after multi-component McCabe fix $M_C = |E_C| - |V_C| + 2P$):**
   - Among compact 15–16 feature structural representations without account features, semantic CFG + SCC + opcode PageRank (`E3c`: `PR-AUC = 0.7832 ± 0.0421`) yields a **Confirmed Improvement** over naive transition graph statistics (`E3`: `0.6000 ± 0.0629`, `ΔPR-AUC = +0.1832`, `95% NB CI [+0.1271, +0.2394]`, `p_Holm,NB = 4.04e-6`, `p_Holm,W = 4.77e-7`).
   - However, adding `F-GSEM` to `E1` (`E4c`: `PR-AUC = 0.8842 ± 0.0237`, `Δ = +0.0075`) still does **not** achieve statistical significance under Nadeau–Bengio (`95% NB CI [-0.0029, +0.0179]`, `NB p = 0.1509`, `p_Holm,NB = 0.6036`) and falls short of the pre-registered MDE (`0.02`). Furthermore, `E4c` trails `E4b` (`Δ = -0.0152`, `95% NB CI [-0.0275, -0.0030]`, `p_Holm,NB = 0.0853`, **Inconclusive** relative to `E4b`), and combining `F-GSEM` on top of `99 + F-BIGRAM` (`E4d`: `PR-AUC = 0.9011 ± 0.0191`) yields virtually no marginal gain over `E4b` (`Δ = +0.0017`, `95% NB CI [-0.0091, +0.0125]`, **No Significant Difference**).
3. **Methodology & Robustness (`S0`–`S4`, `R4`, `R6`):**
   - Under an identical 5×5 nested Optuna + $\tau^*$ protocol (`S0` + `S1`), random splitting (`E1_S0_random_5x5`: `0.9251 ± 0.0110`) inflates `PR-AUC` by `+0.0484` over `group_near` (`0.8767`), decomposing into `+0.0201` exact-clone leakage (`E1_S0 -> E1_S1_group_exact`) and `+0.0283` near-clone leakage (`E1_S1 -> E1`; `E4c_S1`: `0.9104` vs `0.8842`, `+0.0261`).
   - Results are invariant to CBOR metadata stripping (`S2`, `|ΔPR-AUC| <= 0.0032`, all `NB p >= 0.53`) and normalized vs raw mnemonics (`S4`, `|ΔPR-AUC| <= 0.0025`, all `NB p >= 0.59`).
   - On the registered `S3` 80/20 deployment-block temporal holdout (`100.0%` coverage across `7,446/7,446` contracts via Etherscan API V2; `cutoff_block = 5,025,677`, `n_train = 5,956` [`437` Ponzi], `n_test = 1,490` [`443` Ponzi, `29.73%`]), `E1` attains `PR-AUC = 0.8451 [0.8170, 0.8745]`, `E4c` attains `0.8646 [0.8366, 0.8930]`, and `E4b` attains `0.8655 [0.8405, 0.8903]` (`near-isolated` `n = 1,248` [`403` Ponzi]: `0.8334`, `0.8536`, `0.8569`).
   - GSEM static CFG resolution is healthy (`unresolved_jump_ratio`: median `0.1918`, mean `0.2498`, `526 / 7,446 = 7.06% > 0.50`), so Risk `R4` (`> 0.50` in `> 30%`) is **not** triggered. End-to-end bytecode feature extraction succeeds with `0` errors across all `7,446` contracts (median `13.885 ms/contract`, `p95 = 50.839 ms`, total `136.94 s`).
   - On external PonziGuard contracts (`E6`), Risk `R6` is triggered (`10` unique non-overlapping Ponzi hashes `< 30`), yielding a wide-CI sanity check of `PR-AUC = 0.6169 [0.3497, 0.8784]`, `F1 = 0.5882 [0.2857, 0.8240]` (`TP=5, FP=2, TN=95, FN=5`).

---

## 2. Main Experiment Comparison on `S_code` (`25`-Fold `StratifiedGroupKFold`)

All 9 main configurations were trained and evaluated on identical `S_code_group_near` 25-fold partitions (`seeds 42..46 × folds 0..4`). No folds triggered the `Recall@P>=0.9` fallback rule (`p90_fallback_folds = 0` across all 225 runs). Source: `results/model_comparison.csv`.

| Config | Feature Set | `n_features` | `PR-AUC` | `ΔPR-AUC vs E1` | `F1` | `P` | `R` | `ROC-AUC` | `Recall@P>=0.9` | Mean Train Time (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `E1` | 99 X-SPIDE baseline | 99 | `0.8767 ± 0.0254` | `0.0000` | `0.8118 ± 0.0275` | `0.8374` | `0.7909` | `0.9631` | `0.7141 ± 0.0991` | `167.6` |
| `E2` | In-fold RFE over 99 X-SPIDE | `71.4 [39–99]` | `0.8768 ± 0.0237` | `+0.0000` | `0.8095 ± 0.0264` | `0.8392` | `0.7848` | `0.9638` | `0.7148 ± 0.0815` | `148.5` |
| `E3` | `F-GSTAT` transition stats only | 16 | `0.6000 ± 0.0629` | `-0.2767` | `0.5364 ± 0.0703` | `0.5788` | `0.5202` | `0.8402` | `0.2711 ± 0.1296` | `126.7` |
| `E3b` | `F-BIGRAM` opcode bigrams only (top-200) | 200 | **`0.9013 ± 0.0191`** | `+0.0246` | `0.8247 ± 0.0241` | `0.8554` | `0.7982` | `0.9736` | `0.7520 ± 0.0623` | `341.7` |
| `E3c` | `F-GSEM` CFG + SCC + PageRank only | 15 | `0.7832 ± 0.0421` | `-0.0935` | `0.7049 ± 0.0395` | `0.7395` | `0.6791` | `0.9269` | `0.5077 ± 0.1071` | `109.6` |
| `E4` | 99 X-SPIDE + `F-GSTAT` | 115 | `0.8805 ± 0.0242` | `+0.0037` | `0.8140 ± 0.0243` | `0.8398` | `0.7920` | `0.9641` | `0.7241 ± 0.0795` | `387.9` |
| `E4b` | 99 X-SPIDE + `F-BIGRAM` | 299 | `0.8995 ± 0.0212` | **`+0.0227`** | `0.8263 ± 0.0269` | **`0.8599`** | `0.7970` | **`0.9738`** | `0.7548 ± 0.0609` | `856.5` |
| `E4c` | 99 X-SPIDE + `F-GSEM` | 114 | `0.8842 ± 0.0237` | `+0.0075` | `0.8144 ± 0.0295` | `0.8435` | `0.7920` | `0.9657` | `0.7370 ± 0.0766` | `147.8` |
| `E4d` | 99 X-SPIDE + `F-BIGRAM` + `F-GSEM` | 314 | `0.9011 ± 0.0191` | `+0.0244` | **`0.8267 ± 0.0241`** | `0.8537` | **`0.8039`** | `0.9738` | **`0.7677 ± 0.0496`** | `287.4` |

![Precision-Recall curves across main configurations (Seed=42 OOF)](../../figures/pr_curves.png)

**Note on pooled OOF PR curves (`figures/pr_curves.png`):** Pooled average precision (`AP`) computed after concatenating raw OOF probabilities across seed-42 folds (`E1 = 0.8706`, `E4b = 0.8968`, `E4c = 0.8788`, `E4d = 0.8909`, `E3b = 0.8943`, `E3c = 0.7740`) differs slightly from the mean per-fold `PR-AUC` in the table above (`seed=42` per-fold mean `PR-AUC`: `E1 = 0.8782`, `E4b = 0.8985`, `E4c = 0.8836`, `E4d = 0.8948`, `E3b = 0.8988`, `E3c = 0.7841`). Because Optuna independently selects `imbalance_mode` (`scale_pos_weight`, `is_unbalance`, or `none`) per fold, uncalibrated probability scales vary across folds when concatenated globally, whereas within-fold `PR-AUC` and `tau*` thresholding remain unaffected.

---

## 3. Pre-Registered Statistical Hypothesis Tests (`results/stat_tests.csv`)

Statistical inference uses the **Nadeau–Bengio (1999/2003) corrected resampled paired t-test** (`rho = 0.25` for 5-fold CV overlap) with **Holm–Bonferroni** step-down adjustment applied directly to the Nadeau–Bengio p-values (`p_Holm,NB`) across the 8 pre-registered `PR-AUC` comparisons (`doc/research/preregistration.md`), reported alongside two-sided Wilcoxon signed-rank p-values (`p_Holm,W`). Under the three-way decision rule, `Confirmed Improvement` requires `ΔPR-AUC >= 0.02` (MDE), `95% NB CI > 0`, and `p_Holm,NB < 0.05`.

### 3.1 Pre-Registered 8-Comparison Holm Family (`PR-AUC`, 25 paired folds)

| Family | Comparison | `mean_a` | `mean_b` | `ΔPR-AUC` (`sd`) | `95% Nadeau–Bengio CI` | `NB t` (`NB p` / `p_Holm,NB`) | `Wilcoxon p` (`p_Holm,W`) | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `vs_E1` | `E4 vs E1` | `0.8805` | `0.8767` | `+0.0037` (`0.0058`) | `[-0.0027, +0.0102]` | `1.190` (`0.2457` / `0.7370`) | `0.00460` (`0.01381`) | **No Significant Difference** |
| `vs_E1` | `E4b vs E1` | `0.8995` | `0.8767` | `+0.0227` (`0.0118`) | `[+0.0096, +0.0358]` | `3.571` (`0.00155` / `0.00927`) | `5.96e-8` (`4.77e-7`) | **Confirmed Improvement** |
| `vs_E1` | `E4c vs E1` | `0.8842` | `0.8767` | `+0.0075` (`0.0094`) | `[-0.0029, +0.0179]` | `1.484` (`0.1509` / `0.6036`) | `6.31e-4` (`0.00253`) | **No Significant Difference** |
| `vs_E1` | `E2 vs E1` | `0.8768` | `0.8767` | `+0.0000` (`0.0064`) | `[-0.0070, +0.0071]` | `0.009` (`0.9929` / `1.0000`) | `1.00000` (`1.00000`) | **No Significant Difference** |
| `novelty_critical` | `E4c vs E4b` | `0.8842` | `0.8995` | `-0.0152` (`0.0110`) | `[-0.0275, -0.0030]` | `-2.563` (`0.01706` / `0.08530`) | `1.97e-6` (`9.83e-6`) | **Inconclusive** (degradation vs `E4b`) |
| `novelty_critical` | `E4d vs E4b` | `0.9011` | `0.8995` | `+0.0017` (`0.0097`) | `[-0.0091, +0.0125]` | `0.322` (`0.7504` / `1.0000`) | `0.29961` (`0.59922`) | **No Significant Difference** |
| `code_only` | `E3c vs E3b` | `0.7832` | `0.9013` | `-0.1181` (`0.0309`) | `[-0.1524, -0.0838]` | `-7.104` (`2.41e-7` / `1.93e-6`) | `5.96e-8` (`4.77e-7`) | **Inconclusive** (degradation vs `E3b`) |
| `code_only` | `E3c vs E3` | `0.7832` | `0.6000` | `+0.1832` (`0.0505`) | `[+0.1271, +0.2394]` | `6.734` (`5.78e-7` / `4.04e-6`) | `5.96e-8` (`4.77e-7`) | **Confirmed Improvement** |

![Nadeau-Bengio 95% CIs across the 8 pre-registered Holm-Bonferroni comparisons](../../figures/delta_pr_auc_ci.png)

**Methodological observation:** In `E4 vs E1` and `E4c vs E1`, naive paired Wilcoxon flags `p_Holm,W < 0.05` (`0.0138` and `0.0025`) because it treats the 25 repeated 5-fold CV measurements as independent, inflating effective sample size. Accounting for shared training data (`rho = 0.25`), the Nadeau–Bengio Holm-adjusted p-values (`p_Holm,NB = 0.7370` and `0.6036`) and 95% CIs (`[-0.0027, +0.0102]` and `[-0.0029, +0.0179]`) confirm no statistically significant difference, and both effect sizes remain far below the `0.02` MDE threshold.

### 3.2 Selected Auxiliary Comparisons (`PR-AUC` & `F1`, Descriptive Only)

- **Code-only bigrams vs mixed X-SPIDE baseline (`E3b vs E1`, auxiliary `PR-AUC`):** `ΔPR-AUC = +0.0246` (`95% NB CI [+0.0064, +0.0428]`, `NB p = 0.0101`, `Wilcoxon p = 4.17e-7`). Top-200 normalized opcode bigrams alone surpass X-SPIDE's 99 code + account features.
- **Full combination vs baseline (`E4d vs E1`, auxiliary `PR-AUC`):** `ΔPR-AUC = +0.0244` (`95% NB CI [+0.0086, +0.0402]`, `NB p = 0.00404`).
- **`F-BIGRAM` vs `F-GSTAT` among code-only baselines (`E3b vs E3`, auxiliary `PR-AUC`):** `ΔPR-AUC = +0.3013` (`95% NB CI [+0.2377, +0.3649]`).
- **Secondary `F1` comparisons vs `E1`:** `E4b vs E1` achieves `ΔF1 = +0.0145` (`95% NB CI [-0.0055, +0.0345]`, `Wilcoxon p = 0.00063`); `E4d vs E1` achieves `ΔF1 = +0.0149` (`95% NB CI [-0.0101, +0.0398]`, `Wilcoxon p = 0.00226`).

---

## 4. Sensitivity Analyses (`S0`–`S4`) & Feature Extraction Cost

### 4.1 Sensitivity Summary (`results/sensitivity_summary.csv`)

| Study | Variant | Reference | Paired Splits | Variant `PR-AUC` | Ref `PR-AUC` | `ΔPR-AUC` | Variant `F1` | `ΔF1` | `NB p` (`PR-AUC`) | Interpretation |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `S0_clone_leakage_control` | `E1_S0_random_5x5` | `E1` | `False` | `0.9251 ± 0.0110` | `0.8767` | `+0.0484` | `0.8679` | `+0.0561` | unpaired | Random vs `group_near` under identical 5×5 nested protocol (observed random-to-near difference; same corpus, different folds) |
| `S0_exact_clone_control` | `E1_S0_random_5x5` | `E1_S1_group_exact` | `False` | `0.9251 ± 0.0110` | `0.9051` | `+0.0201` | `0.8679` | `+0.0300` | unpaired | Random vs `group_exact` under identical 5×5 nested protocol (observed random-to-exact difference) |
| `S1_split_granularity` | `E1_S1_group_exact` | `E1` | `False` | `0.9051 ± 0.0197` | `0.8767` | `+0.0283` | `0.8379` | `+0.0261` | unpaired | Observed exact-to-near difference (`+0.0283`); different fold partitions |
| `S1_split_granularity` | `E4c_S1_group_exact` | `E4c` | `False` | `0.9104 ± 0.0193` | `0.8842` | `+0.0261` | `0.8449` | `+0.0305` | unpaired | Identical near-clone inflation pattern (`+0.0261`) |
| `S2_cbor_metadata` | `E1_S2_cbor_stripped` | `E1` | `True` | `0.8792 ± 0.0258` | `0.8767` | `+0.0024` | `0.8096` | `-0.0022` | `0.5360` | 76 opcodes recomputed from stripped bytecode match raw CSV baseline |
| `S2_cbor_metadata` | `E4c_S2_raw_cbor` | `E4c` | `True` | `0.8811 ± 0.0251` | `0.8842` | `-0.0032` | `0.8180` | `+0.0036` | `0.5414` | `F-GSEM` on raw vs stripped bytecode shows negligible difference |
| `S2_cbor_metadata` | `E4c_S2_cbor_stripped` | `E4c` | `True` | `0.8851 ± 0.0266` | `0.8842` | `+0.0009` | `0.8189` | `+0.0045` | `0.8375` | Full CBOR-stripped pipeline preserves `E4c` performance |
| `S3_temporal_holdout` | `E1_S3_temporal` | `E1` | `False` | `0.8451 [0.8170, 0.8745]` | `0.8767` | `-0.0317` | `0.5723` | `-0.2395` | `unpaired` | Registered 80/20 temporal holdout (`cutoff=5,025,677`, `n_test=1,490`, `29.73%` Ponzi; `near_isolated=0.8334`) |
| `S3_temporal_holdout` | `E4c_S3_temporal` | `E4c` | `False` | `0.8646 [0.8366, 0.8930]` | `0.8842` | `-0.0197` | `0.4610` | `-0.3534` | `unpaired` | Registered 80/20 temporal holdout (`cutoff=5,025,677`, `n_test=1,490`, `29.73%` Ponzi; `near_isolated=0.8536`) |
| `S3_temporal_holdout` | `E4b_S3_temporal` | `E4b` | `False` | `0.8655 [0.8405, 0.8903]` | `0.8995` | `-0.0339` | `0.5633` | `-0.2630` | `unpaired` | Appendix temporal holdout (`cutoff=5,025,677`, `n_test=1,490`, `29.73%` Ponzi; `near_isolated=0.8569`) |
| `S4_mnemonic_norm` | `E4b_S4_raw_opcodes` | `E4b` | `True` | `0.8969 ± 0.0217` | `0.8995` | `-0.0025` | `0.8226` | `-0.0037` | `0.5906` | Normalized opcodes slightly outperform raw (`+0.0025`, n.s.) |
| `S4_mnemonic_norm` | `E4c_S4_raw_opcodes` | `E4c` | `True` | `0.8843 ± 0.0247` | `0.8842` | `+0.0000` | `0.8216` | `+0.0072` | `0.9920` | Opcode PageRank in `F-GSEM` is insensitive to family normalization |

#### 4.1.1 `S3` Temporal Holdout & Cross-Time Clone Diagnostics (`results/S3_temporal_holdout.csv`)

Using deployment `block_number` (`7,446/7,446 = 100.0%` coverage via Etherscan API V2; `100/100` Mainnet RPC cross-check match), `splits/S_code_temporal_holdout.json` splits chronologically at `cutoff_block = 5,025,677` (`n_train = 5,956` [`437` Ponzi, `7.34%`, blocks `49,880`–`5,025,640`]; `n_test = 1,490` [`443` Ponzi, `29.73%`, blocks `5,025,677`–`10,311,201`]). In the test window, `242/1,490` contracts (`40` Ponzi) share `group_near` with pre-cutoff training contracts; excluding them defines the `temporal_near_isolated` subset (`n_test = 1,248`, `403` Ponzi, `32.29%`). Each model uses 30 inner Optuna TPE trials over 3-fold `StratifiedGroupKFold(groups=group_near)` inside `train`, inner OOF `tau*`, and 1,000-resample stratified bootstrap 95% CIs (`seed = 42`):

| Experiment | Subset | `n_test` (`pos`, rate) | `PR-AUC` [95% Boot CI] | `F1` [95% Boot CI] | `P` | `R` | `ROC-AUC` | `R@P>=0.9` |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `E1_S3_temporal` | `temporal_full` | `1,490` (`443`, `29.73%`) | `0.8451 [0.8170, 0.8745]` | `0.5723 [0.5265, 0.6166]` | `0.9200` | `0.4153` | `0.9222` | `0.5418` |
| `E1_S3_temporal_near_isolated` | `near_isolated` | `1,248` (`403`, `32.29%`) | `0.8334 [0.7996, 0.8676]` | `0.5333 [0.4790, 0.5822]` | `0.9102` | `0.3772` | `0.9127` | `0.5012` |
| `E4c_S3_temporal` | `temporal_full` | `1,490` (`443`, `29.73%`) | `0.8646 [0.8366, 0.8930]` | `0.4610 [0.4133, 0.5066]` | `0.9252` | `0.3070` | `0.9361` | `0.5982` |
| `E4c_S3_temporal_near_isolated` | `near_isolated` | `1,248` (`403`, `32.29%`) | `0.8536 [0.8202, 0.8868]` | `0.4023 [0.3473, 0.4578]` | `0.9123` | `0.2581` | `0.9287` | `0.5385` |
| `E4b_S3_temporal` *(appendix)* | `temporal_full` | `1,490` (`443`, `29.73%`) | `0.8655 [0.8405, 0.8903]` | `0.5633 [0.5186, 0.6074]` | `0.9418` | `0.4018` | `0.9328` | `0.5169` |
| `E4b_S3_temporal_near_isolated` | `near_isolated` | `1,248` (`403`, `32.29%`) | `0.8569 [0.8315, 0.8821]` | `0.5224 [0.4664, 0.5704]` | `0.9359` | `0.3623` | `0.9189` | `0.4516` |

*Prior-shift & threshold calibration note:* X-SPIDE's chronological sampling produces a steep class-prevalence shift from `7.34%` Ponzi in pre-cutoff training (`2015`–early `2018`; `2017` is `2.15%` Ponzi) to `29.73%` in the post-cutoff test window (`2018`–`2020`, reaching `80.85%` in `2020`). Consequently, inner-OOF thresholds fitted on the low-prevalence training regime (`tau* = 0.1377` for `E1`, `0.2543` for `E4c`, `0.0993` for `E4b`) behave conservatively on test—preserving high precision (`0.920`–`0.942`) while sharply reducing recall (`0.307`–`0.415`) and F1 (`0.461`–`0.572`). Because the `2.5x` higher test base rate (`0.2973` vs `0.1182`) mechanically lifts raw PR-AUC, temporal degradation should be read alongside `ROC-AUC` (`0.9631 -> 0.9222` on `E1`) and `Recall@P>=0.9` (`0.7141 -> 0.5418`).

### 4.2 Feature Extraction Latency & Risk `R4` Audit (`results/feature_extraction_cost.csv`)

Measured on `12th Gen Intel(R) Core(TM) i5-12450H` (12 logical threads, `15.63 GB` RAM, Python `3.12.13`) across all `7,446` `S_code` contracts (`0` extraction failures / `0.0%` error rate across all stages):

| Stage | Contracts | Errors | Median (ms) | Mean (ms) | p95 (ms) | Max (ms) | Total (s) | Notes |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `disasm` | 7,446 | 0 | `3.305` | `4.951` | `11.999` | `91.241` | `36.87` | `truncated_push_contracts=554`, `invalid_opcode_contracts=1163` |
| `bigram` | 7,446 | 0 | `3.073` | `3.755` | `9.224` | `55.287` | `27.96` | Sparse normalized + raw relative frequencies |
| `gstat` | 7,446 | 0 | `1.618` | `2.143` | `4.761` | `54.092` | `15.96` | 16 transition-graph descriptors |
| `gsem` | 7,446 | 0 | `5.587` | `7.305` | `15.984` | `111.492` | `54.39` | 15 CFG descriptors ($M_C = |E_C|-|V_C|+2P$); `unresolved_jump_ratio > 0.50`: `526/7,446 (7.06%)` |
| `end_to_end` | 7,446 | 0 | **`13.885`** | `18.391` | `50.839` | `150.736` | `136.94` | Complete single-pass bytecode pipeline |

`gsem` jump resolution statistics across all `7,446` contracts give `unresolved_jump_ratio` median `0.1918` and mean `0.2498`, with only `7.06%` (`526/7,446`) exceeding `0.50`. Therefore, **Risk `R4`** (triggered if median `> 0.50` in `> 30%` of contracts) is **not triggered**.

---

## 5. Conditional External Cross-Dataset Sanity Check (`E6`, Risk `R6`)

As documented in `doc/reports/data_audit.md` and `results/data_audit_summary.json`, PonziGuard overlap deduplication against X-SPIDE `S_code` (via `code_hash` and `group_near` Jaccard similarity) leaves **`10` unique non-overlapping Ponzi hashes** and **`97` unique non-overlapping Non-Ponzi hashes** (`n_test = 107`). Because `10 < 30` Ponzi contracts, **Risk `R6`** is triggered (`R6_SANITY_CHECK_ONLY (<30 non-overlapping Ponzi contracts)`): `E6` is restricted strictly to an exploratory sanity check with 1,000-resample stratified bootstrap 95% CIs rather than a formal external generalization claim.

The `E6` code-only model (`291` features: `76` X-SPIDE opcodes + `200` `F-BIGRAM` + `15` `F-GSEM`) was tuned on all `7,446` X-SPIDE `S_code` contracts (`inner_cv_pr_auc = 0.8946`, `tau* = 0.2523`, `train_time = 356.4s`) and evaluated once on the `107` disjoint PonziGuard contracts (`results/E6_sanity_check.csv`, `results/E6_predictions.csv`):

| Metric | Point Estimate | 95% Bootstrap CI (`n_resamples = 1,000`) | Bootstrap Std |
|---|---:|---|---:|
| `PR-AUC` | `0.6169` | `[0.3497, 0.8784]` | `0.1350` |
| `ROC-AUC` | `0.7804` | `[0.5701, 0.9434]` | `0.0916` |
| `F1` | `0.5882` | `[0.2857, 0.8240]` | `0.1404` |
| `Precision` | `0.7143` | `[0.4163, 1.0000]` | `0.1726` |
| `Recall` | `0.5000` | `[0.2000, 0.8000]` | `0.1590` |
| `Accuracy` | `0.9346` | `[0.8972, 0.9720]` | `0.0209` |

- **Confusion Matrix (`TP=5, FP=2, TN=95, FN=5`):**
  - **True Positives (5/10):** `FastRealisticPyramid` (`0.999966`), `test` (`0.999929`), `NiceGuyTax` (`0.999916`), `TheGame` (`0.999044`), `Coinflip` (`0.964782`).
  - **False Negatives (5/10):** `Etheramid2` (`0.176043`, below `tau* = 0.2523`), `A_Free_Ether_A_Day` (`2.87e-4`), `Free_Ether_A_Day_Funds_Return` (`9.6e-5`), `Best_Bank_with_Interest` (`9.5e-5`), `Bank_With_Interest` (`1.0e-5`) — fixed-interest / time-locked payout schemes assigned sub-`1e-3` probabilities plus one borderline pyramid variant.
  - **False Positives (2/97):** `Ethconomy` (`0.983419`) and `CashBackMoney` (`0.875122`), while `95/97` (`97.9%`) Non-Ponzi contracts are correctly rejected.

---

## 6. Out-of-Fold SHAP Explainability & `F-GSEM` Sanity Check (`Seed=42`, `n=7,446`)

Using LightGBM `TreeExplainer` over held-out test folds for seed `42` (`E1` vs `E4c`), global and `F-GSEM`-specific feature contributions are summarized in `results/xai_gsem_summary.json` and the figures below.

| `E1` Global SHAP Summary | `E4c` Global SHAP Summary |
|---|---|
| ![SHAP beeswarm E1](../../figures/shap_beeswarm_E1.png) | ![SHAP beeswarm E4c](../../figures/shap_beeswarm_E4c.png) |

![F-GSEM global SHAP importance and directional sanity check in E4c](../../figures/shap_gsem_importance.png)

### `F-GSEM` Ranking and `has_loop_with_call` Directional Sanity Check (`results/xai_gsem_summary.json`)

| Rank | `F-GSEM` Feature | Mean `|SHAP|` | Spearman `ρ(val, SHAP)` | Fraction (`val > 0`) | Mean SHAP (`val > 0`) | Mean SHAP (`val <= 0`) |
|---:|---|---:|---:|---:|---:|---:|
| 1 | `call_block_ratio` | `0.2796` | `+0.848` | `85.39%` | `+0.1198` | `-0.5514` |
| 2 | `n_loops_with_call` | `0.2205` | `+0.515` | `9.84%` | **`+1.1058`** | `-0.1239` |
| 3 | `unresolved_jump_ratio` | `0.1582` | `-0.844` | `99.50%` | `-0.0078` | `+0.3976` |
| 4 | `n_blocks_with_call` | `0.1493` | `+0.470` | `85.39%` | `+0.0336` | `-0.1930` |
| 5 | `pagerank_SSTORE` | `0.1167` | `+0.788` | `95.42%` | `+0.0183` | `-0.3049` |
| 6 | `pagerank_CALL` | `0.1019` | `+0.498` | `85.39%` | `+0.0289` | `-0.1534` |
| 7 | **`has_loop_with_call`** | `0.0769` | `+0.509` | `9.84%` | **`+0.3906`** | **`-0.0424`** |
| 8 | `cyclomatic` ($M_C = |E_C|-|V_C|+2P$) | `0.0653` | `-0.238` | `100.00%` | `+0.0009` | `—` *(0 non-positive)* |

- **`has_loop_with_call` directional sanity check:** Even though binary `has_loop_with_call = 1` (and `n_loops_with_call > 0`) occurs in only `9.84%` of contracts, its conditional SHAP push toward Ponzi is positive (`+0.3906` vs `-0.0424` for `has_loop_with_call`, and `+1.1058` vs `-0.1239` for `n_loops_with_call`, `Spearman ρ = +0.515`). Note that `has_loop_with_call` is strictly a static structural heuristic indicating a `CALL` opcode inside a strongly connected component (SCC), not semantic proof of an investor payout loop. `call_block_ratio` (`mean |SHAP| = 0.2796`) remains the top `F-GSEM` feature, showing that `F-GSEM` structural signals are utilized by LightGBM yet do not provide additional `PR-AUC` gain beyond 200 sequential opcode bigrams (`E4b`/`E4d`).
- **Direction of `unresolved_jump_ratio` (`ρ = -0.844`) & Multi-Component `cyclomatic` ($M_C = |E_C| - |V_C| + 2P$):** The `cyclomatic` feature uses the graph-theoretically exact multi-component McCabe definition $M_C = |E_C| - |V_C| + 2P$ where $P \ge 1$ counts weakly connected CFG components (`min = 1.0`, `median = 40.0`, `max = 547.0`, `0 / 7,446` negative values, `frac_gt0 = 100%`). Higher `unresolved_jump_ratio` values push predictions *away* from Ponzi in `E4c` (`ρ = -0.844`), reflecting complex dispatcher/library/proxy contracts vs simpler legacy Ponzi schemes. Note that SHAP attributions describe how `E4c` weights these features rather than proving why `F-GSEM` trails `F-BIGRAM`; the primary structural difference is that `F-GSEM` compresses the graph into 15 coarse scalar summaries whereas `F-BIGRAM` preserves 200 fine-grained local opcode transitions.

---

## 7. Qualitative Error Analysis (`Seed=42`: `99` FP, `202` FN; Audited `12` FP + `12` FN Cases)

On `seed = 42` (`E4c` OOF confusion matrix: `TP=678, FP=99, FN=202, TN=6,467`), **13/99 FPs (13.1%)** and **38/202 FNs (18.8%)** fall inside the `24` mixed-label `group_near` clone clusters identified in the data audit (`doc/reports/data_audit.md`). We exported and disassembled all `24` extreme error cases in `results/error_analysis_cases.csv` (`12 FP` + `12 FN`) and inspected the canonical `TP` / `FP` / `FN` SHAP waterfalls and CFGs (`figures/shap_waterfall_*.png`, `figures/cfg_*.png`).

| Canonical TP (`0x0b230b0710...`, `p=1.000`) | Canonical FP (`0xdd39457768...`, `p=0.990`) | Canonical FN (`0x4e1833a4a6...`, `p=0.000`) |
|---|---|---|
| ![SHAP waterfall TP](../../figures/shap_waterfall_tp.png) | ![SHAP waterfall FP](../../figures/shap_waterfall_fp.png) | ![SHAP waterfall FN](../../figures/shap_waterfall_fn.png) |
| ![CFG TP](../../figures/cfg_tp.png) | ![CFG FP](../../figures/cfg_fp.png) | ![CFG FN](../../figures/cfg_fn.png) |

### 7.1 Taxonomy of Audited False Positives (`12` high-confidence cases, `y=0`)

1. **`acct_tx_asymmetry_mimicking_ponzi` (`6/12`):** `xspide_03270` (`0.9990`), `xspide_06258` (`0.9973`), `xspide_01765` (`0.9951`), `xspide_07388` (`0.9934`), `xspide_07193` (`0.9878`), `xspide_04479` (`0.9842`). All six have `n_loops_with_call = 0`, yet `SLOAD`, `MUL`, `CALLDATALOAD`, and `RETURNDATASIZE`/account transaction ratios push log-odds sharply positive.
2. **`benign_contract_with_payout_loop_motif` (`3/12`):** `xspide_02699` (`0x05af7259...`, `y_proba=0.9998`, `M_C=66`, `n_loops_with_call=1`), `xspide_01691` (`0xa623bca1...`, `0.9997`, `M_C=40`, `n_loops_with_call=3`), and canonical `xspide_06872` (`0xdd394577...`, `0.9903`, `M_C=16`, `n_loops_with_call=1`, `cfg_fp.png`). Disassembly and CFG recovery confirm authentic `CALL` inside SCC loops alongside elevated `SLOAD`, `MUL`, and Byzantium `RETURNDATASIZE`/`RETURNDATACOPY`, reflecting benign batch-distribution, refund, or token/dividend contracts whose control-flow topology mimics a pyramid payout loop.
3. **`mixed_label_near_clone_cluster` (`2/12`):** `xspide_01899` (`0.9996`, `near_01953`, `tx_in=35, tx_out=0, paid_one=0.0`) shares exact bytecode with labeled Ponzi `xspide_02246` (`label=1`) and near-clone `xspide_05297` (`label=1`), while `xspide_04698` (`0.9837`) similarly belongs to a mixed-label near-clone family.
4. **`high_unresolved_dynamic_jumps` (`1/12`):** `xspide_04740` (`0x70e2475b...`, `0.9921`, `27` blocks, `26` edges, $P=4$, $M_C=7$) has `unresolved_jump_ratio = 0.5714` (generating `-0.330` SHAP from `F-GSEM`), yet `SLOAD (+2.235)`, `AND (+1.344)`, and `MUL (+1.044)` dominate the prediction. *(More broadly across `S_code`, heavy dispatch routers such as `xspide_07259` `0xf302...6538` reach `r_unres = 0.9290` with `544` blocks, `301` edges, $P=250$, and $M_C=257$.)*

### 7.2 Taxonomy of Audited False Negatives (`12` lowest-probability cases, `y=1`)

1. **`atypical_ponzi_without_static_call_loop` (`9/12`):** `xspide_04097` (canonical `cfg_fn.png`, `0x4e18...fd06`, `p=5.46e-6`), `xspide_03775` (`7.0e-6`), `xspide_04028` (`1.3e-5`), `xspide_05023` (`1.5e-5`), `xspide_07415` (`3.9e-5`), `xspide_03739` (`4.6e-5`), `xspide_07419` (`5.7e-5`), `xspide_04235` (`7.5e-5`), `xspide_03510` (`1.09e-4`). **All 9 have `n_loops_with_call = 0, has_loop_with_call = 0`**; because queue-based, single-payout-per-deposit, or time-locked HYIP schemes pay out one address per transaction rather than iterating over an array in a loop, no intra-CFG `CALL` cycle appears, and high `ISZERO` / `SUB` / `AND` frequencies pull SHAP negative.
2. **`mixed_label_near_clone_cluster` (`2/12`):** `xspide_04342` (`8.6e-5`, `near_00207`, `label=1` vs clone `xspide_06255` `label=0`) and `xspide_07213` (`8.8e-5`, `near_01781`). These clusters identify cases for independent label auditing. Jaccard measures opcode-shingle sets, not a percentage of opcode/bytecode edits, and connected components may join pairs transitively. Label errors and deployment-specific behavior are possible explanations; the current audit does not determine which applies.
3. **`low_activity_or_early_ponzi_tx_signal` (`1/12`):** `xspide_01764` (`5.9e-5`, `0xaced90c4...`, `n_loops_with_call = 0`, sparse transaction history).

---

## 8. Synthesis for RQ2 & Application Implications

1. **Code-only representation (`E3b`):** Normalized opcode bigram frequencies (top-200 fit strictly inside training folds) constitute the strongest single static addition explored (`PR-AUC = 0.9013`, surpassing even the 99-feature mixed code + account X-SPIDE baseline `0.8767`), using code-only inputs. Performance on a separately sampled day-0/pre-deployment population has not been evaluated.
2. **Role of CFG structural features (`F-GSEM`):** While 15-dimensional static CFG descriptors strongly improve low-dimensional structural detection (`E3c = 0.7832` vs `E3 = 0.6000`) and exhibit clear domain-consistent SHAP behavior (`call_block_ratio`, `n_loops_with_call`, `has_loop_with_call`), simple loop-free queue/single-payout Ponzi schemes (`9/12` sampled FNs) and loop-bearing benign distributors (`3/12` sampled FPs) limit pure topological gains over dense opcode bigrams. CFG complexity uses the multi-component McCabe formula $M_C = |E_C|-|V_C|+2P$.
3. **Dataset integrity:** Under an identical 5×5 nested protocol, random scores exceed near-grouped scores by `+0.0484` `PR-AUC` (`+0.0201` random-to-exact + `+0.0283` exact-to-near; descriptive differences), and mixed-label exact/near-clone groups contain nearly a fifth (`18.8%`) of seed-42 false negatives.

---

## 9. Post-Hoc Multi-Family Robustness Audit (`XGBoost`, `Random Forest`, `Tabular MLP`; `MBL-02`–`MBL-04`)

To test whether the RQ2 advantage of `F-BIGRAM` (`E4b`) over `F-GSEM` (`E4c`) holds beyond leaf-wise LightGBM—and to justify keeping LightGBM in the production evidence registry—we ran `E1_S0_random_5x5`, `E1`, `E4b`, and `E4c` on the exact 25 frozen splits with identical 30-trial Optuna TPE budgets across `XGBoost` (depth-wise `hist`), `Random Forest` (parallel bagging), and `Tabular MLP` (with in-fold `ClippedYeoJohnsonScaler`, `[-10, 10]` clipping). The LightGBM reference values are in `results/model_comparison.csv`; corrected tests are in `results/stat_tests.csv`.

### 9.1 Full 4-Family × 4-Configuration Comparison (`results/multi_baseline_comparison.csv`)

| Model Family | Config | `n_features` | `PR-AUC` | `Δ vs Family E1` | `F1` | `ROC-AUC` | `Recall@P>=0.9` | Mean Time (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **LightGBM** | `E1_S0_random_5x5` | 99 | `0.9251 ± 0.0110` | `+0.0484` | `0.8679` | `0.9785` | `0.8393` | `203.3` |
| **LightGBM** | `E1` | 99 | `0.8767 ± 0.0254` | `0.0000` | `0.8118` | `0.9631` | `0.7141` | `167.6` |
| **LightGBM** | `E4b` (`+F-BIGRAM`) | 299 | **`0.8995 ± 0.0212`** | `+0.0227` | **`0.8263`** | **`0.9738`** | **`0.7548`** | `856.5` |
| **LightGBM** | `E4c` (`+F-GSEM`) | 114 | `0.8842 ± 0.0237` | `+0.0075` | `0.8144` | `0.9657` | `0.7370` | `147.8` |
| **XGBoost** | `E1_S0_random_5x5` | 99 | `0.9229 ± 0.0108` | `+0.0485` | `0.8650` | `0.9779` | `0.8361` | `243.3` |
| **XGBoost** | `E1` | 99 | `0.8744 ± 0.0258` | `0.0000` | `0.8074` | `0.9639` | `0.7045` | `155.9` |
| **XGBoost** | `E4b` (`+F-BIGRAM`) | 299 | `0.8981 ± 0.0181` | `+0.0237` | `0.8224` | `0.9730` | `0.7505` | `699.7` |
| **XGBoost** | `E4c` (`+F-GSEM`) | 114 | `0.8766 ± 0.0264` | `+0.0021` | `0.8063` | `0.9636` | `0.7261` | `324.0` |
| **Random Forest** | `E1_S0_random_5x5` | 99 | `0.9190 ± 0.0119` | `+0.0559` | `0.8518` | `0.9775` | `0.8061` | `402.4` |
| **Random Forest** | `E1` | 99 | `0.8631 ± 0.0310` | `0.0000` | `0.7937` | `0.9604` | `0.6689` | `596.6` |
| **Random Forest** | `E4b` (`+F-BIGRAM`) | 299 | `0.8892 ± 0.0242` | `+0.0261` | `0.8166` | `0.9710` | `0.7123` | `2201.7` |
| **Random Forest** | `E4c` (`+F-GSEM`) | 114 | `0.8701 ± 0.0274` | `+0.0070` | `0.7928` | `0.9626` | `0.6950` | `757.6` |
| **Tabular MLP** | `E1_S0_random_5x5` | 99 | `0.8829 ± 0.0131` | `+0.0436` | `0.8169` | `0.9664` | `0.7089` | `483.0` |
| **Tabular MLP** | `E1` | 99 | `0.8393 ± 0.0318` | `0.0000` | `0.7723` | `0.9522` | `0.6184` | `429.3` |
| **Tabular MLP** | `E4b` (`+F-BIGRAM`) | 299 | `0.8724 ± 0.0278` | `+0.0331` | `0.7985` | `0.9673` | `0.6773` | `290.4` |
| **Tabular MLP** | `E4c` (`+F-GSEM`) | 114 | `0.8462 ± 0.0272` | `+0.0069` | `0.7789` | `0.9492` | `0.6609` | `500.7` |

![Multi-family RQ1 clone leakage and RQ2 structural ablations](../../figures/multi_baseline_rq1_rq2.png)

### 9.2 Within-Family RQ2 & Cross-Family Detector Selection Tests (`results/multi_baseline_stat_tests.csv`)

1. **Group A — Within-Family Structural Ablation (`PR-AUC`, $df = 24$, $\text{MDE} = 0.02$):**
   - **`E4b vs E1` (`+F-BIGRAM`):** All three new families clear MDE with strictly positive 95% NB CIs and achieve **Confirmed Improvement** under within-family Holm ($m=3$): `XGBoost` `+0.0237` (`[+0.0056, +0.0418]`, $p_{\text{Holm}, m=3}=0.0376$, $p_{\text{Holm}, m=9}=0.0871$), `Random Forest` `+0.0261` (`[+0.0112, +0.0409]`, $p_{\text{Holm}, m=3}=0.0040$, $p_{\text{Holm}, m=9}=0.0120$), and `Tabular MLP` `+0.0331` (`[+0.0092, +0.0569]`, $p_{\text{Holm}, m=3}=0.0259$, $p_{\text{Holm}, m=9}=0.0691$).
   - **`E4c vs E1` (`+F-GSEM`):** All three families show **No Significant Difference** (`XGBoost` `+0.0021`, `Random Forest` `+0.0070`, `Tabular MLP` `+0.0069`; all 95% NB CIs span zero, $p_{\text{Holm}, m=3} \ge 0.267$), refuting the hypothesis that `F-GSEM` failed MDE only because of LightGBM's leaf-wise splitting.
   - **`E4c vs E4b`:** `F-GSEM` trails `F-BIGRAM` across every family (`-0.0215` XGB, `-0.0191` RF, `-0.0262` MLP; all 95% NB CIs strictly `< 0`).
2. **Group B — Cross-Family Comparison vs. LightGBM (`PR-AUC`, Holm $m = 6$):**
   - **`XGBoost` vs. `LightGBM`:** Statistically indistinguishable on both `E1` (`-0.0023`, $p_{\text{Holm}}=1.0000$) and `E4b` (`-0.0014`, $p_{\text{Holm}}=1.0000$, `Recall@P>=0.9` `0.7505` vs. `0.7548`).
   - **`Random Forest` vs. `LightGBM`:** Numerically lower on `E1` (`-0.0136`, $p_{\text{Holm}}=0.5674$) and `E4b` (`-0.0102`, $p_{\text{Holm}}=0.5674$, `Recall@P>=0.9` `0.7123`), while requiring `3.56x` (`E1`) and `2.57x` (`E4b`) more training time.
   - **`Tabular MLP` vs. `LightGBM`:** Significantly lower on both `E1` (`-0.0374`, $p_{\text{Holm}}=0.0014$, `Recall@P>=0.9` `0.6184`) and `E4b` (`-0.0271`, $p_{\text{Holm}}=0.0235$, `Recall@P>=0.9` `0.6773`).

### 9.3 Cross-Model TreeSHAP Agreement (`seed=42, fold=0`, `results/multi_baseline_shap_agreement.json`)

- **Global & Structural Attribution Rank Correlation:**
  - On `E4b` (`299` features / `200` `F-BIGRAM`): `xgb` vs. `lgbm` achieves Spearman $\rho = 0.7861$ (`8/10` Top-10 overlap overall; $\rho = 0.6959$, `6/10` Top-10 and `12/20` Top-20 within `F-BIGRAM`), and `rf` vs. `lgbm` achieves $\rho = 0.6564$ (`5/10` overall; $\rho = 0.5307$, `6/10` Top-10 and `11/20` Top-20 within `F-BIGRAM`).
  - On `E4c` (`114` features / `15` `F-GSEM`): `xgb` vs. `lgbm` achieves $\rho = 0.9301$ (`6/10` Top-10, `18/20` Top-20 overall; $\rho = 0.8847$, **`10/10` Top-10 overlap** within `F-GSEM`), and `rf` vs. `lgbm` achieves $\rho = 0.7860$ (`15/20` Top-20 overall; $\rho = 0.7607$, **`9/10` Top-10 overlap** within `F-GSEM`).
- **Track B Anchor Feature Consistency:** In `E4c`, `call_block_ratio` (overall ranks `8/12/17`, `F-GSEM` ranks `1/2/4` for `lgbm`/`xgb`/`rf`), `n_loops_with_call` (`F-GSEM` ranks `3/1/3`), `n_blocks_with_call` (`2/3/5`), and `unresolved_jump_ratio` (`5/5/7`, consistently negative $\rho \in [-0.899, -0.831]$) maintain identical directional signs across all three tree families, as does `DUP|REVERT` in `E4b`.
