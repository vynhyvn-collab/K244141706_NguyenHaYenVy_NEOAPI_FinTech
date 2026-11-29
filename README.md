# ĐỒ ÁN CUỐI KỲ: BỘ LỌC CỔ PHIẾU THÔNG MINH (NEO API FINTECH)
### Smart Stock Screener & Multi-Factor Microstructure Ranking Engine

* **Trường:** Đại học Kinh tế - Luật (UEL) - Đại học Quốc gia TP.HCM  
* **Khoa:** Tài chính - Ngân hàng  
* **Học phần:** Gói phần mềm ứng dụng cho tài chính 1 (Mã lớp: 261BFF401101 / 261BFF401102)  
* **Sinh viên thực hiện:** Nguyễn Hà Yến Vy | **MSSV:** K244141706  
* **Nền tảng hạ tầng:** VPBankS NeoAPI & SSI FastConnect API v3 (dữ liệu thực tế, Zero Mock; snapshot theo phiên truy vấn)  
* **Nguyên tắc an toàn:** Tuyệt đối không lưu trữ khóa bí mật, mật khẩu hay địa chỉ IP riêng tư trên Git.

---

## 👨‍🏫 HƯỚNG DẪN CHẠY ỨNG DỤNG DÀNH CHO GIẢNG VIÊN

Dashboard ưu tiên VPBankS NeoAPI và tự động chuyển sang SSI iBoard khi luồng VPBankS gặp bất kỳ lỗi nào (xác thực, whitelist, mạng/HTTP hoặc dữ liệu không hợp lệ). Nếu cần nhập tài khoản hoặc API key của mình, giảng viên hãy mở PowerShell tại thư mục dự án và chạy lệnh sau để sao chép tệp mẫu thành tệp cấu hình riêng:

```powershell
Copy-Item .env.example .env
```

Lệnh này chỉ tạo bản sao, chưa điền thông tin đăng nhập. Mở tệp `.env` vừa tạo bằng trình soạn thảo văn bản, rồi điền các giá trị được VPBankS hoặc SSI cấp vào những dòng tương ứng bên dưới. Chỉ lưu tệp này trên máy cá nhân; không gửi hoặc đưa lên GitHub.

#### VPBankS NeoAPI

Điền `NEO_USERNAME` và `NEO_PASSWORD` bằng thông tin đăng nhập VPBankS. Điền `NEO_WHITELIST_IP` bằng **IP tĩnh công khai** mà giảng viên đã đăng ký với VPBankS; VPBankS cần đưa IP này vào whitelist trước khi kết nối. `NEO_ACCOUNT_NO` có trong tệp mẫu nhưng phiên bản hiện tại không dùng biến này để xác thực, nên không cần điền.

#### SSI FastConnect / iBoard

Chỉ khi được SSI cấp quyền FastConnect, điền `SSI_API_KEY` và `SSI_API_SECRET`; ứng dụng dùng hai giá trị này để yêu cầu access token. Không cần điền `SSI_PRIVATE_KEY` vì phiên bản hiện tại không dùng giá trị này. Nếu SSI yêu cầu giới hạn IP, hãy liên hệ SSI để đăng ký IP tĩnh công khai của máy chạy ứng dụng. Ứng dụng không có mục nhập IP SSI; `NEO_WHITELIST_IP` chỉ dành cho VPBankS, không dùng cho SSI.

Thông tin đăng nhập, mật khẩu, khóa API và IP whitelist là thông tin cá nhân: chỉ lưu trong `.env` trên máy giảng viên; không gửi, commit lên Git hoặc nộp kèm dự án. Sau khi sửa và lưu `.env`, nếu ứng dụng đang chạy thì nhấn `Ctrl+C` trong cửa sổ PowerShell để dừng, rồi chạy lại ứng dụng như lúc đầu để nạp cấu hình mới.

### Cài đặt dependencies

