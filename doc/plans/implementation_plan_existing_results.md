# Implementation plan: Hoàn thiện X-SPIDE-G với kết quả hiện có

Ngày lập: 07/12/2026. Kế hoạch dựa trên bảy đề xuất hoàn thiện đã trao đổi và ba tài liệu góp ý trong `doc/archive/week5/`.

Mục tiêu là hoàn thiện một đồ án thực nghiệm có thể kiểm chứng: mỗi kết luận có nguồn bằng chứng, mỗi phép đo được gọi đúng tên, giới hạn được công bố nhất quán và gói bàn giao được tạo từ nguồn hiện tại. Công việc tập trung vào tài liệu, nguồn sinh nội dung, khả năng tái lập và đóng gói.

File này là kế hoạch thực hiện. Các checkbox là công việc dự kiến; việc tạo kế hoạch không có nghĩa các phase đã được triển khai hoặc nghiệm thu.

**Cập nhật triển khai 07/12/2026:** người dùng đã yêu cầu thực hiện Phase 0 và commit kết quả, thay cho giới hạn không tự commit của kế hoạch ban đầu trong phạm vi lượt này. Phase 0 đã hoàn tất; xem [hồ sơ thực hiện và Gate P0](phase0_execution.md), baseline và log tại `build/completion/`. Các phase 1–8 chưa triển khai. Quan sát gốc được kiểm tra bảo toàn bằng SHA-256; không chạy thêm thực nghiệm.

**Cập nhật Phase 1, 07/12/2026:** người dùng tiếp tục yêu cầu triển khai và commit Phase 1. Đã chốt phạm vi, ba nhóm đóng góp, năm verdict và bảng protocol × model family có locator CSV; xem [hồ sơ Phase 1 và Gate P1](phase1_execution.md). P1.1–P1.6 hoàn tất, các phase 2–8 chưa triển khai. Baseline/kết quả thực nghiệm gốc được giữ nguyên; kiểm tra mới được lưu tách khỏi hồ sơ lịch sử.

**Cập nhật Phase 2, 07/12/2026:** người dùng yêu cầu triển khai và commit Phase 2. Đã hiệu chỉnh C1–C5 và nguồn sinh theo bằng chứng, giữ số liệu/IDs/kết luận thống kê; xem [hồ sơ Phase 2 và Gate P2](phase2_execution.md). P2.1–P2.7 hoàn tất; 23 test artifact/thống kê đạt, preview nguồn sinh được đối chiếu số, checksum quan sát gốc giữ nguyên. Các phase 3–8 chưa triển khai; chưa xác nhận build/render hoặc gói cuối.

**Cập nhật Phase 3, 07/12/2026:** Đã bắt đầu đồng bộ tiêu đề, abstract, kết luận và nguồn slides; bảo toàn 3.342 file theo baseline. P3.5 và nghiệm thu tổng thể còn mở để rà soát toàn bộ narrative; PDF và bố cục chưa được xác minh do lỗi MiKTeX. Chi tiết tại [hồ sơ Phase 3](phase3_execution.md). Các phase 4–8 chưa triển khai.

**Hoàn tất nội dung Phase 3, 07/12/2026:** Tiếp tục từ commit `2db703e`, đã rà soát P3.5 và đồng bộ introduction/contributions, methodology, results, discussion, conclusion cùng nội dung/notes do generator slides tạo ra. P3.1–P3.8 đã hoàn tất ở mức nguồn nội dung; metadata `CITATION.cff` dùng cùng tiêu đề. Kiểm tra mới: 23 test đạt, 31 manifest entries hợp lệ, preview 23 slides; 3.342 file baseline và 148 file results/configs không đổi. Compile mới vẫn bị chặn bởi quyền truy cập MiKTeX; chưa xác nhận PDF, bố cục hoặc giới hạn 15 trang. Các gate build/render/package của Phase 8 vẫn mở, các phase 4–8 chưa triển khai. Xem hồ sơ Phase 3 để phân biệt nghiệm thu nội dung với phần trình bày chưa xác minh.

**Hoàn tất Phase 4, 07/12/2026:** Người dùng yêu cầu triển khai và commit Phase 4 từ `794b7cb`. P4.1–P4.10 đạt: đồng bộ trạng thái/giới hạn và annotation lịch sử; tái sinh claim/traceability bằng lệnh hẹp, giữ số/IDs/locators. Kiểm tra mới: 28 test đạt, 31 manifest entries hợp lệ, preview 23 slides. SHA-256 giữ nguyên 3.342 file baseline, 145 file results/configs ngoài ba file dẫn xuất sửa prose, và 32 hồ sơ completion trước. Hai baseline gốc không đổi. Xem [hồ sơ và Gate P4](phase4_execution.md), [trạng thái evidence hiện hành](../research/evidence_status.md). Phase 5–8 chưa triển khai; PDF/render/package và giới hạn MiKTeX vẫn mở.

**Hoàn tất Phase 5, 07/12/2026:** Người dùng yêu cầu triển khai và commit Phase 5 từ `c909fcd`. P5.1–P5.7 đạt: bảng D1/D2/D3 chuẩn trong report; đồng bộ LNCS/slides và tài liệu blockchain/demo; phân biệt view gas, receipt latency, dữ liệu chưa đo và giới hạn bảo mật/UI. Đối chiếu code/T5 cho thấy auditor hợp lệ có thể sửa phiếu sau quorum; sửa diễn giải “finalized lock”, không đổi contract, kết quả hay verdict. Kiểm tra mới: 5 test E5/traceability đạt, 31 manifest entries hợp lệ, preview chữ/notes 23 slides. Bảo toàn 3.342 file baseline, toàn bộ 148 file trong snapshot results/configs (ba derived outputs giữ bản Phase 4), và 37 hồ sơ completion trước. Xem [hồ sơ và Gate P5](phase5_execution.md). Phase 6–8 chưa triển khai; build/render/package và UI React tương tác chưa nghiệm thu.

