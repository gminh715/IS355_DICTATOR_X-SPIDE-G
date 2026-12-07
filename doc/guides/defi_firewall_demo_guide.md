# Hướng Dẫn Vận Hành & Kịch Bản Trình Diễn 3 Phút — X-SPIDE-G DeFi Pre-Transaction Firewall

Tài liệu này hướng dẫn khởi chạy hệ thống demo **X-SPIDE-G DeFi Pre-Transaction Firewall** chỉ bằng một lệnh duy nhất, checklist kiểm tra trước giờ thuyết trình, kịch bản trình diễn chuẩn **3 phút**, và phương án xử lý sự cố tức thì.

> [!NOTE]
> **Ranh giới mô phỏng & thực chứng:** Lớp giao diện sàn staking (tên Vault, mức APY quảng cáo, TVL minh họa) được gắn nhãn rõ ràng là **`Simulated DeFi DApp`**. Toàn bộ địa chỉ hợp đồng, bytecode EVM, điểm số **LightGBM E1**, phân rã **TreeSHAP**, đồ thị **F-GSEM CFG**, gói **Canonical JSON (`keccak256` + IPFS CIDv1)** và hợp đồng **`RiskAttestationRegistry.vy` (`D1`)** đều là dữ liệu thật và tính toán trực tiếp từ lõi `src/evidence/`.

---

## 1. Lệnh Khởi Chạy 1-Lệnh (1-Click Launch)

Chạy tại thư mục gốc `Blockchain/`:

### Chế độ Trình Diễn Đầy Đủ (Local Anvil + Seeded Demo State — Khuyến nghị)
```powershell
.\.venv\Scripts\python.exe -m scripts.run_firewall_demo --with-anvil-rpc --seed-demo-state
```
Lệnh này tự động:
1. Khởi chạy cầu nối PyEVM Anvil nội bộ tại `http://127.0.0.1:8545` (`chainId = 31337`) và triển khai sẵn `D1` (`RiskAttestationRegistry.vy`), `D2`, `D3` với Hội đồng 3 Auditor (`threshold = 2`).
2. Mồi sẵn trạng thái mẫu trên chuỗi để trang chủ vừa mở lên đã có đầy đủ sắc thái thực tế:
   - **`TurboPayout 2x Doubler Pool`** (`xspide_05760`): **`ON-CHAIN BLACKLISTED (2/2 AUDITORS)`** (`Approved`).
   - **`Phoenix Flash Yield Farm`** (`xspide_07401`): **`Under Review (1/2)`** (`Open`).
   - **`HyperYield ETH Multiplier Vault`** (`xspide_00439`): cố ý giữ **`Unverified`** để người thuyết trình trực tiếp bấm chặn, giải thích và bỏ phiếu Quorum `0/2 → 2/2` trên sân khấu.
3. Nạp 1 lần mô hình LightGBM + TreeSHAP + pre-warm đồ thị CFG cho 8 Vault và phục vụ cả REST API `/api/*` lẫn giao diện React đã build (`web/dist/`) trên cổng duy nhất **`http://127.0.0.1:8000`**.

> [!TIP]
> **Cách ly dữ liệu sạch với Git:** Toàn bộ bằng chứng tạm sinh ra trong buổi demo được ghi vào `build/firewall_demo_evidence/` (đã nằm trong `.gitignore`), không làm bẩn thư mục `evidence/` đã chốt của bài nghiên cứu.

### Các Tuỳ Chọn Bổ Sung Hữu Ích
- **Tự mở trình duyệt ngay khi sẵn sàng:** thêm `--open-browser`
- **Chế độ Phát triển (Vite HMR `:5173` + API `:8000`):**
  ```powershell
  .\.venv\Scripts\python.exe -m scripts.run_firewall_demo --with-anvil-rpc --seed-demo-state --dev
  ```
- **Chế độ Static ML + CFG / MetaMask Testnet (không cần PyEVM local, hữu ích nếu máy bị chính sách Windows Application Control chặn DLL mở rộng):**
  ```powershell
  .\.venv\Scripts\python.exe -m scripts.run_firewall_demo
  ```
  Hoặc giữ nguyên luồng dự phòng tự động:
  ```powershell
  .\.venv\Scripts\python.exe -m scripts.run_firewall_demo --with-anvil-rpc --seed-demo-state --allow-offline-fallback
  ```
