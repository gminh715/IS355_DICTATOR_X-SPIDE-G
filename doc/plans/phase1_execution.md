# Phase 1 — Phạm vi, đóng góp và tiêu chí hoàn thành

Ngày thực hiện: 07/12/2026, `Asia/Saigon`. Đầu vào: commit Phase 0 `6c24b9bd705e6de9ba6fcfcc7358cc6adcd758c3`; working tree sạch. Phạm vi được người dùng yêu cầu: triển khai Phase 1, cập nhật checklist, bảo toàn kết quả thực nghiệm gốc và commit riêng.

## Thay đổi theo checklist

| Mục | Sản phẩm |
|---|---|
| P1.1 | Thêm phạm vi phiên bản dùng bằng chứng hiện có vào [research report](../reports/final_report.md#version-scope-contributions-and-completion) và phần ngắn tương ứng trong [README](../../README.md#current-completion-scope). Giữ LNCS và phạm vi đồ án môn học. |
| P1.2 | Chốt ba nhóm đóng góp: đánh giá theo giao thức clone; so sánh biểu diễn trên cấu hình đã chạy; ứng dụng risk attestation có thể kiểm chứng. Đồng bộ phần phạm vi ở [design](../design/design_v2.md) và cập nhật có ngày trong [deviations](../research/DEVIATIONS.md). |
| P1.3 | Giữ ba nhóm câu hỏi RQ1–RQ3, năm hypothesis ID RQ1/RQ2a/RQ2b/RQ3a/RQ3b, các E/S/D/T và Result ID. Định nghĩa P1/P2/P3 là tên đối chiếu giao thức, tách khỏi phase triển khai. |
| P1.4 | Thêm bảng verdict: RQ1/RQ2b inconclusive, RQ2a/RQ3a supported, RQ3b rejected. Tách tiêu chí hoàn thành artifact khỏi việc đạt giả thuyết; giữ các kết quả âm, tiêu chí không đạt và phạm vi conditional. |
| P1.5 | Chuyển mục mở rộng sang giới hạn/hướng phát triển ngoài phiên bản. Các mốc 4/11/13 Dec trong deviations được ghi rõ là kế hoạch lịch sử, giữ ngày để truy nguồn và không còn là hạn đang áp dụng. |
| P1.6 | Thêm [bảng protocol × model family](../reports/final_report.md#completed-protocol-and-model-coverage), liên kết trực tiếp CSV của từng ô có bằng chứng. E1-S0/E1-S1/E1 ánh xạ tới ID CSV gốc, không đổi tên file hay thí nghiệm. |

Phạm vi ngoài phiên bản bao gồm thu thập provenance/timestamp; P4/P4a/rolling-origin/PA2; sweep Jaccard, residual similarity, common test T* và cluster bootstrap; các họ P2 còn thiếu; kiểm toán nhãn/Cohen's kappa; mở rộng external; phép đo D3/live E2E/gas/UI bổ sung; thay thuật toán, ngưỡng, hợp đồng hoặc governance. Bản viết lại AITI/conference cũng ngoài phạm vi. Các giới hạn này không chặn hoàn thiện artifact với số liệu hiện có.

## Đối chiếu bằng chứng

Bảng coverage có 17 ô dẫn tới CSV: random, near, near + F-BIGRAM, near + F-GSEM cho bốn họ mô hình và exact E1 cho LightGBM. Mỗi CSV chứa đúng 25 cặp seed/fold phân biệt, seeds 42–46 và folds 0–4; experiment ID và số feature khớp cách gọi trong bảng. Ba ô P2 E1 của XGBoost/Random Forest/MLP ghi “No recorded run”; không suy ra kết quả từ các giao thức khác. LightGBM còn có E4c exact riêng; điều đó không bổ sung ba ô E1 còn thiếu.

Verdict được đối chiếu với bảng `tab:verdict` trong [LNCS source](../week5/report/main.tex), mục audit/confirmation trong deviations, [statistical results](../../results/stat_tests.csv) và [validation lịch sử 03/12](../../results/logs/week5_validation.json). Các kết quả lịch sử không được mô tả là kiểm tra vừa chạy. Không sửa preregistration hoặc các ID lịch sử.

## Kiểm tra và bảo toàn

Hồ sơ mới được lưu riêng dưới `build/completion/`:

- `phase1_start.json`: HEAD và trạng thái sạch đầu lượt; hash baseline Phase 0 và danh sách nguồn dự kiến sửa.
- `phase1_coverage.json`: các CSV thực tế, experiment ID, số dòng/cặp seed-fold/feature và ba ô thiếu bằng chứng.
- `phase1_checks.json`: lệnh, thời điểm, exit code, stdout/stderr của kiểm tra liên kết/LaTeX assets và manifest hiện có.
- `phase1_verification.json`: đối chiếu SHA-256/file set của 3.342 file bảo toàn, toàn bộ 148 file results/configs và phạm vi nguồn thay đổi.

Các lệnh kiểm tra artifact sử dụng venv, chạy từ repo root:

```powershell
.\.venv\Scripts\python.exe scripts/check_documentation.py
.\.venv\Scripts\python.exe scripts/reproduce_all.py --validate-only
git diff --check
```

Baseline gốc `raw_baseline.json`, mọi hồ sơ Phase 0, preregistration, archive, dữ liệu, folds, mô hình, evidence, deployments, cấu hình và toàn bộ `results/` được giữ nguyên bytes. Không chạy pytest, train/refit, aggregate/export, figure generator, build, benchmark, live chain hoặc giao dịch trong Phase 1. Kiểm tra nguồn của `verify_phase0.py` dành riêng cho ranh giới Phase 0 nên không được dùng để gọi các thay đổi tài liệu được cho phép trong Phase 1 là lỗi bảo toàn; receipt riêng của Phase 1 liệt kê các thay đổi này.

## Gate P1 và phần việc tiếp theo

Gate P1: phạm vi LNCS dùng kết quả hiện có và ba đóng góp được nêu rõ; tiêu chí hoàn thành artifact tách khỏi năm verdict; các mở rộng không có hạn thực hiện mới; bảng coverage chỉ đánh dấu ô có CSV thực tế. Checklist P1.1–P1.6 được cập nhật sau khi đối chiếu bằng chứng và kiểm tra bảo toàn.

Kết quả kiểm tra ngày 07/12/2026: **PASS**. Các lệnh kiểm tra liên kết, 31 manifest entries và whitespace trả exit code 0. Đối chiếu lúc 18:50:12 +07:00 xác nhận 3.342 file bảo toàn, 148 file results/configs và 15 file hồ sơ Phase 0 giữ nguyên bytes. Kiểm tra 769 file nguồn gốc chỉ ghi nhận năm thay đổi tài liệu đúng phạm vi; bảng coverage có 17 ô được xác nhận và ba ô thiếu, cả năm verdict khớp nguồn LNCS. Đây là kiểm tra artifact/tài liệu, không phải kết quả thực nghiệm mới.

Các câu overclaim hiện có trong phần kết quả chi tiết, claim–evidence và nguồn sinh vẫn thuộc Phase 2. Việc đồng bộ tiêu đề, abstract, toàn văn và slides thuộc Phase 3; đồng bộ trạng thái/provenance rộng hơn thuộc Phase 4. Phase 1 không được trình bày như đã hoàn thành các gate này. Trở ngại MiKTeX và khả năng render slide chưa kiểm chứng được giữ theo hồ sơ Phase 0; phase này không cần build PDF/slides.
