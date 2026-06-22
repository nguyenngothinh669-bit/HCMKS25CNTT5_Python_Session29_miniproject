"""
main.py
-----------------------------------------------------------------------------
Entry point của chương trình "Rikkei Smart Factory IoT Simulator".

Điều phối toàn bộ 7 chức năng CLI theo đúng kịch bản nghiệp vụ SRS:
    1. Đăng ký & Khởi tạo thiết bị IoT mới
    2. Xem thông tin thiết bị & Thứ tự kế thừa (MRO)
    3. Check-in giờ vận hành & Cập nhật chỉ số hiệu suất (Đa hình)
    4. Thực thi quy trình tự chẩn đoán kỹ thuật (Diagnostic)
    5. Cộng gộp thời gian tải & So sánh hao mòn (Operator Overloading)
    6. Xuất dữ liệu vận hành ra Cổng ngoại vi (Duck Typing)
    7. Thoát chương trình

Chạy chương trình:
    python main.py
"""

from __future__ import annotations

from devices import BaseDevice, HybridSmartActuator, ProductionRobot, ThermalSensor
from exceptions import (
    DeviceNotFoundError,
    IncompatibleOperandError,
    InvalidDeviceCodeError,
    NoActiveDeviceError,
    SmartFactoryError,
)
from gateways import ERPReportGateway, MQTTEngineGateway, export_telemetry_data
from logger_config import get_logger
from utils import prompt_non_empty_text, prompt_positive_number

logger = get_logger(__name__)

MAIN_MENU_RANGE = range(1, 8)  # 1 đến 7
DEVICE_TYPE_RANGE = range(1, 4)  # 1 đến 3
GATEWAY_TYPE_RANGE = range(1, 3)  # 1 đến 2


# =============================================================================
# CHỨC NĂNG 1: Đăng ký & Khởi tạo thiết bị IoT mới
# =============================================================================
def register_new_device(devices_list: list[BaseDevice]) -> BaseDevice | None:
    """
    Thực hiện kịch bản đăng ký một thiết bị IoT mới: chọn phân loại, nhập
    mã thiết bị (validate qua static method), nhập tên (chuẩn hoá qua
    setter), nhập thông số đặc thù theo từng loại, rồi khởi tạo đối tượng.

    Args:
        devices_list: Danh sách lưu trữ tổng các thiết bị, sẽ được append
            thêm thiết bị mới khởi tạo thành công.

    Returns:
        BaseDevice | None: Đối tượng thiết bị mới khởi tạo thành công để
            gán vào current_device, hoặc None nếu người dùng hủy/lỗi.
    """
    print("\n--- ĐĂNG KÝ THIẾT BỊ IOT MỚI ---")
    print("1. Production Robot (Robot sản xuất lắp ráp)")
    print("2. Thermal Sensor (Cảm biến nhiệt độ)")
    print("3. Hybrid Smart Actuator (Thiết bị truyền động lai)")

    try:
        device_type = int(input("Chọn phân loại thiết bị (1-3): ").strip())
        if device_type not in DEVICE_TYPE_RANGE:
            raise ValueError
    except ValueError:
        logger.error("Người dùng chọn phân loại thiết bị không hợp lệ.")
        print("[Lỗi]: Phân loại thiết bị không hợp lệ! Vui lòng chọn từ 1 đến 3.")
        return None

    # --- Nhập & validate mã thiết bị, ép buộc nhập lại ngay tại bước này
    # nếu sai định dạng (ERR-IOT-01) HOẶC nếu mã đã tồn tại trong hệ thống.
    # Gộp cả 2 điều kiện vào CÙNG một vòng lặp để không làm lệch luồng
    # nhập liệu của các bước phía sau.
    existing_codes = {device.device_id for device in devices_list}
    while True:
        device_code = input("Nhập mã thiết bị 10 ký tự: ").strip()
        if not BaseDevice.validate_device_code(device_code):
            logger.error("ERR-IOT-01: Mã thiết bị nhập vào không hợp lệ: '%s'", device_code)
            print(InvalidDeviceCodeError().message)
            continue
        if device_code in existing_codes:
            logger.error("Trùng mã thiết bị khi đăng ký: %s", device_code)
            print(
                f"[Lỗi]: Mã thiết bị '{device_code}' đã tồn tại trong hệ thống! "
                f"Vui lòng nhập một mã khác."
            )
            continue
        break

    raw_name = prompt_non_empty_text(
        "Nhập tên thiết bị: ",
        error_message="[Lỗi] (ERR-IOT-08): Tên thiết bị không được để trống!",
    )

    new_device = _build_device_by_type(device_type, device_code, raw_name)
    if new_device is None:
        return None

    devices_list.append(new_device)
    logger.info(
        "Đăng ký thành công thiết bị mới: id=%s, type=%s",
        new_device.device_id,
        type(new_device).__name__,
    )

    type_label = {
        1: "Robot sản xuất",
        2: "Cảm biến nhiệt độ",
        3: "Thiết bị truyền động lai",
    }[device_type]
    print(f"[Thành công]: Đăng ký {type_label} thành công!")
    print(f"Tên thiết bị: {new_device.name}")
    return new_device