- **Kiểm tra nhanh cấu hình không mở server (`--check-only`):**
  ```powershell
  .\.venv\Scripts\python.exe -m scripts.run_firewall_demo --check-only
  ```

---

## 2. Checklist Chuẩn Bị Trước Giờ Demo (T-2 Phút)

- [ ] **Build frontend mới nhất:** Đảm bảo `web/dist/index.html` đã tồn tại (nếu vừa sửa giao diện, chạy `cd web; npm run build` hoặc thêm cờ `--build-web`).
- [ ] **Mở trình duyệt tại `http://127.0.0.1:8000`** (hoặc `:5173` nếu dùng `--dev`).
- [ ] **Kiểm tra thanh Navbar trên cùng:**
  - Bộ chọn mạng đang ở **`Anvil Local (31337)`** (hoặc **`Sepolia Testnet`** nếu trình diễn ký ví thật).
  - Đèn trạng thái báo **`RPC Live · Block #...`** (nếu chạy có RPC) và hiển thị địa chỉ hợp đồng **`D1: 0x5FbD...0aa3`**.
  - Công tắc lá chắn đang bật xanh: **`X-SPIDE-G Firewall: PROTECTED (ON)`**.
- [ ] **Kiểm tra lưới Vault trên màn hình chính:**
  - `TurboPayout 2x Doubler Pool` mang nhãn đỏ **`ON-CHAIN BLACKLISTED (2/2 AUDITORS)`**.
  - `Phoenix Flash Yield Farm` mang nhãn vàng **`Under Review (1/2)`**.
  - `HyperYield ETH Multiplier Vault` (`xspide_00439`) mang nhãn xám **`Unverified`**.
  - `CoreETH Liquid Staking Vault` (`xspide_03506`) sẵn sàng cho lượt thử giao dịch sạch.
- [ ] *(Tuỳ chọn nếu dùng MetaMask)* Mở sẵn ví MetaMask trên trình duyệt ở mạng **Sepolia** hoặc **Anvil Local (31337)** với tài khoản `Authorized Auditor`.

---

## 3. Kịch Bản Trình Diễn Chuẩn 3 Phút (Step-by-Step)

### Mốc `0:00 – 0:30` (30s) · Bối cảnh DeFi & Khoảnh khắc Chặn Giao Dịch
- **Thao tác:**
  1. Giới thiệu nhanh thanh trạng thái trên cùng (`X-SPIDE-G Firewall: PROTECTED (ON)`) và các Vault giả lập trên sàn `Simulated DeFi DApp` (nhấn mạnh: vỏ giao diện mô phỏng sàn DeFi, nhưng hợp đồng & bytecode là thật 100% từ tập `S_code`).
  2. Chỉ nhanh vào thẻ **`TurboPayout 2x Doubler Pool`** đã bị hội đồng đánh dấu **`ON-CHAIN BLACKLISTED (2/2 AUDITORS)`** và **`Phoenix Flash Yield Farm`** đang **`Under Review (1/2)`**.
  3. Tại thẻ **`HyperYield ETH Multiplier Vault`** (`380% APY`, `xspide_00439`), nhập `1.0` ETH và bấm **`Deposit ETH`**.
- **Điểm nhấn cần nói:**
  > *"Ngay khoảnh khắc người dùng bấm Deposit, tiền chưa hề đi ra khỏi ví. Lá chắn X-SPIDE-G đánh chặn trước khi ký, chạy 3 bước phân tích trong chưa đầy 100 ms và bật phán quyết **BLOCK**: xác suất Ponzi đạt **99.84%** vượt xa ngưỡng **25.67%**, giữ an toàn **1.0 ETH**."*
- **Lưu ý trình bày:** Chỉ vào 3 thẻ cảnh báo ngôn ngữ tự nhiên (`[CFG Flow]` vòng lặp `CALL`, `[CFG Flow]` đường đi `CALLVALUE -> CALL`, `[SHAP Driver]` mật độ đọc/ghi sổ cái).

