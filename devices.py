"""
devices.py
-----------------------------------------------------------------------------
Định nghĩa kiến trúc lớp lõi (Core Class Hierarchy) của hệ thống Rikkei
Smart Factory IoT Simulator.

Sơ đồ kế thừa:

                        BaseDevice (ABC)
                       /            \\
            ProductionRobot      ThermalSensor
                       \\            /
                    HybridSmartActuator

MRO bắt buộc của HybridSmartActuator:
    HybridSmartActuator -> ProductionRobot -> ThermalSensor -> BaseDevice -> object
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from exceptions import IncompatibleOperandError, InvalidDeviceCodeError
from logger_config import get_logger

logger = get_logger(__name__)

DEVICE_CODE_LENGTH = 10
DEVICE_CODE_PREFIX = "IOT"
MECHANICAL_MAINTENANCE_THRESHOLD = 10_000  # sản phẩm


class BaseDevice(ABC):
    """
    Lớp trừu tượng (Abstract Base Class) làm khung nguyên mẫu bắt buộc cho
    mọi thiết bị IoT trong nhà máy. Không thể khởi tạo trực tiếp đối tượng
    từ lớp này (Python tự ném TypeError nhờ cơ chế ABC + @abstractmethod).

    Class Attributes:
        factory_name: Tên nhà máy áp dụng chung cho mọi thiết bị.
        base_maintenance_cost: Chi phí bảo trì cơ bản cố định (VND/lần).
    """

    factory_name: str = "Rikkei Smart Factory"
    base_maintenance_cost: float = 1_000_000

    def __init__(self, device_id: str, name: str) -> None:
        """
        Khởi tạo các thuộc tính nền tảng dùng chung cho mọi thiết bị.

        Args:
            device_id: Mã thiết bị đã được validate hợp lệ (10 ký tự, đúng
                tiền tố). Lưu vào thuộc tính protected `_id`.
            name: Tên thiết bị đã được chuẩn hoá (IN HOA, đã strip) trước
                khi truyền vào đây. Lưu vào thuộc tính protected `_name`.
        """
        logger.debug(
            "Khởi tạo BaseDevice với device_id='%s', name='%s'", device_id, name
        )
        self._id = device_id
        self._name = name
        self.__operating_hours: float = 0.0

    # ------------------------------------------------------------------
    # Encapsulation: operating_hours chỉ đọc, không có setter để chặn
    # đứng hoàn toàn việc thao túng số giờ vận hành từ bên ngoài.
    # ------------------------------------------------------------------
    @property
    def operating_hours(self) -> float:
        """float: Số giờ vận hành tích lũy hiện tại của thiết bị (chỉ đọc)."""
        return self.__operating_hours

    def _accumulate_operating_hours(self, additional_hours: float) -> None:
        """
        Hàm protected nội bộ, là CỔNG DUY NHẤT cho phép tăng số giờ vận
        hành. Các subclass gọi hàm này trong track_performance() để cập
        nhật số giờ chạy mới phát sinh, thay vì cho phép gán trực tiếp
        vào __operating_hours từ bên ngoài lớp.

        Args:
            additional_hours: Số giờ chạy mới phát sinh (phải > 0, việc
                validate đã được thực hiện ở tầng input trước khi gọi).
        """
        self.__operating_hours += additional_hours
        logger.debug(
            "Thiết bị %s: cộng dồn %s giờ -> tổng %s giờ",
            self._id,
            additional_hours,
            self.__operating_hours,
        )

    @property
    def device_id(self) -> str:
        """str: Mã định danh thiết bị (chỉ đọc)."""
        return self._id

    @property
    def name(self) -> str:
        """str: Tên thiết bị đã chuẩn hoá (chỉ đọc qua property này)."""
        return self._name

    @name.setter
    def name(self, raw_name: str) -> None:
        """
        Setter chuẩn hoá tên thiết bị: loại bỏ khoảng trắng thừa hai đầu
        và chuyển toàn bộ chuỗi sang chữ IN HOA, đúng yêu cầu SRS mục 3.1.

        Args:
            raw_name: Chuỗi tên thiết bị thô do người dùng nhập vào.
        """
        self._name = raw_name.strip().upper()
        logger.debug("Chuẩn hoá tên thiết bị thành: '%s'", self._name)

    # ------------------------------------------------------------------
    # Abstract methods - bắt buộc mọi subclass phải triển khai riêng.
    # ------------------------------------------------------------------
    @abstractmethod
    def track_performance(self) -> str:
        """
        Đo lường hiệu suất / mức độ hao mòn thiết bị.

        Returns:
            str: Chuỗi mô tả chỉ số hiệu suất, định dạng tuỳ theo từng
                loại thiết bị con (OEE, biên độ nhiệt, hoặc tổng hợp).
        """
        raise NotImplementedError

    @abstractmethod
    def run_diagnostic(self) -> str:
        """
        Kích hoạt quy trình tự chẩn đoán lỗi kỹ thuật của thiết bị.

        Returns:
            str: Chuỗi kết quả chẩn đoán (an toàn hoặc cảnh báo nguy hiểm).
        """
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Static & Class methods
    # ------------------------------------------------------------------
    @staticmethod
    def validate_device_code(device_code: str) -> bool:
        """
        Kiểm tra tính hợp lệ của mã thiết bị: phải gồm đúng 10 ký tự và
        bắt đầu bằng tiền tố quy định của nhà máy ("IOT").

        Đây là static method vì logic kiểm tra hoàn toàn độc lập, không
        cần truy cập bất kỳ trạng thái nào của instance hay class.

        Args:
            device_code: Mã thiết bị cần kiểm tra.

        Returns:
            bool: True nếu mã hợp lệ, False nếu không hợp lệ.
        """
        is_valid = (
            isinstance(device_code, str)
            and len(device_code) == DEVICE_CODE_LENGTH
            and device_code.startswith(DEVICE_CODE_PREFIX)
        )
        logger.debug(
            "Kiểm tra mã thiết bị '%s' -> %s", device_code, "hợp lệ" if is_valid else "KHÔNG hợp lệ"
        )
        return is_valid

    @classmethod
    def update_maintenance_cost(cls, new_cost: float) -> None:
        """
        Cập nhật chi phí bảo trì cơ bản (base_maintenance_cost) áp dụng
        chung cho TOÀN BỘ thiết bị trong hệ thống (vì đây là class
        attribute, không phải instance attribute).

        Args:
            new_cost: Mức chi phí bảo trì mới (phải > 0).

        Raises:
            ValueError: Nếu new_cost <= 0.
        """
        if new_cost <= 0:
            raise ValueError("Chi phí bảo trì mới phải lớn hơn 0.")
        logger.info(
            "Cập nhật base_maintenance_cost: %s -> %s VND",
            cls.base_maintenance_cost,
            new_cost,
        )
        cls.base_maintenance_cost = new_cost

    # ------------------------------------------------------------------
    # Operator Overloading
    # ------------------------------------------------------------------
    def __add__(self, other: "BaseDevice") -> float:
        """
        Nạp chồng toán tử cộng (+): cộng dồn số giờ vận hành của 2 thiết bị.

        Args:
            other: Đối tượng thiết bị khác cần cộng dồn giờ vận hành.

        Returns:
            float: Tổng số giờ vận hành của cả 2 thiết bị.

        Raises:
            IncompatibleOperandError: Nếu `other` không phải là một
                instance kế thừa từ BaseDevice (ERR-IOT-04).
        """
        logger.debug("Gọi __add__ giữa %s và %s", self._id, other)
        if not isinstance(other, BaseDevice):
            logger.error(
                "ERR-IOT-04: Cộng BaseDevice với kiểu không hợp lệ: %s", type(other)
            )
            raise IncompatibleOperandError()
        return self.operating_hours + other.operating_hours

    def __lt__(self, other: "BaseDevice") -> bool:
        """
        Nạp chồng toán tử so sánh nhỏ hơn (<): so sánh mức độ hao mòn
        (số giờ vận hành) giữa hai thiết bị.

        Args:
            other: Đối tượng thiết bị đối ứng cần so sánh.

        Returns:
            bool: True nếu thiết bị hiện tại có số giờ chạy ÍT HƠN
                thiết bị đối ứng.

        Raises:
            IncompatibleOperandError: Nếu `other` không phải là một
                instance kế thừa từ BaseDevice (ERR-IOT-04).
        """
        logger.debug("Gọi __lt__ giữa %s và %s", self._id, other)
        if not isinstance(other, BaseDevice):
            logger.error(
                "ERR-IOT-04: So sánh BaseDevice với kiểu không hợp lệ: %s", type(other)
            )
            raise IncompatibleOperandError()
        return self.operating_hours < other.operating_hours

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(id={self._id!r}, name={self._name!r}, "
            f"operating_hours={self.operating_hours})"
        )


class ProductionRobot(BaseDevice):
    """
    Subclass quản lý Robot sản xuất lắp ráp (Production Robot / Cobot).

    Instance Attributes:
        completed_products: Số lượng sản phẩm robot đã hoàn thiện.
    """

    STANDARD_CAPACITY_PER_HOUR = 50  # sản phẩm/giờ

    def __init__(self, device_id: str, name: str, completed_products: int = 0) -> None:
        super().__init__(device_id, name)
        logger.debug(
            "Khởi tạo ProductionRobot bổ sung completed_products=%s",
            completed_products,
        )
        self.completed_products = completed_products

    def track_performance(self) -> str:
        """
        Tính chỉ số hiệu suất máy móc tổng thể OEE theo công thức:
            OEE = completed_products / (operating_hours * 50)

        Returns:
            str: Chuỗi mô tả % hiệu suất OEE. Nếu operating_hours = 0 thì
                trả về thông báo chưa đủ dữ liệu để tránh chia cho 0.
        """
        logger.debug("ProductionRobot.track_performance() cho %s", self._id)
        if self.operating_hours <= 0:
            return "Chưa đủ dữ liệu số giờ chạy để tính OEE."

        oee = self.completed_products / (self.operating_hours * self.STANDARD_CAPACITY_PER_HOUR)
        oee_percent = oee * 100
        return f"Chỉ số hiệu suất thiết bị tổng thể (OEE): {oee_percent:.1f}%"

    def run_diagnostic(self) -> str:
        """
        Kiểm tra sản lượng để đưa ra cảnh báo bảo dưỡng cơ khí nếu vượt
        ngưỡng MECHANICAL_MAINTENANCE_THRESHOLD (10,000 sản phẩm).

        Returns:
            str: Thông báo trạng thái an toàn hoặc cảnh báo cần bảo dưỡng.
        """
        logger.debug("ProductionRobot.run_diagnostic() cho %s", self._id)
        if self.completed_products > MECHANICAL_MAINTENANCE_THRESHOLD:
            logger.warning(
                "Robot %s vượt định mức bảo dưỡng: %s sản phẩm",
                self._id,
                self.completed_products,
            )
            return (
                f"Cảnh báo: Vượt định mức bảo dưỡng cơ khí! "
                f"(Sản lượng hiện tại: {self.completed_products:,} sản phẩm "
                f"/ Định mức: {MECHANICAL_MAINTENANCE_THRESHOLD:,} sản phẩm)"
            )
        return f"An toàn. (Sản lượng hiện tại: {self.completed_products:,} sản phẩm)"


class ThermalSensor(BaseDevice):
    """
    Subclass quản lý Cảm biến nhiệt độ phân xưởng (Thermal Sensor).

    Instance Attributes:
        current_temperature: Nhiệt độ hiện tại ghi nhận từ cảm biến (°C).
        safety_threshold: Ngưỡng nhiệt độ an toàn tối đa cho phép (°C).
    """

    def __init__(
        self,
        device_id: str,
        name: str,
        current_temperature: float = 0.0,
        safety_threshold: float = 80.0,
    ) -> None:
        super().__init__(device_id, name)
        logger.debug(
            "Khởi tạo ThermalSensor: current_temperature=%s, safety_threshold=%s",
            current_temperature,
            safety_threshold,
        )
        self.current_temperature = current_temperature
        self.safety_threshold = safety_threshold

    def track_performance(self) -> str:
        """
        Tính mức độ chênh lệch nhiệt độ hiện tại so với ngưỡng an toàn.

        Returns:
            str: Chuỗi mô tả biên độ nhiệt (dương: còn dư địa an toàn,
                âm: đã vượt ngưỡng).
        """
        logger.debug("ThermalSensor.track_performance() cho %s", self._id)
        margin = self.safety_threshold - self.current_temperature
        return f"Biên độ nhiệt so với ngưỡng an toàn: {margin:.1f} độ C"

    def run_diagnostic(self) -> str:
        """
        Kiểm tra nếu nhiệt độ hiện tại vượt ngưỡng an toàn thì cưỡng bức
        chuyển trạng thái cảnh báo nguy hiểm cấp 1.

        Returns:
            str: Thông báo trạng thái an toàn hoặc cảnh báo vượt ngưỡng nhiệt.
        """
        logger.debug("ThermalSensor.run_diagnostic() cho %s", self._id)
        if self.current_temperature > self.safety_threshold:
            logger.warning(
                "Cảm biến %s vượt ngưỡng nhiệt: %s°C / ngưỡng %s°C",
                self._id,
                self.current_temperature,
                self.safety_threshold,
            )
            return (
                f"Nguy hiểm: Vượt ngưỡng nhiệt! "
                f"(Nhiệt độ hiện tại: {self.current_temperature:.1f} độ C "
                f"/ Ngưỡng an toàn: {self.safety_threshold:.1f} độ C)"
            )
        return (
            f"An toàn. (Nhiệt độ hiện tại: {self.current_temperature:.1f} độ C "
            f"/ Ngưỡng an toàn: {self.safety_threshold:.1f} độ C)"
        )


class HybridSmartActuator(ProductionRobot, ThermalSensor):
    """
    Dòng thiết bị lai cao cấp (Multiple Inheritance), kế thừa đồng thời
    từ ProductionRobot và ThermalSensor.

    MRO bắt buộc:
        HybridSmartActuator -> ProductionRobot -> ThermalSensor
        -> BaseDevice -> object

    Khi gọi track_performance() / run_diagnostic(), lớp này ghi đè để
    chạy logic TỔNG HỢP: vừa đánh giá sản lượng Robot, vừa quét nhiệt độ
    của Cảm biến nhiệt, thay vì chỉ dùng phiên bản của lớp đứng đầu MRO.
    """

    def __init__(
        self,
        device_id: str,
        name: str,
        completed_products: int = 0,
        current_temperature: float = 0.0,
        safety_threshold: float = 80.0,
    ) -> None:
        """
        Khởi tạo HybridSmartActuator. Vì Python single super().__init__()
        chỉ đi theo đúng 1 nhánh MRO kế tiếp, ta gọi trực tiếp __init__
        của BaseDevice trước, sau đó gán thủ công các thuộc tính riêng
        của cả hai nhánh ProductionRobot và ThermalSensor để đảm bảo dữ
        liệu của cả 2 nhánh cha đều được khởi tạo đầy đủ và chính xác.
        """
        logger.debug(
            "Khởi tạo HybridSmartActuator: completed_products=%s, "
            "current_temperature=%s, safety_threshold=%s",
            completed_products,
            current_temperature,
            safety_threshold,
        )
        BaseDevice.__init__(self, device_id, name)
        self.completed_products = completed_products
        self.current_temperature = current_temperature
        self.safety_threshold = safety_threshold

    def track_performance(self) -> str:
        """
        Logic tổng hợp: chạy cả track_performance() của ProductionRobot
        (OEE) và của ThermalSensor (biên độ nhiệt), gộp kết quả vào một
        chuỗi báo cáo duy nhất.

        Returns:
            str: Chuỗi tổng hợp gồm cả chỉ số OEE và biên độ nhiệt.
        """
        logger.debug("HybridSmartActuator.track_performance() cho %s", self._id)
        oee_report = ProductionRobot.track_performance(self)
        thermal_report = ThermalSensor.track_performance(self)
        return f"{oee_report} | {thermal_report}"

    def run_diagnostic(self) -> str:
        """
        Logic tổng hợp: chạy cả run_diagnostic() của ProductionRobot
        (cảnh báo bảo dưỡng cơ khí) và của ThermalSensor (cảnh báo vượt
        ngưỡng nhiệt), gộp kết quả vào một báo cáo chẩn đoán duy nhất.

        Returns:
            str: Chuỗi tổng hợp kết quả chẩn đoán từ cả 2 nhánh cha.
        """
        logger.debug("HybridSmartActuator.run_diagnostic() cho %s", self._id)
        mechanical_report = ProductionRobot.run_diagnostic(self)
        thermal_report = ThermalSensor.run_diagnostic(self)
        return f"{mechanical_report} | {thermal_report}"


# Validate ngay khi import module rằng mã thiết bị (static method) vẫn
# hoạt động độc lập, không phụ thuộc instance - chỉ chạy khi debug trực tiếp.
def _raise_for_invalid_code(device_code: str) -> None:
    """Hàm tiện ích nội bộ: raise InvalidDeviceCodeError nếu mã sai."""
    if not BaseDevice.validate_device_code(device_code):
        raise InvalidDeviceCodeError()
