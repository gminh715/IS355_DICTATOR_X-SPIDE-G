# Kế Hoạch Triển Khai Bổ Sung 3 Mô Hình Baseline Đa Họ Thuật Toán (Multi-Family Baselines)

**Dự án:** X-SPIDE-G (`IS355_DICTATOR_X-SPIDE-G`)  
**Baseline hiện tại:** LightGBM `v1.1` (25 frozen splits `5×5` Nested CV, 30 Optuna TPE trials, inner OOF $\tau^*$)  
**3 Baseline bổ sung:**
1. **`XGBoost`** (*Depth-wise Regularized GBDT* — đối chiếu chuẩn Chen et al., WWW 2018)
2. **`Random Forest`** (*Parallel Bagging Ensemble* — đối chiếu chuẩn Bartoletti et al., FGCS 2020)
3. **`Regularized Tabular MLP`** (*Non-Tree Smooth Neural Baseline* + biến đổi `Yeo-Johnson` & `StandardScaler` đóng gói nội bộ từng fold)

---

## 1. Nguyên Tắc Thiết Kế & Kiến Trúc Tổng Thể

> [!IMPORTANT]
> **Bảo toàn tính nguyên vẹn của giao thức đăng ký trước ([preregistration.md](file:///c:/Users/minhg/Desktop/Blockchain/docs/preregistration.md)):** Toàn bộ kết quả gốc của LightGBM (`results/E1_folds.csv`..`E4d_folds.csv`) và họ 8 phép kiểm định Holm–Bonferroni trong [stat_tests.csv](file:///c:/Users/minhg/Desktop/Blockchain/results/stat_tests.csv) được **giữ nguyên 100%**. Các kết quả đa mô hình mới được lưu tách biệt tại `results/baselines/` và gắn nhãn minh bạch là *Post-Hoc Multi-Family Robustness Audit* để không làm loãng mức ý nghĩa thống kê đã đăng ký trước.

```mermaid
flowchart LR
    P1["Phase 1: Môi trường & Model Registry (baselines.py)"] --> P2["Phase 2: Thực nghiệm RQ1 Đa Mô hình (E1_S0 vs E1)"]
    P2 --> P3["Phase 3: Thực nghiệm RQ2 (E4b, E4c) & Kiểm định NB/Holm"]
    P3 --> P4["Phase 4: Biểu đồ Đa Baseline & Đối chiếu XAI"]
    P4 --> P5["Phase 5: Đồng bộ Traceability, Reports & IEEE Paper (<=10 tr)"]
```

### Ma trận thực nghiệm tinh gọn (Parity 100% trên 25 Frozen Splits)
Thay vì chạy dàn trải cả 17 cấu hình nhạy cảm cho từng mô hình, kế hoạch tập trung vào **4 cấu hình cốt lõi × 3 mô hình mới = 12 lượt chạy 25-fold** (`12 × 2,250 = 27,000` lượt fit nội bộ), giải quyết trọn vẹn cả hai câu hỏi nghiên cứu ML:

| Cấu hình | Bộ đặc trưng (Chiều) | Split đóng băng (`splits/`) | Mục tiêu kiểm chứng khoa học |
|---|---|---|---|
| **`E1_S0_random_5x5`** | 99 X-SPIDE baseline (`99`) | `S_code_random` (25 folds) | Đo hiệu năng chia ngẫu nhiên dưới cùng giao thức Nested Optuna + $\tau^*$ |
| **`E1`** | 99 X-SPIDE baseline (`99`) | `S_code_group_near` (25 folds) | Định lượng **rò rỉ clone thuần túy ($\Delta_{\text{leak}} = \text{E1} - \text{E1\_S0}$) cho RQ1** trên từng họ mô hình |
| **`E4b`** | `99 + F-BIGRAM` top-200 in-fold (`299`) | `S_code_group_near` (25 folds) | Kiểm chứng lợi thế của **bigram cục bộ (`RQ2`)** có duy trì trên Bagging, Depth-wise GBDT và mạng nơ-ron hay không |
| **`E4c`** | `99 + F-GSEM` đa thành phần (`114`) | `S_code_group_near` (25 folds) | Bác bỏ giả thuyết rằng `F-GSEM` dưới ngưỡng MDE (`0.02`) chỉ vì giới hạn chia trục tọa độ của cây LightGBM |

---

## 2. Chi Tiết Triển Khai Theo Từng Phase

### Phase 1: Chuẩn Bị Môi Trường, Kiểm Tra Windows App Control & Xây Dựng Model Registry

#### 1.1. Cài đặt thư viện & Cổng kiểm tra tương thích Windows App Control
- Cài đặt `xgboost` vào `.venv` và ghi nhận phiên bản cố định vào [requirements.txt](file:///c:/Users/minhg/Desktop/Blockchain/requirements.txt) & [pyproject.toml](file:///c:/Users/minhg/Desktop/Blockchain/pyproject.toml).

> [!TIP]
> **Phương án dự phòng Windows Application Control:** Trên máy hiện tại, chính sách bảo mật Windows từng chặn binary ngoài (`anvil.exe`, C-extension `_cbor2`). Ngay đầu Phase 1, chạy smoke test nạp `xgboost.XGBClassifier(tree_method="hist")`. Nếu DLL của `xgboost` bị chính sách máy chặn, hệ thống chuyển sang `HistGradientBoostingClassifier` / `GradientBoostingClassifier` (*depth-wise*) có sẵn trong binary `scikit-learn==1.9.1` đã được cấp phép của `.venv` để không làm gián đoạn pipeline.

#### 1.2. Tạo module mới `src/models/baselines.py` (Không gian Optuna 30-trial tương đương)
Thiết kế registry chuẩn hóa cho 4 định danh `{"lgbm", "xgb", "rf", "mlp"}` với cùng ngân sách **30 trials Optuna TPE** tối ưu inner-CV `PR-AUC`:

1. **`xgb` (`XGBClassifier`, `tree_method="hist"`, `eval_metric="logloss"`):**
   - Siêu tham số Optuna: `max_depth` (`3..12`), `learning_rate` (`0.01..0.2`, log), `n_estimators` (`80..350`, step `10`), `min_child_weight` (`1.0..20.0`, log), `subsample` (`0.6..1.0`), `colsample_bytree` (`0.4..1.0`), `gamma` (`1e-4..5.0`, log — phạt độ giảm loss tối thiểu khi tách nút theo chiều sâu), `reg_alpha` (`1e-4..5.0`, log), `reg_lambda` (`1e-4..10.0`, log), `imbalance_mode` (`none` hoặc `scale_pos_weight` `1.5..9.0`).
2. **`rf` (`RandomForestClassifier`):**
   - Siêu tham số Optuna: `n_estimators` (`100..500`, step `25`), `max_depth` (`6..32` hoặc không giới hạn), `min_samples_split` (`2..30`), `min_samples_leaf` (`1..20`), `max_features` (`sqrt`, `log2`, hoặc tỷ lệ thực `0.15..0.55`), `max_samples` (`0.6..1.0`), `criterion` (`gini`, `log_loss`), `imbalance_mode` (`none`, `balanced`, `balanced_subsample`).
3. **`mlp` (`ClippedYeoJohnsonScaler` + `ImbalanceAwareMLPClassifier`):**
   - **`ClippedYeoJohnsonScaler` (Transformer chống rò rỉ & chống nổ gradient):** Bọc `PowerTransformer(method="yeo-johnson", standardize=True)` fit **độc lập trên từng lát cắt train**, kết hợp `np.clip(..., -10.0, 10.0)` ở bước `.transform()` nhằm xử lý phân phối lệch đuôi cực nặng của 23 đặc trưng tài khoản (`balance`, `tx_in`, `tx_out`, `lifetime`) mà không gây tràn số trên tập validation/test. Đặt bước này vào `pipeline_pre_steps` để tận dụng sẵn bộ nhớ đệm `inner_transformed` trong [tuning.py](file:///c:/Users/minhg/Desktop/Blockchain/src/models/tuning.py#L249-L257) (chỉ cần fit biến đổi Yeo-Johnson đúng **3 lần/outer fold** thay vì `90` lần!).
   - **`ImbalanceAwareMLPClassifier`:** Bọc `MLPClassifier(early_stopping=True, validation_fraction=0.12, n_iter_no_change=12, max_iter=200)` hỗ trợ quy đổi `imbalance_mode` (`none`, `balanced`, `pos_weight` `1.5..9.0`) sang `sample_weight` bên trong `.fit(X, y)`.
   - Siêu tham số Optuna: `arch` (`(128, 64)`, `(256, 128)`, `(128, 64, 32)`, `(64, 32)`), `activation` (`relu`, `tanh`), `alpha` (`1e-5..1e-1`, log — $L_2$ regularization), `learning_rate_init` (`3e-4..1e-2`, log), `batch_size` (`64`, `128`, `256`), `imbalance_mode`.

#### 1.3. Mở rộng tương thích ngược trong [tuning.py](file:///c:/Users/minhg/Desktop/Blockchain/src/models/tuning.py)
- Thêm tham số tùy chọn `model_family: str = "lgbm"` vào `run_nested_cv_fold` và `run_25fold_experiment` (giá trị mặc định giữ nguyên 100% hành vi hiện tại của Phase 2 & Phase 4).
- Sửa nhẹ dòng đọc số chiều đặc trưng đầu vào khi `final_pipe` đi qua nhiều bước tiền xử lý để tương thích với cả 4 họ mô hình.

#### 1.4. Exit Gate Phase 1
- Tạo unit test `tests/models/test_multi_baselines.py` kiểm chứng:
  1. Không rò rỉ thống kê qua `ClippedYeoJohnsonScaler` và `TabularBigramAssembler` ([phase4_features.py](file:///c:/Users/minhg/Desktop/Blockchain/src/models/phase4_features.py#L35-L85)).
  2. Chạy thử `n_trials=2` cho cả `xgb`, `rf`, `mlp` sinh ra đúng 20 cột giống hệt `results/E1_folds.csv` và xác suất nằm trong `[0, 1]`.
  3. Toàn bộ test cũ trong `tests/models/` vượt qua 100%.

---

### Phase 2: Thực Nghiệm RQ1 Đa Mô Hình — Định Lượng Rò Rỉ Clone (`E1_S0` vs. `E1`)

#### 2.1. Nội dung thực thi
- Xây dựng script điều phối mới `src/models/run_multi_baselines.py` (hỗ trợ `--models`, `--configs`, `--max-workers`, `--skip-existing` để có thể dừng/chạy tiếp an toàn theo từng file CSV).
- Chạy `E1_S0_random_5x5` (`S_code_random`) và `E1` (`S_code_group_near`) cho 3 mô hình `xgb`, `rf`, `mlp` trên đúng 25 cặp `(seed, fold)` đóng băng trong `splits/`.

#### 2.2. Sản phẩm đầu ra
- `results/baselines/{xgb,rf,mlp}_E1_S0_random_5x5_folds.csv` (3 file × 25 dòng).
- `results/baselines/{xgb,rf,mlp}_E1_folds.csv` (3 file × 25 dòng).
- `results/multi_baseline_rq1_leakage.csv`: Bảng đối chiếu trực tiếp 4 họ mô hình (`LightGBM` nạp từ kết quả chuẩn đã có + 3 baseline mới) về `PR-AUC`, `F1`, `ROC-AUC`, `Recall@P>=0.9` và độ thổi phồng rò rỉ clone thuần túy $\Delta\text{PR-AUC}_{\text{leak}}$, kèm khoảng tin cậy 95%.

#### 2.3. Exit Gate Phase 2
- Đủ `25/25` folds hợp lệ (không `NaN`, không lỗi hội tụ) trên cả 6 file CSV; khóa `(seed, fold)` khớp tuyệt đối với [E1_folds.csv](file:///c:/Users/minhg/Desktop/Blockchain/results/E1_folds.csv).

---

### Phase 3: Thực Nghiệm RQ2 Đa Mô Hình (`E4b`, `E4c`) & Kiểm Định Thống Kê Nadeau–Bengio / Holm

#### 3.1. Nội dung thực thi
- Chạy `E4b` (`99 + F-BIGRAM`, 299 chiều) và `E4c` (`99 + F-GSEM`, 114 chiều) trên 25 folds `S_code_group_near` cho cả `xgb`, `rf`, `mlp`.
- Tái sử dụng trực tiếp bộ kiểm định chuẩn trong [tests.py](file:///c:/Users/minhg/Desktop/Blockchain/src/stats/tests.py) (`nadeau_bengio_test`, `wilcoxon_signed_rank`, `holm_bonferroni`, `classify_preregistered_outcome` với MDE $= 0.02$).

#### 3.2. Thiết kế hai nhóm kiểm định thống kê trong `results/multi_baseline_stat_tests.csv`
1. **Nhóm A — Within-Family Structural Ablation (Kiểm chứng RQ2 trong từng họ mô hình):**
   - Cho mỗi mô hình $M \in \{\text{XGBoost}, \text{Random Forest}, \text{Tabular MLP}\}$, kiểm định 3 cặp cốt lõi:
     - `M_E4b vs M_E1` (Hiệu quả bổ sung `F-BIGRAM`)
     - `M_E4c vs M_E1` (Hiệu quả bổ sung `F-GSEM`)
     - `M_E4c vs M_E4b` (Đối sánh trực tiếp CFG vô hướng vs. Bigram cục bộ)
   - Báo cáo đồng thời $p_{\text{Holm,NB}}$ hiệu chỉnh trong từng họ ($m=3$) và hiệu chỉnh gộp toàn cục ($m=9$).
2. **Nhóm B — Cross-Family Detector Selection (Lý giải việc chọn LightGBM cho pipeline on-chain):**
   - Đối chiếu từng baseline mới với `LightGBM` trên cả `E1` (`99` đặc trưng) và `E4b` (`99 + F-BIGRAM`): `{xgb, rf, mlp} vs lgbm` ($m=6$), kết hợp đối chiếu thời gian huấn luyện trung bình (`train_time_mean_s`) và mức `Recall@P>=0.9`.

#### 3.3. Sản phẩm đầu ra & Exit Gate Phase 3
- `results/baselines/{xgb,rf,mlp}_{E4b,E4c}_folds.csv` (6 file × 25 dòng).
- `results/multi_baseline_comparison.csv` (bảng 16 dòng = `4 họ mô hình × 4 cấu hình` đầy đủ tất cả chỉ số).
- `results/multi_baseline_stat_tests.csv`.
- Test kiểm tra đầu ra tự động `tests/models/test_multi_baseline_outputs.py` xác nhận toàn bộ 12 file fold CSV và 3 bảng tổng hợp nhất quán toán học 100%.

---

### Phase 4: Trực Quan Hóa Đa Baseline & Kiểm Chứng Độ Nhất Quán XAI

#### 4.1. Sinh biểu đồ chuẩn bài báo IEEE (Cập nhật [build_paper_figures.py](file:///c:/Users/minhg/Desktop/Blockchain/scripts/build_paper_figures.py))
- Tạo hình 2 panel `figures/multi_baseline_rq1_rq2.png` và bản vector `paper/figures/multi_baseline_rq1_rq2.pdf`:
  - **Panel (a):** Độ sụt giảm `PR-AUC` từ Random `5×5` (`E1_S0`) sang Near-Clone Grouped `5×5` (`E1`) nhất quán qua cả 4 họ mô hình.
  - **Panel (b):** Mức tăng $\Delta\text{PR-AUC}$ kèm khoảng tin cậy 95% Nadeau–Bengio của `E4b` (`+F-BIGRAM`) so với `E4c` (`+F-GSEM`) và đường ngưỡng MDE `+0.02` trên cả 4 họ mô hình.

#### 4.2. Kiểm chứng độ đồng thuận giải thích giữa các họ cây (`Cross-Model SHAP Agreement`)
- Bổ sung hàm kiểm tra nhẹ (~15 giây) trích xuất `TreeSHAP` của `XGBoost` và `Random Forest` trên fold mẫu `seed=42, fold=0` (cấu hình `E4b` & `E4c`), tính hệ số tương quan hạng **Spearman $\rho$** và tỷ lệ giao thoa `Top-10 features` so với `LightGBM`, lưu tại `results/multi_baseline_shap_agreement.json`.
- Kết quả này củng cố trực tiếp Track B: chứng minh các bằng chứng giải thích neo vào hợp đồng Vyper (`call_block_ratio`, `n_loops_with_call`, `DUP|REVERT`, `JUMPI|INVALID`) mang tính ổn định liên mô hình.

#### 4.3. Exit Gate Phase 4
- File ảnh `.png` (`300 DPI`) và `.pdf` vector render sạch, không tràn lề, tái tạo tự động 100% qua `scripts/build_paper_figures.py`.

---

### Phase 5: Đồng Bộ Hóa Báo Cáo, Traceability Matrix & Bài Báo IEEEtran (`<= 10` Trang)

#### 5.1. Cập nhật hệ thống truy vết & báo cáo dự án
- Cập nhật [build_phase8_traceability.py](file:///c:/Users/minhg/Desktop/Blockchain/scripts/build_phase8_traceability.py) bổ sung các mã truy vết đa mô hình (`MBL-01`..`MBL-04`) trỏ tới `results/multi_baseline_*.csv`, sau đó tái sinh [traceability_matrix.csv](file:///c:/Users/minhg/Desktop/Blockchain/results/traceability_matrix.csv) và [traceability_matrix.md](file:///c:/Users/minhg/Desktop/Blockchain/reports/traceability_matrix.md).
- Cập nhật số liệu thực tế vào:
  - [rq1_reproduction.md](file:///c:/Users/minhg/Desktop/Blockchain/reports/rq1_reproduction.md) & [rq2_results.md](file:///c:/Users/minhg/Desktop/Blockchain/reports/rq2_results.md)
  - [final_report.md](file:///c:/Users/minhg/Desktop/Blockchain/reports/final_report.md) & [README.md](file:///c:/Users/minhg/Desktop/Blockchain/README.md)
  - [defense_qa.md](file:///c:/Users/minhg/Desktop/Blockchain/reports/defense_qa.md) (bổ sung câu hỏi hội đồng về tính tổng quát qua nhiều họ mô hình & lý do chọn LightGBM cho production registry).

#### 5.2. Cập nhật bài báo LaTeX ([main.tex](file:///c:/Users/minhg/Desktop/Blockchain/paper/main.tex) & [references.bib](file:///c:/Users/minhg/Desktop/Blockchain/paper/references.bib))
> [!NOTE]
> Theo quy chuẩn tại [SKILL.md](file:///c:/Users/minhg/Desktop/Blockchain/.agents/skills/ieee-repo-report/SKILL.md), bản PDF biên dịch `paper/main.pdf` **bắt buộc $\le 10$ trang** (2 cột `IEEEtran`) và chỉ báo cáo trung thực các con số thực chạy.

- Bổ sung trích dẫn chuẩn cho XGBoost (Chen & Guestrin, KDD 2016) và Random Forest (Breiman, 2001) vào [references.bib](file:///c:/Users/minhg/Desktop/Blockchain/paper/references.bib).
- Thêm bảng tổng hợp nén gọn **Cross-Family Robustness (`LightGBM`, `XGBoost`, `Random Forest`, `Tabular MLP`)** vào Section V của [main.tex](file:///c:/Users/minhg/Desktop/Blockchain/paper/main.tex), thảo luận ngắn gọn kết quả RQ1/RQ2 liên mô hình và nén nhịp văn vừa khít ngân sách **$\le 10$ trang**.
- Biên dịch kiểm tra qua chuỗi `pdflatex` $\to$ `bibtex` $\to$ `pdflatex` $\times 2$ và xác minh số trang bằng `pdfinfo`.

#### 5.3. Exit Gate Cuối Cùng (Project-Wide Verification)
- Chạy `pytest -q` toàn bộ kho mã (`tests/data`, `tests/features`, `tests/models`, `tests/stats`, `tests/contracts`, `tests/evidence`, `tests/test_phase8_deliverables.py`) đạt **100% pass**.
- Xác nhận `paper/main.pdf` biên dịch sạch (`0` lỗi tham chiếu `??`, `<= 10` trang).

---

## 3. Ước Lượng Thời Gian Chạy Máy (CPU Intel Core i5-12450H, 12 Luồng)

| Phase | Hạng mục công việc | Thời gian ước tính | Ảnh hưởng tới kết quả cũ |
|---|---|---:|---|
| **Phase 1** | Cài `xgboost`, kiểm tra App Control, code `baselines.py` + unit tests | ~3–5 phút | Không ảnh hưởng |
| **Phase 2** | Chạy `E1_S0` & `E1` (25 folds × 30 trials) cho `XGBoost`, `RF`, `MLP` | ~15–25 phút CPU | Không ghi đè file cũ |
| **Phase 3** | Chạy `E4b` (299 chiều) & `E4c` (114 chiều) cho 3 baseline + kiểm định NB/Holm | ~25–40 phút CPU | Giữ nguyên `stat_tests.csv` gốc |
| **Phase 4** | Vẽ biểu đồ đa baseline `.png`/`.pdf` + kiểm tra đồng thuận `TreeSHAP` | ~1–2 phút | Bổ sung hình mới |
| **Phase 5** | Đồng bộ Traceability, Reports, biên dịch `paper/main.pdf` ($\le 10$ trang) & `pytest` | ~5–8 phút | Mở rộng báo cáo & bài báo |