### Mốc `0:30 – 1:30` (60s) · Mổ Xẻ Bằng Chứng Kỹ Thuật (SHAP + Interactive CFG)
- **Thao tác:**
  1. Bấm nút **`Inspect Forensic Proof`** để mở ngăn kéo **Forensic Proof Drawer**.
  2. Ở tab **`SHAP Attribution`**: rà chuột qua các thanh đỏ đứng đầu (`SLOAD`, `SSTORE`, `CALL`, `has_loop_with_call`) để cho thấy đóng góp từng đặc trưng chính xác 6 chữ số thập phân.
  3. Chuyển sang tab **`Interactive CFG (F-GSEM)`**: phóng to/kéo nhẹ đồ thị luồng điều khiển và **click trực tiếp vào một block vòng lặp chứa `CALL`** (được tô màu nổi bật).
  4. Chỉ vào bảng danh sách lệnh EVM (`PC` + `Mnemonic`) hiện ra cho block đó, sau đó lướt nhanh qua tab **`Raw Telemetry & Hashes`** (`code_hash`, `model_version_hash`, `n_scc_cycles`).
- **Điểm nhấn cần nói:**
  > *"Thay vì hộp đen 'AI nói đây là scam', chuyên gia kiểm toán có thể click vào từng basic block trong đồ thị F-GSEM CFG để kiểm chứng tận mắt vòng lặp phân phối tiền của hợp đồng."*

### Mốc `1:30 – 2:15` (45s) · Khép Kín Vòng Lặp Blockchain (IPFS + Quorum `2/2`)
- **Thao tác:**
  1. Bấm tab **`On-Chain Quorum`** (hoặc nút **`Report On-Chain / Quorum`**).
  2. Bấm **`Package IPFS Evidence & Submit to Auditors`** để tạo Canonical JSON, mã băm `keccak256` (`evidence_hash`) và `ipfs://bafkrei...`.
  3. Ở khu vực **`Anvil 1-Click Auditors (31337)`** (hoặc chuyển **`MetaMask Live Signer`** nếu đang ở Sepolia):
     - Chọn **`Auditor #1`** → bấm đăng ký hồ sơ (`register_case`) → bấm bỏ phiếu **`Approve`** → trạng thái chuyển ngay thành **`Open (1/2)`**.
     - Hệ thống tự chuyển sang **`Auditor #2`** → bấm bỏ phiếu **`Approve`** → trạng thái chuyển ngay thành **`Approved (2/2)`** kèm nhật ký sự kiện `CaseRegistered`, `Attested`, `StatusChanged`.
  4. Cuộn nhẹ ra nền hoặc chỉ vào thanh trạng thái trong Modal: nhãn hợp đồng đã đổi thành **`ON-CHAIN BLACKLISTED (2/2 AUDITORS)`**.
- **Điểm nhấn cần nói:**
  > *"Từ giây phút này, mọi người dùng DeFi tiếp theo truy cập sàn đều thấy ngay cảnh báo cấm on-chain từ hội đồng Quorum k-of-n, không cần chạy lại suy luận từ đầu."*

### Mốc `2:15 – 2:45` (30s) · Kiểm Chứng Zero-Trust & Giả Lập Sửa 1 Byte
- **Thao tác:**
  1. Bấm tab **`Zero-Trust Tamper Check`** (hoặc link **`Inspect Canonical JSON in Tamper Check`**).
  2. Bấm **`Verify Against Smart Contract`** → hiện banner xanh **`✅ VERIFIED — verify_evidence() == true`**.
  3. Bấm **`Simulate 1-Byte Tamper`** (hệ thống đổi đúng 1 ký tự từ `0.256746` thành `0.256747` trong JSON) → đối chiếu `keccak256` đổi khác hoàn toàn và hợp đồng trả về **`❌ TAMPERED / REJECTED ON-CHAIN — verify_evidence() == false`**.
  4. Bấm **`Restore Original Canonical JSON`** để khôi phục trạng thái xác thực hợp lệ.