**Hoàn tất Phase 6, 07/12/2026:** Người dùng yêu cầu triển khai và commit Phase 6 từ `0bde983`. P6.1–P6.8 đạt: tách ba luồng artifact/regeneration/research; sửa mô tả side effects và hướng dẫn React/build; rà test/verifier, khôi phục giới hạn fork attribution ở nguồn slide 10 để giữ kiểm tra C02. Kiểm tra mới: 23 test data/model/stats + 4 E5 artifact + 6 deliverable đạt (**33 passed**), manifest đủ 31 entries, React production build thành công và giữ nguyên bytes ba file dist. Preview 23 slides, 20 đối chiếu nguồn/OOXML đạt. Bảo toàn 3.342 file baseline, snapshot 148 results/configs và 42 hồ sơ completion trước; không tái chạy nghiên cứu hoặc ghi quan sát mới. Xem [hồ sơ và Gate P6](phase6_execution.md). Phase 7–8 chưa triển khai; PDF/render/package và UI tương tác vẫn chưa nghiệm thu.

**Triển khai Phase 7, 07/12/2026:** Người dùng yêu cầu thực hiện và commit từ `884b66e`. Đã tạo [ma trận phản hồi](../reports/feedback_response.md) gồm 24 nhóm FB-01–FB-24, đối chiếu đủ 22 trang của ba PDF, code/tài liệu và kết quả sau Phase 6. P7.1–P7.5 và P7.6a hoàn tất; P7.6/P7.6b còn mở vì liên kết/hash sản phẩm cuối chỉ bổ sung khi Phase 8 xong. Ghi rõ thiếu ba script thu thập “đi kèm” và gói e0/, không triển khai ngoài phạm vi. Link/asset check, 31 manifest entries và một test traceability đạt; 3.342 file baseline, snapshot 148 results/configs và 47 hồ sơ completion trước giữ nguyên. Xem [hồ sơ Phase 7](phase7_execution.md). Không gọi đây là hoàn tất nghiệm thu toàn bộ Phase 7 hoặc Phase 8.

## 1. Quyết định phạm vi

### 1.1. Phạm vi đã được người dùng xác định

- Sử dụng dữ liệu, splits, mô hình, kết quả ML, gas, latency, security và evidence đã có trong repo.
- Hoàn thiện cách trình bày, đối chiếu claim với bằng chứng, đồng bộ tài liệu và nguồn sinh của tài liệu.
- Giữ cả kết quả tích cực, kết quả âm, kết quả không kết luận được và tiêu chí không đạt.
- Giữ định dạng báo cáo môn học LNCS hiện tại; không chuyển sang bài IEEE sáu trang hoặc chuẩn bị nộp hội nghị trong đợt này.
- Có thể tính lại bảng, hình và summary từ quan sát đã đóng băng khi cần đồng bộ. Việc đó phải giữ nguyên kết quả số và không tạo thêm thực nghiệm.
- Có thể chạy kiểm tra artifact, test phần mềm và build để xác minh sản phẩm. Phân biệt các kiểm tra này với thực nghiệm nghiên cứu và phép đo bổ sung.

### 1.2. Ngoài phạm vi phiên bản hoàn thiện

- Thu thập timestamp/creation block, creator/factory, đối chiếu Etherscan–BigQuery–Blockscout.
- P4/P4a, rolling origin, temporal holdout mới hoặc PA2 leave-cluster-out mới.
- Sweep Jaccard `0,80/0,85/0,90/0,95`, đo residual similarity, tạo tập test chung T* và cluster bootstrap mới.
- Bổ sung P2 exact cho XGBoost, Random Forest, MLP; huấn luyện lại hoặc mở rộng ma trận ML.
- Kiểm toán nhãn độc lập, Cohen's kappa, sửa nhãn và chạy lại mô hình.
- Mở rộng bộ dữ liệu ngoài, thêm nguồn dữ liệu hoặc thu thập Ponzi mới.
- Đo thêm D3 batch latency, live E2E, gas hoặc lượt MetaMask còn thiếu.
- Đổi thuật toán, hyperparameter, ngưỡng dự đoán, ngưỡng clone, contracts hoặc cơ chế quản trị.
- Tự commit, tạo tag, push, tạo release, triển khai hợp đồng hoặc gửi giao dịch testnet.

Các mục này được ghi là giới hạn/hướng phát triển, không được xem là điều kiện chặn hoàn thành phiên bản hiện tại. Giữ nguyên bản PDF góp ý và tài liệu lịch sử trong archive.

### 1.3. Điều kiện hoàn thành

Hoàn thành sản phẩm và đạt giả thuyết là hai việc khác nhau. Sản phẩm có thể hoàn thiện khi báo cáo trung thực một giả thuyết bị bác bỏ hoặc một phép đo chưa được thực hiện.

Phiên bản được nghiệm thu khi: claim khớp phạm vi bằng chứng; số liệu nhất quán; quan sát gốc được bảo toàn; các kiểm tra được chọn có kết quả và log; báo cáo/slides/gói bàn giao đồng bộ; mọi phần chưa xác minh được nêu cụ thể.

## 2. Hiện trạng làm đầu vào

Các thông tin dưới đây đến từ lần đối chiếu trước trong cùng cuộc trao đổi. Phase 0 phải kiểm tra lại trạng thái file trước khi sửa vì working tree đang có thay đổi chưa commit.

