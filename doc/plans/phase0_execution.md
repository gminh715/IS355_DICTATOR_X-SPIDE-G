# Phase 0 — Đường cơ sở và phạm vi bảo toàn

Ngày thực hiện: 07/12/2026, múi giờ `Asia/Saigon`. Phạm vi: Phase 0 của [kế hoạch hoàn thiện](implementation_plan_existing_results.md). Người dùng đã yêu cầu triển khai Phase 0, cập nhật checklist và commit trong lượt này.

## P0.1–P0.2 — Trạng thái Git và thay đổi sẵn có

Lần đọc đầu tiên ghi nhận HEAD `ae4bdcd2e68141cab7e7dc907c8424ca6e04df00` và working tree dirty: tài liệu chuyển từ `docs/`, `reports/`, `final_report/`, `paper/`, `week5_report/` sang `doc/`; các script, tests và đường dẫn liên quan cũng đã được sửa. Không có `AGENTS.md` trong repo hoặc các thư mục cha đã kiểm tra. Hướng dẫn sở hữu nguồn được đọc từ [documentation index](../README.md), [workflow Week 5](../week5/README.md), `.gitignore` và kế hoạch triển khai.

Trước khi chụp baseline, HEAD đã chuyển sang `257b88cfea0231906979d1397df6862b8ae7cd85`, commit **Reorganize documentation and update project workflows**, lúc 18:28:55 +07:00. Đây là thay đổi xảy ra ngoài các lệnh Phase 0; quá trình Phase 0 chưa chạy lệnh commit nào tại thời điểm đó. Snapshot lúc 18:29:38 +07:00 ghi nhận branch `master`, working tree sạch và index không có thay đổi staged. Không khôi phục những đường dẫn cũ đã bị xóa.

Hai lần quan sát được giữ riêng trong `build/completion/session_entry_observation.json` và `initial_git_state.json`. Danh sách đường dẫn được commit giữa hai HEAD được lưu để đối chiếu; danh sách này không được mô tả là snapshot bytes của working tree dirty ban đầu. `source_snapshot.json` ghi SHA-256 của 769 file nguồn tồn tại tại thời điểm capture. HEAD là mốc tham chiếu của snapshot, không tự đại diện cho mọi working tree ở thời điểm khác.

Commit Phase 0 chỉ chứa kế hoạch/checklist, báo cáo này và hồ sơ mới dưới `build/completion/`. Không gộp hoặc sửa lại commit chuyển tài liệu.

## P0.3 — Baseline bất biến

Baseline được chụp từ 18:29:38 đến 18:29:51 +07:00, trước mọi chỉnh sửa nội dung Phase 0 và trước khi chạy generator/build/packager. File `build/completion/raw_baseline.json` là JSON phẳng ánh xạ đường dẫn tương đối từ repo sang SHA-256, tương thích cách đọc của `scripts/verify_week5_consistency.py --raw-baseline`.

- Tổng số file cần giữ nguyên bytes: **3.342**.
- SHA-256 của file baseline: `0cc895db078e80e3c070e15bedbf02e1bbfda3a17d0d980fe87c8d5adda96479`.
- Đầu vào bất biến: toàn bộ `data/` (gồm manifest, raw, processed/features/labels), `splits/`, `models/`, `evidence/`, `deployments.json`, `contracts/artifacts/`: 3.271 file.
- Quan sát và provenance: `results/raw/`, `results/logs/`, `results/baselines/`: 38 file; 25 CSV folds/benchmarks/observations ở gốc `results/`.
- Lịch sử: `doc/archive/`, preregistration gốc và ghi chú WDAC lịch sử: 8 file.

`inventory.json` liệt kê từng đường dẫn. `results_snapshot.json` lưu thêm SHA-256 của toàn bộ `results/` và `configs/`, để phân biệt sự thay đổi được phép của kết quả dẫn xuất ở phase sau với quan sát bất biến. Trong Phase 0, toàn bộ các file này phải giữ nguyên, kể cả summary/traceability đã có thay đổi từ trước trong commit chuyển tài liệu.

Không đọc hoặc lưu nội dung credentials; không chạy download, đổi nhãn, refit, benchmark, fuzz, ký ví hoặc giao dịch. Không chạy exporter, aggregate, figure generator hoặc packager trong phase này. Không dùng reset/clean/restore.

## P0.4 — Nguồn, nguồn sinh và sản phẩm build

