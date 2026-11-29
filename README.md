# ĐỒ ÁN CUỐI KỲ: BỘ LỌC CỔ PHIẾU THÔNG MINH (NEO API FINTECH)
### Smart Stock Screener & Multi-Factor Microstructure Ranking Engine

* **Trường:** Đại học Kinh tế - Luật (UEL) - Đại học Quốc gia TP.HCM  
* **Khoa:** Tài chính - Ngân hàng  
* **Học phần:** Gói phần mềm ứng dụng cho tài chính 1 (Mã lớp: 261BFF401101 / 261BFF401102)  
* **Sinh viên thực hiện:** Nguyễn Hà Yến Vy | **MSSV:** K244141706  
* **Nền tảng hạ tầng:** VPBankS NeoAPI & SSI FastConnect API v3 (100% Dữ liệu thực tế, Zero Mock)  
* **Nguyên tắc an toàn:** Tuyệt đối không lưu trữ khóa bí mật, mật khẩu hay địa chỉ IP riêng tư trên Git.

---

## 👨‍🏫 HƯỚNG DẪN CHẠY ỨNG DỤNG DÀNH CHO GIẢNG VIÊN

Dashboard ưu tiên VPBankS NeoAPI và chuyển sang SSI iBoard khi VPBankS không xác thực được. Nếu cần nhập tài khoản hoặc API key của mình, giảng viên hãy mở PowerShell tại thư mục dự án và chạy lệnh sau để sao chép tệp mẫu thành tệp cấu hình riêng:

```powershell
Copy-Item .env.example .env
```

Lệnh này chỉ tạo bản sao, chưa điền thông tin đăng nhập. Mở tệp `.env` vừa tạo bằng trình soạn thảo văn bản, rồi điền các giá trị được VPBankS hoặc SSI cấp vào những dòng tương ứng bên dưới. Chỉ lưu tệp này trên máy cá nhân; không gửi hoặc đưa lên GitHub.

#### VPBankS NeoAPI

Điền `NEO_USERNAME` và `NEO_PASSWORD` bằng thông tin đăng nhập VPBankS. Điền `NEO_WHITELIST_IP` bằng **IP tĩnh công khai** mà giảng viên đã đăng ký với VPBankS; VPBankS cần đưa IP này vào whitelist trước khi kết nối. `NEO_ACCOUNT_NO` có trong tệp mẫu nhưng phiên bản hiện tại không dùng biến này để xác thực, nên không cần điền.

#### SSI FastConnect / iBoard

Chỉ khi được SSI cấp quyền FastConnect, điền `SSI_API_KEY` và `SSI_API_SECRET`; ứng dụng dùng hai giá trị này để yêu cầu access token. Không cần điền `SSI_PRIVATE_KEY` vì phiên bản hiện tại không dùng giá trị này. Nếu SSI yêu cầu giới hạn IP, hãy liên hệ SSI để đăng ký IP tĩnh công khai của máy chạy ứng dụng. Ứng dụng không có mục nhập IP SSI; `NEO_WHITELIST_IP` chỉ dành cho VPBankS, không dùng cho SSI.

SSI iBoard mặc định có thể truy cập mà không cần API key nếu endpoint công khai khả dụng trên mạng đang dùng. Nếu endpoint yêu cầu xác thực, cần có thông tin FastConnect hợp lệ hoặc dùng VPBankS. Nếu không có nguồn nào truy cập được, ứng dụng sẽ báo lỗi thay vì tạo dữ liệu giả.

Thông tin đăng nhập, mật khẩu, khóa API và IP whitelist là thông tin cá nhân: chỉ lưu trong `.env` trên máy giảng viên; không gửi, commit lên Git hoặc nộp kèm dự án. Sau khi lưu cấu hình, khởi động lại ứng dụng.