| Hạng mục | Bằng chứng hiện có | Giới hạn phải giữ |
|---|---|---|
| Corpus | 7.446 hợp đồng, 880 Ponzi; 6.417 trường hợp bỏ CBOR | Creation block có dữ liệu ở 0/7.446 dòng |
| Clone | 6.145 cụm exact; 4.711 cụm near tại 0,90 | LSH là tìm kiếm gần đúng; chưa đo cặp bị bỏ sót |
| Mixed labels | 10 cụm exact; 24 cụm near, 131 hợp đồng trong các cụm near mâu thuẫn | Chưa có kiểm toán nhãn độc lập; JSON summary chỉ lưu 15 cụm near đầu |
| LightGBM | Random 0,9251; exact 0,9051; near 0,8767 PR-AUC | Các fold giữa giao thức không giống nhau |
| Multi-family | XGBoost/RF/MLP có random, near, +BIGRAM, +GSEM | Chưa có P2 exact cho ba họ này |
| Features | E4b +0,0227; E4c +0,0075 so E1 | E4b đạt kiểm định đã đăng ký; E4c không cải thiện có ý nghĩa |
| External | E6: 10 Ponzi + 97 non-Ponzi, PR-AUC 0,6169 | Sanity check; không xác nhận khả năng tổng quát hóa rộng |
| On-chain | D1/D2/D3, threat model, security logs, bằng chứng hash/tamper | Attestation không chứng minh dự đoán ML hoặc nhãn là đúng |
| Gas | D1 Cancun 484.818; D3 N=100 Cancun/L2 4.148,1; Sepolia 15.474,7 gas/case | D1 vượt 250k; D3 N=100 không đạt 10k trên Sepolia L1 |
| Latency | D1.attest Sepolia median 10,56 s; Arbitrum Sepolia 1,21 s | Không phải latency toàn quy trình D3; n=30/network |
| Kiểm tra lịch sử | Hồ sơ 03/12 ghi 61 test đạt, 250 fuzz traces | Không đổi thành kết quả chạy mới; manual UI vẫn 1/5 |
| Kiểm tra trong lượt audit trước | 31 manifest entries đầy đủ; 23 test dữ liệu/mô hình/thống kê đạt | Không phải full test suite, kiểm chứng nhân quả hoặc chạy lại toàn bộ hợp đồng |

Nguồn chính: [data audit](../reports/data_audit.md), [RQ1](../reports/rq1_reproduction.md), [RQ2](../reports/rq2_results.md), [RQ3](../reports/rq3_onchain.md), [deviations](../research/DEVIATIONS.md), [validation lịch sử](../../results/logs/week5_validation.json).

## 3. Tổ chức phase và phụ thuộc

| Phase | Kết quả cần đạt | Liên hệ bảy đề xuất | Phụ thuộc |
|---|---|---|---|
| 0 | Đường cơ sở và phạm vi dữ liệu bất biến | Hỗ trợ toàn bộ | Không |
| 1 | Phạm vi, đóng góp và tiêu chí hoàn thành rõ ràng | Đề xuất 1 | 0 |
| 2 | Claim và nguồn sinh nội dung được sửa đúng mức bằng chứng | Đề xuất 2 | 1 |
| 3 | Tiêu đề, abstract, nội dung chính và kết luận thống nhất | Đề xuất 3 | 2 |
| 4 | Tài liệu, trạng thái và provenance nhất quán | Đề xuất 4 | 2–3 |
| 5 | Phần blockchain được tổng hợp từ bằng chứng đã có | Đề xuất 5 | 2–4 |
| 6 | Quy trình tái lập và kiểm tra artifact hoạt động đúng phạm vi | Đề xuất 6 | 3–5 |
| 7 | Ma trận phản hồi góp ý và hồ sơ giới hạn hoàn chỉnh | Đề xuất 7 | 1–6 |
| 8 | Build cuối, kiểm tra trực quan và bàn giao | Nghiệm thu chung | 0–7 |

Thực hiện theo thứ tự trên. Khi phát hiện nguồn sinh có thể ghi đè nội dung đã sửa, quay lại phase sở hữu nguồn sinh rồi mới tạo lại đầu ra.

## 4. Phase 0 — Thiết lập đường cơ sở

### Mục đích

Xác định chính xác trạng thái bắt đầu, bảo toàn thay đổi đang có của người dùng và phân biệt quan sát gốc với nội dung được phép chỉnh sửa.

### Đầu việc

- [x] P0.1. Đọc `git status`, hướng dẫn repo và danh sách file cần sửa. Ghi nhận việc chuyển tài liệu sang `doc/`; không khôi phục các đường dẫn cũ chỉ vì Git báo deleted.
- [x] P0.2. Ghi HEAD và trạng thái dirty. HEAD là mốc tham chiếu, không được mô tả là đại diện đầy đủ working tree chưa commit.
- [x] P0.3. Lập checksum baseline cho quan sát thực nghiệm trước khi chạy bất kỳ script sinh/đóng gói nào.
- [x] P0.4. Lập danh sách nguồn đang được duy trì, nguồn sinh và sản phẩm build. Ghi những chỗ hard-code claim trong script.
- [x] P0.5. Ghi môi trường và công cụ có sẵn: Python/venv, Node/npm, pdfLaTeX/BibTeX, PDF renderer và khả năng xem slides.
- [x] P0.6. Ghi riêng kết quả kiểm tra lịch sử và kiểm tra vừa thực hiện; không kế thừa PASS như kết quả của lượt triển khai mới.

### Phân loại dữ liệu

| Loại | Ví dụ | Cách xử lý |
|---|---|---|
| Quan sát/provenance cần bảo toàn | `results/raw/`, logs gốc, CSV folds/benchmarks, `data/manifest.json`, `splits/`, mô hình đóng băng, evidence, deployments | Giữ nguyên bytes; bổ sung giải thích ở tài liệu đang duy trì |
| Dữ liệu đầu vào đã xử lý | `data/processed/`, features và labels hiện có | Không rebuild/đổi nhãn trong kế hoạch này |
| Kết quả dẫn xuất | `results/processed/`, `results/tables/`, `results/figures/`, traceability | Chỉ tái sinh từ cùng quan sát; kiểm tra số liệu không đổi |
| Tài liệu đang duy trì | `README.md`, `doc/reports/`, `doc/design/`, `doc/research/CLAIM_EVIDENCE.md`, phần cập nhật của deviations | Sửa phạm vi, cách diễn giải và liên kết |
| Lịch sử | `doc/archive/`, preregistration gốc, log và ghi chú thực nghiệm theo thời điểm | Bảo toàn nội dung lịch sử; thêm ghi chú có ngày ở tài liệu phù hợp |
| Sản phẩm build | `build/week5/`, `web/dist/` | Tạo từ nguồn; không lấy sửa trực tiếp bản build làm cách sửa chính |

### Sản phẩm và nghiệm thu