def _build_device_by_type(
    device_type: int, device_code: str, raw_name: str
) -> BaseDevice | None:
    """
    Hàm phụ trợ: thu thập thêm thông số đặc thù theo từng loại thiết bị
    rồi khởi tạo đối tượng tương ứng. Tách riêng khỏi register_new_device
    để giảm độ phức tạp (cyclomatic complexity) của hàm chính.

    Args:
        device_type: 1=Robot, 2=Sensor, 3=Hybrid.
        device_code: Mã thiết bị đã validate hợp lệ.
        raw_name: Tên thiết bị thô (chưa chuẩn hoá), setter sẽ tự xử lý.

    Returns:
        BaseDevice | None: Đối tượng thiết bị khởi tạo thành công.
    """
    if device_type == 1:
        device = ProductionRobot(device_code, "")
        device.name = raw_name
        return device

    if device_type == 2:
        safety_threshold = prompt_positive_number(
            "Nhập ngưỡng nhiệt độ an toàn (độ C): "
        )
        device = ThermalSensor(device_code, "", safety_threshold=safety_threshold)
        device.name = raw_name
        return device

    # device_type == 3 -> Hybrid
    safety_threshold = prompt_positive_number(
        "Nhập ngưỡng nhiệt độ an toàn (độ C): "
    )
    device = HybridSmartActuator(device_code, "", safety_threshold=safety_threshold)
    device.name = raw_name
    return device


# =============================================================================
# CHỨC NĂNG 2: Xem thông tin thiết bị & Thứ tự kế thừa (MRO)
# =============================================================================
def view_device_info(current_device: BaseDevice | None) -> None:
    """
    Hiển thị toàn bộ thông tin chi tiết của thiết bị đang active, kèm
    chuỗi MRO (__mro__) phục vụ kỹ sư kiểm tra cấu trúc đa kế thừa.

    Args:
        current_device: Thiết bị đang được chọn làm active. Nếu None,
            báo lỗi ERR-IOT-02.

    Raises:
        NoActiveDeviceError: Nếu current_device đang là None.
    """
    if current_device is None:
        raise NoActiveDeviceError()

    print("\n--- THÔNG TIN THIẾT BỊ HIỆN TẠI ---")
    print(f"Loại thiết bị: {type(current_device).__name__}")
    print(f"Nhà máy: {current_device.factory_name}")
    print(f"Mã thiết bị: {current_device.device_id}")
    print(f"Tên thiết bị: {current_device.name}")
    print(f"Số giờ vận hành: {current_device.operating_hours} giờ")

    if isinstance(current_device, ProductionRobot):
        print(f"Sản phẩm hoàn thành: {current_device.completed_products} sản phẩm")
    if isinstance(current_device, ThermalSensor):
        print(f"Nhiệt độ hiện tại: {current_device.current_temperature} độ C")
        print(f"Ngưỡng an toàn: {current_device.safety_threshold} độ C")

    # Lọc bỏ lớp "ABC" khỏi chuỗi hiển thị: ABC chỉ là cơ chế triển khai
    # nội bộ của module abc (giúp BaseDevice không thể bị khởi tạo trực
    # tiếp), không phải một lớp nghiệp vụ trong sơ đồ kiến trúc của SRS.
    mro_chain = " -> ".join(
        klass.__name__ for klass in type(current_device).__mro__ if klass.__name__ != "ABC"
    )
    print(f"[Hệ thống MRO]: {mro_chain}")
    logger.info("Hiển thị thông tin + MRO cho thiết bị %s", current_device.device_id)


