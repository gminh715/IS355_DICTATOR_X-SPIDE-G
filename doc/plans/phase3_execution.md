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