Lưu baseline và log triển khai dự kiến dưới `build/completion/`, tách khỏi staging `build/week5/`. Định dạng raw baseline là JSON ánh xạ đường dẫn tương đối từ repo sang SHA-256, tương thích `verify_week5_consistency.py --raw-baseline`.

Gate P0: có baseline trước chỉnh sửa, có danh sách file bảo toàn và có danh sách thay đổi sẵn của người dùng. Không dùng reset/clean để làm working tree sạch.

## 5. Phase 1 — Chốt phạm vi và đóng góp

### Đầu việc

- [x] P1.1. Viết phạm vi phiên bản vào research report và mô tả ngắn trong README.
- [x] P1.2. Chốt ba nhóm đóng góp: đánh giá theo giao thức clone; so sánh biểu diễn trên các cấu hình đã chạy; ứng dụng risk attestation có thể kiểm chứng.
- [x] P1.3. Giữ hệ thống RQ/hypothesis lịch sử và các ID đã dùng trong bảng/log. Không thay bằng RQ1–RQ4 mới của bản đề xuất hội nghị.
- [x] P1.4. Phân biệt trạng thái hoàn thành artifact với kết luận của giả thuyết. Đối chiếu hồ sơ hiện tại: RQ1/RQ2b inconclusive, RQ2a/RQ3a supported, RQ3b rejected trong phạm vi đã đăng ký.
- [x] P1.5. Chuyển các mở rộng đã loại khỏi phạm vi thành giới hạn/hướng phát triển, không gắn hạn phải làm hoặc trạng thái đang triển khai.
- [x] P1.6. Chuẩn bị bảng protocol × model family chỉ đánh dấu ô có CSV thực tế. P1/P2/P3 là tên đối chiếu; giữ locator E1-S0/E1-S1/E1 của repo.

### File dự kiến

[README](../../README.md), [final report](../reports/final_report.md), [design](../design/design_v2.md), [deviations](../research/DEVIATIONS.md).

### Nghiệm thu

Người đọc nhận ra đây là nghiên cứu với kết quả hiện có; không hiểu rằng nhóm cam kết thực hiện roadmap AITI. Không có ô P2 exact của XGB/RF/MLP bị ghi là đã chạy.

## 6. Phase 2 — Hiệu chỉnh claim và nguồn sinh

### Quy tắc diễn đạt

| Chủ đề | Cách trình bày mục tiêu | Ranh giới phải nêu |
|---|---|---|
| Clone | Clone-aware evaluation tại ngưỡng Jaccard 0,90 | Không bảo đảm tìm hết near-clone |
| Chênh lệch 0,0484 | Chênh lệch PR-AUC random → near-grouped dưới cùng ngân sách tuning | Chưa cô lập hiệu ứng rò rỉ thuần bằng test chung |
| 0,0201 và 0,0283 | Chênh lệch tuần tự giữa random/exact/near | Không mô tả là phân rã nhân quả đã được chứng minh |
| Multi-family | Xu hướng quan sát nhất quán trên bốn họ đã thử | Không suy rộng sang mọi kiến trúc |
| GSEM | Chưa cho cải thiện có ý nghĩa khi thêm vào E1 trong cấu hình hiện tại | Không kết luận CFG luôn vô ích |
| E6 | Code-only sanity check với 10 Ponzi và CI rộng | Không gọi là xác nhận tổng quát hóa mạnh |
| Mixed labels | Cụm có nhãn khác nhau cần kiểm toán | Không suy ra các nhãn đó chắc chắn sai |
| MinHash threshold | Thiết lập đã sử dụng và giải thích lịch sử 0,85/0,90 | Chưa chứng minh 0,90 tối ưu |
| Attestation | Bảo toàn commitment, lịch sử và đồng thuận của auditor | Không chứng minh ground truth hoặc độ chính xác ML |

### Đầu việc

- [x] P2.1. Quét các cụm từ `clone-leakage-free`, `leak-free`, `pure clone leakage`, `causal decomposition`, `architecture-invariant` và các câu có nghĩa tương đương.
- [x] P2.2. Phân biệt phép kiểm tra không giao nhau của group ID với bảo đảm không có cặp near-clone bị bỏ sót.
- [x] P2.3. Sửa claim C1–C5 trong tài liệu và nguồn sinh, giữ Result ID, metric ID, công thức và giá trị thực nghiệm.
- [x] P2.4. Sửa phần mô tả có thể tái sinh overclaim trong `scripts/aggregate.py`, `scripts/build_phase8_traceability.py`, caption/label của figures nếu có và các script dựng slides.
- [x] P2.5. Kiểm tra comment/docstring hoặc summary prose trong `src/` có đưa claim sai vào đầu ra tương lai. Chỉ sửa nội dung mô tả cần thiết; không đổi thuật toán hay luồng train.
- [x] P2.6. Cập nhật strength/missing-evidence trong claim–evidence theo từng claim. Giữ kết luận thống kê hợp lệ trong cùng giao thức.
- [x] P2.7. Kiểm tra lại diễn giải random vs grouped: mỗi seed đều có OOF trên cùng corpus, nhưng các fold và train context khác nhau. Không viết thành hai corpus hoàn toàn khác nhau.

### Nguồn cần đọc/sửa có chọn lọc

[Claim–evidence](../research/CLAIM_EVIDENCE.md), [RQ1](../reports/rq1_reproduction.md), [aggregate](../../scripts/aggregate.py), [traceability builder](../../scripts/build_phase8_traceability.py), [figure builder](../../scripts/make_figures.py), [model summary source](../../src/models/run_phase4_experiments.py).

Không chạy `export_from_repo.py` để sửa prose: exporter có thể ghi lại raw/logs. Chuỗi cũ trong quan sát lịch sử được bảo toàn và giải thích bằng ghi chú, không thay thế hàng loạt.

### Nghiệm thu

Không còn claim tuyệt đối không được hỗ trợ trong nội dung đang duy trì hoặc nguồn sinh được sử dụng. Số liệu, thống kê, splits, mô hình và evidence không đổi. Quét text không coi một câu trích dẫn lịch sử hoặc câu phủ định overclaim là lỗi tự động.