- **Điểm nhấn cần nói:**
  > *"Chỉ cần ai đó sửa 1 byte trên báo cáo off-chain, hàm `verify_evidence()` trên `RiskAttestationRegistry` từ chối tức thì — đảm bảo tính bất biến tuyệt đối cho bằng chứng AI."*

### Mốc `2:45 – 3:00` (15s) · Giao Dịch Sạch `ALLOW` & Mở Rộng Hỏi Đáp
- **Thao tác:**
  1. Đóng Modal bằng **`Cancel Transaction & Keep Funds Safe`** (hoặc nút `X`), chỉ vào thẻ `HyperYield ETH Multiplier Vault` ngoài trang chủ lúc này đã cập nhật nhãn đỏ **`ON-CHAIN BLACKLISTED (2/2 AUDITORS)`**.
  2. Tại thẻ **`CoreETH Liquid Staking Vault`** (`xspide_03506`), bấm **`Deposit ETH`** → Modal bật xanh **`ALLOW`** với nút **`Proceed to Wallet Confirmation`** (hoặc **`Connect MetaMask to Proceed`**).
- **Gợi ý phần Hỏi Đáp (Q&A):** Nếu ban giám khảo muốn thử một hợp đồng lạ bất kỳ, cuộn xuống khung **`Interact with Custom Contract`**, dán một địa chỉ `0x...` (kèm RPC) hoặc chuỗi bytecode hex để quét trực tiếp ngay tại chỗ (và lưu ý rõ thông báo minh bạch rằng 23 đặc trưng tài khoản được gán `0.0` khi quét tĩnh bytecode đơn lẻ).

---

## 4. Phương Án Dự Phòng & Xử Lý Sự Cố (Troubleshooting)

| Tình huống gặp phải | Nguyên nhân thường gặp | Cách xử lý nhanh trong < 15 giây |
| :--- | :--- | :--- |
| **Chạy `--with-anvil-rpc` báo `ImportError: DLL load failed while importing _util` (Application Control)** | Chính sách bảo mật Windows chặn native `.pyd` của `bitarray` khi nạp `web3` / `py-evm` | Chạy ở chế độ không dùng PyEVM local: `.\.venv\Scripts\python.exe -m scripts.run_firewall_demo` (hoặc thêm `--allow-offline-fallback`). Toàn bộ luồng ML LightGBM + SHAP + F-GSEM CFG + đóng gói Canonical JSON + kiểm chứng off-chain vẫn chạy đủ 100%, và có thể kết nối trực tiếp MetaMask sang **Sepolia / Arbitrum Sepolia** qua trình duyệt. |
| **Mất kết nối Internet tại hội trường** | Wi-Fi yếu, không gọi được RPC Sepolia | Luôn ưu tiên chạy `--with-anvil-rpc --seed-demo-state` ở mạng **`Anvil Local (31337)`** — toàn bộ hệ thống chạy 100% offline trên localhost. |
| **Cổng `:8000` hoặc `:8545` đang bị chiếm dụng** | Phiên demo trước chưa tắt hẳn | Chạy đổi cổng ngay: `.\.venv\Scripts\python.exe -m scripts.run_firewall_demo --with-anvil-rpc --seed-demo-state --port 8010 --rpc-port 8546`. |
| **Truy cập `http://127.0.0.1:8000` chỉ thấy JSON `{ "spa_built": false }`** | Thư mục `web/dist/` chưa được build | Chạy lại kèm `--build-web` hoặc chạy `cd web; npm run build` rồi mở lại launcher. |
| **MetaMask báo lỗi nonce / RPC mismatch khi chuyển phiên Anvil** | Restart PyEVM Anvil làm reset số block & nonce về `0` | Trong MetaMask: **Settings → Advanced → Clear activity tab data** để đồng bộ lại nonce cho mạng local `31337`. |
| **Muốn reset toàn bộ hồ sơ mồi về trạng thái ban đầu** | Đã bấm `Approved` hết cho `xspide_00439` ở lượt chạy thử | Tắt launcher (`Ctrl+C`), xóa thư mục tạm `build/firewall_demo_evidence` (nếu muốn) rồi chạy lại lệnh `run_firewall_demo --with-anvil-rpc --seed-demo-state`. |