| Loại | Nguồn đang dùng | Quy tắc cho các phase sau |
|---|---|---|
| Tài liệu hiện hành | `README.md`, `doc/reports/`, `doc/design/`, `doc/guides/`, claim–evidence và phần cập nhật deviations trong `doc/research/` | Chỉnh phạm vi, diễn giải và liên kết ở nguồn |
| Manuscript/slides | `doc/week5/report/main.tex`, `references.bib`, `doc/week5/slides_source.pptx` | Giữ LNCS; sửa canonical source và script dựng trước khi xuất |
| Bảng/claim | `scripts/aggregate.py` → `results/processed/`, `results/tables/` | Chỉ tái sinh từ cùng quan sát; so giá trị số với snapshot |
| Hình | `scripts/make_figures.py`, `paper_style.py` → `results/figures/` | Giữ metric và bằng chứng; kiểm tra caption/label |
| Traceability | `scripts/build_phase8_traceability.py` → `doc/reports/traceability_matrix.md`, `results/traceability_matrix.csv` | Sửa claim trong generator trước khi tái sinh |
| Slides dựng | `build_week5_slides.py` → `update_week5_slides.py`, `sync_week5_content.py`, `clean_week5_annotations.py` | Wrapper dùng source PPTX; đầu ra trong `build/week5/` |
| Staging | `scripts/prepare_week5_release.py` | Xóa/tạo lại đúng hai thư mục generated `build/week5/report/` và `build/week5/is355-week5-results/` |
| Build/đóng gói | `scripts/build_week5_submission.py` | Compile LNCS và tạo ZIP dưới `build/week5/`; optional slide PDF có thể là bản cũ; `source_commit=HEAD` chưa mô tả đủ dirty bytes |
| Web | `web/src/`, `web/package.json` | Build là `tsc --noEmit && vite build`; `web/dist/` là sản phẩm generated |
| Export nghiên cứu | `scripts/export_from_repo.py` | Có thể ghi `results/raw/` và logs; không dùng để sửa prose |
| Runner nghiên cứu | `scripts/run_all.py --mode verify` | Mặc định refit E1 fold 0 và chạy gas suite cục bộ; không coi là kiểm tra artifact chỉ đọc |

Inventory nhận diện 69 file dẫn xuất, 27 file tài liệu hiện hành, 83 file thuộc nhóm nguồn sinh/cấu hình và 238 file build đã tồn tại. Sự tồn tại của sản phẩm build không xác nhận chúng khớp nguồn hiện tại.

Các locator cần xử lý trong phase tiếp theo (chưa sửa ở Phase 0):

| Locator tại snapshot | Nội dung hard-code cần rà soát | Phase sở hữu |
|---|---|---|
| `scripts/aggregate.py:333,750–791` | Caption clone-leakage deflation và claim C1–C5; số test lịch sử/gas/latency gắn trong prose | 2, 4, 5 |
| `scripts/build_phase8_traceability.py:101,173,245` | “pure clone leakage”, so sánh cross-family và phạm vi traceability | 2, 4 |
| `src/models/run_phase4_experiments.py:403` | Note “total pure clone leakage” trong đầu ra tương lai | 2 |
| `scripts/make_figures.py:51–92` | Tên/caption clone leakage; cần rà semantic, không đổi ID chỉ vì wording | 2 |
| `scripts/update_week5_slides.py:59–67` | Hạn 4/11/13 Dec và “No separate lecturer feedback supplied” | 3, 4 |
| `scripts/export_from_repo.py:861` | Quy nguyên nhân gas cho EIP-8037 trong note sẽ xuất | 4; không chạy exporter |
| `scripts/sync_week5_content.py:38–44`, `verify_week5_consistency.py:57` | Quy tắc thay text và assertion EIP-8037; đây là xử lý/phủ định claim, không tự coi là overclaim | 4, 6 |

`generator_claim_inventory.json` lưu 29 dòng khớp từ khóa để truy nguồn. Đây là danh sách rà soát, không phải 29 lỗi được xác nhận. Chuỗi lịch sử/chuỗi tìm kiếm và câu phủ định cần được đọc theo ngữ cảnh.

## P0.5 — Môi trường và khả năng công cụ