## 7. Phase 3 — Hoàn thiện câu chuyện trong báo cáo và slides

### Đầu việc

- [x] P3.1. Đồng bộ tiêu đề giữa report, README, slides và metadata đang được duy trì. Tiêu đề làm việc đề xuất: **X-SPIDE-G: Clone-Aware Evaluation of Smart Ponzi Detection and On-Chain Risk Attestation**.
- [x] P3.2. Viết lại abstract theo thứ tự: vấn đề → cách đánh giá đã làm → kết quả biểu diễn → attestation → phạm vi kết luận.
- [x] P3.3. Giảm mật độ mã E4b/D3/T13 trong abstract; chỉ giữ số và ký hiệu cần thiết để hiểu kết quả.
- [x] P3.4. Tách câu gas D3 khỏi câu latency D1.attest. Nêu môi trường và quy mô mẫu khi trình bày các phép đo.
- [x] P3.5. Đồng bộ introduction/contributions, methodology, results, discussion và conclusion với claim đã hiệu chỉnh ở Phase 2.
- [x] P3.6. Giữ nguyên kết quả âm và sự khác nhau giữa giá trị giải thích của GSEM với khả năng cải thiện chỉ số dự đoán.
- [x] P3.7. Giữ tên model/feature/config nhất quán. Phân biệt thời gian trích feature, local E2E diagnostic, thời gian receipt và quy trình có người ký ví.
- [x] P3.8. Kiểm tra nội dung slides qua nguồn editable và script dựng; không sửa riêng PPTX trong `build/`.

### File dự kiến

[LNCS source](../week5/report/main.tex), [bibliography](../week5/report/references.bib), [final report](../reports/final_report.md), [slide source](../week5/slides_source.pptx), [slide updater](../../scripts/update_week5_slides.py), [slide sync](../../scripts/sync_week5_content.py).

Không đưa thêm nghiên cứu liên quan chưa được kiểm tra chỉ để làm đầy danh mục. Không thêm tuyên bố về tính mới, thứ hạng hoặc lịch hội nghị chưa xác minh.

### Nghiệm thu

Tiêu đề–abstract–contributions–conclusion thống nhất về phạm vi. Abstract không gán 10,56 s cho D3; không coi sanity check là formal external validation. Giữ template LNCS và giới hạn 15 trang hiện có.

**Trạng thái Gate P3:** Đạt phần nội dung nguồn và preview chữ của slides; giữ template LNCS. Chưa nghiệm thu phần PDF/bố cục/15 trang vì compile MiKTeX thất bại. Đây là phần còn mở của build/render Phase 8, không phải một kết quả PASS được kế thừa từ bản PDF cũ.

## 8. Phase 4 — Đồng bộ trạng thái, giới hạn và provenance

### Đầu việc

- [x] P4.1. Rà soát toàn bộ `doc/reports/`, `doc/design/`, `doc/research/`, README và các metadata/caption đang dùng để xuất bản.
- [x] P4.2. Ghi rõ S3 chưa chạy và 0% block coverage; bỏ cách diễn đạt tuyệt đối rằng dữ liệu thời gian không thể thu thập.
- [x] P4.3. Với lệch F1, giữ các phép so sánh đã có; đổi phần nguyên nhân chưa được chứng minh thành giả thuyết giải thích/chưa xác định.
- [x] P4.4. Giữ lịch sử khác nhau giữa 25 fuzz traces ngày 21/11 và confirmation 250 traces ngày 03/12. Không gộp hai lần chạy hoặc thay metadata cũ.
- [x] P4.5. Giữ manual UI 1/5 và giới hạn các batch E2E; năm timing local không được dùng để bù lượt UI còn thiếu.
- [x] P4.6. Thống nhất gas: D1 không đạt 250k; D3 N=100 đạt trên Cancun/L2, không đạt 10k trên Sepolia L1. Phân biệt testnet fee tham khảo với mainnet cost.
- [x] P4.7. Thay diễn giải khẳng định EIP-8037 đã kích hoạt bằng kết quả gas Sepolia quan sát được và nguyên nhân chưa xác minh. Với frozen configs/logs, giữ bytes và thêm locator giải thích; chỉ sửa metadata đang được duy trì khi đã xác định nó không phải quan sát bất biến.
- [x] P4.8. Thêm cập nhật có ngày cho câu lịch sử “chưa được cung cấp góp ý giảng viên”, trỏ tới ba PDF đã có; bảo toàn ý nghĩa lịch sử tại thời điểm ghi.
- [x] P4.9. Đổi các follow-up đã quá hạn thành trạng thái lịch sử/chưa thực hiện hoặc ngoài phạm vi phiên bản. Không đặt lại hạn tương lai khi chưa có quyết định thực hiện.
- [x] P4.10. Tái sinh traceability/claim tables sau khi sửa generator, rồi so sánh trường số với baseline. Không đổi ID chỉ vì đổi wording.

### File trọng tâm

[Deviations](../research/DEVIATIONS.md), [RQ3](../reports/rq3_onchain.md), [defense Q&A](../reports/defense_qa.md), [threat model](../design/threat_model.md), [traceability](../reports/traceability_matrix.md), [gas config](../../configs/T5-01.yaml), [manifest](../../results/RESULTS_MANIFEST.csv).

### Nghiệm thu

Cùng một sự kiện không có hai trạng thái trái ngược trong tài liệu hiện hành. Bảng và caption khớp nguồn; mọi annotation cũ trong raw/log có giải thích ở tài liệu hiện hành. Không thay historical verdict để làm kết quả trông tốt hơn.

## 9. Phase 5 — Hoàn thiện phần blockchain

### Đầu việc

