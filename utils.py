"""
utils.py
-----------------------------------------------------------------------------
Tập hợp các hàm tiện ích (helper functions) dùng chung để thu thập và kiểm
tra dữ liệu nhập từ người dùng qua CLI.

Mục tiêu: tách hoàn toàn logic "hỏi - kiểm tra - nhập lại" ra khỏi luồng
nghiệp vụ chính (main.py), tránh lặp code (DRY) và giúp main.py chỉ tập
trung vào điều phối kịch bản, không lo việc validate vụn vặt.

Toàn bộ các hàm prompt_* đều tự lặp lại việc hỏi khi người dùng nhập sai,
theo đúng yêu cầu SRS mục 7 (Edge Cases): "giữ nguyên giá trị cũ trong bộ
nhớ và chỉ cho phép chuyển bước khi dữ liệu nhập vào hợp lệ".
"""

from __future__ import annotations

from exceptions import InvalidNumericInputError
from logger_config import get_logger

logger = get_logger(__name__)


def prompt_positive_number(prompt_text: str, allow_float: bool = True) -> float:
    """
    Yêu cầu người dùng nhập một số dương (> 0), tự động lặp lại việc hỏi
    nếu dữ liệu nhập vào sai định dạng hoặc <= 0.

    Đây là nơi triển khai bẫy lỗi ERR-IOT-03 theo đúng SRS: "Áp dụng cấu
    trúc vòng lặp while lồng tại ô nhập liệu kết hợp try-except".

    Args:
        prompt_text: Thông điệp hiển thị khi yêu cầu nhập (đã có sẵn dấu
            hai chấm + khoảng trắng ở cuối theo quy ước UI/UX của SRS).
        allow_float: True nếu cho phép số thực (ví dụ nhiệt độ), False nếu
            chỉ chấp nhận số nguyên (ví dụ số lượng sản phẩm).

    Returns:
        float: Giá trị số dương hợp lệ do người dùng nhập.
    """
    while True:
        raw_value = input(prompt_text).strip()
        try:
            value = float(raw_value) if allow_float else float(int(raw_value))
            if value <= 0:
                raise InvalidNumericInputError()
            logger.debug("Nhận giá trị số hợp lệ: %s (raw='%s')", value, raw_value)
            return value
        except (ValueError, InvalidNumericInputError):
            logger.error(
                "ERR-IOT-03: Người dùng nhập dữ liệu số không hợp lệ: raw='%s'",
                raw_value,
            )
            print(InvalidNumericInputError().message)


def prompt_non_empty_text(prompt_text: str, error_message: str) -> str:
    """
    Yêu cầu người dùng nhập một chuỗi văn bản không rỗng (sau khi đã
    strip() khoảng trắng hai đầu), tự động lặp lại nếu chuỗi rỗng.

    Triển khai Edge Case của SRS mục 7: "Người dùng nhập chuỗi rỗng hoặc
    chỉ chứa toàn ký tự khoảng trắng tại ô Tên thiết bị".

    Args:
        prompt_text: Thông điệp hiển thị khi yêu cầu nhập.
        error_message: Thông điệp lỗi hiển thị khi chuỗi nhập vào rỗng.

    Returns:
        str: Chuỗi văn bản hợp lệ (chưa qua chuẩn hoá hoa/thường).
    """
    while True:
        raw_value = input(prompt_text)
        cleaned = raw_value.strip()
        if cleaned:
            return raw_value
        logger.error("Người dùng nhập chuỗi rỗng tại trường bắt buộc.")
        print(error_message)


def prompt_menu_choice(prompt_text: str, valid_choices: range | list[int]) -> int:
    """
    Yêu cầu người dùng chọn một số trong tập các lựa chọn hợp lệ
    (ví dụ menu chính 1-7, hoặc menu phân loại thiết bị 1-3).

    Khác với các hàm prompt_* khác, hàm này KHÔNG tự lặp lại vô hạn mà
    raise InvalidMenuChoiceError / trả None để tầng gọi (main.py) tự quyết
    định luồng xử lý (vì menu chính cần quay lại đầu while True, không
    nên lặp ngay tại đây).

    Args:
        prompt_text: Thông điệp hiển thị khi yêu cầu nhập.
        valid_choices: Tập các giá trị int hợp lệ.

    Returns:
        int: Lựa chọn hợp lệ của người dùng.

    Raises:
        InvalidNumericInputError: Khi input không phải số hoặc nằm ngoài
            tập lựa chọn hợp lệ. Tầng gọi sẽ bắt lỗi này để in ERR-IOT-06
            hoặc thông báo tương ứng theo từng context.
    """
    raw_value = input(prompt_text).strip()
    try:
        choice = int(raw_value)
    except ValueError as exc:
        logger.error("Lựa chọn menu không phải số: raw='%s'", raw_value)
        raise InvalidNumericInputError(
            f"Giá trị '{raw_value}' không phải là số nguyên hợp lệ."
        ) from exc

    if choice not in valid_choices:
        logger.error("Lựa chọn menu nằm ngoài phạm vi cho phép: %s", choice)
        raise InvalidNumericInputError(
            f"Lựa chọn '{choice}' nằm ngoài phạm vi cho phép."
        )

    return choice
