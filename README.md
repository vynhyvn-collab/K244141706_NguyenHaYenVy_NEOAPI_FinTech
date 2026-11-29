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

Dashboard có thể chạy trực tiếp từ thư mục dự án. Cần cài Python và kết nối Internet để lấy dữ liệu thị trường. Để dùng VPBankS NeoAPI, giảng viên phải tự cấu hình tài khoản được VPBankS cấp và địa chỉ IP tĩnh công khai đã được whitelist trong tệp `.env` trên máy của mình. Nếu không có hoặc xác thực không thành công, ứng dụng chuyển sang endpoint SSI iBoard được cấu hình sẵn trong dự án (`SSI_IBOARD_URL`). Repository không chứa tài khoản, mật khẩu, khóa API hay IP whitelist cá nhân.

### Cách nhanh: cài đặt và chạy dashboard

Mở PowerShell tại thư mục gốc sau khi tải/giải nén dự án, rồi chạy:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run src/app/main.py
```

Mở `http://localhost:8501` nếu trình duyệt không tự bật. Để dừng ứng dụng, nhấn `Ctrl+C` trong PowerShell.

Với cấu hình mặc định, ứng dụng thử truy cập dữ liệu SSI iBoard mà không cần tài khoản VPBankS hoặc API key SSI, miễn endpoint iBoard công khai truy cập được từ mạng của giảng viên. Nếu endpoint yêu cầu xác thực hoặc không truy cập được, cần dùng thông tin SSI được cấp hợp lệ hoặc cấu hình VPBankS như hướng dẫn bên dưới; nếu không có nguồn nào khả dụng, ứng dụng sẽ báo lỗi thay vì tạo dữ liệu giả. Khi chạy thành công, xem mục **Nguồn cấp** trên dashboard để biết nguồn nào đang thực sự cung cấp dữ liệu.

### Tùy chọn: kết nối tài khoản VPBankS NeoAPI

Chỉ làm bước này nếu đã được cấp thông tin đăng nhập và IP máy tính đã được VPBankS đưa vào whitelist:

```powershell
Copy-Item .env.example .env
```

Mở `.env`, điền `NEO_USERNAME`, `NEO_PASSWORD` và `NEO_WHITELIST_IP` (IP tĩnh công khai đã đăng ký với VPBankS), cùng các thông tin khác nếu được cấp. Đây là thông tin cá nhân của chủ tài khoản: chỉ lưu cục bộ trên máy giảng viên, không gửi cho người khác, không commit hoặc nộp tệp `.env`. SSI API key/secret chỉ điền nếu giảng viên được SSI cấp quyền FastConnect. Lưu tệp rồi khởi động lại dashboard bằng lệnh ở trên.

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