- [x] P5.1. Tạo một bảng D1/D2/D3 chuẩn trong report, tái dùng nội dung ngắn tương ứng ở manuscript/slides.
- [x] P5.2. Mỗi hàng nêu: đơn vị được attest, state/commitment trên chuỗi, dữ liệu ngoài chuỗi cần có, cách kiểm chứng, gas theo môi trường và latency đúng phép đo.
- [x] P5.3. Dẫn số view gas kiểm chứng Merkle đã có với đúng đơn vị và bối cảnh. Phân biệt eth_call không trả phí giao dịch với tài nguyên EVM và chi phí vận hành.
- [x] P5.4. Ghi “chưa đo” cho thời gian chờ tích lũy N và latency toàn quy trình D3; không suy ra từ D1 hoặc local timing.
- [x] P5.5. Đồng bộ giới hạn owner EOA, >=k auditor bị chiếm quyền/thông đồng, RPC và mất dữ liệu IPFS/Git.
- [x] P5.6. Kiểm tra giới hạn của test coverage: 58/58 explicit assert branches là phạm vi đã báo cáo, không phải bằng chứng an toàn tuyệt đối của hệ thống.
- [x] P5.7. Phân biệt walkthrough Streamlit lịch sử với React/Starlette demo hiện tại. Không gắn bằng chứng UI lịch sử cho giao diện mới khi chưa có bằng chứng tương ứng.

### File dự kiến

[Contract spec](../design/contract_spec.md), [threat model](../design/threat_model.md), [security review](../design/security_review.md), [RQ3](../reports/rq3_onchain.md), [demo guide](../guides/defi_firewall_demo_guide.md), [API](../../src/firewall_api/app.py), [web app](../../web/src/App.tsx).

### Nghiệm thu

Người đọc biết registry chứng minh được điều gì, phụ thuộc dữ liệu nào và phép đo nào còn thiếu. Không cần đổi contract, triển khai mới, ký ví hay gửi giao dịch để hoàn thành phase này.

## 10. Phase 6 — Chuẩn hóa tái lập và kiểm tra kỹ thuật

### Đầu việc

- [x] P6.1. Viết ba luồng hướng dẫn riêng: kiểm tra artifact đã có; tái sinh bảng/hình; chạy lại nghiên cứu như một khả năng của repo nằm ngoài đợt hoàn thiện.
- [x] P6.2. Rà soát tác dụng phụ của lệnh trước khi đưa vào quick start. `scripts.run_all --mode verify` hiện có thể refit E1 và chạy lại local gas suite; không gọi đó là chỉ đọc artifact.
- [x] P6.3. Chọn luồng artifact verification bằng các kiểm tra đầu ra hiện có, không tự chạy phase1–phase7 hoặc `make verify` cho đợt này.
- [x] P6.4. Sửa đường dẫn cũ trong tài liệu đang duy trì. Với raw/log lịch sử, dùng bảng ánh xạ đường dẫn của documentation index.
- [x] P6.5. Xác minh `web/package.json` và hướng dẫn build/demo khớp React/Starlette hiện tại. Chạy web build trước test Phase 8 có yêu cầu `web/dist/index.html`.
- [x] P6.6. Rà soát các test/verifier hard-code vị trí slide, label bảng, số Result ID hoặc câu cũ. Chỉ sửa giả định thực sự thay đổi; không bỏ kiểm tra để che sai lệch.
- [x] P6.7. Kiểm tra semantic claim, số liệu, link và build bằng các công cụ hiện có. Chỉ thêm test nếu một thay đổi logic thực sự cần bảo vệ; không tạo test chỉ để buộc prose phải giống một câu cố định.
- [x] P6.8. Lưu lệnh, exit code, thời điểm, phạm vi và kết quả dưới `build/completion/`. Không ghi đè JUnit/validation lịch sử.

### Bộ kiểm tra ưu tiên dự kiến

Các lệnh sau để người triển khai chạy ở phase tương ứng, chưa được thực hiện bởi việc tạo kế hoạch.

```powershell
# Chạy từ repository root, dùng môi trường dự án hiện có.
.\.venv\Scripts\python.exe scripts/check_documentation.py
.\.venv\Scripts\python.exe scripts/reproduce_all.py --validate-only

# Kiểm tra thống kê và artifact đã đóng băng; không chạy full ML sweep.
.\.venv\Scripts\python.exe -m pytest tests/stats tests/models/test_phase2_outputs.py tests/models/test_phase4_outputs.py tests/models/test_multi_baseline_outputs.py tests/data/test_phase1_outputs.py -q -p no:cacheprovider --disable-warnings

# Build giao diện bằng dependency đã có; cài dependency chỉ khi thiếu.
npm --prefix web run build

# Chạy sau web build và sau khi traceability đã được đồng bộ.
.\.venv\Scripts\python.exe -m pytest tests/test_phase8_deliverables.py -q -p no:cacheprovider --disable-warnings
```

Nếu thay đổi phạm vi diễn giải gas/latency, chạy thêm `tests/contracts/test_phase7_outputs.py` sau khi đọc fixture và xác nhận không có live transaction. Nếu thay đổi code demo, chỉ chạy nhóm firewall/evidence liên quan sau khi kiểm tra side effects; mọi kiểm tra cần tạo local evidence phải ghi vào thư mục tạm, không thay canonical evidence.

Không mặc định chạy full contracts/fuzz hoặc full pytest cho thay đổi prose. Hồ sơ test lịch sử vẫn được trích đúng ngày; chỉ mở rộng kiểm tra khi có code thay đổi, lỗi mới hoặc nghi vấn chưa giải quyết.

### Nghiệm thu

Lệnh kiểm tra được chọn chạy được hoặc có lý do cụ thể cho từng mục bị chặn. PASS chỉ có nghĩa trong phạm vi kiểm tra; không dùng việc 31 file tồn tại để kết luận mọi claim khoa học đã đúng.

## 11. Phase 7 — Viết ma trận phản hồi góp ý

### Sản phẩm dự kiến

Tạo `doc/reports/feedback_response.md` và liên kết từ documentation index. Đây là file dự kiến tạo khi triển khai, chưa tồn tại chỉ vì được nhắc trong kế hoạch.

### Đầu việc