### Kiểm thử tùy chọn

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Nếu cổng 8501 đang được sử dụng, chạy bằng cổng khác:

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/app/main.py --server.port 8502
```

---

## 🌐 KHẢ NĂNG XỬ LÝ 100% DỮ LIỆU THỰC TẾ TOÀN BỘ CÁC MÃ TRÊN THỊ TRƯỜNG

Hệ thống được lập trình dựa trên 2 bộ tài liệu kỹ thuật chính thức:
1. **VPBankS NEO API Specification (158 trang):**
   * Endpoint `GET /stock/stockDetail?marketCode=ALL` hỗ trợ phân trang (`pageNo`, `pageSize`, `totalPages`) tải toàn bộ dữ liệu thị trường.
   * Endpoint `GET /stock/stockDetailByIndex?indexCode=VN30` tải rổ chỉ số VN30.
2. **SSI FastConnect API v3 & iBoard Query Specification (457 trang):**
   * Sàn HOSE (`/stock/exchange/hose`): ~414 mã cổ phiếu niêm yết.
   * Sàn HNX (`/stock/exchange/hnx`): ~299 mã cổ phiếu niêm yết.
   * Sàn UPCOM (`/stock/exchange/upcom`): ~807 mã cổ phiếu đăng ký giao dịch.
   * Rổ VN30 (`/stock/group/VN30`): 30 cổ phiếu đầu ngành có tính thanh khoản cao nhất.

Khi người dùng chọn tùy chọn `ALL (100% Toàn bộ Thị trường: HOSE, HNX, UPCOM)`, hệ thống sẽ quét và hợp nhất hơn **1.520+ mã cổ phiếu**, mang lại bức tranh định lượng hoàn chỉnh cho toàn thị trường chứng khoán Việt Nam mà không dùng bất kỳ dữ liệu giả lập (Zero Mock Data).

---

## 🖥️ THIẾT KẾ GIAO DIỆN HỢP NHẤT 1 TAB DUY NHẤT (ALL-IN-ONE DASHBOARD)

Nhằm tối ưu hóa luồng thao tác của Giảng viên và Nhà đầu tư, giao diện ứng dụng được cấu trúc thành **1 Tab Duy Nhất**:  
`📊 BẢNG ĐIỀU KHIỂN ĐỊNH LƯỢNG TOÀN THỊ TRƯỜNG & HỖ TRỢ RA QUYẾT ĐỊNH`

Toàn bộ 5 phân khu chức năng được trình bày liên tục, trực quan theo thứ tự phân tích tài chính logic:

```
┌────────────────────────────────────────────────────────────────────────┐
│  THANH TRẠNG THÁI HỆ THỐNG: Kênh dữ liệu thực tế, Whitelist IP, Giờ VN │
├────────────────────────────────────────────────────────────────────────┤
│  TỔNG QUAN ÁP LỰC: Đồng hồ Market OBI Gauge & 6 Thẻ Metric Thanh khoản │
├────────────────────────────────────────────────────────────────────────┤
│  [TAB DUY NHẤT: BẢNG ĐIỀU KHIỂN ĐỊNH LƯỢNG TOÀN DIỆN & HỖ TRỢ RA QUYẾT ĐỊNH]
│                                                                        │
│  📋 PHẦN 1: BẢNG LỌC CỔ PHIẾU ĐỊNH LƯỢNG & CHIẾN LƯỢC THỰC CHIẾN       │
│     • Bảng lọc realtime đa nhân tố (Giá, %ΔP, OBI, Khối ngoại, Điểm)   │
│     • Gắn nhãn chiến lược tự động: 🚀 Mua Bứt Phá, 🛡️ Tích Lũy Gom,    │
│       ⚪ Quan Sát, ⚠️ Cảnh Báo Bán                                     │
│     • Lọc động theo sàn (HOSE, HNX, UPCOM) và điểm số tối thiểu        │
│                                                                        │
│  📈 PHẦN 2: TRỰC QUAN HÓA VI CẤU TRÚC TOÀN THỊ TRƯỜNG                 │
│     • Scatter Plot: Mối quan hệ giữa Độ lệch Sổ lệnh (OBI) & %ΔP Giá   │
│     • Bar Chart: Phân bổ thanh khoản tiền thật Top 15 cổ phiếu lớn nhất│
│                                                                        │
│  🔬 PHẦN 3: SOI KÈO SỔ LỆNH CHI TIẾT & KHUNG QUẢN TRỊ RỦI RO           │
│     • Bóc tách độ sâu sổ lệnh Top 3 Bước giá Bids / Asks               │
│     • Thanh tiến trình đo tỷ lệ Gom Mua vs Đè Bán                      │
│     • Khung mô phỏng tham chiếu: Vùng mua, Target, Stop-Loss, Tỷ lệ R:R│
│     • Radar Chart 3 trục sức mạnh: Động lượng - Khối ngoại - OBI       │
│                                                                        │
│  📢 PHẦN 4: BẢN TIN PHÂN TÍCH HỌC THUẬT (BROKER FLASH NOTE)            │
│     • Trình tạo tự động báo cáo phân tích vi cấu trúc 1-click          │
│     • Sẵn sàng sao chép gửi khách hàng/nhà đầu tư                      │
│                                                                        │
│  📚 PHẦN 5: PHƯƠNG PHÁP LUẬN ĐỊNH LƯỢNG & MIỄN TRỪ TRÁCH NHIỆM         │
│     • Minh bạch công thức toán học OBI, Momentum, Liquidity, Foreign   │
│     • Tuyên bố miễn trừ rủi ro học thuật chuẩn mực UEL                 │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 🔒 CAM KẾT BẢO MẬT VÀ QUYỀN RIÊNG TƯ (SECURITY BY DESIGN)

