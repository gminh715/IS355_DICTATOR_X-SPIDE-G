# Phase 5 — Tổng hợp blockchain từ bằng chứng hiện có

Ngày thực hiện: 07/12/2026, Asia/Saigon. Bắt đầu tại `c909fcd733d3fa2e8276318140c241eddeffb8e4`, working tree sạch. Người dùng yêu cầu thực hiện Phase 5, cập nhật checklist, giữ nguyên kết quả thực nghiệm gốc và commit. Phase 6–8 nằm ngoài lượt này.

## Checklist và bằng chứng

| Mục | Xử lý và locator |
|---|---|
| P5.1 | [Bảng registry chuẩn](../reports/final_report.md#registry-comparison-attested-unit-verification-and-measurement-scope) trong §6.3; tái dùng bản ngắn ở LNCS §Improvement I2 và nguồn slide 10/notes 10. [RQ3](../reports/rq3_onchain.md#6-architectural-trade-off-matrix-d1-vs-d2-vs-d3-v11) và [spec](../design/contract_spec.md) trỏ về bảng này. |
| P5.2 | Ba hàng D1/case, D2/case, D3/batch có state/commitment, dữ liệu JSON/model/events/Merkle cần có, cách kiểm chứng, gas theo từng môi trường và latency đúng phạm vi. D3 inclusion không đồng nghĩa batch Approved; cần đọc status/quorum riêng. URI là event field, không phải string lưu trong state. |
| P5.3 | View estimates lấy từ `results/E5_gas.csv`, `operation=verify_inclusion_est/verify_case_inclusion_est`, `storage_mode=view_estimate`, network `anvil_pyevm`. Khoảng 36.993–42.110 / 38.004–43.134 **gas/lần gọi**; N=100: 40.551 / 41.563. Tách khỏi write gas/case, phí giao dịch eth_call bằng 0 và tài nguyên EVM/RPC/hosting chưa đo chi phí vận hành. |
| P5.4 | Report, RQ3, spec, LNCS, slides/notes và guide ghi chờ tích lũy N, D3 receipt benchmark và toàn quy trình D3 chưa đo; D2 không có benchmark latency riêng. Không dùng D1.attest n=30/network hoặc năm local timing để điền phần thiếu. |
| P5.5 | Đồng bộ >=k auditor thông đồng/bị chiếm khóa, EOA quản trị case mới, rủi ro RPC và mất JSON/model/Merkle data từ IPFS/Git. Bổ sung giới hạn liveness: gỡ auditor có thể gián đoạn tham gia trên case cũ dù threshold/roster snapshot vẫn giữ. CID không xác nhận pin từ xa. |
| P5.6 | Spec, threat model, security review, coverage, report, LNCS và notes 11 ghi 58/58 là explicit assert guards (20/20 D1, 20/20 D2, 18/18 D3), không bao phủ mọi đường chạy hoặc chứng minh an toàn tuyệt đối. Giữ riêng các lần fuzz/tests lịch sử và verdict. |
| P5.7 | Guide, threat model, Q&A, report, LNCS và slides/notes tách walkthrough Streamlit/MetaMask lịch sử 1/5 khỏi React/Vite + Starlette hiện tại. Không gán historical UI PASS cho interface mới; chưa chạy tương tác UI mới trong phase này. |

## Hiệu chỉnh nghĩa của “finalized” theo code hiện có

Đọc `attest` / `attest_batch` trong cả ba contract cho thấy không có terminal-status guard cho đổi phiếu của auditor hợp lệ. `tests/contracts/test_registry_d1_d2.py::test_t5_attestation_replacement_updates_revision_counts_and_status` đã mô tả Approved → Disputed → Rejected; RQ3 gas warm-replacement cũng có Approved → Disputed. Chỉ `revoke_removed_auditor_vote` chặn Approved/Rejected.

Vì vậy các câu “locks finalized records”, “permanently immutable verdicts”, “vote monotonically” trước đó vượt phạm vi implementation. Đã sửa spec, threat/security/design update, report, Q&A, coverage annotation, LNCS và nguồn slides: identity/commitment/event history được bảo toàn, nhưng phiếu hiện hành và status có thể đổi qua endpoint hợp lệ. `finalized_case_total` và `batch_finalized_total` vẫn giữ tên/ID và số liệu, được giải thích là chuỗi benchmark đạt quorum. Không sửa comment trong contract, thuật toán, test, log hoặc verdict lịch sử để thay hiện trạng; [evidence status](../research/evidence_status.md) ghi clarification hiện hành.

## Đối chiếu claim và phạm vi kiểm tra

| Nhận định | Bằng chứng | Kết luận |
|---|---|---|
| Write gas theo D1/D2/D3 và môi trường | E5 gas CSV, 19 hàng tổng lifecycle/view được trích vào `build/completion/phase5_e5_locators.json` | Số đo có sẵn; giữ D1 FAIL và D3 N=100 Sepolia FAIL; N>=155 là suy ra |
| Receipt median 10,560 s / 1,212 s | 60 hàng E5 latency, 30/network | Chỉ D1.attest; không xác nhận D2/D3/full workflow |
| Membership và quorum có kiểm tra riêng | D3 `verify_inclusion`, `verify_case_inclusion`, `batches` và spec | Inclusion ràng buộc leaf/root; không xác nhận ML/nhãn/Approved |
| Không khóa terminal status cho auditor hợp lệ | Ba contract và T5 hiện có | Sửa prose; không chạy lại EVM hoặc thêm thí nghiệm |
| Remote pinning và đối chiếu RPC là điều kiện | API package `storage_receipt.pin_status`, `pin_remote=false`; verify response có off-chain/on-chain/RPC fields; `TamperCheckPanel.tsx` hiển thị riêng | Rà source, không gán PASS tương tác; không gọi server hoặc ký ví |

Đã dùng skill `latex-paper-en`, module section-writing cho đoạn blockchain/measurement scope. Giữ citation keys, labels, công thức và template LNCS; thêm hai tham chiếu tới bảng gas/latency đã có. Không cần tra cứu ngoài vì mọi nhận định dùng code/artifact trong repo.

## Kiểm tra mới và bảo toàn

Lệnh đã chạy (exit 0), log thời điểm/phạm vi/stdout/stderr tại `build/completion/phase5_checks.json`:

```powershell
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -B -m pytest tests/contracts/test_phase7_outputs.py tests/test_phase8_deliverables.py::test_phase8_traceability_matrix_complete -q -p no:cacheprovider --disable-warnings
```

**5 tests passed**; manifest **31 entries, 0 thiếu**; local documentation links và LaTeX assets hợp lệ. Test Phase 7 chỉ đọc artifact/report, không dùng EVM fixture/live RPC. Không coi đây là full contracts hoặc Phase 8 suite.

`check_phase5.py` tạo preview dưới `build/completion/phase5_preview/`, không sửa staging/build chính hoặc PPTX template. Preview có **23 slides / 956 đoạn chữ và notes**. Đã đọc chữ/notes thay đổi ở slides 10–12 và đối chiếu nghĩa với report. Đây là kiểm tra nguồn, không render hoặc xác minh bố cục. Kiểm tra đầu tiên của helper trả exit 1 do đòi danh sách LaTeX references giống hệt, trong khi prose vừa thêm hai tham chiếu hợp lệ; đã sửa checker để giữ toàn bộ anchor cũ và chỉ cho phép hai Cref mới. Không có build/test nghiên cứu nào thất bại hoặc bị bỏ qua để đạt PASS.

SHA-256 và file-set checks cuối trong `build/completion/phase5_verification.json` xác nhận:

- **3.342 file baseline gốc** không đổi; hai baseline Phase 0 giữ bytes.
- **147 file results/configs tracked** giữ nguyên từ đầu Phase 5; snapshot Phase 0 có **148 file**, gồm một log ignored cũng được kiểm tra. Trong đó 145 file khớp baseline gốc; ba derived prose outputs của Phase 4 khớp mốc đầu Phase 5, không tái sinh trong lượt này.
- **37 file completion trước**, contracts, API/web source, evidence, datasets, splits/models, deployment metadata, archive, frozen configs/logs, PPTX template và bibliography được bảo toàn trong phạm vi hash/inventory ghi nhận.
- Không chạy training, exporter, `run_all`, full contracts/fuzz, benchmark mới, launcher/demo, deployment hoặc giao dịch. Không có số liệu nghiên cứu mới.

Refresh receipt/preview mà không chạy lại test:

```powershell
.\.venv\Scripts\python.exe -B build/completion/check_phase5.py --verify-only
```

## Gate P5

**PASS** cho P5.1–P5.7 trong phạm vi tổng hợp blockchain và nguồn tài liệu. Registry guarantees, dữ liệu cần có và các phép đo còn thiếu đã được nêu cùng locator; số liệu và kết quả thực nghiệm gốc giữ nguyên. Checklist plan đã cập nhật.

Phase 6–8 còn mở. Chưa build/render PDF/slides cuối, chưa xác minh giới hạn 15 trang, chưa đóng gói release hoặc nghiệm thu React/Starlette tương tác. Giới hạn MiKTeX của Phase 3 vẫn là trạng thái build đã ghi, không được kiểm tra lại hoặc chuyển thành PASS trong phase này.