- [x] P7.1. Gán ID FB-01… cho các nhóm góp ý; ghi PDF, trang/mục, cách hiểu, hiện trạng, xử lý và evidence locator.
- [x] P7.2. Dùng trạng thái nhất quán: đã xử lý; đã có một phần/đã làm rõ; ngoài phạm vi phiên bản; chưa xác minh.
- [x] P7.3. Phân biệt xử lý bằng sửa diễn giải với bổ sung thực nghiệm. Không ghi “đã khắc phục clone leakage” khi chỉ đổi thuật ngữ.
- [x] P7.4. Ghi lại các nhận xét cần hiệu chỉnh theo repo: P2 chưa đủ bốn họ; có giải thích lịch sử ngưỡng; đã khảo sát một phần lệch F1; đã có threat model; đã có near-clone dedup dữ liệu ngoài.
- [x] P7.5. Ghi thiếu script thu thập “đi kèm” như hiện trạng bàn giao, không tự triển khai script ngoài phạm vi.
- [x] P7.6. Đối chiếu toàn bộ ma trận với code/tài liệu sau Phase 6 và bổ sung liên kết đến sản phẩm cuối khi Phase 8 xong.
- [x] P7.6a. Đã đối chiếu ma trận với nguồn sau Phase 6; bảng bàn giao liên kết nguồn canonical và chỉ rõ trạng thái chờ của binary/kit/ZIP.
- [x] P7.6b. Sau Phase 8, bổ sung locator/hash sản phẩm cuối đã render/verify, cập nhật FB-24 và đóng P7.6. Không dùng release cũ hoặc đường dẫn dự kiến để đánh dấu hoàn tất.

### Mẫu một dòng

| ID | Góp ý | Hiện trạng | Xử lý trong phiên bản này | Bằng chứng | Trạng thái |
|---|---|---|---|---|---|
| FB-01 | Không đủ cơ sở gọi clone-leakage-free | Có grouped splits và LSH, chưa đo residual similarity | Đã sửa thuật ngữ/claim ở nguồn, không khẳng định exhaustive clone removal | Xem FB-01 trong [ma trận hiện hành](../reports/feedback_response.md) | Đã xử lý ở phạm vi thuật ngữ |

### Bao phủ tối thiểu

Ma trận phải có các nhóm: thuật ngữ clone; test chung/nhân quả; P2 theo family; ngưỡng Jaccard; S3/P4; external; kiểm toán nhãn; novelty của bigram; F1 reproduction; D1/D2/D3 guarantees; latency; gas/EIP attribution; cấu trúc bài/abstract; roadmap và sản phẩm khảo sát.

### Nghiệm thu

Mỗi nhóm góp ý được trả lời và truy được về bằng chứng hoặc quyết định phạm vi. Các hướng phát triển không bị trình bày như kết quả đã có hoặc việc đã hứa thực hiện trong đợt này.

## 12. Phase 8 — Build cuối và bàn giao

### Thứ tự thực hiện

1. Hoàn thành mọi chỉnh sửa canonical source, generator, ma trận phản hồi và locator.
2. Tái sinh các derived artifact bị ảnh hưởng. Nếu chỉ wording đổi, chọn lệnh hẹp thay vì rebuild mọi thứ.
3. So sánh giá trị số với baseline; kiểm tra checksum của quan sát bất biến.
4. Xác minh manifest có đúng Result ID, table label và vị trí slide hiện tại.
5. Stage portable kit, dựng slides, compile/package report theo thứ tự bên dưới.
6. Render và đọc toàn bộ trang PDF/slides mới; sửa nguồn và build lại phần bị ảnh hưởng nếu có lỗi.
7. Chạy consistency verifier trên gói cuối, kiểm tra ZIP và file hashes; xác nhận baseline bất biến lần cuối.
8. Ghi execution report/handoff với các mục đạt, chưa kiểm tra và bị chặn. Cập nhật checkbox plan đúng việc đã làm.

### Lệnh dựng dự kiến

```powershell
# Chỉ chạy nếu nội dung derived tương ứng đã sửa; số liệu phải giữ nguyên.
.\.venv\Scripts\python.exe scripts/aggregate.py claim-evidence
.\.venv\Scripts\python.exe scripts/build_phase8_traceability.py

# Stage hai thư mục generated; script có xóa/tạo lại staging do nó sở hữu.
.\.venv\Scripts\python.exe scripts/prepare_week5_release.py
.\.venv\Scripts\python.exe scripts/update_week5_slides.py --fuzz-complete
.\.venv\Scripts\python.exe scripts/build_week5_submission.py --compile-only
# Xuất PDF/PNG từ PPTX hiện tại và đọc đủ report/slides; tạo visual-review receipt.
# Xem doc/week5/README.md và hồ sơ Phase 8 cho lệnh/receipt thực tế.
.\.venv\Scripts\python.exe scripts/build_week5_submission.py --package-only

# Baseline phải đã được tạo ở Phase 0, không lấy baseline sau chỉnh sửa.
.\.venv\Scripts\python.exe scripts/verify_week5_consistency.py --raw-baseline build/completion/raw_baseline.json
```

`--fuzz-complete` dựa trên hồ sơ confirmation 03/12, không có nghĩa vừa chạy thêm 250 traces. Kiểm tra dependency native/LaTeX trước khi build; không sửa chính sách bảo mật của máy để vượt lỗi môi trường.

### Kiểm tra trực quan

- [x] P8.1. Đọc đủ các trang báo cáo sau build: không cắt chữ, tràn bảng, figure mờ hoặc caption sai phép đo.
- [x] P8.2. Kiểm tra abstract và conclusion bằng mắt sau xuất PDF, không chỉ đọc TeX.
- [x] P8.3. Đọc toàn bộ slides: cùng tiêu đề/phạm vi, bảng readable, số và nguồn khớp report.
- [x] P8.4. Giữ template LNCS, không vượt 15 trang; không còn citation/reference chưa resolve.
- [x] P8.5. Kiểm tra file build không còn sót binary cũ, ví dụ slide PDF optional từ bản trước. Chỉ đóng gói khi xác nhận cùng phiên bản; không đưa file cũ chỉ vì nó tồn tại.
- [x] P8.6. Kiểm tra portable kit đồng bộ với nguồn canonical và chạy validate-only từ bên trong kit.

### Provenance gói bàn giao

