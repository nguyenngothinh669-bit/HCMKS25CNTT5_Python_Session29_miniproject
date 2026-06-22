"""
gateways.py
-----------------------------------------------------------------------------
Minh hoạ cơ chế Duck Typing: các lớp cổng ngoại vi (Gateway) hoàn toàn
ĐỘC LẬP, KHÔNG có quan hệ kế thừa với nhau và không kế thừa từ BaseDevice.
Điểm chung duy nhất giữa chúng là cùng sở hữu phương thức `process_stream`.

Hàm toàn cục `export_telemetry_data` không quan tâm kiểu dữ liệu cụ thể
của `data_gateway` truyền vào - nó chỉ đơn giản gọi `process_stream()`.
Nếu đối tượng truyền vào "trông giống con vịt và kêu như con vịt" (tức là
có phương thức process_stream phù hợp) thì coi như hợp lệ -> đúng tinh
thần "Duck Typing" của Python.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from exceptions import IncompatibleGatewayError
from logger_config import get_logger

if TYPE_CHECKING:
    from devices import BaseDevice

logger = get_logger(__name__)


class MQTTEngineGateway:
    """Cổng đẩy dữ liệu vận hành lên Cloud thông qua giao thức MQTT."""

    def process_stream(self, device: "BaseDevice") -> None:
        """
        Giả lập việc đóng gói và xuất dữ liệu thiết bị qua giao thức MQTT.

        Args:
            device: Đối tượng thiết bị cần xuất dữ liệu.
        """
        logger.debug("MQTTEngineGateway.process_stream() cho thiết bị %s", device.device_id)
        print("[Hệ thống MQTT Engine]: Đang khởi tạo băng thông kết nối dữ liệu IoT...")
        print("Xác thực cổng ngoại vi bằng Duck Typing thành công!")
        print(
            f"Dữ liệu của thiết bị {device.device_id} đã được đóng gói "
            f"và xuất chuỗi luồng thành công."
        )
        logger.info("Xuất dữ liệu thiết bị %s qua cổng MQTT thành công.", device.device_id)


class ERPReportGateway:
    """Cổng đồng bộ số liệu vận hành vào hệ thống quản trị ERP doanh nghiệp."""

    def process_stream(self, device: "BaseDevice") -> None:
        """
        Giả lập việc đồng bộ dữ liệu thiết bị vào phần mềm ERP.

        Args:
            device: Đối tượng thiết bị cần đồng bộ dữ liệu.
        """
        logger.debug("ERPReportGateway.process_stream() cho thiết bị %s", device.device_id)
        print("[Hệ thống ERP Report]: Đang thiết lập kết nối tới máy chủ quản trị tài nguyên...")
        print("Xác thực cổng ngoại vi bằng Duck Typing thành công!")
        print(
            f"Dữ liệu của thiết bị {device.device_id} đã được đồng bộ "
            f"vào hệ thống ERP thành công."
        )
        logger.info("Đồng bộ dữ liệu thiết bị %s vào ERP thành công.", device.device_id)


def export_telemetry_data(data_gateway: object, device_object: "BaseDevice") -> None:
    """
    Hàm toàn cục độc lập (Loosely Coupled) - không thuộc về bất kỳ class
    nào, không kiểm tra kiểu dữ liệu cụ thể (isinstance) của data_gateway.

    Đây là minh chứng cho thiết kế Duck Typing: hệ thống cốt lõi có thể
    kết nối với HÀNG TRĂM loại cổng ngoại vi của bên thứ ba trong tương
    lai, miễn là cổng đó có phương thức `process_stream(device)`, mà
    KHÔNG CẦN sửa đổi mã nguồn gốc của hàm này hay của class BaseDevice.

    Args:
        data_gateway: Đối tượng cổng ngoại vi bất kỳ (không yêu cầu kế
            thừa từ class nào cả).
        device_object: Đối tượng thiết bị IoT cần xuất dữ liệu.

    Raises:
        IncompatibleGatewayError: Nếu data_gateway KHÔNG có phương thức
            process_stream (ERR-IOT-05).
    """
    logger.debug(
        "export_telemetry_data() gọi với gateway=%s, device=%s",
        type(data_gateway).__name__,
        getattr(device_object, "device_id", "N/A"),
    )
    try:
        data_gateway.process_stream(device_object)  # type: ignore[attr-defined]
    except AttributeError as exc:
        logger.error(
            "ERR-IOT-05: Gateway %s thiếu phương thức process_stream tương thích.",
            type(data_gateway).__name__,
        )
        raise IncompatibleGatewayError() from exc