1. **Không rò rỉ khóa bí mật:** Toàn bộ khóa truy cập và thông tin nhạy cảm được quản lý độc quyền qua biến môi trường cục bộ `.env`.
2. **Loại trừ khỏi Git:** Tệp `.env` đã được đưa vào `.gitignore`, tuyệt đối không bao giờ xuất hiện trên GitHub hay kho lưu trữ mã nguồn mở.
3. **Chế độ Chỉ Đọc (Read-Only Safety):** Hệ thống chỉ thực hiện các lệnh truy vấn dữ liệu thị trường (Market Data), không có mã lệnh gửi/hủy lệnh tiền thật, triệt tiêu mọi rủi ro tài chính.
4. **Bảo vệ Hạ tầng API (Rate Limiting 5 RPS):** Tích hợp thuật toán `TokenBucket` kiểm soát tốc độ gọi API tối đa 5 yêu cầu/giây, tuân thủ đạo đức sử dụng hạ tầng của công ty chứng khoán.

---

## 📂 CẤU TRÚC THƯ MỤC DỰ ÁN

```
D:\K244141706_NguyenHaYenVy_NEOAPI_FinTech\
├── README.md                      # Tài liệu hướng dẫn chi tiết dành cho Giảng viên & Nhà đầu tư
├── requirements.txt               # Danh mục thư viện Python phụ thuộc
├── .env.example                   # Tệp mẫu cấu hình biến môi trường an toàn
├── .gitignore                     # Bảo vệ tệp .env và bí mật cục bộ
├── report/
│   └── K244141706_NguyenHaYenVy_BaoCao.md  # Báo cáo học thuật cuối kỳ 10 chương
├── src/
│   ├── neo_api/
│   │   ├── config.py              # Pydantic Settings & nạp biến môi trường an toàn
│   │   ├── models.py              # Pydantic Data Models (Snapshot, OrderBook, ForeignTrade)
│   │   ├── client.py              # NeoAPI client, quản lý kết nối & điều phối thông minh
│   │   └── ssi_client.py          # SSI FastConnect v3 client (100% dữ liệu thật HOSE, HNX, UPCOM)
│   ├── finance/
│   │   └── indicators.py          # Bộ chỉ báo vi cấu trúc: OBI Top 3, Intra-day Momentum, Foreign Impact
│   ├── analytics/
│   │   └── ranking.py             # Động cơ Xếp hạng đa nhân tố & phân loại chiến lược thực chiến
│   └── app/
│       └── main.py                # Dashboard Streamlit Hợp nhất 1 Tab duy nhất (All-in-One)
└── tests/
    ├── test_neo_api.py            # Kiểm thử xác thực JWT, IP whitelist, SSI Client & Parse dữ liệu
    └── test_finance_ranking.py    # Kiểm thử công thức chỉ báo tài chính & động cơ xếp hạng
```