# =============================================================================
# CHỨC NĂNG 3: Check-in giờ vận hành & Cập nhật chỉ số hiệu suất (Đa hình)
# =============================================================================
def update_operating_metrics(current_device: BaseDevice | None) -> None:
    """
    Ghi nhận số giờ chạy mới phát sinh và cập nhật chỉ số đặc thù tuỳ
    loại thiết bị (sản lượng cho Robot, nhiệt độ cho Sensor, cả hai cho
    Hybrid), sau đó gọi track_performance() theo cơ chế ĐA HÌNH.

    Args:
        current_device: Thiết bị đang active.

    Raises:
        NoActiveDeviceError: Nếu current_device đang là None.
    """
    if current_device is None:
        raise NoActiveDeviceError()

    print("\n--- GHI NHẬN SỐ LIỆU VẬN HÀNH ---")
    additional_hours = prompt_positive_number("Nhập số giờ chạy mới phát sinh: ")
    # Cổng duy nhất tăng giờ vận hành (encapsulation - xem devices.py)
    current_device._accumulate_operating_hours(additional_hours)

    if isinstance(current_device, ProductionRobot):
        new_products = prompt_positive_number(
            "Nhập số lượng sản phẩm hoàn thành mới bổ sung: ", allow_float=False
        )
        current_device.completed_products += int(new_products)

    if isinstance(current_device, ThermalSensor):
        new_temperature = prompt_positive_number(
            "Nhập nhiệt độ hiện tại ghi nhận (độ C): "
        )
        current_device.current_temperature = new_temperature

    # Tính đa hình: cùng 1 lệnh gọi, hành vi tự thay đổi theo kiểu đối tượng.
    performance_report = current_device.track_performance()

    print("[Thành công]: Đã cập nhật số liệu vận hành.")
    print(f"Tổng số giờ chạy tích lũy: {current_device.operating_hours} giờ.")
    print(performance_report)
    logger.info(
        "Cập nhật vận hành thiết bị %s: +%s giờ. Báo cáo: %s",
        current_device.device_id,
        additional_hours,
        performance_report,
    )


# =============================================================================
# CHỨC NĂNG 4: Thực thi quy trình tự chẩn đoán kỹ thuật (Diagnostic)
# =============================================================================
def run_device_diagnostic(current_device: BaseDevice | None) -> None:
    """
    Gọi phương thức đa hình run_diagnostic() và hiển thị kết quả kèm
    định mức chi phí bảo trì dự kiến (lấy từ class attribute).

    Args:
        current_device: Thiết bị đang active.

    Raises:
        NoActiveDeviceError: Nếu current_device đang là None.
    """
    if current_device is None:
        raise NoActiveDeviceError()

    print("\n--- QUY TRÌNH TỰ CHẨN ĐOÁN LỖI KỸ THUẬT ---")
    diagnostic_result = current_device.run_diagnostic()
    is_warning = "Nguy hiểm" in diagnostic_result or "Cảnh báo" in diagnostic_result

    if is_warning:
        print("[Cảnh báo hệ thống]: Thiết bị phát hiện trạng thái bất thường!")
        logger.warning(
            "Thiết bị %s phát hiện bất thường: %s",
            current_device.device_id,
            diagnostic_result,
        )
    else:
        print("[Thành công]: Thiết bị vận hành ổn định, không phát hiện bất thường.")
        logger.info("Thiết bị %s an toàn: %s", current_device.device_id, diagnostic_result)

    print(f"Kết quả chẩn đoán: {diagnostic_result}")
    print(
        f"Định mức chi phí bảo trì hệ thống dự kiến: "
        f"{current_device.base_maintenance_cost:,.0f} VND"
    )


