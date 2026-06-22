"""
logger_config.py
-----------------------------------------------------------------------------
Cấu hình hệ thống logging tập trung (Centralized Logging Configuration).

Theo SRS mục 4, hệ thống KHÔNG được dùng print() để ghi nhận log nội bộ.
Format log bắt buộc:
    [Thời gian yyyy-mm-dd HH:MM:SS] - [Cấp độ Log] - [Thông điệp chi tiết]

Log được ghi đồng thời ra 2 nơi:
    1. File "system.log"  -> Lưu trữ lâu dài, phục vụ audit / debug sau này.
    2. Console (stdout)   -> Chỉ hiển thị từ mức INFO trở lên để không làm
                             rối giao diện CLI với các dòng DEBUG quá chi tiết.
                             File log thì lưu đầy đủ cả DEBUG.

Cách dùng ở các module khác:
    from logger_config import get_logger
    logger = get_logger(__name__)
    logger.info("Khởi tạo thiết bị thành công")
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_LOG_FILE_PATH = Path(__file__).resolve().parent / "system.log"
_LOG_FORMAT = "[%(asctime)s] - [%(levelname)s] - [%(name)s] - %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_is_configured = False


def configure_logging() -> None:
    """
    Khởi tạo cấu hình logging gốc (root logger) một lần duy nhất cho
    toàn bộ chương trình.

    - File handler: ghi từ DEBUG trở lên (đầy đủ nhất, phục vụ điều tra lỗi).
    - Console handler: chỉ ghi từ INFO trở lên (tránh spam màn hình CLI).

    Hàm có cờ bảo vệ `_is_configured` để tránh add handler trùng lặp
    nếu vô tình được gọi nhiều lần (gây log bị in lặp 2-3 lần mỗi dòng).
    """
    global _is_configured
    if _is_configured:
        return

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)

    file_handler = logging.FileHandler(_LOG_FILE_PATH, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    _is_configured = True


def get_logger(name: str) -> logging.Logger:
    """
    Trả về một logger con đã được cấu hình sẵn, đặt tên theo module gọi
    (thường truyền vào `__name__`) để dễ dàng truy vết log xuất phát từ
    file/class nào.

    Args:
        name: Tên định danh logger, thường là __name__ của module gọi.

    Returns:
        logging.Logger: Đối tượng logger sẵn sàng sử dụng.
    """
    configure_logging()
    return logging.getLogger(name)
