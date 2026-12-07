# Phase 8 — Build cuối và bàn giao

Ngày thực hiện: 07/12/2026, Asia/Saigon. Base revision: `b0120bf6927ee993021cfb79e09833435f91455d` (Phase 7), working tree sạch lúc bắt đầu. Người dùng yêu cầu Phase 8, hoàn tất P7.6b, cập nhật checklist, bảo toàn kết quả gốc và commit. Đây là bàn giao local; không tạo tag, push hoặc phát hành release.

## Kết quả nghiệm thu

| Mục | Bằng chứng / kết quả |
|---|---|
| P8.1 / P8.2 | Báo cáo LNCS **15 trang gồm references**, render Poppler, đọc từng trang 1–15; xem abstract trang 1 và conclusion trang 13–14. Không còn clipped text, overfull box hoặc reference/citation chưa resolve. |
| P8.3 | **23 slide** xuất PDF/PNG bằng Microsoft PowerPoint 16.0, đọc từng slide; 16 slide chính và 7 phụ lục. Sửa các badge/caption xuống dòng và locator phản hồi trên slide 17; xuất lại và duyệt lại các slide bị ảnh hưởng. |
| P8.4 | Giữ nguyên `llncs.cls`, `splncs04.bst`, bibliography, font và layout template. Compile pdfLaTeX → BibTeX → pdfLaTeX qua skill driver, shell escape tắt. |
| P8.5 | Năm binary/gói cũ được cách ly dưới `build/completion/phase8_prior/`. Gói cuối có member list tường minh; kiểm tra hash compiled inputs/PPTX export/visual review bắt buộc, từ chối bytes cũ. |
| P8.6 | Stage kit từ nguồn canonical; validate-only **31 manifest entries** từ bên trong kit; mirror configs/results/docs và ZIP member bytes khớp. Đây là results kit, không phải full research environment. |
| P7.6b / P7.6 | [Ma trận phản hồi](../reports/feedback_response.md#liên-kết-nguồn-và-bàn-giao-sau-phase-8) có locator cuối và receipt SHA-256; FB-24 thành Đã xử lý. Các hạn chế nghiên cứu giữ nguyên. |

## Thay đổi nguồn và bố cục

Nguồn sau các phase trước compile ra 16 trang. Đã bỏ đoạn diễn giải lặp trong abstract, contributions, phương pháp/setup và discussion để đạt 15 trang; chi tiết vẫn truy được về reports/records. Không thu nhỏ font hoặc thay template. Giữ ba phương trình, labels và tập citation keys. Tám bảng giữ bytes; bảng related-work chỉ đổi dấu nối không ngắt dòng trước citation thành khoảng trắng để wrap. Các giá trị trong cả chín bảng giữ nguyên, cùng tất cả CSV/JSON/figures và verdict.

Làm rõ setup E6 chỉ có 107 binaries PonziGuard, Unica dùng overlap audit; sửa mô tả `make verify` đúng side effects refit/gas/tests. Slides cập nhật ngày handoff, các giới hạn C1/C4/C5 và D3/CFG, bỏ dòng còn nói formal response pending. Không nâng chất lượng dự đoán hoặc an toàn hệ thống từ việc đóng gói.

Builder lưu `BUILD_RECEIPT.json`, hash input TeX/bibliography/class/style/figures, PDF/page count và compile driver. `SOURCE_PROVENANCE.json` lưu base commit, trạng thái dirty lúc package, hash từng source thực tế và aggregate SHA-256, receipts render/review. Verifier kiểm tra source bytes và base ancestor, do đó commit cuối không làm sai provenance dù label vẫn là base Phase 7. Nhãn `v1.0.3-report` chỉ là metadata lịch sử. Không sửa run provenance/manifest nghiên cứu.

`prepare_week5_release.py --kit-only` cho phép đồng bộ tài liệu cuối mà giữ bản PDF đã duyệt. Gói submission gồm report PDF, PPTX, slide PDF, LaTeX ZIP, kit ZIP, ma trận phản hồi, Week 4 DOCX và hai JSON manifest/provenance. Kit bao gồm các PDF góp ý gốc. Receipt hash ngoài ZIP tránh tự tham chiếu: ma trận dẫn tới receipt, không chèn hash ZIP vào chính member của ZIP.

## Kiểm tra đã thực hiện

Lệnh và stdout/exit được ghi trong [phase8_checks.json](../../build/completion/phase8_checks.json); [verification receipt](../../build/completion/phase8_verification.json) ghi bảo toàn và so khớp cuối. Có **38 test** phù hợp: 23 thống kê/saved data-model outputs, 4 saved E5 artifacts, 6 deliverable-source checks và 5 test mới cho source drift/compiled-input drift/stale slide export/incomplete visual review. Không dùng full research runner hoặc contract/fuzz fixtures. Web source không đổi, dùng dist đã build và xác minh trong Phase 6; không coi test existence là UI interaction.

Compile và export được chạy với quyền native được duyệt vì sandbox chặn registry/cache MiKTeX và COM PowerPoint. Lần chạy có quyền đã thành công; không sửa security policy, cài dependencies hoặc bật shell escape. Hai warning còn lại: amsmath không redefine `vec`, epstopdf không có shell escape; không cần chuyển đổi figure ngoài luồng. Không có overfull box/citation/reference warning ở bản cuối. [Compile log](../../build/completion/phase8_compile_final.txt) và [visual review receipt](../../build/completion/phase8_visual_review.json) gắn với bytes cuối.

Các checks riêng: canonical documentation links; manifest validate-only ở full repo; kit validate-only từ cwd của kit; selected pytest; consistency verifier C01–C09 cùng baseline; ZIP integrity/member/hash; kiểm tra bảng/phương trình/citation keys; `git diff --check`. Đây là kiểm tra bàn giao, không tái xác nhận thực nghiệm bằng chạy lại.

## Bảo toàn và giới hạn

**3.342 file baseline** không đổi. Snapshot Phase 0 **148 results/configs** được đối chiếu (ba derived prose outputs giữ bản Phase 4); **147 tracked results/configs** giữ bytes đầu Phase 8. **55 hồ sơ completion trước** và ba PDF góp ý giữ nguyên. Dữ liệu đầu vào, splits, models, algorithms, contracts, evidence/deployments, preregistration, nghiên cứu logs, template PPTX/class/bibliography và các test cũ không sửa. Không train/refit, rerun gas/fuzz, gọi RPC, thu thập thêm, deployment hoặc ký ví.

Giữ RQ1/RQ2b inconclusive, RQ2a/RQ3a supported, RQ3b rejected. Manual UI vẫn 1/5; React/Starlette tương tác và fresh clean-clone research workflow chưa xác minh. S3/timestamps, residual similarity/common-test causal audit, larger external data, label audit, systematic literature verification và các mở rộng governance/CFG vẫn giữ giới hạn. Không dùng build PASS thay cho kết quả còn thiếu.

## Locator và hash cuối

[Receipt sản phẩm](../../build/completion/phase8_artifacts.json) ghi SHA-256 đầy đủ của PDF/PPTX/ZIP/feedback/provenance, source snapshot và hash manifest trong ZIP. [Bảng handoff](../reports/feedback_response.md#liên-kết-nguồn-và-bàn-giao-sau-phase-8) liên kết trực tiếp sản phẩm đã kiểm tra. Generated binaries ở `build/week5/` theo convention ignored; commit lưu nguồn, checklist và receipts kiểm tra, không ghi lại experimental outputs.