# =============================================================================
# CHỨC NĂNG 5: Cộng gộp thời gian tải & So sánh hao mòn (Operator Overloading)
# =============================================================================
def compare_and_aggregate_devices(
    current_device: BaseDevice | None, devices_list: list[BaseDevice]
) -> None:
    """
    Cho phép chọn một thiết bị đối ứng khác trong devices_list để so sánh
    hao mòn (toán tử <) và tính tổng thời gian tải (toán tử +).

    Args:
        current_device: Thiết bị hiện tại (vế A của phép toán).
        devices_list: Danh sách tổng các thiết bị để tìm thiết bị đối ứng.

    Raises:
        NoActiveDeviceError: Nếu current_device đang là None.
        DeviceNotFoundError: Nếu mã thiết bị đối ứng không tồn tại.
    """
    if current_device is None:
        raise NoActiveDeviceError()

    other_devices = [d for d in devices_list if d.device_id != current_device.device_id]
    if not other_devices:
        print("[Thông báo]: Hệ thống chưa có thiết bị khác để so sánh.")
        return

    print("\n--- KIỂM KÊ & SO SÁNH TẢI (OPERATOR OVERLOADING) ---")
    print(
        f"Thiết bị hiện tại (A): {current_device.device_id} "
        f"(Số giờ chạy: {current_device.operating_hours} giờ)"
    )
    print("Danh sách thiết bị khác trong hệ thống:")
    for device in other_devices:
        print(f"  - {device.device_id} ({device.name} - Số giờ chạy: {device.operating_hours} giờ)")

    target_code = input("Chọn mã thiết bị đối ứng (B): ").strip()
    target_device = next(
        (d for d in other_devices if d.device_id == target_code), None
    )
    if target_device is None:
        logger.error("Mã thiết bị đối ứng không tồn tại: '%s'", target_code)
        raise DeviceNotFoundError()

    try:
        is_less_worn = current_device < target_device
        total_hours = current_device + target_device
    except IncompatibleOperandError:
        # Về lý thuyết không thể xảy ra vì cả 2 đều lấy từ devices_list,
        # nhưng vẫn bắt riêng để đảm bảo tính phòng thủ của hệ thống.
        raise

    comparison_text = "ÍT HƠN" if is_less_worn else "NHIỀU HƠN HOẶC BẰNG"
    print(
        f"[Kết quả So sánh (__lt__)]: Hao mòn (số giờ chạy) của thiết bị A "
        f"{comparison_text} thiết bị B."
    )
    print(f"[Kết quả Tổng hợp (__add__)]: Tổng thời gian tải vận hành của cả 2 thiết bị là: {total_hours} giờ.")
    logger.info(
        "So sánh %s vs %s: A<B=%s, tổng giờ=%s",
        current_device.device_id,
        target_device.device_id,
        is_less_worn,
        total_hours,
    )


# =============================================================================
# CHỨC NĂNG 6: Xuất dữ liệu vận hành ra Cổng ngoại vi (Duck Typing)
# =============================================================================
def export_device_data(current_device: BaseDevice | None) -> None:
    """
    Cho phép chọn cổng ngoại vi (MQTT hoặc ERP) và gọi hàm toàn cục
    export_telemetry_data() để minh hoạ cơ chế Duck Typing.

    Args:
        current_device: Thiết bị đang active cần xuất dữ liệu.

    Raises:
        NoActiveDeviceError: Nếu current_device đang là None.
        IncompatibleGatewayError: Nếu cổng được chọn không tương thích
            (về lý thuyết không xảy ra ở menu này vì cả 2 cổng đều hợp
            lệ, nhưng vẫn được lan truyền lên nếu phát sinh).
    """
    if current_device is None:
        raise NoActiveDeviceError()

    print("\n--- XUẤT DỮ LIỆU VẬN HÀNH RA CỔNG NGOẠI VI ---")
    print("1. Xuất dữ liệu qua cổng MQTT (Cloud Stream)")
    print("2. Đồng bộ số liệu vào hệ thống quản trị ERP")

    try:
        gateway_choice = int(input("Chọn cổng kết nối ngoại vi (1-2): ").strip())
        if gateway_choice not in GATEWAY_TYPE_RANGE:
            raise ValueError
    except ValueError:
        print("[Lỗi]: Lựa chọn cổng ngoại vi không hợp lệ! Vui lòng chọn 1 hoặc 2.")
        logger.error("Lựa chọn cổng ngoại vi không hợp lệ.")
        return

    gateway = MQTTEngineGateway() if gateway_choice == 1 else ERPReportGateway()
    export_telemetry_data(gateway, current_device)


