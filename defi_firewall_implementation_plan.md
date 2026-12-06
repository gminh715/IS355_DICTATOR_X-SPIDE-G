# Kế Hoạch Triển Khai Web Demo Thực Tế — Ý Tưởng 1: X-SPIDE-G DeFi Pre-Transaction Firewall

**Dự án:** X-SPIDE-G (*Graph-Enhanced Explainable Ponzi Detection & Multi-Auditor On-Chain Risk Attestation*)  
**Mục tiêu:** Thay thế trải nghiệm form học thuật rời rạc trên Streamlit bằng một **ứng dụng Web3 thực tế mô phỏng Ví / Sàn DeFi Staking có tích hợp Lá chắn Chặn Lừa đảo Trước Giao dịch (Pre-Transaction Firewall)**, tận dụng 100% lõi mô hình LightGBM + SHAP + đồ thị EVM CFG (`F-GSEM` / `F-GSTAT`) + hợp đồng thông minh Vyper `RiskAttestationRegistry.vy` đã kiểm chứng.

---

## 1. Nguyên Tắc Thiết Kế & Ràng Buộc Bất Biến

> [!IMPORTANT]
> **1. Bảo toàn tuyệt đối hệ thống hiện tại (Zero Regression):**  
> Giữ nguyên 100% [streamlit_app.py](file:///c:/Users/minhg/Desktop/Blockchain/app/streamlit_app.py), [signer/index.html](file:///c:/Users/minhg/Desktop/Blockchain/signer/index.html), [requirements.txt](file:///c:/Users/minhg/Desktop/Blockchain/requirements.txt), [Makefile](file:///c:/Users/minhg/Desktop/Blockchain/Makefile) và toàn bộ bài kiểm thử hiện hữu (đặc biệt là [test_phase8_deliverables.py](file:///c:/Users/minhg/Desktop/Blockchain/tests/test_phase8_deliverables.py)). Web demo mới nằm độc lập tại `src/firewall_api/`, `web/` và `scripts/run_firewall_demo.py`, chạy trên cổng riêng (`:8000`) không xung đột với Streamlit (`:8501`).

> [!IMPORTANT]
> **2. Dữ liệu thật, Mô hình thật, Blockchain thật (Zero Mocked Inference):**  
> Chỉ phần "vỏ sản phẩm DeFi" (tên gọi Vault, mức lãi suất quảng cáo kiểu *380% APY* để tái hiện bẫy Ponzi ngoài đời) được gắn nhãn rõ là *Simulated DeFi DApp*. Toàn bộ **địa chỉ hợp đồng, runtime bytecode, điểm rủi ro LightGBM, đóng góp SHAP, cấu trúc đồ thị CFG, gói Canonical JSON (`keccak256`) và trạng thái Quorum `k-of-n` trên chuỗi** đều tính toán trực tiếp từ [src/evidence/](file:///c:/Users/minhg/Desktop/Blockchain/src/evidence/).

> [!TIP]
> **3. Tương thích Windows Application Control & Offline-Safe Demo:**  
> - **Backend Python:** Xây dựng trên `starlette==1.10.0` + `pydantic==2.14.3` + `uvicorn==0.54.0` **đã được cài sẵn và xác thực trong `.venv`**, tránh phải cài thêm thư viện chứa C-extension/DLL lạ dễ bị Windows Application Control chặn.  
> - **Frontend:** React + Vite + TypeScript + Tailwind CSS + `ethers.js v6` chạy trên `Node.js v24.18.0` sẵn có trên máy, biên dịch ra gói tĩnh `web/dist/` để Uvicorn phục vụ chung trên **1 cổng duy nhất** khi trình diễn.  
> - **Chế độ Mạng Kép:** Hỗ trợ chuyển mượt giữa **Anvil PyEVM Local (`chainId = 31337`)** qua [local_rpc_server.py](file:///c:/Users/minhg/Desktop/Blockchain/scripts/local_rpc_server.py) (đảm bảo demo không bao giờ lỗi vì mất mạng/kẹt gas) và **Sepolia / Arbitrum Sepolia** ký trực tiếp bằng ví **MetaMask** ngay trên trang.

---

## 2. Kiến Trúc Tổng Thể & Luồng Chặn Giao Dịch

```mermaid
flowchart LR
    subgraph UI["Frontend Web App (React + Vite + Tailwind + ethers.js v6)"]
        V["1. DeFi Yield Hub<br/>(Vault Cards + Custom 0x Deposit)"]
        M["2. X-SPIDE-G Firewall Modal<br/>(Block / Warn / Clear Verdict)"]
        D["3. Forensic Proof Drawer<br/>(Interactive CFG + SHAP + Tamper Check)"]
        Q["4. In-Modal Wallet Signer<br/>(MetaMask / Anvil 1-Click Quorum)"]
    end

    subgraph API["Backend ASGI (Starlette + Pydantic + Uvicorn)"]
        I["/api/firewall/intercept"]
        E["/api/evidence/package & verify"]
        A["/api/anvil/act (chain_id == 31337 only)"]
    end

    subgraph CORE["Lõi X-SPIDE-G Hiện Hữu (src/evidence/ & src/features/)"]
        ML["inference.py<br/>LightGBM + TreeSHAP + F-GSEM CFG"]
        TR["translator.py (Mới)<br/>SHAP/CFG -> Cảnh báo dễ hiểu"]
        CA["canonical.py & storage.py<br/>Canonical JSON + IPFS CIDv1 + Git Mirror"]
        CH["chain_client.py<br/>Web3 RPC + Event Decoder"]
    end

    subgraph CHAIN["EVM Blockchain (Anvil 31337 / Sepolia / Arbitrum Sepolia)"]
        SC["RiskAttestationRegistry.vy (D1)<br/>k-of-n Quorum & verify_evidence()"]
    end

    V -->|"Bấm 'Deposit ETH'"| I
    I --> ML
    ML --> TR
    I --> CH
    CH <--> SC
    I -->|"Verdict + Cảnh báo + Graph JSON"| M
    M -->|"Xem bằng chứng sâu"| D
    D <--> E
    E --> CA
    M -->|"MetaMask (Live) / 1-Click (Anvil)"| Q
    Q -->|"Tx trực tiếp qua trình duyệt"| SC
    Q -.->|"Local test (31337)"| A
    A -.-> SC
```

---

## 3. Lộ Trình Triển Khai Chi Tiết Theo 6 Phase

```mermaid
flowchart LR
    P1["Phase 1<br/>Kịch bản Vault &<br/>Risk Translator"] --> P2["Phase 2<br/>Backend ASGI API &<br/>Graph Serializer"]
    P2 --> P3["Phase 3<br/>Giao diện Sàn DeFi<br/>& Kết nối Ví"]
    P3 --> P4["Phase 4<br/>Firewall Modal &<br/>Interactive CFG/SHAP"]
    P4 --> P5["Phase 5<br/>Quorum On-Chain &<br/>Live Tamper Check"]
    P5 --> P6["Phase 6<br/>1-Click Launcher,<br/>Test & Kịch bản Demo"]
```

---

### Phase 1: Chuẩn Hóa Danh Mục DeFi Vault & Bộ Dịch Cảnh Báo Ngôn Ngữ Tự Nhiên

**Mục tiêu:** Chuyển hóa các con số kỹ thuật khô khan (`shap_top_k`, `has_loop_with_call`, `path_callvalue_to_call`, `status`) thành ngôn ngữ bảo mật trực quan cho người dùng cuối, đồng thời tuyển chọn danh sách hợp đồng thật từ tập `S_code` để đóng vai các dự án trên sàn DeFi.

#### Công việc chi tiết
1. **Xây dựng danh mục Vault thực tế (`src/firewall_api/vault_catalog.py`):**
   - Tuyển chọn tự động `6–8` hợp đồng thật từ tập holdout trong `data/processed/contracts.parquet` (`S_code`), trộn lẫn hợp đồng **Ponzi thật** (bắt buộc có mặt mẫu chuẩn `xspide_00439` — `0x2c2e3baa2191cf325a28a01ff42340f2ae677572` với điểm `0.998390`) và hợp đồng **Non-Ponzi sạch**.
   - Gắn metadata trình diễn ở tầng UI (tên Pool, mô tả chiến lược, mức APY quảng cáo, TVL minh họa) nhưng giữ nguyên `sample_id`, `subject_address`, `code_hash` và `stripped_bytecode_hex` thật.
2. **Xây dựng bộ dịch giải thích tất định (`src/firewall_api/translator.py`):**
   - Thiết kế quy tắc ánh xạ 1-1 (không sinh văn bản ngẫu nhiên, không dùng LLM bịa lý do) từ đầu ra của `AnalysisResult` sang các thẻ cảnh báo dễ hiểu theo 3 mức độ (`CRITICAL`, `WARNING`, `SAFE`):
     - `has_loop_with_call == 1` → *"Phát hiện vòng lặp đi kèm lệnh chuyển tiền ngoại bộ (`CALL`) — cấu trúc điển hình dùng để chia trả tiền nhà đầu tư sau cho người vào trước."*
     - `path_callvalue_to_call == 1` → *"Tồn tại luồng điều khiển nối trực tiếp từ tiền nạp vào (`CALLVALUE`) sang lệnh giải ngân (`CALL`)."*
     - `has_selfdestruct == 1` → *"Hợp đồng chứa mã lệnh tự hủy (`SELFDESTRUCT`), có nguy cơ rút cạn thanh khoản và xóa mã nguồn."*
     - Top SHAP dương lớn trên nhóm opcode lưu trữ/gọi hàm (`SLOAD`, `SSTORE`, `CALL`, `CALLDATALOAD`) → dịch thành chỉ báo mật độ đọc/ghi sổ cái nhà đầu tư bất thường so với hợp đồng chuẩn.
     - `account_features_imputed == True` (khi quét bytecode mới chưa có lịch sử giao dịch) → hiển thị rõ cảnh báo minh bạch rằng 23 đặc trưng tài khoản đang đặt mặc định `0.0`.
3. **Định nghĩa Ma trận Quyết định của Lá chắn (Firewall Policy):**
   - `BLOCK` (Đỏ): `score >= threshold` (`0.256746`) **HOẶC** trạng thái on-chain trên `RiskAttestationRegistry` là `Approved` (đã xác nhận rủi ro bởi hội đồng `k-of-n`).
   - `WARN` (Vàng): `score < threshold` nhưng trên chain đang có hồ sơ `Open` / `Disputed`, hoặc bytecode chỉ phân tích tĩnh (`account_features_imputed == True`) có chỉ số tiệm cận ngưỡng.
   - `ALLOW` (Xanh): `score < threshold` và không có cảnh báo rủi ro trên chain.

#### Sản phẩm bàn giao & Tiêu chí hoàn thành (Exit Criteria)
- File mới: `src/firewall_api/__init__.py`, `src/firewall_api/vault_catalog.py`, `src/firewall_api/translator.py`.
- Unit test `tests/firewall/test_translator_and_catalog.py` xác nhận: `xspide_00439` trả về quyết định `BLOCK` kèm đúng cảnh báo vòng lặp `CALL` và top SHAP khớp tuyệt đối với [inference.py](file:///c:/Users/minhg/Desktop/Blockchain/src/evidence/inference.py).

---

### Phase 2: Xây Dựng Backend ASGI API & Bộ Tuần Tự Hóa Đồ Thị Tương Tác

**Mục tiêu:** Cung cấp REST API phản hồi nhanh (`< 100 ms` mỗi lượt chặn cho mẫu có sẵn) và xuất dữ liệu đồ thị `CFG` / `Opcode Transition` dưới dạng JSON (`nodes`, `edges`, danh sách lệnh từng block) thay cho ảnh tĩnh Matplotlib.

#### Công việc chi tiết
1. **Bộ chuyển đổi đồ thị sang JSON (`src/firewall_api/graph_json.py`):**
   - Chuyển `CFGResult` ([gsem.py](file:///c:/Users/minhg/Desktop/Blockchain/src/features/gsem.py)) thành danh sách `nodes` (gồm `block_id`, `start_pc`, `end_pc`, cờ `has_call`, `has_callvalue`, `has_sstore`, `has_selfdestruct`, `in_cycle`, và danh sách tối đa các lệnh `pc + mnemonic` bên trong block) và `edges` (gồm `source`, `target`, loại cạnh jump/fallthrough).
   - Chuyển `transition_graph` (`nx.DiGraph`) thành top cạnh chuyển tiếp có trọng số cao nhất để vẽ nhanh trên trình duyệt.
2. **Thiết kế các Endpoint chuẩn hóa (`src/firewall_api/app.py` & `schemas.py`):**
   - Nạp 1 lần duy nhất (`lifespan`) mô hình `load_baseline_model()` và `load_s_code_catalog()` vào bộ nhớ.
   - `GET /api/status`: Trả về cấu hình mạng (`anvil`, `sepolia`, `arbitrum-sepolia`), kết nối RPC hiện tại, thông tin hợp đồng `D1` (`address`, `threshold`, `auditor_count`, danh sách `auditors`).
   - `GET /api/vaults?network=...`: Trả về danh sách các DeFi Vault kèm trạng thái on-chain mới nhất (quét từ sự kiện `CaseRegistered` & `get_case()`).
   - `POST /api/firewall/intercept`: Đầu vào nhận `sample_id` hoặc `subject_address` + `rpc_url` hoặc `bytecode_hex`, số lượng `deposit_eth` và `network`. Trả về trọn gói: quyết định Firewall (`BLOCK` / `WARN` / `ALLOW`), điểm số ML, ngưỡng $\tau^*$, `shap_top_k`, cảnh báo ngôn ngữ tự nhiên, JSON đồ thị CFG/Opcode, và hồ sơ on-chain (nếu hợp đồng đã từng được đăng ký trên `RiskAttestationRegistry`).
   - `POST /api/evidence/package`: Gọi [canonical.py](file:///c:/Users/minhg/Desktop/Blockchain/src/evidence/canonical.py) và [storage.py](file:///c:/Users/minhg/Desktop/Blockchain/src/evidence/storage.py) để tạo gói bằng chứng chuẩn hóa, lưu IPFS CIDv1 + Git mirror `evidence/<case_id>.json`, trả về toàn bộ tham số sẵn sàng ký giao dịch.
   - `POST /api/evidence/verify`: Đối chiếu bất kỳ chuỗi JSON bằng chứng nào với `evidence_hash` và định danh lưu trên smart contract (`verify_evidence_payload` + `verify_evidence_onchain`).
   - `POST /api/anvil/act`: Chế độ ký nhanh phục vụ demo offline cho Auditor `#1/#2/#3`, **khóa bảo mật cứng `chain_id == 31337`** (mọi mạng khác trả `HTTP 403 Forbidden`).

#### Sản phẩm bàn giao & Tiêu chí hoàn thành (Exit Criteria)
- File mới: `src/firewall_api/graph_json.py`, `src/firewall_api/schemas.py`, `src/firewall_api/app.py`.
- Test tự động `tests/firewall/test_api_endpoints.py` kiểm tra toàn bộ endpoint, cấu trúc JSON đồ thị và chốt chặn an toàn `chain_id == 31337`.

---

### Phase 3: Khởi Tạo Giao Diện Sàn DeFi Giả Lập (DeFi Yield Hub Frontend)

**Mục tiêu:** Xây dựng giao diện người dùng mang đúng diện mạo một nền tảng DeFi Staking thực tế, tích hợp ví MetaMask trực tiếp và công tắc bật/tắt lá chắn X-SPIDE-G để tạo hiệu ứng đối lập trực quan khi thuyết trình.

#### Công việc chi tiết
1. **Khởi tạo dự án Frontend (`web/`):**
   - Cấu hình **Vite + React + TypeScript + Tailwind CSS + Lucide Icons + `ethers` (v6)**.
   - Cấu hình proxy `/api` về `http://127.0.0.1:8000` khi phát triển và xuất bản tĩnh vào `web/dist/` khi đóng gói.
2. **Thanh Điều Hướng & Trạng Thái Bảo Vệ (Top Security Bar):**
   - Bộ chọn mạng (`Anvil Local 31337`, `Sepolia Testnet`, `Arbitrum Sepolia`).
   - Nút **Connect MetaMask** ngay trên góc phải: tự động kiểm tra địa chỉ ví với contract `D1` để gắn huy hiệu vai trò (`DeFi User`, `Authorized Auditor`, hoặc `Registry Owner`).
   - Công tắc nổi bật **"🛡️ X-SPIDE-G Firewall: PROTECTED (ON) / BYPASSED (OFF)"**:
     - Khi tắt (`OFF`), bấm *Deposit* sẽ đi thẳng tới bước gọi ví thông thường (minh họa người dùng DeFi không được bảo vệ).
     - Khi bật (`ON`), mọi thao tác *Deposit* đều bị X-SPIDE-G đánh chặn và kiểm tra trước.
3. **Màn hình Sàn Đầu Tư (Vault Marketplace & Custom Contract Input):**
   - Lưới thẻ **Yield Vaults**: hiển thị tên Vault, địa chỉ rút gọn (có nút copy), APY quảng cáo, nhãn trạng thái On-Chain hiện tại (*Verified Safe*, *Unverified*, hoặc *🚨 Flagged by Quorum*), ô nhập số `ETH` muốn gửi và nút **"Deposit ETH"**.
   - Khung **"Interact with Custom Contract"**: cho phép giám khảo/người xem nhập bất kỳ địa chỉ `0x...` (tự động kéo `eth_getCode` qua RPC) hoặc dán trực tiếp chuỗi hex runtime bytecode để thử thách hệ thống ngay tại chỗ.

#### Sản phẩm bàn giao & Tiêu chí hoàn thành (Exit Criteria)
- Thư mục `web/` biên dịch thành công (`npm run build` không lỗi TypeScript), giao diện hiển thị đầy đủ danh sách Vault thật từ `/api/vaults` và kết nối được ví MetaMask.

---

### Phase 4: Xây Dựng Hộp Thoại Đánh Chặn (Firewall Modal) & Ngăn Kéo Giải Thích Tương Tác

**Mục tiêu:** Hoàn thiện "trái tim" của Ý tưởng 1 — màn hình lá chắn bật lên ngay khoảnh khắc người dùng bấm nạp tiền, kết hợp giữa **cảnh báo cực kỳ dễ hiểu cho người phổ thông (Lớp 1)** và **bằng chứng AI + đồ thị sâu cho hội đồng chuyên môn (Lớp 2)**.

#### Công việc chi tiết
1. **Lớp 1 — Màn hình Phán quyết Tức thì (Consumer Shield View):**
   - Thanh tiến trình quét 3 bước thời gian thực: *(1) Disassembling EVM Bytecode → (2) Running LightGBM + CFG Analysis → (3) Querying On-Chain Attestation Registry*.
   - **Banner Phán quyết & Đồng hồ Rủi ro (Risk Gauge):** Hiển thị rõ xác suất Ponzi (ví dụ `99.84%` so với ngưỡng $\tau^* = 25.67\%$), số tiền đang định nạp (ví dụ `1.0 ETH` được giữ an toàn), và huy hiệu trạng thái từ `RiskAttestationRegistry`.
   - **Danh sách Cảnh báo Ngôn ngữ Tự nhiên:** Hiển thị 3–4 lý do cụ thể kèm nhãn nguồn gốc (`[CFG Flow]`, `[SHAP Driver]`, `[On-Chain Quorum]`).
   - **Cụm Nút Hành động:**
     - Nếu `BLOCK`: Nút chính màu xanh lá/xanh dương lớn **"Cancel Transaction & Keep Funds Safe"**; nút phụ **"Inspect Forensic Proof"**; nút ẩn dưới cảnh báo phụ *"Proceed Anyway (Unsafe)"*.
     - Nếu `ALLOW`: Nút chính **"Proceed to Wallet Confirmation"** để ký giao dịch mẫu an toàn.
2. **Lớp 2 — Ngăn kéo Hồ sơ Kỹ thuật (Expandable Forensic Proof Drawer):**
   - **Tab 1 — SHAP Feature Attribution:** Biểu đồ thanh ngang tương tác hiển thị Top-10 đặc trưng đẩy điểm rủi ro tăng (đỏ) hoặc giảm (xanh), di chuột xem giá trị chuẩn hóa 6 chữ số thập phân.
   - **Tab 2 — Interactive Basic-Block CFG (`F-GSEM`):** Sơ đồ luồng điều khiển tương tác (phóng to/thu nhỏ, kéo thả); tô màu nổi bật các basic block chứa `CALL` trong vòng lặp, `CALLVALUE` và `SELFDESTRUCT`. **Click vào bất kỳ node nào** sẽ mở bảng đọc từng dòng lệnh EVM (`PC` + `Mnemonic`) bên trong block đó.
   - **Tab 3 — Raw Telemetry & Hashes:** Hiển thị `code_hash`, `model_version_hash`, `feature_schema_hash` và các chỉ số `F-GSEM` (`n_blocks`, `n_scc_cycles`, `unresolved_jump_ratio`).

#### Sản phẩm bàn giao & Tiêu chí hoàn thành (Exit Criteria)
- Bấm *Deposit* vào Vault chứa `xspide_00439` bật ngay màn hình chặn đỏ với điểm `99.84%`, mở được sơ đồ CFG tương tác và xem được danh sách lệnh EVM khi click vào từng khối.
- Bấm *Deposit* vào Vault hợp đồng sạch hiển thị màn hình xanh `ALLOW` mượt mà.

---

### Phase 5: Khép Kín Vòng Lặp Blockchain — Báo Cáo Lên Chuỗi, Bỏ Phiếu Quorum & Thử Giả Mạo

**Mục tiêu:** Biến lá chắn từ công cụ đọc thụ động thành một mạng lưới bảo mật phi tập trung sống động: phát hiện hợp đồng độc hại → đóng gói bằng chứng IPFS → Hội đồng Auditor xác nhận `k-of-n` ngay trong Modal → mọi người dùng tiếp theo tự động thấy nhãn cấm trên chuỗi, kèm tính năng thử phá bằng chứng 1-byte.

#### Công việc chi tiết
1. **Luồng Đóng gói & Ký Xác nhận Ngay trong Modal (Tab *"On-Chain Quorum"*):**
   - Nếu hợp đồng bị chặn chưa có trên `RiskAttestationRegistry`, hiển thị nút **"Package IPFS Evidence & Submit to Auditors"** → sinh Canonical JSON, hiển thị `case_id`, `evidence_hash` và `evidence_uri` (`ipfs://bafkrei...`).
   - Hỗ trợ **2 phương thức ký liền mạch** ngay tại chỗ (không cần mở trang rời):
     - **MetaMask Live Signer (`ethers.js v6`):** Gọi trực tiếp `register_case(...)` và `attest(case_id, decision, reason_hash)` từ trình duyệt trên Sepolia / Arbitrum Sepolia / Anvil.
     - **Anvil Demo Fast-Switcher (Chỉ hiện khi mạng là `31337`):** Thanh chọn nhanh `Auditor #1`, `Auditor #2`, `Auditor #3` để trình diễn trọn vẹn kịch bản chuyển trạng thái `Open (0/2) → Open (1/2) → Approved (2/2)` (hoặc `Disputed` khi 1 thuận 1 chống) chỉ trong 15 giây.
   - Ngay khi giao dịch xác nhận đủ Quorum `2/2`, thẻ Vault ngoài trang chủ tự động cập nhật huy hiệu **"🚨 ON-CHAIN BLACKLISTED (2/2 AUDITORS)"** và dòng thời gian sự kiện (`CaseRegistered`, `Attested`, `StatusChanged`) cập nhật trực tiếp.
2. **Trình Kiểm chứng Không Tin cậy & Giả lập Sửa 1 Ký tự (Zero-Trust Tamper Simulator):**
   - Tích hợp khung xem Canonical JSON tải từ IPFS/Git mirror kèm nút **"Verify Against Smart Contract"** (`verify_evidence() == true` → **✅ VERIFIED**).
   - Nút bấm 1-click **"Simulate 1-Byte Tamper"** (hoặc tự gõ sửa trực tiếp trong khung JSON, ví dụ đổi `"threshold":"0.256746"` thành `"0.256747"`): giao diện lập tức tính lại `keccak256`, gọi lại `verify_evidence()` trên hợp đồng thông minh và đổi sang **❌ TAMPERED / REJECTED ON-CHAIN**.

#### Sản phẩm bàn giao & Tiêu chí hoàn thành (Exit Criteria)
- Thực hiện trọn vẹn luồng khép kín trên trình duyệt: *Chặn giao dịch → Đóng gói Evidence → Ký đủ Quorum 2/2 → Cập nhật trạng thái Vault → Kiểm chứng JSON gốc (`True`) & JSON bị sửa 1 byte (`False`)*.

---

### Phase 6: Công Cụ Khởi Chạy 1-Lệnh, Kiểm Thử Tổng Thể & Kịch Bản Trình Diễn

**Mục tiêu:** Đảm bảo chỉ cần chạy **1 lệnh duy nhất** là toàn bộ hệ thống (Blockchain local đã mồi sẵn dữ liệu mẫu + Backend API + Giao diện DeFi Firewall) sẵn sàng trình diễn trong vòng 5 giây, không phát sinh lỗi cấu hình khi lên bục demo.

#### Công việc chi tiết
1. **Xây dựng trình khởi chạy hợp nhất (`scripts/run_firewall_demo.py`):**
   - Hỗ trợ cờ `--with-anvil-rpc` (tự bật [local_rpc_server.py](file:///c:/Users/minhg/Desktop/Blockchain/scripts/local_rpc_server.py) trên cổng `:8545` và triển khai sẵn `RiskAttestationRegistry`).
   - Hỗ trợ cờ `--seed-demo-state`: tự động đăng ký trước 1 hồ sơ Ponzi đã được duyệt `2/2 Approved` và 1 hồ sơ đang chờ `1/2 Open` trên Anvil local để giao diện Sàn DeFi vừa mở lên đã có đủ các trạng thái thực tế đẹp mắt (trong khi mẫu chính `xspide_00439` vẫn để trống `Unregistered` cho người thuyết trình tự tay bấm demo trực tiếp!).
   - Phục vụ đồng thời REST API `/api/*` và giao diện đã build `web/dist/` tại `http://127.0.0.1:8000` (hoặc kèm cờ `--dev` để chạy Vite HMR ở `:5173`).
2. **Kiểm thử hồi quy & End-to-End:**
   - Viết test tích hợp `tests/firewall/test_e2e_firewall_flow.py` mô phỏng trọn vẹn kịch bản từ lúc bấm *Deposit* đến lúc xác minh chống giả mạo trên PyEVM.
   - Chạy lại toàn bộ `pytest` của kho mã nguồn để xác nhận không ảnh hưởng bất kỳ kết quả nghiên cứu hay bài kiểm thử Phase 1–8 nào.
3. **Tài liệu hướng dẫn & Kịch bản nói 3 phút (`docs/defi_firewall_demo_guide.md`):**
   - Viết checklist chuẩn bị trước giờ demo 2 phút, kịch bản bấm từng bước (30s mở màn chặn giao dịch → 60s mổ xẻ CFG/SHAP → 45s ký Quorum 2/2 → 30s thử giả mạo 1 byte) và phương án dự phòng sự cố.

#### Sản phẩm bàn giao & Tiêu chí hoàn thành (Exit Criteria)
- Lệnh `.\.venv\Scripts\python.exe -m scripts.run_firewall_demo --with-anvil-rpc --seed-demo-state` khởi động trơn tru và mở web tại `http://127.0.0.1:8000`.
- `.\.venv\Scripts\python.exe -m pytest` vượt qua 100% (bao gồm cả bộ test cũ và bộ test mới trong `tests/firewall/`).

---

## 4. Cấu Trúc Thư Mục Dự Kiến Bổ Sung

```text
Blockchain/
├── defi_firewall_implementation_plan.md   # Tài liệu kế hoạch triển khai này
├── docs/
│   └── defi_firewall_demo_guide.md        # Kịch bản trình diễn 3 phút & xử lý sự cố (Phase 6)
├── scripts/
│   └── run_firewall_demo.py               # Lệnh chạy 1-click (PyEVM RPC + Seed + API + Web UI) (Phase 6)
├── src/
│   └── firewall_api/                      # Backend ASGI bọc lõi src/evidence/ (Phase 1–2)
│       ├── __init__.py
│       ├── vault_catalog.py               # Ánh xạ các Vault giả lập -> mẫu thật trong S_code
│       ├── translator.py                  # Dịch tất định SHAP + CFG -> cảnh báo người dùng cuối
│       ├── graph_json.py                  # Xuất Basic-Block CFG & Transition Graph sang JSON
│       ├── schemas.py                     # Pydantic request/response models
│       └── app.py                         # Starlette ASGI routes + static SPA serving
├── web/                                   # Frontend React + Vite + TypeScript + Tailwind (Phase 3–5)
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── api/                           # Client gọi /api/*
│       ├── web3/                          # Tích hợp MetaMask & RiskAttestationRegistry (ethers v6)
│       ├── components/
│       │   ├── Navbar.tsx                 # Chọn mạng, nối ví, công tắc Firewall ON/OFF
│       │   ├── VaultGrid.tsx              # Danh sách các Staking Vault & ô nhập Custom 0x
│       │   ├── FirewallModal.tsx          # Hộp thoại chặn giao dịch (Lớp 1: Cảnh báo dễ hiểu)
│       │   ├── ForensicDrawer.tsx         # Ngăn kéo kỹ thuật (Lớp 2: SHAP + Interactive CFG)
│       │   ├── QuorumActionPanel.tsx      # Đóng gói IPFS + Ký MetaMask / 1-click Anvil Quorum
│       │   └── TamperCheckPanel.tsx       # Kiểm chứng Zero-Trust & thử sửa 1-byte JSON
│       └── App.tsx
└── tests/
    └── firewall/                          # Bộ kiểm thử tự động cho API & E2E flow (Phase 1, 2, 6)
        ├── test_translator_and_catalog.py
        ├── test_api_endpoints.py
        └── test_e2e_firewall_flow.py
```

---

## 5. Bảng Tóm Tắt Tiến Độ & Cổng Kiểm Soát Chất Lượng

| Phase | Hạng mục chính | Thành phần cốt lõi | Cổng kiểm tra hoàn thành (Exit Gate) |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Danh mục Vault & Bộ dịch cảnh báo | `vault_catalog.py`, `translator.py` | Ánh xạ đúng hợp đồng thật trong `S_code`; luật dịch SHAP/CFG tất định, có unit test |
| **Phase 2** | Backend ASGI & Graph JSON | `graph_json.py`, `schemas.py`, `app.py` | Toàn bộ API phản hồi chuẩn, khóa cứng `chain_id == 31337` cho khóa test Anvil |
| **Phase 3** | Giao diện Sàn DeFi & Ví Web3 | `Navbar`, `VaultGrid`, `ethers.js v6` | Build sạch không lỗi TS; kết nối được MetaMask; bật/tắt được lá chắn Firewall |
| **Phase 4** | Hộp thoại Chặn & Đồ thị Tương tác | `FirewallModal`, `ForensicDrawer` | Chặn đúng `xspide_00439` (`99.84%`), click vào node CFG xem được lệnh EVM |
| **Phase 5** | Bỏ phiếu On-Chain & Thử giả mạo | `QuorumActionPanel`, `TamperCheckPanel` | Ký đủ `2/2` cập nhật nhãn Vault real-time; sửa 1 byte JSON báo `TAMPERED` tức thì |
| **Phase 6** | Đóng gói 1-Lệnh & Kiểm thử tổng thể | `run_firewall_demo.py`, `pytest` | Chạy 1 lệnh lên đủ cả chuỗi + API + Web; 100% `pytest` toàn repo xanh |
