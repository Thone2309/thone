# 🚀 KHỞI ĐỘNG NHANH - Ubuntu

## Cài đặt (chỉ chạy 1 lần)

```bash
chmod +x setup_ubuntu.sh
./setup_ubuntu.sh
```

## Sử dụng hàng ngày

```bash
# Khởi động
./start.sh

# Mở trình duyệt: http://localhost:5000

# Dừng (Ctrl+C hoặc)
./stop.sh
```

## Xử lý lỗi nhanh

```bash
# Mosquitto không chạy
sudo systemctl start mosquitto

# Port 5000 bị chiếm
./stop.sh

# Thiếu thư viện
source venv/bin/activate
pip install -r requirements.txt
```

---
📖 Xem chi tiết: `HUONG_DAN_UBUNTU.md`