# =============================================================================
# MENU CHÍNH & ĐIỀU PHỐI CHUNG
# =============================================================================
def print_main_menu() -> None:
    """In ra menu chính 7 chức năng."""
    print("\n========== RIKKEI SMART FACTORY IOT SIMULATOR ==========")
    print("1. Đăng ký & Khởi tạo thiết bị IoT mới")
    print("2. Xem thông tin thiết bị & Thứ tự kế thừa (MRO)")
    print("3. Check-in giờ vận hành & Cập nhật chỉ số hiệu suất")
    print("4. Thực thi quy trình tự chẩn đoán kỹ thuật")
    print("5. Cộng gộp thời gian tải & So sánh hao mòn")
    print("6. Xuất dữ liệu vận hành ra Cổng ngoại vi")
    print("7. Thoát chương trình")


def main() -> None:
    """
    Hàm điều phối chính: vòng lặp menu vô hạn (while True), điều hướng
    tới từng chức năng tương ứng và xử lý mọi exception nghiệp vụ phát
    sinh theo đúng mã lỗi quy định trong SRS, đảm bảo chương trình KHÔNG
    BAO GIỜ bị crash bất kể người dùng nhập gì.
    """
    devices_list: list[BaseDevice] = []
    current_device: BaseDevice | None = None

    logger.info("Khởi động chương trình Rikkei Smart Factory IoT Simulator.")

    while True:
        print_main_menu()
        try:
            choice_raw = input("Chọn chức năng (1-7): ").strip()
            choice = int(choice_raw)
            if choice not in MAIN_MENU_RANGE:
                raise ValueError
        except ValueError:
            logger.error("Lựa chọn menu chính không hợp lệ: raw='%s'", choice_raw)
            print(
                "[Lỗi] (ERR-IOT-06): Lựa chọn không hợp lệ! "
                "Vui lòng nhập đúng số thứ tự chức năng từ 1 đến 7."
            )
            continue

        try:
            if choice == 1:
                new_device = register_new_device(devices_list)
                if new_device is not None:
                    current_device = new_device

            elif choice == 2:
                view_device_info(current_device)

            elif choice == 3:
                update_operating_metrics(current_device)

            elif choice == 4:
                run_device_diagnostic(current_device)

            elif choice == 5:
                compare_and_aggregate_devices(current_device, devices_list)

            elif choice == 6:
                export_device_data(current_device)

            elif choice == 7:
                print(
                    "\nCảm ơn bạn đã sử dụng hệ thống Quản lý Thiết bị "
                    "Rikkei Smart Factory IoT Pro!"
                )
                logger.info("Người dùng thoát chương trình. Kết thúc phiên làm việc.")
                break

        except SmartFactoryError as business_error:
            # Bắt riêng từng exception nghiệp vụ (ERR-IOT-xx) đã được
            # log chi tiết ngay tại nơi raise; ở đây chỉ cần in cho người dùng.
            print(business_error.message)
        except Exception as unexpected_error:  # noqa: BLE001
            # Lưới an toàn cuối cùng: không để chương trình crash vì bất
            # kỳ lỗi không lường trước nào (ví dụ KeyboardInterrupt trong
            # input(), lỗi hệ thống...).
            logger.error("Lỗi không xác định: %s", unexpected_error, exc_info=True)
            print(f"[Lỗi hệ thống không xác định]: {unexpected_error}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nChương trình đã bị dừng đột ngột bởi người dùng (Ctrl+C).")
        logger.warning("Chương trình bị ngắt bởi KeyboardInterrupt.")
