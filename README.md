# Rikkei Smart Factory IoT Simulator

Hệ thống giám sát & quản lý thiết bị IoT cho nhà máy thông minh, mô phỏng
trên giao diện dòng lệnh (CLI) bằng Python — minh hoạ các kỹ thuật OOP
nâng cao: Abstract Base Class, đa kế thừa + MRO, Encapsulation, Đa hình,
Operator Overloading, Duck Typing, Static/Class Method.

## Cấu trúc project

```
rikkei_smart_factory/
├── devices.py          # BaseDevice (ABC), ProductionRobot, ThermalSensor, HybridSmartActuator
├── gateways.py          # MQTTEngineGateway, ERPReportGateway + export_telemetry_data (Duck Typing)
├── exceptions.py         # Custom exceptions ánh xạ theo mã lỗi ERR-IOT-01 → 08
├── logger_config.py      # Cấu hình logging (ghi đồng thời ra file system.log và console)
├── utils.py               # Hàm tiện ích validate input (số dương, chuỗi không rỗng...)
├── main.py                 # Entry point - vòng lặp menu CLI điều phối 7 chức năng
└── system.log               # File log sinh ra khi chạy chương trình (không commit lên git)
```

## Yêu cầu môi trường

- Python 3.10+ (sử dụng cú pháp `X | None` cho type hint)

## Cách chạy

```bash
cd rikkei_smart_factory
python3 main.py
```

## Kiến trúc lớp (Class Hierarchy)

```
                        BaseDevice (ABC)
                       /              \
            ProductionRobot        ThermalSensor
                       \              /
                    HybridSmartActuator
```

MRO của `HybridSmartActuator`:
```
HybridSmartActuator -> ProductionRobot -> ThermalSensor -> BaseDevice -> object
```
(Lớp `ABC` của module `abc` được lọc bỏ khi hiển thị ra màn hình vì nó chỉ
là cơ chế triển khai nội bộ, không thuộc sơ đồ kiến trúc nghiệp vụ.)

## Các kỹ thuật OOP được áp dụng

| Kỹ thuật | Vị trí trong code |
|---|---|
| Abstract Base Class | `BaseDevice` trong `devices.py`, dùng `abc.ABC` + `@abstractmethod` |
| Encapsulation | `__operating_hours` (private) chỉ đọc qua `@property`, không có setter |
| Đa kế thừa & MRO | `HybridSmartActuator(ProductionRobot, ThermalSensor)` |
| Đa hình | `track_performance()` / `run_diagnostic()` gọi đồng nhất, hành vi thay đổi theo từng subclass |
| Operator Overloading | `__add__` (cộng giờ vận hành), `__lt__` (so sánh hao mòn) |
| Static Method | `BaseDevice.validate_device_code()` |
| Class Method | `BaseDevice.update_maintenance_cost()` |
| Duck Typing | `export_telemetry_data(data_gateway, device)` trong `gateways.py` — không kiểm tra `isinstance`, chỉ gọi `process_stream()` |
| Exception Handling | `try/except` + custom exceptions trong `exceptions.py`, không để chương trình crash |
| Logging chuẩn doanh nghiệp | `logger_config.py` — ghi đồng thời ra `system.log` (đầy đủ DEBUG) và console (từ INFO) |

## Danh mục mã lỗi

| Mã lỗi | Nguyên nhân |
|---|---|
| ERR-IOT-01 | Mã thiết bị sai độ dài hoặc sai tiền tố `IOT` |
| ERR-IOT-02 | Thao tác khi chưa có thiết bị active (`current_device is None`) |
| ERR-IOT-03 | Dữ liệu số nhập vào không phải số dương hợp lệ |
| ERR-IOT-04 | Toán tử `+` / `<` với đối tượng không kế thừa `BaseDevice` |
| ERR-IOT-05 | Gateway không có phương thức `process_stream` tương thích |
| ERR-IOT-06 | Lựa chọn menu nằm ngoài phạm vi cho phép |
| ERR-IOT-07 | Mã thiết bị đối ứng (Chức năng 5) không tồn tại trong hệ thống |
| ERR-IOT-08 | Tên thiết bị nhập vào rỗng |

## Ghi chú thiết kế

- `_accumulate_operating_hours()` là **cổng duy nhất** được phép tăng số
  giờ vận hành — đảm bảo không có đường nào khác bên ngoài lớp có thể
  thao túng `__operating_hours`, đúng tinh thần Encapsulation nghiêm ngặt.
- `HybridSmartActuator` không dùng `super().__init__()` đơn tuyến (vì
  MRO chỉ cho phép đi qua **một** nhánh kế tiếp), mà gọi trực tiếp
  `BaseDevice.__init__()` rồi tự gán các thuộc tính riêng của cả 2 nhánh
  cha, đảm bảo dữ liệu của cả Robot và Sensor đều được khởi tạo đầy đủ.
- `track_performance()` / `run_diagnostic()` của `HybridSmartActuator`
  chủ động gọi rõ `ProductionRobot.xxx(self)` và `ThermalSensor.xxx(self)`
  để gộp logic của cả 2 nhánh, thay vì chỉ thừa hưởng theo MRO mặc định.
