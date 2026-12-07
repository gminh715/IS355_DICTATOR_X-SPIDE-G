# Phase 7 — Phản hồi góp ý và hồ sơ giới hạn

Ngày thực hiện: 07/12/2026, Asia/Saigon. Đầu vào: `884b66e5c667a8b2c2ae13def4f442008f99f3f7`, working tree sạch. Người dùng yêu cầu thực hiện Phase 7, cập nhật checklist, giữ nguyên kết quả thực nghiệm gốc và commit. Sản phẩm là [ma trận phản hồi](../reports/feedback_response.md), không phải bổ sung nghiên cứu hay triển khai Phase 8.

## Checklist và phạm vi hoàn thành

| Mục | Kết quả |
|---|---|
| P7.1 | 24 nhóm FB-01–FB-24, mỗi hàng có PDF/trang/mục, hiện trạng, cách hiểu, xử lý/phạm vi và locator code/docs/artifacts. Đọc đủ GY 13 trang, KS 6 trang, TT 3 trang; số trang PDF từ 1. |
| P7.2 | Bốn trạng thái có định nghĩa: đã xử lý; đã có một phần/đã làm rõ; ngoài phạm vi phiên bản; chưa xác minh. Phân bố 8 / 9 / 5 / 2 theo thứ tự này, chỉ kết luận trong phạm vi từng dòng. |
| P7.3 | Phân biệt sửa wording/claim, nguồn sinh và kiểm tra artifact với thí nghiệm mới. Giữ khác biệt cùng corpus nhưng khác folds/training contexts; T*, residual similarity và bootstrap mới chưa làm. Không gọi đổi thuật ngữ là đã khắc phục leakage. |
| P7.4 | Năm hiệu chỉnh có bằng chứng: P2 thiếu XGB/RF/MLP; threshold history đã có; F1 có alternatives nhưng chưa rõ nguyên nhân; threat model đã có; audit/E6 loader đã có near-clone filtering. Không suy diễn các phần này thành exhaustive dedup hoặc full protocol coverage. |
| P7.5 | Kiểm kê thiếu ba script và sản phẩm khảo sát ở mục dưới. Không tạo collector, CSV/PDF rỗng, dữ liệu hoặc kết quả G1 thay thế. |
| P7.6a | Toàn bộ ma trận đối chiếu sau Phase 6; bảng bàn giao liên kết nguồn canonical đã có, nêu rõ final outputs chưa nghiệm thu. |
| P7.6b / P7.6 | **Còn mở**. Sau Phase 8 mới bổ sung locator/hash report/slides/kit/ZIP cuối, cập nhật FB-24 và đóng checkbox. Không đánh dấu toàn bộ Phase 7 hoàn tất sớm. |

Bao phủ tối thiểu của plan đều có dòng tương ứng; ngoài ra có thống kê/CFG, literature verification, coverage/UI, tái lập và bàn giao. PDF nguồn chứa đề xuất nghiên cứu AITI và hạn tương lai; tài liệu phản hồi giữ chúng là đề xuất lịch sử/ngoài phạm vi, không biến thành lịch chạy hoặc cam kết mới. Các hypothesis IDs và verdict hiện hành giữ nguyên.

## Đọc và đối chiếu PDF

Dùng skill `pdf` cho việc đọc, trích text và xem trang nguồn. `read_phase7_feedback.py` đọc bằng **pypdf trong bundled Python 3.12.16**, render bằng Poppler `pdftoppm`, lưu text/page JSON/PNG/contact sheets riêng dưới `build/completion/phase7_pdf/`. Đã đọc text và xem đủ 22 trang qua contact sheets, gồm các bảng giao thức/gate và mục sản phẩm. Không chỉnh hoặc xuất lại PDF gốc.

Lệnh extraction/render thành công:

```powershell
& 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1205-1369-0_26.1205.1369.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe' -B build/completion/read_phase7_feedback.py
```

Trước đó, thử `pdftotext` cùng thư mục bundled Poppler trả FileNotFound (bundle không có binary này); `pdftotext` MiKTeX trả exit `3221226505`, yêu cầu hoàn tất setup MiKTeX. Đã chuyển sang thư viện có sẵn, không cài package hoặc thay cấu hình máy. `pdfinfo` đọc được metadata; số trang xác minh lại bằng pypdf và render count. Receipt `phase7_pdf_sources.json` ghi đường dẫn, SHA-256, page count, extractor và render command/exit 0. PDF có ngày in 03/12/2026; ngày đó không được dùng làm ngày chạy kiểm tra mới.

Không mở URL/API/hội nghị hoặc literature bên ngoài: các nhận định về nội dung đề xuất dẫn đúng trang PDF; thông tin dịch vụ/hạn/metadata chưa xác minh không được trình bày như kết quả tra cứu hiện hành. FB-19 giữ systemic literature/full-text verification là chưa xác minh.

## Kiem ke san pham khao sat

Kiểm kê file trong checkout nguồn bằng `rg --files --hidden --no-ignore`, loại Git/dependencies/backup/build và data raw/processed; không suy ra tình trạng attachment ngoài repo hoặc remote service. Lệnh và matches ghi trong `build/completion/phase7_scope_inventory.json`. Thư mục gốc `e0/` không tồn tại.

