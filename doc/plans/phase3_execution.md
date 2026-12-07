# Phase 3 — Đồng bộ câu chuyện báo cáo và slides

Ngày thực hiện: 07/12/2026, Asia/Saigon. Đầu vào: commit `688884d`, working tree sạch. Phase 3 đang thực hiện; gate tổng thể chưa được xác nhận.

- P3.1–P3.4: Đồng bộ tiêu đề trong README, final report, LNCS, slide nguồn và metadata; viết lại abstract theo vấn đề, giao thức, biểu diễn, attestation và giới hạn. Tách gas D3 N=100 theo Cancun/Sepolia khỏi receipt D1.attest, n=30 mỗi mạng.
- P3.6–P3.7: Giữ kết quả âm của GSEM và phân biệt attribution với cải thiện dự đoán; nêu riêng trích xuất feature, local stage timings và receipt. Manual UI vẫn 1/5.
- P3.8: Kiểm tra PPTX nguồn, script và preview 23 slide/notes; sửa tiêu đề nguồn và wording sinh. Preview không phải gói cuối; chưa xem trực quan.
- P3.5 còn mở: đã sửa introduction, related work, sensitivity và conclusion, nhưng cần tiếp tục rà soát toàn bộ kết quả/thảo luận và slide để tìm diễn giải chưa đồng bộ. Một số wording lịch sử vẫn tồn tại ở PPTX nguồn và được hiệu chỉnh qua generator.

## Kiểm tra mới

- So SHA-256 với baseline Phase 0: 3.342 file, 0 thiếu, 0 thay đổi. Không chạy thực nghiệm mới.
- `scripts/check_documentation.py`: exit 0; `scripts/reproduce_all.py --validate-only`: exit 0, 31 manifest entries.
- Preview generator: 23 slides, 5 claim IDs và evidence locators, 2 bảng T1 và 44 dòng traceability được đối chiếu. Script Phase 2 ghi lại receipt cũ trong lúc kiểm tra; receipt đã được khôi phục đúng bytes từ HEAD.
- `build/completion/verify_phase2.py`: exit 1 vì verifier Phase 2 coi thay đổi README và PPTX của Phase 3 là ngoài phạm vi; đồng thời báo 3.342 file bảo toàn, 148 results/configs, 19 hồ sơ trước, 9 bảng số và các cite/ref/label/phương trình không đổi. Không coi exit 1 là PASS.
- `analyze_logic.py --motivation-thread`: exit 0, cảnh báo heuristic về gap và alignment cần được duyệt thủ công; `analyze_abstract.py`: exit 0 nhưng báo thiếu conclusion theo heuristic, 175 từ. Câu kết luận và giới hạn được viết rõ trong abstract; không coi heuristic là phán quyết semantic.
- `.\.venv\Scripts\python.exe -B .agents/skills/latex-paper-en/scripts/compile.py doc/week5/report/main.tex --recipe pdflatex --outdir build/completion/phase3_latex`: exit 1, pdflatex exit 3221226505, MiKTeX bị từ chối truy cập registry và thư mục cấu hình. Chưa có PDF mới, chưa kiểm tra 15 trang hoặc bố cục. Build/render cuối thuộc Phase 8.

Không sửa kết quả, splits, models hay evidence; chưa chạy thêm giao dịch hoặc training. Không kết luận gate P3 đạt cho đến khi P3.5 được rà soát xong.

## Tiếp tục và hoàn tất nội dung — 07/12/2026

Lần tiếp tục bắt đầu từ commit `2db703e`, working tree sạch. Yêu cầu hiện tại của người dùng cho phép thực hiện Phase 3 và commit; không triển khai Phase 4–8. Phần trên ghi lại lần triển khai đầu, không phải kết quả kiểm tra của lần tiếp tục này.

P3.5 đã hoàn tất ở mức nội dung nguồn. Tiêu đề trong README, final report, LNCS và slide nguồn đã thống nhất từ lần đầu; lần này sửa nốt `CITATION.cff`. Không thay version/ngày phát hành lịch sử hoặc tạo release mới.

