# 🧭 OpenWorkspace - Tool mở nhanh không gian làm việc 

**OpenWorkspace**, cung cấp một **giao diện chuyên nghiệp** giúp bạn **quản lý và chỉnh sửa trực tiếp các cấu hình workspace** của mình, **kèm hiển thị logo trực quan**.

---

## 🖥️ Giao diện chính

Giao diện được chia làm hai phần:

- **🧩 Cột bên trái:** Hiển thị danh sách tất cả các workspace có trong tệp `workspaces.json`.  
- **🪶 Khung bên phải:** Là khu vực làm việc chính.
  - **Phía trên:** Hiển thị tên workspace đang chọn và **logo của nó**.
  - **Phía dưới:** Là **trình soạn thảo JSON** để bạn xem và chỉnh sửa cấu hình của workspace đó.

---

## ⚙️ Cài đặt và sử dụng

### 🔧 Yêu cầu:
- Cài đặt **Python** trên máy tính.  
- Cài đặt thư viện **Pillow** để xử lý và hiển thị logo:  
  ```bash
  pip install Pillow
