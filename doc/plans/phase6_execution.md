# Phase 6 — Chuẩn hóa tái lập và kiểm tra artifact

Ngày thực hiện: 07/12/2026, Asia/Saigon. Đầu vào: `0bde983859df1535484a9a26d6c3611a30442f13`, working tree sạch. Người dùng yêu cầu thực hiện Phase 6, cập nhật checklist, giữ nguyên kết quả thực nghiệm gốc và commit. Không triển khai Phase 7–8 trong lượt này.

## Checklist và sản phẩm

| Mục | Xử lý / bằng chứng |
|---|---|
| P6.1 | [Reproducibility](../reproducibility.md) có ba workflow riêng: kiểm tra artifact hiện có; tái sinh bảng/hình ghi derived outputs; chạy lại nghiên cứu ngoài phạm vi. README và README portable-kit do generator sinh dùng cùng phân biệt này. |
| P6.2 | Đọc `scripts/run_all.py`, Makefile, `reproduce_all.py`, aggregate/figure generators và launcher. `verify` có bootstrap khi thiếu data, mặc định refit E1, gọi local gas suite và contract/evidence tests; `--no-refit` không bỏ gas/bootstrap. Sửa docstring/CLI help/Makefile help và hướng dẫn, giữ nguyên execution AST ngoài docstrings/help. |
| P6.3 | Chạy các checker/test artifact hiện hữu, không gọi `run_all` modes, `make verify`, download, pipeline, training, E5 gas execution hoặc full contract/fuzz suite. CLI `run_all --help` chỉ kiểm tra help text và thoát trước dispatch. |
| P6.4 | Rà local links/assets và các path dạng text trong tài liệu hiện hành. Bảng [historical paths](../README.md#source-ownership) giải thích Streamlit/signer đã nghỉ dùng; team/Q&A phân biệt đóng góp lịch sử với launch hiện tại. Raw/log/archive giữ path cũ và bytes. |
| P6.5 | Đối chiếu `web/package.json` (`tsc --noEmit && vite build`), Vite `dist`, launcher và Starlette routes. Hướng dẫn dùng `npm --prefix web run build`; build thành công trước deliverable tests. `--check-only` được mô tả đúng là khởi tạo app/RPC/seed đã chọn rồi thoát, không phải artifact-only. Không đổi API/UI logic hoặc dependencies. |
| P6.6 | Đọc các output tests và `verify_week5_consistency.py`. Mapping 23 slides, 31 Result IDs, tám LNCS table locators và tám hình vẫn đúng. C02 đòi giới hạn fork attribution trên slide 10; Phase 5 đã chuyển footer sang view gas và bỏ cụm này. Khôi phục cụm `fork attribution unverified` trong nguồn sinh footer, không hạ/bỏ kiểm tra hoặc sửa manifest. |
| P6.7 | Link/asset check, manifest validation, 33 test, frontend build và 20 đối chiếu nguồn/OOXML đạt. Rà ngữ nghĩa: group separation không bảo đảm exhaustiveness; manifest tồn tại không xác nhận claim; web build không xác nhận UI ký ví; chi phí chưa đo, lịch sử fuzz và verdict giữ nguyên. Không thêm test prose cố định hay sửa test để đạt PASS. |
| P6.8 | `build/completion/phase6_start.json`, `phase6_checks.json`, `phase6_source_checks.json`, `phase6_verification.json` và helper `check_phase6.py`. Có lệnh, exit code, thời điểm +07:00, stdout/stderr, phạm vi và hash. Không ghi đè hồ sơ completion trước hoặc JUnit/validation lịch sử. |

## Phạm vi side effects đã đối chiếu

| Lệnh / nguồn | Side effects và cách dùng |
|---|---|
| `reproduce_all.py --validate-only`, `make validate-results` | Kiểm tra manifest và companion files; không tái sinh data/results. |
| `reproduce_all.py`, `make results`, `reproduce.sh` | Ghi tables, processed summaries, figures. Không chạy trong phase này; hướng dẫn tách khỏi validation. |
| `export_from_repo.py`, `make export-raw` | Có thể ghi lại standardized raw/log/provenance; không dùng cho completion. |
| `run_all --mode verify`, `--no-refit`, `make verify` | Research execution; mặc định refit + local gas/tests, có bootstrap missing data. Chỉ chạy CLI `--help`, không chạy mode. |
| Frontend build | Vite thay generated `web/dist/` sau typecheck; không khởi động app hoặc ký ví. Ba file dist sau build khớp bytes trước build. |
| Demo launcher | Nạp model/app/evidence store; cờ local RPC/seed triển khai và mồi local contracts. Không chạy trong phase này, kể cả `--check-only`. |
| Submission staging/build | Hai staging directory generated bị reset; compile/package ghi dưới `build/week5/`. `--commit` gắn nhãn, không checkout source. Phase 8 còn phải kiểm tra dirty/source hashes, slide PDF freshness, render và kit/ZIP. |

Đã cập nhật nguồn README portable-kit trong `prepare_week5_release.py`, nhưng không chạy staging/package. Preview chỉ trích literal README vào `build/completion/phase6_preview/portable_README.md`; không coi đó là portable kit đã nghiệm thu. README LNCS đổi câu “đã <=15 trang” thành yêu cầu cần xác minh ở final build. Giới hạn MiKTeX trước đó chưa được chạy lại hoặc gán PASS.

## Kiểm tra mới

Lệnh chính (đều exit 0), dùng dependency đang có; không cài thêm:

```powershell
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -B -m pytest tests/stats tests/models/test_phase2_outputs.py tests/models/test_phase4_outputs.py tests/models/test_multi_baseline_outputs.py tests/data/test_phase1_outputs.py -q -p no:cacheprovider --disable-warnings
.\.venv\Scripts\python.exe -B -m pytest tests/contracts/test_phase7_outputs.py -q -p no:cacheprovider --disable-warnings
npm --prefix web run build
.\.venv\Scripts\python.exe -B -m pytest tests/test_phase8_deliverables.py -q -p no:cacheprovider --disable-warnings
.\.venv\Scripts\python.exe -B -m scripts.run_all --help
```

Kết quả: **23 + 4 + 6 = 33 tests passed**; manifest **31 entries, 0 thiếu, 0 example**. Model test dự đoán từ model đã đóng băng; không fit. E5 output tests không dùng fixture EVM hoặc live RPC. Phase 8 test module chỉ kiểm tra sources/artifacts/traceability/web file/secret patterns, không kiểm tra PDF/slides render hay ZIP. Build `Vite 6.4.6` xử lý 1.744 modules, exit 0; có cảnh báo JS chunk 622,14 kB vượt ngưỡng 500 kB. Không đổi code splitting/ngưỡng cảnh báo vì đây là kiểm tra build, không tối ưu app trong phase này.

`check_phase6.py` dùng helper preview Phase 5 đã đóng băng để dựng PPTX trong scratch riêng, rồi đối chiếu các quy tắc nguồn liên quan của final verifier. **23 slides / 956 đoạn chữ và notes**, **20 source consistency checks** đạt: fuzz dates/counts, fork boundary, runtime stages, 214 records, manifest slide positions, table labels/numbers, references, sensitivity bound, embedded PNGs và README inventory. Đây là subset nguồn/OOXML; không chạy hoặc tuyên bố full `verify_week5_consistency.py` trên gói chưa build. Test/verifier hiện hữu giữ bytes.

Refresh bảo toàn/preview sau chỉnh tài liệu, không chạy lại tests/build:

```powershell
.\.venv\Scripts\python.exe -B build/completion/check_phase6.py --verify-only
```

## Bảo toàn và Gate P6

Hash và inventory checks cuối xác nhận **3.342 baseline files** không đổi; **147 results/configs tracked** giữ nguyên từ đầu phase. Snapshot Phase 0 có **148** file gồm một log ignored: 145 giữ baseline gốc, ba derived prose outputs giữ bản Phase 4 qua hash tại đầu Phase 6. Hai baseline gốc không đổi. **42 hồ sơ completion trước**, datasets/splits/models/evidence, contracts, tests, API/web source, dependency/lock files, deployment metadata, LNCS TeX/bibliography/PPTX template và archive/logs được bảo toàn theo hash/inventory. Build frontend giữ nguyên cả ba file dist. Không có quan sát nghiên cứu mới.

**Gate P6: PASS** cho P6.1–P6.8 trong phạm vi hướng dẫn, artifact verification và frontend build. Checklist đã cập nhật. Phase 7–8 còn mở: feedback-response matrix, build/render báo cáo/slides, giới hạn 15 trang, portable kit/ZIP/provenance cuối và UI React/MetaMask tương tác chưa nghiệm thu. Không dùng PASS lịch sử hoặc 33 test hiện tại để thay các gate đó.
