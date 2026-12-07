# Phase 2 — Hiệu chỉnh claim và nguồn sinh

Ngày thực hiện: 07/12/2026, `Asia/Saigon`. Đầu vào: commit Phase 1 `ab00559`, working tree sạch. Người dùng yêu cầu hoàn thành Phase 2, cập nhật checklist, giữ nguyên kết quả thực nghiệm gốc và commit riêng.

## Xử lý theo checklist

| Mục | Thay đổi và bằng chứng |
|---|---|
| P2.1 | Quét báo cáo, design, claim–evidence, nguồn LNCS, scripts và `src/`; kiểm tra thêm text/notes trong PPTX nguồn. Kết quả trước/sau và phân loại ngữ cảnh được lưu riêng dưới `build/completion/`. |
| P2.2 | Làm rõ LSH là tìm kiếm ứng viên gần đúng, exact Jaccard chỉ kiểm tra ứng viên tìm được, connected components có thể nối bắc cầu. Kiểm tra không giao nhau của group ID không đo missed pairs hoặc residual similarity. |
| P2.3 | Sửa C1–C5 trong [claim–evidence](../research/CLAIM_EVIDENCE.md), báo cáo RQ1/RQ2, final report, defense Q&A, deviations và nguồn LNCS. Giữ metric/Result ID, số liệu và kết luận kiểm định hợp lệ. |
| P2.4 | Sửa prose/caption trong `aggregate.py`, `build_phase8_traceability.py`, figure-builder docstring và các bước đồng bộ/clean slides. Xử lý đoạn text ghép từ nhiều run của PPTX để loại overclaim cả trong speaker notes. |
| P2.5 | Sửa note/docstring/prose trong `src/data/audit.py`, `pipeline.py`, `src/features/bigram.py`, `src/models/tuning.py`, `run_phase2.py`, `run_phase4_experiments.py`. Đối chiếu AST xác nhận không thay tính toán nghiên cứu hoặc luồng train. |
| P2.6 | Ghi strength/missing-evidence riêng cho từng claim: descriptive protocol differences; improvement trong cấu hình đã thử; fitted-model XAI stability; invariants/threat-model có giới hạn; gas và receipt latency theo môi trường. |
| P2.7 | Nêu rõ mỗi seed có OOF trên cùng corpus, với fold và training context khác nhau giữa random/exact/near. Giữ chênh lệch tuần tự dưới dạng mô tả; không gọi là hai corpus khác nhau hoặc phân rã nhân quả. |

## Mức khẳng định sau sửa

- C1: chênh lệch random→near `-0.0484` PR-AUC của LightGBM, gồm các chênh lệch tuần tự `-0.0201` và `-0.0283`; cùng hướng trong bốn họ đã thử. Chưa có common test T*, residual-similarity/LSH recall, cluster bootstrap hay sweep để xác lập hiệu ứng nhân quả hoặc ngưỡng tối ưu.
- C2: E4b đạt tiêu chí cải thiện; E4c chưa cải thiện có ý nghĩa trong cấu hình hiện tại. Giữ các Holm family đã dùng và kết quả âm. E6 có 10 Ponzi, CI rộng và chỉ là code-only sanity check; hiệu quả day-0/kiến trúc khác chưa được xác nhận.
- C3: SHAP thể hiện attribution của mô hình đã fit và độ ổn định quan sát được. Không suy ra nguyên nhân của false negatives hoặc tính đúng của nhãn. Mixed-label groups cần kiểm toán độc lập; Jaccard trên shingle sets không phải phần trăm bytecode edits.
- C4: hồ sơ test lịch sử hỗ trợ các invariant đã định nghĩa, commitment integrity và auditor agreement. Không chứng nhận ML/ground truth hoặc an toàn tuyệt đối; giữ giới hạn `>=k` auditor, EOA tương lai, RPC và mất evidence ngoài chuỗi.
- C5: tách gas D3 khỏi receipt inclusion của D1.attest. Giữ các giá trị, giới hạn mẫu và khác biệt Cancun/L2/Sepolia; D3 accumulation/full-pipeline latency chưa đo. Manual UI vẫn 1/5 và kết quả RQ3b vẫn rejected.

Các tên file/metric ID chứa `leakage`, chuỗi lịch sử trong raw/logs, preregistration và khóa tìm/thay thế trong script được bảo toàn hoặc phân loại theo ngữ cảnh. Câu phủ định overclaim không bị xem là lỗi chỉ vì khớp từ khóa.

## Xác minh nguồn sinh và dữ liệu

Lệnh kiểm tra nguồn sinh:

```powershell
.\.venv\Scripts\python.exe build/completion/check_phase2_generators.py
```

