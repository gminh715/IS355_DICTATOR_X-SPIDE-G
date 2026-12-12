# Kế Hoạch Triển Khai Hoàn Thiện Đồ Án Môn Học IS355 (`X-SPIDE-G` → `v2.0-final`)

**Ngày lập kế hoạch:** 2026-12-11  
**Môn học:** IS355 – Công nghệ Blockchain (UIT – ĐHQG-HCM) · Nhóm 4 – DICTATOR  
**Mốc nền (Baseline):** Commit `50cab5b` (kế thừa tag `v1.0-report` tại `d3e3523`, **không** di chuyển tag cũ)  
**Đích phát hành cuối kỳ:** Tag mới **`v2.0-final`** (báo cáo Springer LNCS ≤ 15 trang + bộ slide `slides_v2` 16 slide chính / 17 phụ lục + gói tái lập `Results_Kit` + demo Web DApp)

---

## 1. Phạm vi & 5 Quyết Định Đã Chốt

Kế hoạch này chỉ tập trung **hoàn thiện đồ án môn học IS355** theo đúng rubric trong `doc/requirements/IS355_Week5_Project_Requirements_ENG.pdf` và các góp ý phù hợp từ 3 tài liệu ngày 03/12/2026 (`doc/comments/`), **không** chuyển đổi sang bài báo hội nghị AITI 2027 (IEEE 6 trang, ẩn danh, P4 rolling-origin, kiểm toán nhãn 2 người, gộp nhiều nguồn ngoài).

| # | Quyết định đã chốt | Tác động kỹ thuật |
|---|---|---|
| **D1** | **Bộ slide chính thức:** Dùng `slides_v2` (16 slide chính + 17 phụ lục) | Cập nhật `scripts/build_slides_v2.cjs`, `scripts/verify_slides_v2.py` và nối pipeline `build_release.py` / `verify_release.py` sang `slides_v2` thay cho `slides_source.pptx` (23 slide). |
| **D2** | **Thực nghiệm bổ sung (Nhóm 3):** Chạy bổ sung **`S3` (temporal holdout)** cho `E1` và `E4c` | Thu thập `block_number` cho 7.446 hợp đồng qua Etherscan API V2 (`ETHERSCAN_API_KEY` trong `.env`), sinh `splits/S_code_temporal_holdout.json`, chạy `S3` đúng ngân sách 30 lượt Optuna TPE + $\tau^*$. Giữ nguyên P2 (LightGBM-only) và `T6-01` (1/5 manual UI). |
| **D3** | **Xử lý RQ1:** Thêm run đối chứng tái lập đúng notebook gốc X-SPIDE + giữ đồng nhất **`RQ1 = Inconclusive`** | Bổ sung `E0_1009_47feats_notebook_bug_exact` (`F1=0.8669` vs `0.867`) vào `src/models/e0_repro.py` để chứng minh nguyên nhân gốc là lỗi tráo 72/76 tên cột opcode trong `1009_best_features_SHAP.ipynb`; sửa `slides_v2` từ `Rejected` về `Inconclusive` để đồng bộ với báo cáo. |
| **D4** | **Tag cuối kỳ & Part 0:** Tạo tag mới **`v2.0-final`** (giữ nguyên `v1.0-report`); lập phản hồi từ 3 PDF ngày 03/12 và ghi rõ tình trạng góp ý Tuần 4 | Khôi phục `results/DEVIATIONS.md` có ngày tháng + mục phản hồi góp ý + mốc M1–M4; giữ nguyên tag `v1.0-report` không sửa lịch sử; gói đóng gói cuối kỳ xuất dưới `build/release/2.0/`. |
| **D5** | **Vị trí tài liệu kế hoạch:** `doc/plans/course_project_completion_plan.md` | Nằm ngoài danh sách thư mục copy vào `results-kit`, giữ pass `tests/test_submission_staging.py`. |

### Nguyên tắc bảo toàn bắt buộc (Guardrails)
1. **Không sửa tay bất kỳ file raw CSV nào** trong `results/raw/` hoặc `results/*_folds.csv`; mọi số liệu mới phải do script sinh ra và truy vết được tới commit/config.
2. **Không làm thay đổi 80 split đóng băng hiện có** (`S_code_group_near`, `S_code_group_exact`, `S_code_random`, `S_full_E0_random`) và các kết quả 25-fold đã chốt (`E1`–`E4d`, `S0`, `S1`, `S2`, `S4`, `E5`, `E6`, `Multi-Baseline`, `SHAP`).
3. **Không commit `.env`, API key, private key hoặc file dữ liệu lớn** (`data/raw/*`, `data/processed/*.parquet`).
4. **Không di chuyển tag `v1.0-report` hoặc `1.0`** sau khi đã tồn tại.

---

## 2. Bản Đồ Ánh Xạ 4 Nhóm Vấn Đề → 7 Phases

