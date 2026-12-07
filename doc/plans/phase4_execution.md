# Phase 4 — Trạng thái, giới hạn và provenance

Ngày thực hiện: 07/12/2026, Asia/Saigon. Đầu vào: commit `794b7cb`, working tree sạch. Người dùng yêu cầu tiếp tục Phase 4, cập nhật checklist, bảo toàn kết quả thực nghiệm gốc và commit. Không triển khai Phase 5–8 hoặc thực nghiệm bổ sung.

## Checklist và xử lý

| Mục | Kết quả |
|---|---|
| P4.1 | Rà soát toàn bộ Markdown trong `doc/reports/`, `doc/design/`, `doc/research/`, README, metadata CITATION/LNCS, các caption/annotation liên quan và nguồn sinh claim/traceability/slides. Danh sách file và các dòng cần phân loại nằm trong `build/completion/phase4_scan.json`. [Evidence status](../research/evidence_status.md) là trang đối chiếu hiện hành, liên kết từ hai README và tài liệu trọng tâm. |
| P4.2 | Data audit, RQ2, Q&A, final report và design ghi S3 chưa chạy, coverage 0/7.446 (0%); bỏ nhận định bất khả thi hoặc đã lên lịch. Local BigQuery unavailable là quan sát của lần audit; khả năng thu thập timestamp chưa bị phủ định. |
| P4.3 | Giữ bảng E0 và mọi phép so sánh F1. RQ1 ghi nguyên nhân lệch F1 chưa xác định; environment, feature sets, seed/threshold là giả thuyết cần đối chiếu có kiểm soát. Không thay verdict inconclusive. |
| P4.4 | Coverage/security/deviations và notes slides phân biệt 25 traces ngày 21/11 với confirmation 250 traces ngày 03/12. Giữ riêng các CSV/JUnit/log và thời lượng 286,28 s / 605,77 s; không coi confirmation là test mới. |
| P4.5 | Giữ manual UI 1/5, các batch trên môi trường khác nhau, N=1000 local và năm case timing R31. Q&A không còn gán “Verified ready” cho screenshot/video vắng trong checkout hoặc workflow chưa chạy lại. Streamlit lịch sử không xác nhận UI React/Starlette hiện tại; hoàn thiện phần blockchain/demo tiếp thuộc Phase 5. |
| P4.6 | RQ3/Q&A/final report giữ D1 FAIL >250k; D3 N=100 PASS trên Cancun/Arbitrum Sepolia và FAIL trên Sepolia L1 (15.474,70 >10k). D1.attest receipt n=30/network tách D3 latency chưa đo. N>=155 là crossover tính từ batch gas; không phải batch đo tại N=155. USD mainnet từ price anchor/Cancun là tính toán điều kiện; L2 testnet fee chỉ tham khảo. |
| P4.7 | Bỏ câu Sepolia đã kích hoạt Glamsterdam/EIP-8037 và ngày kích hoạt chưa được xác minh. RQ3 giữ gas quan sát được, ghi nguyên nhân chưa xác định. Frozen `configs/T5-01.yaml`, E5 summary/raw/logs và figure bytes giữ nguyên; [bảng locator](../research/evidence_status.md#frozen-annotations-and-provenance) giải thích annotation cũ. Không thay run metadata hoặc gọi snapshot cũ là provenance của prose vừa sửa. |
| P4.8 | Thêm clarification ngày 07/12 ngay sau câu “No separate lecturer feedback…” trong deviations, trỏ ba PDF góp ý/tóm tắt/khảo sát đã có. Giữ nghĩa lịch sử của câu 03/12; slide appendix nói rõ internal audits khác formal feedback response. Ma trận phản hồi chưa được tạo trong phase này. |
| P4.9 | Các mục UI/batches/S3/governance/CFG là historical targets hoặc ngoài phạm vi phiên bản; bỏ deadline mới khỏi output generator. Bảng target lịch sử của deviations và preregistration được giữ. |
| P4.10 | Tái sinh claim CSV/TeX và traceability CSV/Markdown bằng hai lệnh hẹp. Đối chiếu 44 metric rows giữ số, ID, nguồn, config và commit; 5 claim giữ số chính và evidence IDs. Nội dung missing-evidence mở rộng chỉ giải thích evidence/giới hạn đã có. |

Design v2 giữ thông số thiết kế gốc có annotation rõ rằng v1.1 spec thay thế struct/global-threshold/tie rules cũ; CFG dùng công thức multi-component và testnet owner vẫn EOA. Không thay contract hoặc thuật toán. `preregistration.md`, `wdac_environment_note.txt`, archive, logs và bản góp ý PDF thuộc vùng bảo toàn.

## Sửa lỗi generator provenance

Trong lần đối chiếu in-memory trước tái sinh, `_git_phase_commits()` chỉ đọc 40 commit mới nhất; lịch sử dài thêm làm 9 locator cũ thành `working_tree`. Bỏ giới hạn 40 để tìm các commit phase gốc trong toàn bộ lịch sử HEAD. Đối chiếu tích hợp sau sửa giữ đúng cả 44 `git_commit` locators, kể cả các sentinel `working_tree` đã có trong các dòng MBL; không gán HEAD mới để thay provenance không rõ. Thay đổi này chỉ ảnh hưởng tìm lịch sử cho tài liệu, không tác động tính toán nghiên cứu.

Manifest gốc giữ nguyên 31 Result IDs cùng `git_commit`, `execution_git_commit`, `run_date` và commands. Các locator của publication snapshot cũ không được mô tả là hash của prose hiện tại. `phase4_start.json` ghi mốc đầu lượt; `phase4_verification.json` ghi hash nguồn/output hiện hành. Build/package provenance cuối tiếp tục thuộc Phase 8.

## Tái sinh và xác minh

Đã đọc side effects của hai generator và nhóm test trước khi chạy. `aggregate.py claim-evidence` chỉ ghi hai file bảng; traceability builder chỉ ghi CSV và Markdown. Không chạy exporter, `run_all`, `make verify`, training, full contracts/fuzz, deployment hoặc giao dịch testnet.

```powershell
.\.venv\Scripts\python.exe -B scripts/aggregate.py claim-evidence
.\.venv\Scripts\python.exe -B scripts/build_phase8_traceability.py
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -B -m pytest tests/stats tests/models/test_phase2_outputs.py tests/models/test_phase4_outputs.py tests/models/test_multi_baseline_outputs.py tests/data/test_phase1_outputs.py tests/contracts/test_phase7_outputs.py tests/test_phase8_deliverables.py::test_phase8_traceability_matrix_complete -q -p no:cacheprovider --disable-warnings
```

Tất cả exit 0; nhóm test **28 passed**. Test Phase 7 chỉ đọc E5 artifacts/report, không dùng EVM fixture hoặc live RPC. Chỉ chạy kiểm tra traceability riêng trong Phase 8 test module, không gọi đây là full Phase 8 suite hoặc kiểm tra web build. Link/asset check đạt; manifest 31 entries, 0 thiếu, 0 example files.

`check_phase4.py` so output với CSV tại commit đầu lượt và snapshot Phase 0, kiểm tra CSV/TeX/Markdown khớp generator, tạo preview dưới `phase4_preview/` và lưu receipt mới. Preview có 23 slides, 956 đoạn chữ/notes; không còn assertion EIP-8037, feedback chưa cung cấp, JUnit “current” hoặc các deadline bị thay thế trong nội dung output. Đây là rà soát nguồn chữ, không render/xem bố cục. Lệnh refresh không chạy lại nghiên cứu hoặc test:

```powershell
.\.venv\Scripts\python.exe -B build/completion/check_phase4.py --verify-only
```

Kết quả bảo toàn: **3.342 file baseline giữ nguyên**, **145/148 file results/configs giữ nguyên**. Ba ngoại lệ dẫn xuất được phép là `results/tables/Tab_Claim_Evidence.csv`, `.tex` và `results/traceability_matrix.csv`: chỉ sửa prose, giữ số/IDs qua đối chiếu. Bản gốc các file này còn ở Git và preview scratch; không thay `raw_baseline.json` hoặc `results_snapshot.json` để che thay đổi. **32 hồ sơ completion trước** và tập file của các vùng immutable/historical giữ nguyên. LNCS, bibliography, PPTX template, hình gốc, manifest, frozen config, splits/models/evidence/deployments không đổi bytes trong phase này.

## Gate P4 và phần còn lại

**Gate P4: PASS** trong phạm vi trạng thái/giới hạn/provenance và các derived outputs nêu trên. Checklist P4.1–P4.10 hoàn tất; không thay historical verdict. Phân loại ngữ cảnh giữ các historical target, preregistration, annotation raw/log/figure và câu phủ định — không đánh giá chỉ bằng grep. Nguồn sinh không tái đưa lại các trạng thái đã sửa trong preview đã kiểm tra.

Phase 5–8 chưa triển khai. Sản phẩm build cuối, render slides/PDF, portable kit và gói ZIP chưa nghiệm thu. Lỗi MiKTeX của Phase 3 vẫn là giới hạn build đã ghi; không chạy lại compile vì Phase 4 không sửa LNCS và không thay cấu hình máy. Không kế thừa PASS từ release hoặc test lịch sử cho gói hiện tại.