Script chỉ xuất preview dưới `build/completion/phase2_preview/`; không chạy entrypoint train/data pipeline/exporter và không ghi vào canonical `results/` hoặc staging `build/week5/`. Đối chiếu trước/sau cho C1–C5 giữ số và evidence IDs; hai bảng T1 và processed CSV giữ nguyên số/bytes; 44 dòng traceability giữ số, IDs và provenance. Preview PPTX có 23 slide, kiểm tra cả text và notes sau chuỗi updater/clean/sync. Đây là kiểm tra cấu trúc/nội dung, chưa render hoặc đọc trực quan từng slide.

Nguồn PPTX editable và hình gốc được giữ nguyên; script dựng xử lý các chuỗi lịch sử trước khi xuất. Toàn bộ chỉnh sửa tiêu đề/abstract/narrative/slides và kiểm tra bố cục thuộc Phase 3; Phase 2 chỉ sửa các claim quá mức cần thiết trong nguồn LNCS và nguồn sinh. Canonical claim tables/CSV traceability giữ bytes của snapshot trước, có annotation trong tài liệu hiện hành; tái sinh canonical và đối chiếu số thuộc Phase 4. Không chạy `export_from_repo.py`.

Các lệnh xác minh bổ sung dùng venv và log mới, tách khỏi kết quả ngày 03/12:

```powershell
.\.venv\Scripts\python.exe scripts/check_documentation.py
.\.venv\Scripts\python.exe scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -m pytest tests/stats tests/models/test_phase2_outputs.py tests/models/test_phase4_outputs.py tests/models/test_multi_baseline_outputs.py tests/data/test_phase1_outputs.py -q -p no:cacheprovider --disable-warnings
git diff --check
```

Nhóm test đã được đọc trước khi chạy: kiểm tra artifact/statistics, hash/splits, ảnh và smoke inference từ mô hình đóng băng; không refit, tạo kết quả nghiên cứu mới hoặc gửi giao dịch. Kiểm tra bảo toàn dùng baseline Phase 0 cho 3.342 file và snapshot 148 file results/configs. Hồ sơ Phase 0/1 cũng được đối chiếu bytes.

Hồ sơ mới: `phase2_start.json`, `phase2_scan_before.json`, `phase2_scan_after.json`, `phase2_generator_checks.json`, `phase2_checks.json`, `phase2_verification.json` và script kiểm tra dưới `build/completion/`. Preview là sản phẩm kiểm tra tạm, không phải bộ bàn giao cuối và không stage vào commit.

Trong lúc chuẩn bị kiểm tra có lỗi encoding khi in inventory ra terminal, hai mẫu thay text chưa khớp line endings/nội dung và một lỗi dấu ngoặc trong script preview. Các lỗi được sửa trước khi nghiệm thu; chúng không phải lượt nghiên cứu hoặc test PASS. JSON inventory ban đầu được giữ, raw/logs không bị ghi lại và kết quả kiểm tra cuối được lưu riêng.

## Gate P2 và bàn giao

Gate P2 yêu cầu claim hiện hành và nguồn sinh được sử dụng khớp phạm vi bằng chứng, không còn assertion tuyệt đối không được hỗ trợ trong phạm vi đã rà soát; số liệu/IDs/phương pháp và quan sát gốc được bảo toàn. Checklist P2.1–P2.7 chỉ hoàn tất sau kiểm tra preview, artifact và checksum.

Kết quả nghiệm thu: **PASS**. Nhóm test chọn lọc đạt **23/23**; kiểm tra link/LaTeX assets, 31 manifest entries và diff đều trả exit code 0. Lượt preview cuối lúc 19:03:44 +07:00 giữ số và evidence IDs của năm claim, hai bảng T1, processed CSV và 44 dòng traceability; kiểm tra 23 slide/notes xác nhận cách gọi riêng D1.attest cho các headline latency. Đối chiếu lúc 19:04:59 +07:00 xác nhận 3.342 file bảo toàn, 148 file results/configs và 19 hồ sơ Phase 0/1 giữ nguyên bytes. Chín bảng LNCS giữ nguyên các giá trị số; citation/reference/label và các phương trình không đổi. Rà soát ngữ cảnh 22 dòng khớp từ khóa không còn assertion tuyệt đối không được hỗ trợ trong phạm vi đã rà soát.

Có thể chạy lại `.\.venv\Scripts\python.exe build/completion/verify_phase2.py` để đối chiếu snapshot và các receipt hiện có; `--record` chỉ ghi lần đầu và từ chối ghi đè receipt gốc. Việc kiểm tra này không thay thế các gate build/render của Phase 8.

Phase 3–8 chưa hoàn thành. Hiệu chỉnh toàn bộ câu chuyện, build/render PDF/slides, đồng bộ provenance và gói cuối giữ nguyên chủ sở hữu phase trong kế hoạch. Trở ngại MiKTeX ghi ở Phase 0 không được diễn giải thành build thành công trong lượt này.