| Phase | Tên Phase | Nhóm vấn đề giải quyết | Đầu ra chính |
|---|---|---|---|
| **Phase 0** | Khóa baseline, vệ sinh git & khôi phục hồ sơ quản trị (`Part 0`) | Nhóm 1 (#1), Nhóm 2 (#8) | `results/DEVIATIONS.md`, xử lý `doc/comments/`, baseline SHA-256 của raw files hiện có |
| **Phase 1** | Xử lý triệt để RQ1 (run đối chứng lỗi tráo cột X-SPIDE) | Nhóm 1 (#2) | Cập nhật `src/models/e0_repro.py`, `results/E0_reproduction.csv`, `Tab_T1-01_published_vs_reproduced.*` |
| **Phase 2** | Thu thập `block_number` (Etherscan API V2) & chạy thực nghiệm `S3` | Nhóm 3 (#10) | `scripts/fetch_creation_blocks.py`, `splits/S_code_temporal_holdout.json`, `results/S3_temporal_holdout.csv`, cập nhật `contracts.parquet` & `audit.py` (24/24 cụm) |
| **Phase 3** | Dọn dẹp lỗi sót kỹ thuật & tái tạo toàn bộ bảng/hình (`make results`) | Nhóm 2 (#5, #6, #7) | Sạch `EIP-8037` ở `Tab_T6_e2e`/`export_from_repo.py`, sạch `leakage-free` docstring, đủ 24/24 cụm mixed-label, `RESULTS_MANIFEST.csv` & `traceability_matrix.*` cập nhật |
| **Phase 4** | Đồng bộ báo cáo LNCS (`main.tex`), `README.md`, tài liệu Markdown & Q&A bảo vệ | Nhóm 1 (#2, #4), Nhóm 2 (#7, #8), Nhóm 4 (#14) | `doc/paper/main.tex` (≤15 trang, Abstract gọn, `\repotag{v2.0-final}`), `references.bib`, `README.md` chuẩn Part 6d, `final_report.md`, `rq1/rq2/data_audit.md`, `defense_qa.md` |
| **Phase 5** | Đồng bộ bộ slide chuẩn `slides_v2` & hợp nhất pipeline phát hành (`2.0`) | Nhóm 1 (#3), Nhóm 4 (#13) | `scripts/build_slides_v2.cjs`, `scripts/verify_slides_v2.py`, `scripts/prepare_release.py`, `scripts/build_release.py`, `scripts/verify_release.py`, unit tests tương ứng |
| **Phase 6** | Kiểm thử toàn diện, gắn tag `v2.0-final`, build/review/đóng gói & kiểm tra demo bảo vệ | Nhóm 4 (#12, #13, #14) | Tag `v2.0-final`, `build/release/2.0/X-SPIDE-G-2.0.zip` (đủ PDF báo cáo, LaTeX ZIP, Slides PPTX/PDF, Results Kit ZIP, `SUBMISSION_MANIFEST.json`), smoke-test `make dapp` |

---

## 3. Kế Hoạch Triển Khai Chi Tiết Theo Từng Phase

### Phase 0 — Khóa Baseline, Vệ Sinh Git & Khôi Phục `results/DEVIATIONS.md` (`Part 0`)

**Mục tiêu:** Bảo vệ toàn bộ kết quả cũ trước khi chạy bổ sung `E0`/`S3`, xử lý thư mục `doc/comments/`, và khôi phục đầy đủ hồ sơ Part 0 (`DEVIATIONS.md`, phản hồi góp ý, mốc M1–M4).

#### Công việc chi tiết
1. **Ghi nhận SHA-256 baseline của các kết quả bất biến:**
   - Xuất danh sách hash cho 80 file trong `splits/S_code_*.json`, `splits/S_full_*.json`, các file `results/E1*_folds.csv`..`E4d_folds.csv`, `results/baselines/*.csv`, `results/E5_*.csv`, `results/E6_*.csv` ra file tạm (hoặc `results/logs/v1_baseline_checksums.json`) để kiểm chứng cuối Phase 2 rằng không có split/kết quả cũ nào bị ghi đè.
2. **Xử lý thư mục `doc/comments/` (đang untracked):**
   - Thêm `doc/comments/` vào `.gitignore` (hoặc di chuyển ra ngoài repo nếu không muốn giữ trong thư mục làm việc) để không lọt file PDF góp ý của giảng viên vào commit `v2.0-final` và gói nộp.
3. **Khôi phục `results/DEVIATIONS.md` (bắt buộc theo Part 0 & Part 4a):**
   - Tạo mới `results/DEVIATIONS.md` (dựa trên lịch sử commit `c3d0168:doc/research/DEVIATIONS.md` và cập nhật tới hiện trạng `v2.0-final`), gồm 4 mục rõ ràng:
     - **Mục 1 — Tình trạng các mốc M1–M4:** Bảng có ngày mục tiêu, ngày đạt thực tế, commit/tag (`1d344d2`, `9f9a032`, `5120e68`, `v1.0-report` / `d3e3523`, và mốc cuối kỳ `v2.0-final`).
     - **Mục 2 — Nhật ký sai lệch so với kế hoạch Tuần 4 (Deviations #1–#11):** Ghi đầy đủ ngày, Scenario ID, đăng ký Tuần 4, thực tế đã làm, lý do, ảnh hưởng kết luận:
       - `#1`: MinHash Jaccard `0.85` (văn bản Tuần 4) vs `0.90` (pipeline đóng băng `clones.py`).
       - `#2`: Bổ sung `E1_S0_random_5x5` cùng ngân sách Optuna + bổ sung phân tích lỗi tráo cột X-SPIDE cho `E0`.
       - `#3`: Sửa công thức `cyclomatic` sang đa thành phần $M_C = |E_C| - |V_C| + 2P$.
       - `#4`: Bổ sung kiểm định đa họ mô hình (XGBoost, RF, MLP — ghi rõ P2 chỉ chạy cho LightGBM).
       - `#5`: `S3` temporal holdout — ở `v1.0-report` chưa chạy do thiếu `block_number`, ở `v2.0-final` bổ sung thu thập từ Etherscan API V2 và chạy holdout cho `E1`/`E4c` (giữ nguyên toàn bộ split CV cũ).
       - `#6`: `T11` fuzz (25 traces lịch sử 21/11 → xác nhận lại 250 traces ngày 03/12).
       - `#7`: Gas `E5` trên Sepolia (bỏ gán nguyên nhân EIP-8037 → *fork attribution unverified*; D1 FAIL `>250k`, D3 Sepolia N=100 FAIL `>10k`).
       - `#8`: `T5-02` latency 30 tx/mạng trong 1 cửa sổ UTC (`D1.attest` only, tách khỏi `D3`).
       - `#9`: `T6-01` 1/5 manual MetaMask UI + 5 local diagnostics (`R31`), `T6-02` batch đa môi trường.
       - `#10`: `E6` PonziGuard kích hoạt Risk `R6` (`10 < 30` Ponzi → `SANITY_CHECK_ONLY`).
       - `#11`: Giữ 5 hypothesis IDs gốc (`RQ1`, `RQ2a`, `RQ2b`, `RQ3a`, `RQ3b`) và thống nhất `RQ1 = Inconclusive`.
     - **Mục 3 — Phản hồi góp ý Tuần 4 & Tuần 5 (Part 0):**
       - Ghi minh bạch tình trạng tài liệu góp ý Tuần 4 (không có file góp ý riêng lưu trong repo; các hạng mục sửa sau Tuần 4 bám theo bảng góp ý trong `4_DICTATOR_IS355_Week4.docx` và thiết kế `doc/design/`).
       - Bảng phản hồi ngắn gọn các điểm áp dụng cho đồ án từ 3 PDF ngày 03/12/2026 (thuật ngữ *clone-aware*, giải thích `E0` `-0.033`, chạy bổ sung `S3`, đủ 24 cụm mixed-label, bảng `D1/D2/D3`, tách latency `D1.attest` khỏi `D3`, bỏ khẳng định EIP-8037, phân tách phạm vi đồ án vs hướng bài báo AITI).
     - **Mục 4 — Quy tắc không sửa đổi dữ liệu gốc.**
4. **Cập nhật liên kết tài liệu:** Liên kết `results/DEVIATIONS.md` từ `doc/README.md` và `doc/research/limitations.md`.

#### Lệnh kiểm chứng Phase 0
```powershell
git status --short
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
```

#### Cổng nghiệm thu Phase 0
- `results/DEVIATIONS.md` tồn tại, đủ 4 mục, có ngày tháng và ánh xạ đúng Scenario ID.
- `doc/comments/` không xuất hiện trong danh sách file sẽ commit.
- File checksum baseline `v1` đã lưu để đối chiếu sau Phase 2.

---

### Phase 1 — Xử Lý Triệt Để RQ1 (Chứng Minh Lỗi Tráo Cột X-SPIDE & Đồng Bộ Verdict)

**Mục tiêu:** Giải quyết dứt điểm điểm yếu lớn nhất của RQ1 (`E0` F1 lệch `-0.033` chưa rõ nguyên nhân) bằng bằng chứng tái lập chạy trực tiếp từ code trong repo, đồng thời chốt `RQ1 = Inconclusive` thống nhất.

#### Công việc chi tiết
1. **Cập nhật `src/models/e0_repro.py`:**
   - Giữ nguyên 100% các run `E0` hiện có (`E0_1009_47feats_unbal`, `E0_1009_47feats_default`, `E0_2710_43feats`, `E0_gridsearch10cv_99feats`, `E0_random5fold_*`).
   - Thêm 1 run đối chứng mới ngay sau `E0_1009_47feats_unbal`:
     - `run_id = "E0_1009_47feats_notebook_bug"`
     - `split_type = "random_85_15_stratified"`
     - Tái lập chính xác đoạn Cell 5–7 & Cell 21 của `data/raw/x-spide/code/1009_best_features_SHAP.ipynb` (đọc `DS_deployed_bytecode.csv`, chuẩn hóa opcode trên `db.iloc[:, 24:100]`, gán lại tên cột bằng danh sách `transaction_frequency_opcode[1:-1]` bị lệch thứ tự 72/76 cột opcode, sau đó chọn `PAPER_47_FEATURES` và fit cùng cấu hình `clf_1009` với `is_unbalance=True`).
     - `notes`: `"Diagnostic control replicating 72/76 opcode column-name misalignment in official 1009_best_features_SHAP.ipynb (cells 5-7)"`.
   - Thêm hàm kiểm chứng nhỏ (hoặc unit test trong `tests/models/test_phase2_pipeline.py`) xác nhận:
     - Clean `E0_1009_47feats_unbal` giữ nguyên `F1 = 0.8340`, `ROC-AUC = 0.9772`.
     - Control `E0_1009_47feats_notebook_bug` đạt `Acc = 0.9687`, `P = 0.8702`, `R = 0.8636`, `F1 = 0.8669` ($\Delta\text{F1} = -0.0001$), `ROC-AUC = 0.9773` ($\Delta\text{ROC-AUC} = +0.0003$), khớp bài báo gốc (`0.969 / 0.870 / 0.864 / 0.867 / 0.977`) tới 4 chữ số thập phân.
2. **Chạy lại `E0` để sinh lại `results/E0_reproduction.csv` từ code (không sửa tay):**
   - Viết cờ CLI hoặc gọi `run_e0_reproduction(Path('.'))` để ghi đè sạch `results/E0_reproduction.csv` (mất ~5 phút cho bước `GridSearchCV` 10-fold, hoặc giữ y hệt mọi dòng cũ và chỉ kiểm tra bit-for-bit các dòng cũ không đổi).
3. **Cập nhật `scripts/export_from_repo.py` & `scripts/aggregate.py` (`t1-repro`):**
   - Bảo đảm `results/raw/T1-01_runs.csv` và `results/tables/Tab_T1-01_published_vs_reproduced.{csv,tex}` đưa thêm dòng `E0_1009_47feats_notebook_bug` (ghi chú rõ là *diagnostic bug-replication control*, giữ `E0_1009_47feats_unbal` là bản tái lập sạch chính thức để bảo toàn quy tắc đánh giá RQ1 = `Inconclusive`).
   - Kiểm tra lưu ý ở `scripts/verify_release.py` (số bản ghi duy nhất trong `T1-01_runs.csv` tăng thêm 1 run từ `214` → `215` nếu thêm vào `T1-01_runs.csv` — ghi nhận chính xác số mới cho Phase 5).
4. **Chốt diễn giải thống nhất cho RQ1:**
   - **Verdict chính thức:** **`Inconclusive`** (bảo thủ: bản tái lập đọc đúng tên cột `E0_1009_47feats_unbal` lệch F1 `-0.033`, vượt ngưỡng bác bỏ `0.03`; nhưng nguyên nhân đã được cô lập hoàn toàn là do lỗi tráo 72/76 cột opcode trong notebook gốc của tác giả X-SPIDE — khi tái lập đúng lỗi đó thì khớp `±0.0001`, đồng thời các cấu hình sạch `default` và `5-fold` đều đạt ngưỡng `±0.02`; phần chênh lệch random-vs-near `-0.0484` là kết quả phụ được hỗ trợ mạnh).

#### Lệnh thực thi & kiểm chứng Phase 1
```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; from src.models.e0_repro import run_e0_reproduction; df = run_e0_reproduction(Path('.')); df.to_csv('results/E0_reproduction.csv', index=False); print(df[['run_id','F1','ROC-AUC','delta_F1','delta_ROC-AUC']].head(7))"
.\.venv\Scripts\python.exe -m pytest tests/models/test_phase2_pipeline.py -v
```

#### Cổng nghiệm thu Phase 1
- `results/E0_reproduction.csv` có đủ các dòng cũ không lệch số liệu + dòng `E0_1009_47feats_notebook_bug` khớp bài báo gốc (`|ΔF1| <= 0.001`, `|ΔROC-AUC| <= 0.001`).
- Không còn mô tả nào trong repo nói "chưa rõ nguyên nhân F1 lệch `-0.033`".

---

### Phase 2 — Thu Thập `block_number` (Etherscan API V2) & Chạy Thực Nghiệm `S3` (Temporal Holdout)

**Mục tiêu:** Hoàn thành kịch bản `S3` đã đăng ký trong `doc/research/preregistration.md` (§2, dòng `S3`: *latest 20% deployment blocks* cho `E1` và `E4c`) và gợi ý kết quả lõi của nhóm DICTATOR (trang 17 đề Week 5), đồng thời kiểm tra chất lượng dữ liệu triển khai và giữ nguyên 100% các split CV cũ.

#### Công việc chi tiết
1. **Viết script thu thập thời điểm triển khai `scripts/fetch_creation_blocks.py`:**
   - Đọc `ETHERSCAN_API_KEY` từ `.env` (qua `python-dotenv` hoặc `os.environ`, **không bao giờ in key ra stdout/log**).
   - Endpoint: `https://api.etherscan.io/v2/api?chainid=1&module=contract&action=getcontractcreation&contractaddresses=...&apikey=...` (tối đa **5 địa chỉ/lần gọi**).
   - Giới hạn tốc độ an toàn: **≤ 2.5 req/s** (delay ~0.42 s giữa các request, backoff exponential khi gặp HTTP 429/rate-limit, timeout 15 s, retry tối đa 5 lần).
   - Lưu checkpoint tự động sau mỗi 50 batch (250 địa chỉ) vào `data/raw/creation_blocks_cache.json` (JSON map `address -> {block_number, timestamp, creator, factory, tx_hash, status}`) để có thể chạy tiếp nếu đứt mạng.
   - Hỗ trợ cờ `--limit 50` (thí điểm trước), `--verify-sample 100` (đối chiếu chéo mẫu ngẫu nhiên 100 địa chỉ bằng Ethereum Mainnet RPC công khai `eth_getTransactionReceipt(txHash)` — hoàn toàn miễn phí, không cần key — hoặc Blockscout API để xác nhận `blockNumber` khớp 100%).
   - Xuất bảng chuẩn gọn `results/logs/creation_blocks_audit.json` (tỷ lệ phủ `/7,446`, số địa chỉ lỗi/thiếu nếu có, khoảng block min–max, phân bố Ponzi theo năm/quý, kết quả đối chiếu chéo 100 mẫu, SHA-256 của cache).
2. **Chạy thí điểm 50 địa chỉ → chạy toàn bộ 7.446 địa chỉ (~1.490 lời gọi ≈ 10–12 phút):**
   - Kiểm tra điều kiện đạt cổng `S3` trong `src/data/splits.py` (`>= 50%` coverage theo code cũ; mục tiêu thực tế `>= 98–99%`).
   - Ghi nhận các địa chỉ không trả về dữ liệu (nếu có, ví dụ tạo bằng internal tx đặc biệt hoặc genesis/self-destruct) vào `results/logs/creation_blocks_audit.json`.
3. **Cập nhật cột `block_number` vào `data/processed/contracts.parquet` & sinh `splits/S_code_temporal_holdout.json`:**
   - **Quan trọng:** Không chạy đè làm thay đổi thứ tự dòng hay bất kỳ file split CV nào trong `splits/S_code_group_near_*`, `S_code_group_exact_*`, `S_code_random_*`, `S_full_E0_random_*`!
   - Viết bước cập nhật an toàn (hoặc cập nhật `src/data/pipeline.py` để đọc `data/raw/creation_blocks_cache.json` nếu tồn tại, kèm chế độ `--temporal-only` chỉ gán `block_number` vào `contracts.parquet` và gọi `generate_temporal_holdout(df_code, out_dir=Path('splits'))`).
   - Kiểm tra `splits/S_code_temporal_holdout.json`:
     - Ghi rõ `cutoff_block`, `n_train` (~80%), `n_test` (~20%), `train_pos`, `test_pos`, tỷ lệ dương của tập test (`random_pr_auc_s3 = test_pos / n_test`).
     - Tính thêm **chẩn đoán minh bạch về bản sao xuyên thời gian**: trong tập test `S3` (20% mới nhất), có bao nhiêu hợp đồng (và bao nhiêu Ponzi) có bản sao `group_near` nằm trong 80% tập train trước mốc `cutoff_block`? Nếu tập test sau khi loại bản sao `group_near` vẫn có đủ Ponzi ($\ge 15$–$20$), lưu thêm một bản ghi chẩn đoán phụ `S3_temporal_near_isolated` để báo cáo song song (giúp trả lời xuất sắc câu hỏi bảo vệ về rò rỉ xuyên thời gian mà vẫn trung thành 100% với định nghĩa `S3` đã đăng ký ở `preregistration.md`!).
4. **Chạy thực nghiệm `S3` cho `E1` và `E4c` (cùng `E4b` làm phụ lục so sánh):**
   - Thêm hàm `run_s3_temporal_holdout(...)` vào `src/models/run_phase4_experiments.py` (có thể chạy độc lập bằng cờ `--only-s3` để không chạm các file `E1`–`E4d` hiện có):
     - Dùng đúng pipeline/ngân sách đã đăng ký: 30 lượt Optuna TPE trên 3-fold inner `StratifiedGroupKFold(groups=group_near)` bên trong tập `train` của `S3` (không chạm tập `test` của `S3`), chọn ngưỡng $\tau^*$ tối ưu inner OOF F1, fit trên toàn bộ `train`, đánh giá 1 lần trên `test`.
     - Tính **95% stratified bootstrap CI (1.000 lần, seed 42)** cho `PR-AUC`, `F1`, `Precision`, `Recall`, `ROC-AUC`, `Recall@P>=0.9` trên tập `test` của `S3` (đáp ứng yêu cầu Part 2a: mọi kết quả đều có `n` và độ bất định; kèm mốc ngẫu nhiên = tỷ lệ dương của đúng tập test `S3`).
     - Xuất kết quả chuẩn:
       - `results/S3_temporal_holdout.csv` (tóm tắt cho `E1_S3_temporal`, `E4c_S3_temporal`, và phụ lục `E4b_S3_temporal`, cùng biến thể `near_isolated` nếu khả thi).
       - `results/S3_predictions.csv` (dự đoán từng hợp đồng trên test `S3` để tái lập bootstrap CI).
   - **Đảm bảo tính toàn vẹn:** Đối chiếu SHA-256 của toàn bộ 80 split cũ và các file fold cũ với baseline Phase 0 — phải khớp 100%.

#### Lệnh thực thi & kiểm chứng Phase 2
```powershell
# 1. Thí điểm 50 địa chỉ trước
.\.venv\Scripts\python.exe -B scripts/fetch_creation_blocks.py --limit 50
# 2. Chạy toàn bộ 7,446 địa chỉ + đối chiếu 100 mẫu qua RPC
.\.venv\Scripts\python.exe -B scripts/fetch_creation_blocks.py --verify-sample 100
# 3. Gán block_number & sinh splits/S_code_temporal_holdout.json (không đụng 80 split cũ)
.\.venv\Scripts\python.exe -m src.data.pipeline --skip-rpc --temporal-only
# 4. Chạy S3 temporal holdout cho E1, E4c (và E4b phụ lục)
.\.venv\Scripts\python.exe -m src.models.run_phase4_experiments --only-s3
```

#### Cổng nghiệm thu Phase 2
- Tỷ lệ phủ `block_number` ≥ 95% (kỳ vọng ~99–100%), mẫu đối chiếu chéo khớp 100% (hoặc giải thích rõ mọi sai khác).
- `splits/S_code_temporal_holdout.json` tồn tại với `max(train.block_number) < min(test.block_number)` và `test_pos > 0`.
- `results/S3_temporal_holdout.csv` có đủ `PR-AUC`, `F1`, `Recall`, `ROC-AUC`, `95% bootstrap CI`, `n_train`, `n_test`, `test_pos_rate`, `best_params_json`.
- **100% 80 split cũ và toàn bộ CSV 25-fold cũ giữ nguyên SHA-256 như Phase 0.**

#### Rủi ro & phương án dự phòng Phase 2
- *Rủi ro A — Etherscan API V2 giới hạn hoặc thiếu một số hợp đồng:* Script tự chuyển dự phòng sang Blockscout API (`https://eth.blockscout.com/api/v2/smart-contracts/{addr}` hoặc endpoint tương thích Etherscan) cho các địa chỉ bị thiếu.
- *Rủi ro B — Trong 20% block cuối có quá ít Ponzi (`test_pos < 20`):* Vẫn báo cáo trung thực `S3` đúng định nghĩa 80/20 đã đăng ký, gắn nhãn *low-positive-count caveat* với bootstrap CI rộng, và không tự ý thay đổi mốc cắt sau khi xem kết quả mô hình.

---

### Phase 3 — Dọn Dẹp Lỗi Sót Kỹ Thuật & Tái Tạo Toàn Bộ Bảng/Hình (`make results`)

**Mục tiêu:** Sửa toàn bộ các lỗi sót còn tồn đọng trong mã nguồn/bảng phụ, tích hợp `E0` đối chứng và `S3` vào luồng sinh kết quả tự động để 1 lệnh `make results` sinh lại toàn bộ bảng & hình sạch sẽ.

#### Công việc chi tiết
1. **Xuất đủ 24/24 cụm mâu thuẫn nhãn trong `src/data/audit.py`:**
   - Sửa dòng 68 của `src/data/audit.py`: đổi `"mixed_label_groups": mixed_groups[:15]` thành `"mixed_label_groups": mixed_groups` (xuất đủ cả 24 cụm `group_near` và 10 cụm `group_exact`).
   - Cập nhật `results/data_audit_summary.json` và `doc/reports/data_audit.md` (phản ánh đủ 24 cụm mixed-label + độ phủ `block_number` thực tế + `splits/S_code_temporal_holdout.json`).
2. **Dọn sạch nhãn khẳng định `EIP-8037` trong config/bảng/script:**
   - `configs/T5-01.yaml` (dòng 14): đổi `note: "EIP-8037 state/gas pricing active"` → `note: "Measured Sepolia live gas (3.47x-3.88x vs Cancun; fork attribution unverified)"`.
   - `scripts/export_from_repo.py` (dòng 861): đổi `"Live Sepolia D3 N=100 quorum batch (EIP-8037 state creation gas multiplier)"` → `"Live Sepolia D3 N=100 quorum batch (measured live gas; fork attribution unverified)"`.
   - Chạy lại `export_from_repo.py` và `aggregate.py t6-e2e` để tự động làm sạch `results/raw/T6-02_merkle_e2e.csv`, `results/tables/Tab_T6_e2e.csv` và `results/tables/Tab_T6_e2e.tex`.
   - Kiểm tra `tests/contracts/test_phase7_outputs.py` (dòng 175 vẫn kiểm tra `"EIP-8037"` trong `doc/reports/rq3_onchain.md` — giữ nguyên ghi chú *"fork attribution unverified; historical EIP-8037 label"* trong `rq3_onchain.md` để test vẫn pass và minh bạch lịch sử).
3. **Dọn sạch cụm từ `"leakage-free"` trong docstring mã nguồn/test:**
   - Cập nhật docstring thành `"clone-aware"` / `"in-fold"` tại:
     - `src/models/baselines.py` (dòng 1, 71, 495)
     - `src/models/tuning.py` (dòng 1)
     - `tests/data/test_clones_and_splits.py` (dòng 1)
     - `tests/models/test_phase2_pipeline.py` (dòng 1)
4. **Cập nhật luồng export → aggregate → figures → manifest → traceability cho `E0` control & `S3`:**
   - `configs/T2-01.yaml` (hoặc `configs/T1-01.yaml`): cập nhật ghi nhận `S3` đã chạy với `S_code_temporal_holdout.json` và ghi rõ tham số bootstrap CI (1.000 lần).
   - `scripts/export_from_repo.py`:
     - Export thêm dòng `E0_1009_47feats_notebook_bug` từ `results/E0_reproduction.csv`.
     - Export kết quả `S3` thực tế từ `results/S3_temporal_holdout.csv` vào `results/raw/T2-01_s3_temporal.csv` (hoặc `T2-01_runs.csv`) và cập nhật `s3_temporal_gate_status = "COMPLETED"` + `s3_block_number_coverage_pct` thực tế.
   - `scripts/aggregate.py`:
     - `t1-repro`: hiển thị thêm dòng đối chứng `E0_1009_47feats_notebook_bug` trong `Tab_T1-01_published_vs_reproduced.{csv,tex}`.
     - `t2-ablation`: thay dòng `S3` `Not run` bằng kết quả thực tế (`E1_S3_temporal`, `E4c_S3_temporal` với PR-AUC, 95% bootstrap CI, F1, tỷ lệ dương `test_pos_rate`, và chênh lệch so với `E1`/`E4c` grouped — ghi rõ `unpaired` vì khác phân hoạch).
     - `claim-evidence`: cập nhật `Tab_Claim_Evidence.{csv,tex}` bỏ câu `"S3 was not run (0% block coverage)"`, thay bằng tóm tắt ngắn gọn kết quả `S3` thực tế và giữ nguyên các giới hạn còn lại (single 80/20 temporal split, không quét $\tau$, không có common test $T^*$, P2 LightGBM-only, E6 sanity-only, UI 1/5).
   - `results/RESULTS_MANIFEST.csv` & `scripts/build_traceability.py`:
     - Cập nhật `RESULTS_MANIFEST.csv` (chú ý đồng bộ cột `slide_no` theo `slides_v2`, cập nhật `run_date` / `git_commit` cho các file thay đổi, giữ đủ các ID gốc `R1..R31`, có thể bổ sung `R32` cho `S3` nếu tách file bảng riêng hoặc giữ gộp gọn trong `R7` `Tab_T2-01_ablation_sensitivity`).
     - Chạy `make phase8-trace` (`scripts/build_traceability.py`) để cập nhật `results/traceability_matrix.csv` và `doc/reports/traceability_matrix.md`.
5. **Chạy tái tạo toàn bộ bằng 1 lệnh:**
   - Chạy `make results` (tạo lại toàn bộ `results/tables/*` và `results/figures/*` từ `results/raw/`, sau đó chạy `scripts/reproduce_all.py --validate-only`).

#### Lệnh thực thi & kiểm chứng Phase 3
```powershell
.\.venv\Scripts\python.exe -B scripts/export_from_repo.py
.\.venv\Scripts\python.exe -B scripts/aggregate.py all
.\.venv\Scripts\python.exe -B scripts/make_figures.py all
.\.venv\Scripts\python.exe -B scripts/build_traceability.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
```

#### Cổng nghiệm thu Phase 3
- `scripts/reproduce_all.py --validate-only` báo **PASS 100%**.
- `Select-String` trên `results/tables/`, `configs/`, `scripts/export_from_repo.py` trả **0 kết quả** cho `"EIP-8037"` khẳng định sai, và **0 kết quả** cho `"leakage-free"` trong `src/` & `tests/`.
- `results/data_audit_summary.json` chứa đủ `24` mục trong `clones_near.mixed_label_groups`.

---

### Phase 4 — Đồng Bộ Báo Cáo LNCS (`main.tex`), `README.md`, Báo Cáo Markdown & Q&A Bảo Vệ

**Mục tiêu:** Bảo đảm toàn bộ tài liệu (báo cáo LaTeX LNCS, `README.md`, báo cáo Markdown, Q&A bảo vệ) phản ánh chính xác kết quả sau Phase 1–3, tuân thủ tuyệt đối định dạng Part 6 của đề và giới hạn **≤ 15 trang LNCS**.

#### Công việc chi tiết
1. **Cập nhật [doc/paper/main.tex](../paper/main.tex) và [doc/paper/references.bib](../paper/references.bib):**
   - Đổi `\newcommand{\repotag}{v1.0-report}` → `\newcommand{\repotag}{v2.0-final}` (dòng 35); giữ `\guidefalse` (dòng 27).
   - **Abstract (dòng 56):** Rút gọn mật độ mã nội bộ (`E4b`, `D3`, `T13`, `S0`) để đọc tự nhiên như bản báo cáo học thuật (150–250 từ), giữ đủ các con số cốt lõi + độ bất định, giữ tách bạch gas `D3` và độ trễ `D1.attest`, giữ footnote link GitHub.
   - **Section 4–5 (Setup & Results):**
     - Bảng `tab:rq1` (dòng 215–233): bổ sung kết quả dòng đối chứng lỗi tráo cột X-SPIDE (`E0` notebook-bug control: `F1=0.8669`, `ROC-AUC=0.9773`) + giải thích 2 câu ngắn gọn về lỗi tráo 72/76 cột opcode trong notebook gốc của Pennella et al.; thay dòng `S3 Not run` bằng kết quả `S3` thực tế (kèm `cutoff_block`, `n_test`, `test_pos`, PR-AUC + 95% bootstrap CI, mốc ngẫu nhiên).
     - Bảng `tab:sensitivity` (dòng 274–294): bổ sung dòng `S3` cho `E1` và `E4c` (từ `Tab_T2-01_ablation_sensitivity`).
     - Bảng `tab:verdict` (dòng 402–417): giữ **RQ1 = Inconclusive** (nhưng nêu rõ đã tìm ra nguyên nhân gốc là lỗi tráo cột trong notebook gốc X-SPIDE); cập nhật `RQ2b` phản ánh `S3` đã chạy (vẫn giữ **RQ2b = Inconclusive** vì điều kiện top-5 CFG vẫn không đạt và `E6` vẫn là sanity check 10 Ponzi).
     - **Section 6–8 (Discussion, Threats, Conclusion):** Cập nhật tương ứng phần `S3` đã chạy (chuyển hạn chế từ "thiếu `block_number`" sang "chỉ là 1 mốc holdout 80/20, chưa làm rolling-origin đa mốc"). Kiểm tra kỹ không vượt quá **15 trang LNCS** (không chỉnh sửa `llncs.cls`, margin hay `\vspace` âm).
   - **`doc/paper/references.bib`:** Kiểm tra từng entry có đủ tác giả, tên, venue, năm, DOI/URL; bổ sung `@misc{dictator2026repo, ...}` trích dẫn chính repo GitHub nhóm theo đúng yêu cầu Part 6d trang 14 (`"as a @misc entry in references.bib"`) và trích dẫn trong Mục Reproducibility / Code Availability.
2. **Nâng cấp [README.md](../../README.md) gốc đạt 100% checklist Part 6d:**
   - Bổ sung đầy đủ các mục bắt buộc ngay tại `README.md` gốc (ngắn gọn, rõ lệnh copy-paste):
     - Mô tả dự án & bảng kết quả/verdict mới nhất (`RQ1/RQ2b inconclusive`, `RQ2a/RQ3a supported`, `RQ3b rejected`, `S3` đã chạy, `v2.0-final`).
     - Cấu trúc thư mục (`contracts/`, `src/`, `scripts/`, `configs/`, `results/`, `tests/`, `doc/`, `web/`).
     - Môi trường & phiên bản (`Python 3.12`, `Vyper 0.4.3`, `LightGBM`, `Node.js` cho React/slides).
     - Cài đặt & **1 lệnh tái tạo bảng/hình (`make results`)** + lệnh validate (`make validate-results`).
     - Bảng lệnh chạy từng thực nghiệm (`make phase1`..`phase8-trace`, `fetch_creation_blocks.py`, `--only-s3`, `make test`, `make dapp`).
     - Hướng dẫn deploy contract lên **Anvil** và **Sepolia** (dùng `.env.example`, cảnh báo không commit khóa).
     - Bảng nguồn dữ liệu (`X-SPIDE`, `PonziGuard`, `Blockchain@Unica`): link tải, phiên bản/commit, ngày tải và SHA-256 hash (đối chiếu từ `data/manifest.json` và `results/logs/dataset_checksums.json`).
     - Link tới báo cáo LNCS (`doc/paper/main.tex` & bản release PDF tại tag `v2.0-final`).
3. **Đồng bộ các tài liệu báo cáo & nghiên cứu trong `doc/`:**
   - `doc/reports/rq1_reproduction.md`: cập nhật bảng `E0` và phân tích nguyên nhân gốc lỗi tráo 72/76 cột opcode.
   - `doc/reports/rq2_results.md`: cập nhật mục `S3` (bảng kết quả `S3`, bootstrap CI, tỷ lệ trùng near-clone xuyên thời gian).
   - `doc/reports/data_audit.md`: đủ 24 cụm mixed-label + độ phủ `block_number` + `S_code_temporal_holdout.json`.
   - `doc/reports/final_report.md`: đồng bộ RQ1, S3, 24 cụm, bỏ câu tham chiếu tới `demo/screenshots/` không tồn tại (dòng 250), cập nhật version `2.0` / `v2.0-final`.
   - `doc/research/CLAIM_EVIDENCE.md`, `doc/research/limitations.md`, `doc/research/validation.md`: cập nhật trạng thái `S3` đã chạy, liên kết `results/DEVIATIONS.md`, giữ nguyên các giới hạn trung thực (`P2` LightGBM-only, `E6` 10 Ponzi, `T6-01` 1/5 UI, `D3` latency chưa đo).
   - `doc/reports/defense_qa.md`: cập nhật Q4/Probe C (đã thu thập `block_number` và chạy `S3`) và bổ sung **Probe F** (giải thích lỗi tráo 72/76 cột opcode trong notebook X-SPIDE cho RQ1) + **Probe G** (tách rõ độ trễ `D1.attest` 10,56 s khỏi `D3` và lý do bỏ khẳng định EIP-8037).

#### Lệnh kiểm chứng Phase 4
```powershell
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -m pytest tests/test_phase8_deliverables.py tests/contracts/test_phase7_outputs.py -v
```

#### Cổng nghiệm thu Phase 4
- `scripts/check_documentation.py` báo `PASS` (0 link gãy, 0 asset LaTeX thiếu).
- `main.tex`, `final_report.md`, `README.md`, `CLAIM_EVIDENCE.md`, `defense_qa.md` thống nhất 100% số liệu, tag `v2.0-final` và verdict (`RQ1=Inconclusive`).

---

### Phase 5 — Đồng Bộ Bộ Slide Chuẩn `slides_v2` & Hợp Nhất Pipeline Đóng Gói (`2.0`)

**Mục tiêu:** Đưa `slides_v2` thành **bộ slide duy nhất chính thức** (đã sửa đồng bộ `RQ1 = Inconclusive`, có kết quả `S3`, có liên kết `results/DEVIATIONS.md`, có tag `v2.0-final`), và cập nhật toàn bộ script đóng gói/kiểm định (`prepare_release.py`, `build_release.py`, `verify_release.py`, tests) dùng đúng `slides_v2` và release `2.0`.

#### Công việc chi tiết
1. **Cập nhật `scripts/build_slides_v2.cjs`:**
   - **Tag & commit động:** Thay đoạn hardcode `v1.0-report` (dòng 41–42, 117, 385) để đọc `\repotag` từ `doc/paper/main.tex` (`v2.0-final`) và kiểm tra commit tương ứng của `HEAD` (tương thích hoàn toàn với `scripts/release_metadata.py`).
   - **Đồng bộ RQ1 = `Inconclusive`:**
     - Sửa dòng 69–70, Slide 2 (Summary), Slide 13 (Expected vs Observed, dòng 325–334), Slide 14 (Six benchmarks, dòng 343), và `BUILD_RECEIPT_v2.json` (dòng 571): đổi verdict RQ1 từ `Rejected` → **`Inconclusive`** (tổng kết: *2 Supported, 2 Inconclusive, 1 Rejected*), nêu ngắn gọn phát hiện lỗi tráo 72/76 cột opcode trong notebook gốc X-SPIDE (control `F1=0.8669` khớp `0.867`).
   - **Cập nhật `S3` đã chạy:**
     - Cập nhật Slide 6 (Status vs Plan), Slide 8 (T2 sensitivity), Slide 13/14/15/16 (bỏ câu `S3 unrun`), Appendix A3 (Deviation log), Appendix A4 (Milestones) và Slide 32 (bảng `Tab_T2-01` hiển thị số liệu `S3` thực tế thay vì `Not run`).
   - **Cập nhật Appendix A2 & A3 (Part 0):**
     - Xóa câu `"The repo lacks a dated results/DEVIATIONS.md"` (dòng 420), dẫn thẳng sang `results/DEVIATIONS.md` đã khôi phục và tóm tắt phản hồi góp ý 03/12/2026 + tình trạng Tuần 4.
   - **Cập nhật Appendix phân công thuyết trình:** Kiểm tra slide phân công ai trình bày phần nào trong 12 phút (Part 5 yêu cầu đủ tên 5 thành viên).
   - **Cập nhật `doc/paper/slides_v2/RESULTS_MANIFEST_v2.csv`:** Khớp 1-1 với `results/RESULTS_MANIFEST.csv` sau Phase 3.
2. **Cập nhật `scripts/verify_slides_v2.py`:**
   - Đọc commit/tag mục tiêu từ `BUILD_RECEIPT_v2.json` thay vì hardcode `'evidence commit d3e3523'` (dòng 58).
   - Cập nhật kiểm tra RQ1 (dòng 70–74) thành `['Inconclusive', 'Supported', 'Inconclusive', 'Supported', 'Rejected']` + kiểm tra dòng đối chứng `E0_1009_47feats_notebook_bug` có mặt.
   - Cập nhật kiểm tra bảng `T2` (dòng 80–86) hỗ trợ dòng `S3` đã có số liệu + bootstrap CI.
   - Cập nhật `remaining_source_gaps` (dòng 139–145): gỡ 3 mục đã giải quyết (`DEVIATIONS.md`, `S3 unrun`, `RQ1 paper vs v2 mismatch`), giữ trung thực các giới hạn thực tế (`Original Week 4 feedback file`, `Manual UI 1/5`, `E6 sanity-only`, `D3 latency unmeasured`).
3. **Hợp nhất pipeline phát hành sang `2.0` (`v2.0-final`) & `slides_v2`:**
   - `scripts/prepare_release.py`:
     - Đổi đường dẫn staging sang `build/release/2.0/` (`report` và `results-kit`).
     - **Sửa lỗi thiếu file ở dòng 50–52:** thêm `"DEVIATIONS.md"` vào tập allowlist `{"RESULTS_MANIFEST.csv", "data_audit_summary.json", "DEVIATIONS.md"}` để `results/DEVIATIONS.md` **luôn được đóng gói vào `results-kit`**.
     - Cập nhật `KIT/README.md` sang `X-SPIDE-G 2.0 (v2.0-final)` và tổng số Result ID thực tế.
   - `scripts/build_release.py`:
     - Đổi `FINAL = ROOT / "build/release/2.0"`, `STEM = "X-SPIDE-G-2.0"`, `release_kind = "X-SPIDE-G 2.0"`, `release_tag_role = "Immutable final course project submission tag"`.
     - Lấy file slide từ `doc/paper/slides_v2/X-SPIDE-G_Slides_v2.pptx` và `doc/paper/slides_v2/X-SPIDE-G_Slides_v2.pdf` (copy sang `FINAL / f"{STEM}_Slides.{pptx,pdf}"` hoặc đọc trực tiếp) và cập nhật `evidence_boundaries` (bỏ `S3 not run`).
   - `scripts/verify_release.py`:
     - Nối với `build/release/2.0/` và kiểm tra các chỉ số/slide dựa trên `slides_v2` (33 slide, gọi/tái sử dụng kiểm tra của `verify_slides_v2.py` thay vì chỉ số slide cũ `slides[5..20]` của bộ 23 slide).
     - Kiểm tra `results/DEVIATIONS.md` có mặt và khớp byte giữa repo gốc và `results-kit`.
   - **Dọn bộ slide cũ:** Lưu ghi chú trong `doc/paper/README.md` rằng `slides_v2` là bộ slide nộp chính thức (xóa hoặc tách rõ `doc/paper/slides_source.pptx` và `scripts/build_slides.py` để tránh nhầm lẫn; cập nhật tương ứng `tests/test_release_metadata.py` và `tests/test_submission_staging.py`).
4. **Cập nhật unit tests đóng gói:**
   - Cập nhật `tests/test_release_metadata.py`, `tests/test_submission_staging.py`, `tests/test_submission_provenance.py` theo đường dẫn `build/release/2.0/`, `DEVIATIONS.md` trong kit, và luồng `slides_v2`.

#### Lệnh thực thi & kiểm chứng Phase 5
```powershell
# Kiểm tra Node & pptxgenjs, dựng lại slides_v2
node scripts/build_slides_v2.cjs
.\.venv\Scripts\python.exe -B scripts/verify_slides_v2.py
.\.venv\Scripts\python.exe -B scripts/export_slides.py --input doc/paper/slides_v2/X-SPIDE-G_Slides_v2.pptx --pdf doc/paper/slides_v2/X-SPIDE-G_Slides_v2.pdf --images build/release/2.0/render/slides
.\.venv\Scripts\python.exe -m pytest tests/test_release_metadata.py tests/test_submission_staging.py tests/test_submission_provenance.py -v
```

#### Cổng nghiệm thu Phase 5
- `scripts/verify_slides_v2.py` pass **100%** mọi check, `AUDIT_v2.json` không còn cảnh báo lệch RQ1, thiếu `DEVIATIONS.md` hay `S3 unrun`.
- `X-SPIDE-G_Slides_v2.pptx` và `X-SPIDE-G_Slides_v2.pdf` xuất sạch từ PowerPoint không vỡ layout/tràn chữ.
- Toàn bộ unit test release/staging pass.

---

### Phase 6 — Kiểm Thử Toàn Diện, Gắn Tag `v2.0-final`, Đóng Gói & Sẵn Sàng Bảo Vệ

**Mục tiêu:** Đảm bảo 100% tính tái lập, an toàn bí mật, biên dịch báo cáo chuẩn LNCS ≤ 15 trang, đóng gói trọn bộ file nộp Moodle/GitHub tại tag `v2.0-final`, và kiểm tra demo bảo vệ.

#### Công việc chi tiết
1. **Chạy toàn bộ bộ kiểm thử tự động & build frontend:**
   - `make results` (xác nhận sinh lại bảng/hình từ `results/raw/` không lỗi, manifest PASS).
   - `.\.venv\Scripts\python.exe -B scripts/check_documentation.py`.
   - `.\.venv\Scripts\python.exe -m pytest -v` (toàn bộ `tests/`).
   - `npm --prefix web run build` (xác nhận TypeScript + Vite build sạch cho Web DApp).
   - Kiểm tra bảo mật: `git status`, `git check-ignore .env`, đảm bảo không có private key/API key nào trong staged diff.
2. **Commit sạch & tạo tag cuối kỳ `v2.0-final` (KHÔNG chạm `v1.0-report`):**
   - Kiểm tra `git tag -l` xác nhận `v1.0-report` vẫn trỏ đúng `d3e3523`.
   - Commit toàn bộ thay đổi Phase 0–5 với thông điệp rõ ràng.
   - Tạo annotated tag: `git tag -a v2.0-final -m "IS355 Final Course Project Release (X-SPIDE-G 2.0)"`.
   - Dựng lại `slides_v2` một lần ngay trên checkout sạch của `v2.0-final` (nếu commit hash gắn vào slide) — *lưu ý thứ tự chuẩn*: đặt `\repotag{v2.0-final}` trước khi commit, hoặc chạy `prepare_release.py` + `build_release.py --compile-only` ngay trên commit gắn tag `v2.0-final` để `release-info.tex` ghi chính xác 7 ký tự commit của `v2.0-final`.
3. **Biên dịch báo cáo LNCS, review trực quan toàn bộ trang/slide & đóng gói cuối:**
   - Chạy `scripts/prepare_release.py` và `scripts/build_release.py --compile-only`.
   - Kiểm tra log biên dịch (`build/release/2.0/compile-current.txt`): **≤ 15 trang**, **0 undefined citation/reference**, `\guidefalse`, hình đọc đúng từ `figures/`.
   - Render tất cả các trang của `build/release/2.0/report/main.pdf` và tất cả 33 slide của `X-SPIDE-G_Slides_v2.pdf`, kiểm tra trực quan từng trang/slide (không tràn lề, không cắt bảng, số liệu khớp bảng), lưu kết quả vào `build/release/2.0/visual_review.json`.
   - Chạy `scripts/prepare_release.py --kit-only` và `scripts/build_release.py --package-only` để xuất bộ file nộp hoàn chỉnh dưới `build/release/2.0/`:
     - `X-SPIDE-G-2.0_Report.pdf` (đổi tên nộp Moodle: `4_DICTATOR_IS355_Final_Report.pdf` hoặc theo quy ước lớp)
     - `X-SPIDE-G-2.0_Report_LaTeX.zip` (tải lên Overleaf kiểm tra biên dịch sạch 1 lần nữa)
     - `X-SPIDE-G-2.0_Slides.pptx` & `X-SPIDE-G-2.0_Slides.pdf`
     - `X-SPIDE-G-2.0_Results_Kit.zip`
     - `SOURCE_PROVENANCE.json` & `SUBMISSION_MANIFEST.json` bên trong `X-SPIDE-G-2.0.zip`
   - Chạy xác minh chéo:
     - `.\.venv\Scripts\python.exe -B scripts/verify_release.py`
     - Giải nén/vào `build/release/2.0/results-kit/` và chạy độc lập `python scripts/reproduce_all.py --validate-only` (xác nhận gói di động tự chạy được).
4. **Đẩy lên GitHub & tạo GitHub Release:**
   - `git push origin master` và `git push origin v2.0-final`.
   - Tạo GitHub Release từ tag `v2.0-final` đính kèm `Report.pdf` và `Slides.pdf`.
   - Kiểm tra quyền truy cập repo (Public hoặc đã mời giảng viên làm collaborator).
5. **Diễn tập demo & Q&A bảo vệ (12 phút trình bày + 5 phút Q&A):**
   - Chạy smoke-test `make dapp` (kiểm tra FastAPI + React + Anvil RPC + hiển thị SHAP/CFG + kiểm tra tamper-check).
   - Chạy thử 1 vòng thuyết trình bấm giờ đúng 12 phút theo `slides_v2` (Slide 1–16), phân rõ phần trình bày của từng thành viên, ôn kỹ [doc/reports/defense_qa.md](../reports/defense_qa.md) (đặc biệt: lỗi tráo cột X-SPIDE, kết quả `S3`, lý do `F-GSEM` không thắng `F-BIGRAM`, `D1/D2/D3` trade-offs, tách latency `D1.attest` khỏi `D3`).

#### Lệnh thực thi & kiểm chứng Phase 6
```powershell
# Kiểm tra tổng thể trước khi tag
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -m pytest -v
npm --prefix web run build

# Đóng gói & xác minh bản release 2.0 (trên checkout sạch tại tag v2.0-final)
.\.venv\Scripts\python.exe -B scripts/prepare_release.py
.\.venv\Scripts\python.exe -B scripts/build_release.py --compile-only
# (Sau khi render và cập nhật build/release/2.0/visual_review.json)
.\.venv\Scripts\python.exe -B scripts/prepare_release.py --kit-only
.\.venv\Scripts\python.exe -B scripts/build_release.py --package-only
.\.venv\Scripts\python.exe -B scripts/verify_release.py
```

#### Cổng nghiệm thu Phase 6
- `pytest` pass 100%, `check_documentation.py` pass, `verify_slides_v2.py` pass, `verify_release.py` pass, `results-kit` validate độc lập pass.
- Báo cáo LNCS ≤ 15 trang, biên dịch sạch trên cả local `pdflatex` lẫn Overleaf.
- Tag `v2.0-final` đã push lên GitHub kèm Release; tag `v1.0-report` không bị di chuyển.
- Demo `make dapp` chạy ổn định cho buổi bảo vệ.

---

## 4. Bảng Đối Chiếu Nhanh Với Rubric 10 Điểm IS355

| Tiêu chí chấm điểm | Trọng số | Cách kế hoạch này đáp ứng trọn vẹn |
|---|---:|---|
| **Update & progress** (Part 0 & 1) | 1.0 | Phase 0 khôi phục `results/DEVIATIONS.md` có ngày tháng + bảng phản hồi góp ý + mốc M1–M4; Phase 5 đồng bộ lên slide Progress & Appendix A2–A4. |
| **Experimental results** (Part 2) | 2.0 | Đầy đủ T1–T7 kèm `n`, SD, 95% CI, paired NB+Holm, wins/losses; Phase 1 chốt gốc rễ `E0`; Phase 2 bổ sung `S3` có 95% bootstrap CI & mốc ngẫu nhiên. |
| **Evaluation of results** (Part 3a–3d) | 2.0 | Đủ 6 benchmark, bảng 5 verdict đồng nhất tuyệt đối giữa paper & `slides_v2` (`RQ1=Inconclusive`), self-rating & sanity checks minh bạch. |
| **Analysis & validity** (Part 3e–3f) | 1.0 | Đủ ablation, error analysis (24 ca + đủ 24 cụm mixed-label ở Phase 3), 4 nhóm Threats to Validity, tách rõ giới hạn `EIP-8037` / `D1.attest` / LSH. |
| **Report as a paper** (Part 6a–6c) | 1.5 | LNCS ≤ 15 trang, `\guidefalse`, Abstract gọn rõ, bảng/hình sinh trực tiếp từ `results/`, `references.bib` đầy đủ kể cả `@misc` repo nhóm. |
| **Source code & results package** (Part 4 & 6d) | 1.5 | `README.md` đủ mọi mục Part 6d, 1 lệnh `make results`, `results/DEVIATIONS.md` nằm trong `results-kit`, tag mới `v2.0-final` (giữ `v1.0-report`), không lộ bí mật. |
| **Presentation & Q&A** (Part 5) | 1.0 | `slides_v2` đúng 16 slide chính (12 phút) + 17 phụ lục, headline dạng kết luận, có Assessment box & Result ID khớp `results/tables/`, `defense_qa.md` đầy đủ. |