| Sản phẩm được PDF KS đề xuất | Hiện trạng checkout nguồn |
|---|---|
| `lay_thoi_diem_trien_khai.py` | Không thấy; không chạy thí điểm 50 địa chỉ |
| `lay_thoi_diem_bigquery.sql` | Không thấy; không chạy BigQuery/two-source query |
| `doi_chieu_hai_nguon.py` | Không thấy; chưa có pipeline đối chiếu tương ứng |
| `e0/creation.csv`, `e0/anomalies.csv` | Không có gói e0; không có thu thập creation dữ liệu mới |
| `e0/time_hist.pdf` | Chưa có sản phẩm khảo sát phân bố thời gian theo KS |
| `e0/external.csv` | Chưa có bộ ngoài đa nguồn theo KS; E6 sanity CSV hiện có là artifact khác |
| `e0/mixed_label_clusters.csv` | Chưa có CSV khảo sát đủ 24 nhóm/pairs; JSON audit chỉ lưu 15 nhóm near đầu |
| `e0/g1_checklist.md` | Không có nghiệm thu G1 hoặc quyết định PA1/PA2 |
| `docs/lit_search.csv` (GY Phụ lục A) | Không thấy file cùng tên; không khẳng định systematic review đã hoàn tất |

`src/data/recovery.py` cung cấp eth_getCode latest và kiểm tra cấu hình BigQuery, không phải ba collector được nói “đi kèm”. `src/data/audit.py::check_cross_dataset_overlap` và `src/models/phase4_features.py::load_e6_ponziguard_sanity_datasets` đã lọc hash/near-clone 0,90; không cần viết lại để trả lời góp ý. Mixed-label groups trong `results/data_audit_summary.json` có count 24 nhưng danh sách bị giới hạn `mixed_groups[:15]` tại audit generator; không nhầm danh sách đó với full label audit. Không chạy các hàm này hoặc dựng lại nhóm trong phase này.

## Kiểm tra mới và bảo toàn

`check_phase7.py` kiểm tra ID FB liên tục/duy nhất, 24 hàng đủ cột/trạng thái, mỗi feedback có PDF page locator nằm trong page count và evidence link; lưu mapping 18 nhóm chủ đề sang IDs. Đây là kiểm tra cấu trúc/locator, không tự kết luận semantic bằng keyword. Nội dung từng dòng đã đối chiếu thủ công với PDF, source và các hồ sơ Phase 1–6. Không thêm test ép prose theo câu cố định.

Lệnh kiểm tra (log đầy đủ tại `phase7_checks.json`, thời điểm +07:00, phạm vi/stdout/stderr/exit):

```powershell
.\.venv\Scripts\python.exe -B build/completion/check_phase7.py
```

Helper chỉ gọi documentation checker, `reproduce_all.py --validate-only`, một test `test_phase8_traceability_matrix_complete` và `git diff --check`. Kết quả exit 0: local links/LaTeX assets hợp lệ, **31 manifest entries**, **1 traceability test passed**. Không gọi đây là full Phase 8 suite, lần chạy lại 33 test của Phase 6 hoặc kiểm tra binary cuối. Không lặp web build/test model khi chỉ thêm tài liệu.

`phase7_verification.json` ghi hash source và kết quả bảo toàn: **3.342 file baseline** không đổi; **147 results/configs tracked** giữ bytes đầu Phase 7; snapshot Phase 0 **148 file** gồm một log ignored vẫn được đối chiếu (145 baseline gốc, ba derived prose outputs giữ bản Phase 4). **47 hồ sơ completion trước**, ba PDF góp ý và mọi tracked file ngoài allowlist bốn tài liệu hiện hành giữ nguyên. Các vùng immutable/historical giữ file sets. Algorithms, contracts, models, splits, input data, evidence/deployments, test/generator sources, TeX/bibliography/PPTX template, web nguồn/build và logs nghiên cứu không đổi. Hai baseline Phase 0 giữ nguyên; không có quan sát thực nghiệm mới.

Chỉ thêm ma trận/hồ sơ và cập nhật documentation index, plan, phần giải thích hiện hành của deviations/evidence status. Câu lịch sử “No separate lecturer feedback…” giữ nguyên nghĩa/ngày, dẫn tới ma trận mới bằng clarification tách biệt.

## Gate P7 và bàn giao

**Đạt cho sản phẩm ma trận và P7.1–P7.5/P7.6a**: các nhóm góp ý có phản hồi, locator và quyết định scope; thiếu bằng chứng được ghi cụ thể. **Chưa đóng nghiệm thu tổng thể Phase 7** do P7.6b phụ thuộc sản phẩm cuối Phase 8. Bảng nguồn/bàn giao trong matrix đã chuẩn bị điểm cập nhật cho report, slides, kit và ZIP; không liên kết binary cũ hoặc file chưa được xác minh.

Phase 8 còn mở với build/render/page limit, provenance dirty/source hashes, portable-kit validation và ZIP consistency. Các thực nghiệm, gói e0, systematic literature audit và UI repetitions nằm ngoài phạm vi hoặc chưa xác minh như từng dòng, không tự đổi trạng thái khi đóng gói thành công. Không chạy training, gas/fuzz suite, collector, RPC, deployment, ký ví hoặc package trong lượt này.

## Đóng phụ thuộc Phase 8 — 07/12/2026

Các trạng thái còn mở phía trên ghi đúng thời điểm kết thúc Phase 7 và giữ nguyên như hồ sơ lịch sử. Sau đó [Phase 8](phase8_execution.md) đã dựng/render/đọc đủ report 15 trang và 23 slide, kiểm tra kit/ZIP/provenance và giữ nguyên baseline. [Ma trận hiện hành](../reports/feedback_response.md#liên-kết-nguồn-và-bàn-giao-sau-phase-8) bổ sung locator thật cùng [SHA-256 cuối](../../build/completion/phase8_artifacts.json), chuyển FB-24 thành Đã xử lý. P7.6b/P7.6 đã đóng. Các receipts Phase 7 không bị ghi lại; trạng thái thống kê cũ vẫn là snapshot lịch sử.