| Phần rà soát | Hiệu chỉnh và đối chiếu |
|---|---|
| Introduction / contributions | Nêu rõ `+0.0227`, `+0.0075` và 25/25 là kết quả LightGBM; ba họ bổ sung là audit hậu nghiệm. Gas 4.148,10/case được gắn Cancun. Phạm vi kiểm tra là explicit assert branches. |
| Method / setup | Tách paired feature comparisons cùng folds khỏi random/exact/near khác partitions/training contexts trên cùng corpus. Nêu exact-grouped baseline chỉ có LightGBM; giữ Holm-8 chính, Holm m=3 trong family và m=6 giữa family. |
| Results | Đổi diễn giải S1 từ “near-clone bias” sang chênh lệch exact/near; diễn đạt CI của CFG addition chứa 0, không coi điểm ước lượng là 0. Các bảng số, ID và verdict giữ nguyên. |
| Discussion / threats | Nguyên nhân chênh lệch bigram/CFG chưa được cô lập; SHAP là attribution của mô hình, không xác minh cơ chế nhân quả hoặc nhãn. E6 là sanity-only; N>=155 là crossover dẫn xuất từ gas, không phải một batch đo mới. |
| Conclusion | Khép lại ba nhóm đóng góp với cùng phạm vi abstract: clone-aware comparison, feature results và risk attestation. Giữ CFG addition không có cải thiện có ý nghĩa, Sepolia D3 N=100 không đạt gas bound, manual UI 1/5 và D3 full latency chưa đo. |
| Slides / notes | Rà soát 22 slide đầu vào editable và generator, sau đó đọc toàn bộ chữ/notes trong preview 23 slide. Sửa generator cho các đoạn diễn giải, tách D3 gas/D1.attest receipt, bổ sung phạm vi LSH/SHAP/commitment; notes ghi đúng confirmation lịch sử 03/12. Template PPTX đầu vào vẫn giữ các wording/rows cũ được generator thay thế; preview editable mới là đầu ra để kiểm tra nội dung. Không thay riêng binary trong `build/week5/`. |

Đối chiếu semantic dùng `doc/research/CLAIM_EVIDENCE.md` C1–C5 và các bảng/CSV đã dẫn trong final report. Mục âm hoặc không kết luận được vẫn hiện diện. Các extension không còn là lời hứa có deadline trong narrative của report/slides. Đồng bộ toàn bộ tài liệu, annotation lịch sử và metadata còn lại vẫn thuộc Phase 4; ma trận góp ý thuộc Phase 7.

## Kiểm tra trong lần tiếp tục

Lệnh, thời điểm, stdout/stderr và exit code: `build/completion/phase3_checks.json`. Snapshot đầu lượt: `phase3_start.json`. Kiểm tra bảo toàn và preview: `check_phase3.py`, `phase3_verification.json`; toàn bộ nằm dưới `build/completion/`. Không chạy lại script kiểm tra Phase 2 hoặc ghi đè receipt trước đó.

- `scripts/check_documentation.py`: exit 0; liên kết và asset LaTeX hợp lệ.
- `scripts/reproduce_all.py --validate-only`: exit 0; 31 manifest entries, 0 thiếu, 0 example files.
- Nhóm pytest artifact/thống kê theo kế hoạch: **23 passed**, exit 0. Không chạy full ML sweep, contracts/fuzz hay giao dịch testnet.
- Preview generator: 23 slides, 956 đoạn chữ/notes; ZIP hợp lệ. Quét cụm overclaim có chọn lọc không còn hit trong preview; kết luận nội dung dựa thêm vào rà soát semantic phía trên. Đây chưa phải render hoặc gói cuối.
- So SHA-256: **3.342 file baseline, 148 file results/configs và 28 hồ sơ completion trước giữ nguyên**. Giữ các giá trị số của 9 bảng LNCS, mọi bảng số trong final report, citations/references/labels và phương trình LNCS.
- `analyze_logic.py --motivation-thread`: exit 0, còn heuristic warning về gap cuối related work và alignment. Đã đối chiếu thủ công ba contribution với abstract/results/conclusion; không thêm novelty hoặc citation chỉ để thỏa keyword heuristic.
- `analyze_experiment.py ... --section results`: exit 0, heuristic báo thiếu significance/variance. Bảng RQ2, caption và đoạn kết quả có SD, NB CI, Holm p và fold wins; không coi cảnh báo keyword là bằng chứng thiếu số liệu.
- `.\.venv\Scripts\python.exe -B .agents/skills/latex-paper-en/scripts/compile.py doc/week5/report/main.tex --recipe pdflatex --outdir build/completion/phase3_preview/latex`: exit `4294967295` (tương đương `-1`); pdflatex bên trong exit `3221226505`. MiKTeX báo `RegOpenKeyExW` / `CreateDirectoryW: Access is denied` với registry/cấu hình người dùng. Không có PDF mới để nghiệm thu, không thay chính sách bảo mật/cấu hình máy. Log lưu đường dẫn outdir tuyệt đối tương ứng.

**Gate P3:** P3.1–P3.8 đạt phần nguồn nội dung và preview chữ. PDF, bố cục, citation resolution sau compile và giới hạn 15 trang **chưa xác minh**; gate trình bày tổng thể chưa đạt và tiếp tục mở tại Phase 8. Không diễn giải bản PDF hoặc test lịch sử thành kiểm tra mới. Checklist đánh dấu đúng phần nội dung đã làm, không đánh dấu P8.1–P8.6.
