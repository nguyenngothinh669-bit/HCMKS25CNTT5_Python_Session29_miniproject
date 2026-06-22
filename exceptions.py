"""
exceptions.py
-----------------------------------------------------------------------------
Định nghĩa toàn bộ các Custom Exception của hệ thống Rikkei Smart Factory.

Mỗi exception tương ứng 1-1 với một mã lỗi nghiệp vụ (ERR-IOT-xx) được quy
định trong tài liệu SRS (mục 6 - Danh mục lỗi và Mã thông báo hệ thống).

Việc tách riêng exception cho từng loại lỗi giúp:
    - main.py có thể bắt lỗi cụ thể (except InvalidDeviceCodeError) thay vì
      bắt Exception chung, tránh che lấp các lỗi không mong muốn (bad smell).
    - Đảm bảo message hiển thị ra console LUÔN đúng 100% với yêu cầu SRS,
      không bị lệch chuỗi do gõ tay nhiều nơi trong code.
"""

from __future__ import annotations


class SmartFactoryError(Exception):
    """
    Lớp exception gốc (base) cho toàn bộ lỗi nghiệp vụ của hệ thống.

    Mọi exception nghiệp vụ khác đều kế thừa từ lớp này, cho phép main.py
    có thể bắt gọn bằng `except SmartFactoryError` khi cần xử lý chung,
    nhưng vẫn có thể bắt riêng từng loại khi cần xử lý chi tiết.

    Attributes:
        error_code (str): Mã lỗi nghiệp vụ, ví dụ "ERR-IOT-01".
        message (str): Nội dung thông báo đầy đủ hiển thị ra console.
    """

    error_code: str = "ERR-IOT-00"
    default_message: str = "[Lỗi] (ERR-IOT-00): Lỗi không xác định."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class InvalidDeviceCodeError(SmartFactoryError):
    """ERR-IOT-01: Mã thiết bị không hợp lệ (sai độ dài hoặc sai tiền tố)."""

    error_code = "ERR-IOT-01"
    default_message = (
        "[Lỗi] (ERR-IOT-01): Mã thiết bị không hợp lệ! "
        "Phải gồm đúng 10 ký tự và bắt đầu bằng tiền tố quy định."
    )


class NoActiveDeviceError(SmartFactoryError):
    """ERR-IOT-02: Thao tác bị từ chối vì chưa có thiết bị nào đang active."""

    error_code = "ERR-IOT-02"
    default_message = (
        "[Lỗi] (ERR-IOT-02): Thao tác bị từ chối! "
        "Hệ thống chưa có thông tin thiết bị hoạt động."
    )


class InvalidNumericInputError(SmartFactoryError):
    """ERR-IOT-03: Dữ liệu nhập vào không phải số dương hợp lệ."""

    error_code = "ERR-IOT-03"
    default_message = (
        "[Lỗi] (ERR-IOT-03): Định dạng dữ liệu sai! "
        "Giá trị nhập vào phải là số lớn hơn 0."
    )


class IncompatibleOperandError(SmartFactoryError):
    """ERR-IOT-04: Thực hiện toán tử (+, <) với đối tượng ngoài hệ thống."""

    error_code = "ERR-IOT-04"
    default_message = (
        "[Lỗi] (ERR-IOT-04): Lỗi kiểu dữ liệu! "
        "Không thể thực hiện toán tử với đối tượng ngoài hệ thống."
    )


class IncompatibleGatewayError(SmartFactoryError):
    """ERR-IOT-05: Cổng ngoại vi không tương thích (thiếu process_stream)."""

    error_code = "ERR-IOT-05"
    default_message = (
        "[Lỗi] (ERR-IOT-05): Xung đột kiến trúc! "
        "Không thể xuất dữ liệu do cấu hình cổng ngoại vi không tương thích."
    )


class InvalidMenuChoiceError(SmartFactoryError):
    """ERR-IOT-06: Lựa chọn menu nằm ngoài phạm vi [1, 7] hoặc không phải số."""

    error_code = "ERR-IOT-06"
    default_message = (
        "[Lỗi] (ERR-IOT-06): Lựa chọn không hợp lệ! "
        "Vui lòng nhập đúng số thứ tự chức năng từ 1 đến 7."
    )


class DeviceNotFoundError(SmartFactoryError):
    """
    Lỗi phụ trợ: mã thiết bị đối ứng không tồn tại trong devices_list
    (Chức năng 5). SRS không cấp mã ERR-IOT riêng cho trường hợp này nên
    dùng chung tiền tố thông báo lỗi nghiệp vụ, không có mã chuẩn hoá.
    """

    error_code = "ERR-IOT-07"
    default_message = (
        "[Lỗi] (ERR-IOT-07): Không tìm thấy thiết bị! "
        "Mã thiết bị đối ứng không tồn tại trong hệ thống."
    )


class EmptyDeviceNameError(SmartFactoryError):
    """
    Lỗi phụ trợ: Tên thiết bị rỗng hoặc chỉ chứa khoảng trắng (Chức năng 1).
    """

    error_code = "ERR-IOT-08"
    default_message = (
        "[Lỗi] (ERR-IOT-08): Tên thiết bị không hợp lệ! "
        "Tên thiết bị không được để trống."
    )