Mở PowerShell tại thư mục gốc dự án, tạo môi trường ảo (nếu chưa có) và cài các thư viện trong `requirements.txt`:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Nếu thư mục `.venv` đã tồn tại, chỉ cần chạy lệnh `pip install -r requirements.txt` ở trên.

### Khởi chạy mặc định

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/app/main.py
```

Ứng dụng mặc định mở ở `http://localhost:8501` và tải universe `ALL` (HOSE, HNX, UPCOM). Nếu trình duyệt không tự bật, mở địa chỉ trên thủ công. Để dừng ứng dụng, nhấn `Ctrl+C` trong PowerShell.

### Kiểm thử tùy chọn

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Nếu cổng 8501 đang được sử dụng, chạy bằng cổng khác:

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/app/main.py --server.port 8502
```

---

## 🌐 TRUY VẤN SNAPSHOT DỮ LIỆU THỰC TẾ TOÀN THỊ TRƯỜNG

Hệ thống lấy **snapshot tại thời điểm truy vấn** từ API thật (không dùng dữ liệu mô phỏng) và chỉ lưu trong bộ nhớ phiên Streamlit; không lưu bền vững và không cung cấp chuỗi lịch sử. Độ phủ phụ thuộc phản hồi của nguồn tại thời điểm chạy.

Hệ thống được lập trình dựa trên 2 bộ tài liệu kỹ thuật chính thức:
1. **VPBankS NEO API Specification:**
   * Endpoint `GET /stock/stockDetail` được gọi lần lượt với `marketCode` = `HOSE`, `HNX`, `UPCOM` (phân trang theo `pageNo`, `pageSize`, `totalPages`), sau đó gộp và khử trùng theo mã. Mã hiện tại không dùng `marketCode=ALL`.
   * Endpoint `GET /stock/stockDetailByIndex?indexCode=VN30` tải rổ chỉ số VN30.
2. **SSI FastConnect API v3 & iBoard Query Specification:**
   * Sàn HOSE (`/stock/exchange/hose`): ~414 mã cổ phiếu niêm yết.
   * Sàn HNX (`/stock/exchange/hnx`): ~299 mã cổ phiếu niêm yết.
   * Sàn UPCOM (`/stock/exchange/upcom`): ~807 mã cổ phiếu đăng ký giao dịch.
   * Rổ VN30 (`/stock/group/VN30`): 30 cổ phiếu đầu ngành có tính thanh khoản cao nhất.

Khi người dùng chọn `ALL (Toàn bộ Thị trường: HOSE, HNX, UPCOM)`, hệ thống quét lần lượt ba sàn, gộp và khử trùng theo mã; kết quả thường khoảng **1.500+ mã** tùy phản hồi nguồn. Dữ liệu là snapshot thực tế tại thời điểm truy vấn, không phải dữ liệu lịch sử và không phải cam kết bao phủ 100% mọi mã niêm yết.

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
│   └── K244141706_NguyenHaYenVy_BaoCao.md
├── src/
│   ├── neo_api/
│   │   ├── config.py              # Pydantic Settings & nạp biến môi trường an toàn
│   │   ├── models.py              # Pydantic Data Models (Snapshot, OrderBook, ForeignTrade)
│   │   ├── client.py              # NeoAPI client, quản lý kết nối & điều phối thông minh
│   │   └── ssi_client.py          # SSI FastConnect v3 client (dữ liệu thật HOSE, HNX, UPCOM)
│   ├── finance/
│   │   └── indicators.py          # Bộ chỉ báo vi cấu trúc: OBI Top 3, Intra-day Momentum, Foreign Impact
│   ├── analytics/
│   │   └── ranking.py             # Động cơ Xếp hạng đa nhân tố & phân loại chiến lược thực chiến
│   └── app/
│       └── main.py
└── tests/
    ├── test_neo_api.py            # Kiểm thử xác thực JWT, IP whitelist, SSI Client & Parse dữ liệu
    └── test_finance_ranking.py    # Kiểm thử công thức chỉ báo tài chính & động cơ xếp hạng
```