Builder trước Phase 8 gắn `source_commit=HEAD`, nhưng có thể đóng gói bytes của working tree dirty. Vì vậy phải lưu thêm trạng thái dirty và SHA-256 của source thực tế; không mô tả commit là tái tạo được toàn bộ gói khi các thay đổi chưa nằm trong commit.

Nếu manifest chính chưa biểu diễn được điều đó, bổ sung trường snapshot/hash hoặc một file provenance kèm gói và cập nhật verifier tương ứng. Đây là sửa metadata đóng gói, không chỉnh run provenance lịch sử. Không tự commit/tag để làm đẹp provenance.

### Sản phẩm bàn giao dự kiến

- Tài liệu nguồn đã sửa trong `doc/`, README và generators cần thiết.
- `doc/reports/feedback_response.md`.
- Báo cáo PDF, slides editable và gói LaTeX/submission trong `build/week5/` theo convention hiện có.
- Baseline, log kiểm tra, source snapshot hashes và execution report dưới `build/completion/`.
- Danh sách giới hạn/chưa xác minh còn lại; không có kết quả nghiên cứu mới.

Hoàn tất ngày 07/12/2026: [hồ sơ Phase 8](phase8_execution.md), [hash sản phẩm](../../build/completion/phase8_artifacts.json), [verification receipt](../../build/completion/phase8_verification.json). P7.6b/P7.6 và P8.1–P8.6 đã đóng sau build/render/kit/ZIP checks.

## 13. Bảng kiểm nghiệm thu cuối

| Gate | Tiêu chí đạt | Cách kiểm tra |
|---|---|---|
| A — Phạm vi | Không còn cam kết thực hiện roadmap mở rộng trong phiên bản này | Đọc scope, conclusion, deviations và feedback response |
| B — Claim | Mức khẳng định không vượt bằng chứng | Rà soát semantic và nguồn sinh; không chỉ grep |
| C — Số liệu | Metric, CI, verdict, đơn vị và sample size khớp nguồn | So bảng/report/slides với canonical CSV/JSON |
| D — Quan sát | Raw, folds, splits, model và evidence baseline giữ nguyên | SHA-256 comparison và diff |
| E — Tái lập | Luồng artifact verification rõ ràng và chạy được | Log lệnh, manifest validation, test được chọn |
| F — Trình bày | Report/slides đọc được, đúng template và giới hạn | Compile, render và xem toàn bộ trang |
| G — Đóng gói | Source, binary, kit, ZIP và provenance cùng phiên bản | Consistency verifier, archive/hash checks |
| H — Phản hồi | Mọi nhóm góp ý được xử lý hoặc ghi giới hạn | Feedback response có locator và trạng thái đúng |

Chỉ đánh dấu phase hoàn thành khi sản phẩm và gate của phase đã được kiểm tra. Một test thất bại vì môi trường hoặc công cụ thiếu phải ghi là bị chặn/chưa xác minh, không chuyển thành PASS hoặc thay bằng kết quả lịch sử.

## 14. Rủi ro và cách xử lý trong phạm vi

| Rủi ro | Cách xử lý |
|---|---|
| Generator đưa lại overclaim sau khi đã sửa MD/TeX | Sửa nguồn sinh trước; so đầu ra sau regenerate |
| Exporter hoặc runner ghi đè raw/huấn luyện lại | Đọc side effects; không dùng các lệnh đó trong luồng hoàn thiện |
| Staging reset làm mất sửa trực tiếp | Mọi sửa có ý nghĩa phải ở canonical source; staging được xem là disposable |
| PDF/slides mới nhưng ZIP cũ | Package lại sau build; xác nhận hash và thời điểm/source snapshot |
| Đổi bố cục làm sai hard-code verifier | Giữ labels/layout nếu có thể; cập nhật đúng mapping và kiểm tra thực tế |
| Tên mới vô tình đổi RQ/metric IDs lịch sử | Giữ ID, thêm bảng ánh xạ tên; không viết lại preregistration |
| Thiếu LaTeX/renderer/dependency | Ghi rõ artifact nào chưa build/xem được; hoàn tất phần độc lập trước |
| Tài liệu lịch sử và hiện hành dùng wording khác nhau | Ghi chú có ngày và locator; không sửa bytes quan sát để đồng nhất hình thức |
| Diễn giải sai test PASS thành bằng chứng khoa học | Ghi đúng phạm vi: existence, numerical consistency, functional behavior hoặc reviewer judgment |

## 15. Phân công và quyết định còn lại

Vai trò triển khai gồm: người hiệu chỉnh claim/nội dung; người đồng bộ nguồn sinh và build; người duyệt chéo số liệu/trình bày. Có thể một người kiêm nhiệm; kế hoạch chưa gán tên thành viên hoặc hạn cá nhân.

Phạm vi không nghiên cứu mở rộng đã được người dùng quyết định. Không có câu hỏi bắt buộc nào chặn việc dùng kế hoạch này để triển khai; wording cuối của tiêu đề và phân công là lựa chọn thực hiện, miễn giữ các ranh giới đã nêu.

Việc triển khai chỉ bắt đầu khi người dùng yêu cầu thực hiện. Tạo file kế hoạch không bao gồm sửa report, thay generator, chạy test nghiên cứu, build gói hoặc phát hành.

## 16. Tài liệu tham chiếu

- [Bản góp ý chi tiết](../archive/week5/DICTATOR_gop_y.pdf).
- [Bản tóm tắt đề tài](../archive/week5/DICTATOR_tom_tat_de_tai.pdf).
- [Bản khảo sát dữ liệu](../archive/week5/DICTATOR_khao_sat_du_lieu.pdf).
- [Documentation index và quy tắc sở hữu nguồn](../README.md).
- [Hướng dẫn tái lập](../reproducibility.md).
- [Quy trình build Tuần 5](../week5/README.md).
- [Preregistration lịch sử](../research/preregistration.md).
- [Manifest kết quả](../../results/RESULTS_MANIFEST.csv).
- [Consistency verifier](../../scripts/verify_week5_consistency.py).
- [Deliverable tests](../../tests/test_phase8_deliverables.py).