| Công cụ | Quan sát trong Phase 0 | Ý nghĩa |
|---|---|---|
| Python dự án | `.venv/Scripts/python.exe`, Python 3.12.13; pytest 9.2.0, pandas 3.1.1 | Dùng venv cho các lệnh dự án |
| Python trên PATH | Python 3.14.6 | Khác venv; không dùng lệnh `python` chung để suy ra môi trường dự án |
| Node/npm | Node v24.18.0; npm 11.16.0; `web/node_modules/` có sẵn | Chưa chạy web build ở Phase 0 |
| pdfLaTeX/BibTeX | Có trên PATH, nhưng cả hai `--version` trả exit code 3221226505; MiKTeX yêu cầu hoàn tất setup | Chưa sẵn sàng compile; ghi trở ngại cho Phase 8, không đổi chính sách máy |
| PDF renderer | `pdfinfo` và `pdftoppm` 26.11.0 chạy được | Chưa render hoặc đọc PDF ở Phase 0 |
| PPTX | python-pptx 1.0.2; pywin32 312; PowerPoint có đăng ký COM | Có khả năng inspect XML/native app; chưa xác minh render/export hoặc xem từng slide |
| Công cụ bổ sung | `mutool`, `soffice` không có trên PATH; PyMuPDF không có trong venv | Không suy ra rằng không thể dùng Poppler/PowerPoint |

`environment.json` giữ lệnh probe, thời điểm, executable, stdout/stderr và exit code thực tế. Không cài dependency hoặc sửa cấu hình hệ thống trong phase này.

## P0.6 — Kiểm tra lịch sử và kiểm tra hiện tại

| Hồ sơ | Phạm vi và trạng thái |
|---|---|
| `results/logs/week5_validation.json`, ngày 03/12/2026 | Lịch sử: 61 test, 250 fuzz traces, 0 counterexamples; 29 stats/model tests theo log. Không chạy lại trong Phase 0 |
| Preregistration/deviations và log fuzz 21/11 | Lịch sử: 25 traces, tách biệt confirmation 03/12; manual UI vẫn 1/5 |
| Audit được dẫn trong phần hiện trạng của kế hoạch | Ghi trước đó: 31 manifest entries và 23 test đạt. Không kế thừa thành PASS của lượt này; kế hoạch không thay thế log thực thi |
| Capture/tool probes Phase 0 | Mới thực hiện: inventory, checksum và version probes; lỗi MiKTeX được giữ nguyên trong log |
| Kiểm tra artifact Phase 0 | Chỉ kiểm tra link/LaTeX assets tồn tại và manifest hiện có; lệnh, exit code, thời gian và output lưu riêng trong `build/completion/phase0_checks.json` |
| Kiểm tra bảo toàn Phase 0 | Đối chiếu 3.342 SHA-256, snapshot results/configs và source; kết quả ở `build/completion/phase0_verification.json` |

Không chạy pytest, ML sweep, kiểm tra live chain hoặc consistency verifier toàn gói trong Phase 0. Verifier toàn gói cần bộ build đồng bộ và thuộc Phase 8; việc baseline có định dạng tương thích không có nghĩa toàn bộ gói đã đạt verifier.

## Gate P0 và bàn giao

Gate P0 đạt khi baseline đúng định dạng, mọi file bảo toàn khớp SHA-256, toàn bộ results/configs giữ nguyên và mọi thay đổi nguồn ngoài checklist đều được giải thích. Hồ sơ ban đầu, chuyển HEAD, inventory, môi trường và lịch sử kiểm tra đã được tách riêng.

Kết quả lúc 18:32:06 +07:00: **PASS**, 3.342 file bảo toàn và 148 file results/configs khớp bytes; 769 file nguồn ban đầu được kiểm tra, chỉ kế hoạch thay đổi đúng phạm vi. Cả hai lệnh kiểm tra artifact trả exit code 0: liên kết/LaTeX assets tồn tại, 31 manifest entries không thiếu file. Lỗi công cụ MiKTeX vẫn được ghi là lỗi, không chuyển thành PASS.

Checklist P0.1–P0.6 trong kế hoạch được đánh dấu sau khi các kiểm tra trên hoàn tất. Các phase 1–8 chưa triển khai. Trở ngại cần lưu ý ở Phase 8: MiKTeX chưa sẵn sàng; khả năng render slide chưa được kiểm chứng. Không có kết quả nghiên cứu mới.

Hồ sơ nằm ở `build/completion/`, tách khỏi staging `build/week5/`. Vì `build/` đang bị Git ignore, chỉ các file hồ sơ Phase 0 được stage đích danh bằng `git add -f`; không thay `.gitignore` để đưa toàn bộ sản phẩm build hoặc dữ liệu vào commit. `capture_phase0.py` từ chối ghi đè baseline đã có, giúp tránh chụp nhầm baseline sau chỉnh sửa.

`build/completion/.gitattributes` đặt `-text` cho riêng hồ sơ trong thư mục này để Git không đổi line endings của baseline/receipt khi checkout. Kiểm tra lại bằng `.\.venv\Scripts\python.exe build/completion/verify_phase0.py`; dùng `--record` chỉ cho lần ghi receipt đầu tiên, không ghi đè log gốc.
