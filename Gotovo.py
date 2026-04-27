#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import ctypes
import base64
import hashlib
import platform
import sys
from pathlib import Path

try:
    from PIL import Image
except Exception:
    Image = None

from PyQt6.QtCore import QByteArray, QEasingCurve, QPoint, QPropertyAnimation, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QMouseEvent, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

try:
    from PyQt6.QtSvg import QSvgRenderer
except Exception:
    QSvgRenderer = None


SVG_FILE = """
<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'>
  <path d='M6 3h8l4 4v14H6z' fill='#1f2937' stroke='#7c96ff' stroke-width='1.5'/>
  <path d='M14 3v5h5' fill='none' stroke='#7c96ff' stroke-width='1.5'/>
</svg>
"""

SVG_LOCK = """
<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'>
  <rect x='5' y='10' width='14' height='10' rx='2' fill='#2b2d33' stroke='#adb5bd' stroke-width='1.6'/>
  <path d='M8 10V7a4 4 0 018 0v3' fill='none' stroke='#adb5bd' stroke-width='1.6' stroke-linecap='round'/>
</svg>
"""

SVG_EYE = """
<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'>
  <path d='M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6z' fill='none' stroke='#9fa8ff' stroke-width='1.8'/>
  <circle cx='12' cy='12' r='2.6' fill='#9fa8ff'/>
</svg>
"""

SVG_EYE_OFF = """
<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'>
  <path d='M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6z' fill='none' stroke='#9fa8ff' stroke-width='1.8'/>
  <path d='M4 4l16 16' stroke='#9fa8ff' stroke-width='1.8' stroke-linecap='round'/>
</svg>
"""

SVG_CHECK = """
<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'>
  <circle cx='12' cy='12' r='10' fill='#2f9e44'/>
  <path d='M7 12.2l3.1 3.1L17 8.6' fill='none' stroke='white' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/>
</svg>
"""

SVG_MINIMIZE = """
<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'>
  <path d='M6 12h12' stroke='#c1c2c5' stroke-width='2' stroke-linecap='round'/>
</svg>
"""

SVG_CLOSE = """
<svg viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'>
  <path d='M7 7l10 10M17 7L7 17' stroke='#c1c2c5' stroke-width='2' stroke-linecap='round'/>
</svg>
"""


def svg_icon(svg_data: str, size: int) -> QIcon:
    if QSvgRenderer is None:
        return QIcon()

    renderer = QSvgRenderer(QByteArray(svg_data.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


class LoadingButton(QPushButton):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self._base_text = text
        self._frames = ["|", "/", "-", "\\"]
        self._frame_idx = 0
        self._timer = QTimer(self)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self._tick)

    def _tick(self):
        self._frame_idx = (self._frame_idx + 1) % len(self._frames)
        self.setText(f"{self._base_text}  {self._frames[self._frame_idx]}")

    def start_loading(self):
        self.setEnabled(False)
        self._frame_idx = 0
        self._timer.start()
        self._tick()

    def stop_loading(self):
        self._timer.stop()
        self.setEnabled(True)
        self.setText(self._base_text)


class PasswordField(QFrame):
    def __init__(self, placeholder: str, parent=None):
        super().__init__(parent)
        self.setObjectName("passwordField")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        self.lock_icon = QLabel()
        self.lock_icon.setObjectName("lockIcon")
        self.lock_icon.setPixmap(svg_icon(SVG_LOCK, 16).pixmap(16, 16))

        self.input = QLineEdit()
        self.input.setEchoMode(QLineEdit.EchoMode.Password)
        self.input.setPlaceholderText(placeholder)
        self.input.setObjectName("passwordInput")

        self.toggle_btn = QToolButton()
        self.toggle_btn.setObjectName("eyeButton")
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.setIcon(svg_icon(SVG_EYE, 16))
        self.toggle_btn.setIconSize(QSize(16, 16))
        self.toggle_btn.setToolTip("Показать / скрыть")
        self.toggle_btn.clicked.connect(self.toggle_echo)

        layout.addWidget(self.lock_icon)
        layout.addWidget(self.input, 1)
        layout.addWidget(self.toggle_btn)

    def toggle_echo(self):
        is_hidden = self.input.echoMode() == QLineEdit.EchoMode.Password
        self.input.setEchoMode(QLineEdit.EchoMode.Normal if is_hidden else QLineEdit.EchoMode.Password)
        self.toggle_btn.setIcon(svg_icon(SVG_EYE_OFF if is_hidden else SVG_EYE, 16))


class FileDropZone(QFrame):
    fileChosen = pyqtSignal(str)

    def __init__(self, title_text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._file_path = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)

        self.icon = QLabel()
        self.icon.setObjectName("dropZoneIcon")
        self.icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon.setPixmap(svg_icon(SVG_FILE, 28).pixmap(28, 28))

        self.text = QLabel(title_text)
        self.text.setObjectName("dropZoneTitle")
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status_row = QWidget()
        status_layout = QHBoxLayout(self.status_row)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setSpacing(6)
        status_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status_icon = QLabel()
        self.status_icon.setPixmap(QPixmap())

        self.status = QLabel("Файл не выбран")
        self.status.setObjectName("dropZoneStatus")

        status_layout.addWidget(self.status_icon)
        status_layout.addWidget(self.status)

        layout.addWidget(self.icon)
        layout.addWidget(self.text)
        layout.addWidget(self.status_row)

    @property
    def file_path(self):
        return self._file_path

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() != Qt.MouseButton.LeftButton:
            return

        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите BMP файл",
            "",
            "BMP Files (*.bmp)",
        )
        if file_name:
            self.set_file(file_name)
            self.fileChosen.emit(file_name)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and any(
            url.isLocalFile() and url.toLocalFile().lower().endswith(".bmp")
            for url in event.mimeData().urls()
        ):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if path.lower().endswith(".bmp"):
                    self.set_file(path)
                    self.fileChosen.emit(path)
                    event.acceptProposedAction()
                    return
        event.ignore()

    def set_file(self, file_path: str):
        self._file_path = file_path
        file_name = Path(file_path).name
        self.status_icon.setPixmap(svg_icon(SVG_CHECK, 14).pixmap(14, 14))
        self.status.setText(f"{file_name} (выбран)")
        self.setProperty("selected", True)
        self.style().unpolish(self)
        self.style().polish(self)


class SteganographyApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.encode_file_path = None
        self.decode_file_path = None
        self._drag_pos = QPoint()

        self.accent = "#4c6ef5"
        self.success = "#2f9e44"
        self.error = "#c92a2a"

        self._build_window()
        self._build_styles()
        self._init_toast()

    @staticmethod
    def _md5_key(password: str) -> bytes:
        return hashlib.md5(password.encode("utf-8")).digest()

    @staticmethod
    def _keystream(key: bytes, length: int) -> bytes:
        stream = bytearray()
        counter = 0
        while len(stream) < length:
            stream.extend(hashlib.md5(key + counter.to_bytes(4, "big")).digest())
            counter += 1
        return bytes(stream[:length])

    @staticmethod
    def _xor_bytes(data: bytes, key_stream: bytes) -> bytes:
        return bytes(a ^ b for a, b in zip(data, key_stream))

    # Encode text into ASCII-safe payload so Cyrillic survives lsb hide/reveal.
    @staticmethod
    def _pack_message(text: str, password: str = "") -> str:
        raw = text.encode("utf-8")
        if not password:
            encoded = base64.b64encode(raw).decode("ascii")
            return f"UTF8B64:{encoded}"

        key = SteganographyApp._md5_key(password)
        encrypted = SteganographyApp._xor_bytes(raw, SteganographyApp._keystream(key, len(raw)))
        sign = hashlib.md5(key + encrypted).hexdigest()
        payload = base64.b64encode(encrypted).decode("ascii")
        return f"MD5X1:{sign}:{payload}"

    # Decode payload created by _pack_message; fallback for legacy plain messages.
    @staticmethod
    def _repair_mojibake(text: str) -> str:
        candidates = []
        for src_enc, dst_enc in (("latin1", "utf-8"), ("cp1251", "utf-8"), ("latin1", "cp1251")):
            try:
                fixed = text.encode(src_enc).decode(dst_enc)
                candidates.append(fixed)
            except Exception:
                continue

        if not candidates:
            return text

        def score(s: str) -> int:
            return sum("а" <= ch.lower() <= "я" for ch in s)

        best = max(candidates, key=score)
        return best if score(best) > score(text) else text

    @staticmethod
    def _unpack_message(text: str, password: str = "") -> str:
        if text.startswith("MD5X1:"):
            parts = text.split(":", 2)
            if len(parts) != 3:
                raise ValueError("Поврежденный зашифрованный контейнер.")
            _, expected_sign, payload = parts
            if not password:
                raise ValueError("Для этого сообщения нужен пароль.")

            key = SteganographyApp._md5_key(password)
            try:
                encrypted = base64.b64decode(payload.encode("ascii"))
            except Exception as exc:
                raise ValueError("Поврежденный зашифрованный контейнер.") from exc

            actual_sign = hashlib.md5(key + encrypted).hexdigest()
            if actual_sign != expected_sign:
                raise ValueError("Неверный пароль или поврежденные данные.")

            plain = SteganographyApp._xor_bytes(encrypted, SteganographyApp._keystream(key, len(encrypted)))
            try:
                return plain.decode("utf-8")
            except Exception as exc:
                raise ValueError("Неверный пароль или поврежденные данные.") from exc

        if text.startswith("UTF8B64:"):
            payload = text[len("UTF8B64:") :]
            try:
                return base64.b64decode(payload.encode("ascii")).decode("utf-8")
            except Exception:
                return text
        return SteganographyApp._repair_mojibake(text)

    @staticmethod
    def _build_block_order(key: str, block_size: int = 256):
        if not key:
            return list(range(block_size))

        key_bytes = key.encode("utf-8")
        order = list(range(block_size))

        # Fisher-Yates shuffle driven by a byte stream derived from md5(key||counter).
        stream = bytearray()
        counter = 0

        def next_byte():
            nonlocal counter
            if not stream:
                stream.extend(hashlib.md5(key_bytes + counter.to_bytes(4, "big")).digest())
                counter += 1
            value = stream[0]
            del stream[0]
            return value

        for i in range(block_size - 1, 0, -1):
            j = next_byte() % (i + 1)
            order[i], order[j] = order[j], order[i]

        return order

    @staticmethod
    def _bytes_to_bits(data: bytes):
        bits = []
        for byte in data:
            for shift in range(7, -1, -1):
                bits.append((byte >> shift) & 1)
        return bits

    @staticmethod
    def _bits_to_bytes(bits):
        out = bytearray()
        for i in range(0, len(bits), 8):
            b = 0
            chunk = bits[i : i + 8]
            for bit in chunk:
                b = (b << 1) | bit
            out.append(b)
        return bytes(out)

    def _embed_with_stegokey(self, image_path: str, message: str, key: str):
        if Image is None:
            raise RuntimeError("Для встраивания нужен Pillow.")

        img = Image.open(image_path).convert("RGB")
        pixels = list(img.getdata())
        total_bits_capacity = len(pixels)  # 1 LSB bit per pixel (Blue channel)

        payload = message.encode("utf-8")
        header = b"STG1" + len(payload).to_bytes(4, "big")
        bitstream = self._bytes_to_bits(header + payload)

        if len(bitstream) > total_bits_capacity:
            raise ValueError("Сообщение слишком большое для этого изображения.")

        block_size = 256
        order_256 = self._build_block_order(key, block_size)

        bit_idx = 0
        pixel_idx = 0

        while bit_idx < len(bitstream):
            remaining_bits = len(bitstream) - bit_idx
            available_pixels = min(block_size, total_bits_capacity - pixel_idx)
            bits_this_block = min(remaining_bits, available_pixels)
            if bits_this_block <= 0 or available_pixels <= 0:
                break

            block_order = order_256 if available_pixels == block_size else [p for p in order_256 if p < available_pixels]
            positions = block_order[:bits_this_block]

            for pos in positions:
                if bit_idx >= len(bitstream):
                    break
                r, g, b = pixels[pixel_idx + pos]
                b = (b & 0xFE) | bitstream[bit_idx]
                pixels[pixel_idx + pos] = (r, g, b)
                bit_idx += 1

            pixel_idx += block_size

        img.putdata(pixels)
        return img

    def _extract_with_stegokey(self, image_path: str, key: str):
        if Image is None:
            raise RuntimeError("Для извлечения нужен Pillow.")

        img = Image.open(image_path).convert("RGB")
        pixels = list(img.getdata())
        total_bits_capacity = len(pixels)
        block_size = 256
        order_256 = self._build_block_order(key, block_size)

        def read_bits(count: int):
            result = []
            pixel_idx = 0
            while len(result) < count and pixel_idx < total_bits_capacity:
                remaining = count - len(result)
                available_pixels = min(block_size, total_bits_capacity - pixel_idx)
                bits_this_block = min(remaining, available_pixels)
                if bits_this_block <= 0 or available_pixels <= 0:
                    break

                block_order = order_256 if available_pixels == block_size else [p for p in order_256 if p < available_pixels]
                positions = block_order[:bits_this_block]

                for pos in positions:
                    if len(result) >= count:
                        break
                    _, _, b = pixels[pixel_idx + pos]
                    result.append(b & 1)

                pixel_idx += block_size
            return result

        header_bits = read_bits(64)
        if len(header_bits) < 64:
            return None

        header_bytes = self._bits_to_bytes(header_bits)
        if len(header_bytes) < 8 or header_bytes[:4] != b"STG1":
            return None

        msg_len = int.from_bytes(header_bytes[4:8], "big")
        if msg_len <= 0:
            return None

        payload_bits = read_bits(64 + msg_len * 8)
        if len(payload_bits) < 64 + msg_len * 8:
            return None

        payload_only = payload_bits[64:]
        payload = self._bits_to_bytes(payload_only)
        try:
            return payload.decode("utf-8")
        except Exception:
            return None

    def _build_window(self):
        self.setWindowTitle("LSB Стеганография")
        self.resize(980, 680)
        self.setMinimumSize(820, 600)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(20, 20, 20, 20)

        self.window_card = QFrame()
        self.window_card.setObjectName("windowCard")
        card_layout = QVBoxLayout(self.window_card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(36)
        shadow.setOffset(0, 14)
        self.window_card.setGraphicsEffect(shadow)

        self.title_bar = self._build_title_bar()
        card_layout.addWidget(self.title_bar)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(14)

        self.tab_shell = QFrame()
        self.tab_shell.setObjectName("tabShell")
        self.tab_shell.setFixedWidth(320)
        self.tab_shell.setFixedHeight(42)
        tab_layout = QHBoxLayout(self.tab_shell)
        tab_layout.setContentsMargins(3, 3, 3, 3)
        tab_layout.setSpacing(3)

        self.tab_indicator = QFrame(self.tab_shell)
        self.tab_indicator.setObjectName("tabIndicator")
        self.tab_indicator.lower()

        self.btn_embed = QPushButton("Встраивание")
        self.btn_extract = QPushButton("Извлечение")
        for btn in (self.btn_embed, self.btn_extract):
            btn.setObjectName("tabButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.setFixedHeight(34)
            tab_layout.addWidget(btn)

        self.btn_embed.setChecked(True)
        self.btn_embed.clicked.connect(lambda: self.switch_tab(0))
        self.btn_extract.clicked.connect(lambda: self.switch_tab(1))

        content_layout.addWidget(self.tab_shell, 0, Qt.AlignmentFlag.AlignHCenter)

        self.stack = QStackedWidget()
        self.stack.setObjectName("stack")
        content_layout.addWidget(self.stack, 1)

        self.encode_page = self._build_encode_page()
        self.decode_page = self._build_decode_page()
        self.stack.addWidget(self.encode_page)
        self.stack.addWidget(self.decode_page)

        self.status_badge = QLabel("• Макс. стего-объем: не определен")
        self.status_badge.setObjectName("statusBadge")
        content_layout.addWidget(self.status_badge)

        card_layout.addWidget(content, 1)
        root_layout.addWidget(self.window_card)

        self.setCentralWidget(root)
        QTimer.singleShot(0, lambda: self._move_tab_indicator(animated=False))

    def _build_title_bar(self):
        bar = QFrame()
        bar.setObjectName("titleBar")
        bar.setFixedHeight(48)

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 8, 10, 8)
        layout.setSpacing(8)

        title = QLabel("LSB Стеганография")
        title.setObjectName("titleLabel")

        subtitle = QLabel("Dark UI")
        subtitle.setObjectName("subtitleLabel")

        title_wrap = QVBoxLayout()
        title_wrap.setSpacing(0)
        title_wrap.addWidget(title)
        title_wrap.addWidget(subtitle)

        minimize_btn = QToolButton()
        minimize_btn.setObjectName("windowButton")
        minimize_btn.setIcon(svg_icon(SVG_MINIMIZE, 14))
        minimize_btn.setIconSize(QSize(14, 14))
        minimize_btn.clicked.connect(self.showMinimized)

        close_btn = QToolButton()
        close_btn.setObjectName("windowButtonClose")
        close_btn.setIcon(svg_icon(SVG_CLOSE, 14))
        close_btn.setIconSize(QSize(14, 14))
        close_btn.clicked.connect(self.close)

        layout.addLayout(title_wrap)
        layout.addStretch(1)
        layout.addWidget(minimize_btn)
        layout.addWidget(close_btn)

        bar.mousePressEvent = self._title_mouse_press
        bar.mouseMoveEvent = self._title_mouse_move
        return bar

    def _build_encode_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.encode_drop_zone = FileDropZone("Перетащите BMP файл или нажмите для выбора")
        self.encode_drop_zone.fileChosen.connect(self._on_encode_file_chosen)

        self.encode_message_text = QTextEdit()
        self.encode_message_text.setObjectName("textArea")
        self.encode_message_text.setPlaceholderText("Введите сообщение для скрытия...")
        self.encode_message_text.textChanged.connect(self._update_encode_counter)
        self.encode_message_text.setMaximumHeight(210)

        self.encode_counter = QLabel("0 символов")
        self.encode_counter.setObjectName("charCounter")
        self.encode_counter.setAlignment(Qt.AlignmentFlag.AlignRight)

        self.encode_password = PasswordField("Пароль (опционально)")

        self.encode_button = LoadingButton("Встроить сообщение")
        self.encode_button.setObjectName("actionButton")
        self.encode_button.setFixedHeight(44)
        self.encode_button.clicked.connect(self.encode_message)

        layout.addWidget(self.encode_drop_zone)
        layout.addWidget(self.encode_message_text, 1)
        layout.addWidget(self.encode_counter)
        layout.addWidget(self.encode_password)
        layout.addWidget(self.encode_button)
        return page

    def _build_decode_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.decode_drop_zone = FileDropZone("Перетащите BMP файл или нажмите для выбора")
        self.decode_drop_zone.fileChosen.connect(self._on_decode_file_chosen)

        self.decode_password = PasswordField("Пароль (опционально)")

        self.decode_message_text = QTextEdit()
        self.decode_message_text.setObjectName("textArea")
        self.decode_message_text.setPlaceholderText("Здесь появится извлеченное сообщение...")
        self.decode_message_text.setReadOnly(True)
        self.decode_message_text.setMaximumHeight(210)

        self.decode_button = LoadingButton("Извлечь сообщение")
        self.decode_button.setObjectName("actionButton")
        self.decode_button.setFixedHeight(44)
        self.decode_button.clicked.connect(self.decode_message)

        layout.addWidget(self.decode_drop_zone)
        layout.addWidget(self.decode_password)
        layout.addWidget(self.decode_message_text, 1)
        layout.addWidget(self.decode_button)
        return page

    def _build_styles(self):
        app_font = QFont()
        app_font.setFamilies(["Segoe UI", "Arial", "sans-serif"])
        app_font.setPointSize(10)
        QApplication.instance().setFont(app_font)

        self.setStyleSheet(
            """
            QMainWindow {
                background: transparent;
            }
            #windowCard {
                background-color: rgba(26, 27, 30, 225);
                border-radius: 12px;
                border: none;
            }
            #titleBar {
                background: rgba(31, 32, 35, 220);
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.06);
            }
            #titleLabel {
                color: #f1f3f5;
                font-size: 14px;
                font-weight: 600;
            }
            #subtitleLabel {
                color: #868e96;
                font-size: 11px;
            }
            #windowButton, #windowButtonClose {
                min-width: 30px;
                max-width: 30px;
                min-height: 30px;
                max-height: 30px;
                border-radius: 7px;
                border: 1px solid #3b3d44;
                background: rgba(37, 38, 43, 200);
            }
            #windowButton:hover {
                background: #2d2f36;
            }
            #windowButtonClose:hover {
                background: #c92a2a;
                border-color: #c92a2a;
            }
            #tabShell {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0f2034, stop:1 #0b1728);
                border: 1px solid #1f3651;
                border-radius: 10px;
            }
            #tabIndicator {
                background: transparent;
                border-radius: 10px;
            }
            #tabButton {
                background: transparent;
                color: #b6c2d1;
                border: none;
                border-radius: 8px;
                font-weight: 600;
                padding: 0 14px;
            }
            #tabButton:hover:!checked {
                background: rgba(76, 110, 245, 0.10);
                color: #d8e2f2;
            }
            #tabButton:checked {
                color: white;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4c6ef5, stop:1 #364fc7);
            }
            #dropZone {
                background: #25262b;
                border: 2px dashed #4c6ef5;
                border-radius: 10px;
            }
            #dropZone[selected="true"] {
                border: 2px solid #2f9e44;
            }
            #dropZoneTitle {
                color: #c1c2c5;
                font-size: 13px;
                font-weight: 600;
            }
            #dropZoneStatus {
                color: #868e96;
                font-size: 12px;
                padding-bottom: 2px;
            }
            #dropZone[selected="true"] #dropZoneStatus {
                color: #8ce99a;
            }
            #textArea {
                background: #1a1b1e;
                border: 1px solid #3b3d44;
                border-radius: 8px;
                color: #c1c2c5;
                padding: 10px;
                selection-background-color: #4c6ef5;
            }
            #textArea:focus {
                border: 1px solid #4c6ef5;
            }
            #charCounter {
                color: #868e96;
                font-size: 11px;
                margin-top: 0px;
            }
            #passwordField {
                background: #25262b;
                border: 1px solid #3b3d44;
                border-radius: 8px;
            }
            #passwordInput {
                border: none;
                background: transparent;
                color: #c1c2c5;
                selection-background-color: #4c6ef5;
            }
            #eyeButton {
                border: none;
                background: transparent;
                padding: 2px;
            }
            #actionButton {
                background: #4c6ef5;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: 700;
                font-size: 13px;
            }
            #actionButton:hover {
                background: #5c7cfa;
            }
            #actionButton:disabled {
                background: #3b5bdb;
                color: #e7f5ff;
            }
            #statusBadge {
                background: #2b2d33;
                color: #adb5bd;
                border: 1px solid #3d4048;
                border-radius: 999px;
                padding: 7px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            #toast {
                border-radius: 8px;
                padding: 10px 12px;
                color: white;
                font-weight: 600;
            }
            """
        )

    def _init_toast(self):
        self.toast = QLabel(self.window_card)
        self.toast.setObjectName("toast")
        self.toast.hide()

        self.toast_anim_in = QPropertyAnimation(self.toast, b"pos", self)
        self.toast_anim_in.setDuration(180)
        self.toast_anim_in.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.toast_anim_out = QPropertyAnimation(self.toast, b"pos", self)
        self.toast_anim_out.setDuration(180)
        self.toast_anim_out.setEasingCurve(QEasingCurve.Type.InCubic)
        self.toast_anim_out.finished.connect(self.toast.hide)

    def switch_tab(self, index: int):
        if index == self.stack.currentIndex():
            return

        self.stack.setCurrentIndex(index)
        self.btn_embed.setChecked(index == 0)
        self.btn_extract.setChecked(index == 1)
        self._move_tab_indicator(animated=True)
        self._animate_page_fade(index)
        self._refresh_status_badge()

    def _animate_page_fade(self, index: int):
        page = self.stack.widget(index)
        effect = QGraphicsOpacityEffect(page)
        effect.setOpacity(0.0)
        page.setGraphicsEffect(effect)

        self.page_fade_anim = QPropertyAnimation(effect, b"opacity", self)
        self.page_fade_anim.setDuration(240)
        self.page_fade_anim.setStartValue(0.0)
        self.page_fade_anim.setEndValue(1.0)
        self.page_fade_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

        def clear_effect():
            page.setGraphicsEffect(None)

        self.page_fade_anim.finished.connect(clear_effect)
        self.page_fade_anim.start()

    def _move_tab_indicator(self, animated: bool):
        active_btn = self.btn_embed if self.stack.currentIndex() == 0 else self.btn_extract
        rect = active_btn.geometry().adjusted(1, 1, -1, -1)

        if not animated:
            self.tab_indicator.setGeometry(rect)
            return

        self.indicator_anim = QPropertyAnimation(self.tab_indicator, b"geometry", self)
        self.indicator_anim.setDuration(220)
        self.indicator_anim.setStartValue(self.tab_indicator.geometry())
        self.indicator_anim.setEndValue(rect)
        self.indicator_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.indicator_anim.start()

    def _update_encode_counter(self):
        count = len(self.encode_message_text.toPlainText())
        self.encode_counter.setText(f"{count} символов")

    def _on_encode_file_chosen(self, path: str):
        self.encode_file_path = path
        self._refresh_status_badge()

    def _on_decode_file_chosen(self, path: str):
        self.decode_file_path = path
        self._refresh_status_badge()

    def _estimate_capacity(self, file_path: str):
        if not file_path:
            return None
        try:
            if Image is None:
                return None
            with Image.open(file_path) as img:
                # 1 bit per pixel + 64-bit header ("STG1" + length).
                capacity = max((img.width * img.height - 64) // 8, 0)
                return max(capacity, 0)
        except Exception:
            return None

    def _refresh_status_badge(self):
        active_path = self.encode_file_path if self.stack.currentIndex() == 0 else self.decode_file_path
        capacity = self._estimate_capacity(active_path)

        if active_path and capacity is not None:
            self.status_badge.setText(f"✓ Макс. стего-объем: ~{capacity} символов")
            self.status_badge.setStyleSheet(
                "background:#1f3a24; color:#d3f9d8; border:1px solid #2f9e44; border-radius:999px; padding:7px 12px; font-size:12px; font-weight:600;"
            )
        else:
            self.status_badge.setText("• Макс. стего-объем: не определен")
            self.status_badge.setStyleSheet(
                "background:#2b2d33; color:#adb5bd; border:1px solid #3d4048; border-radius:999px; padding:7px 12px; font-size:12px; font-weight:600;"
            )

    def show_toast(self, text: str, kind: str = "success"):
        bg = self.success if kind == "success" else self.error
        self.toast.setStyleSheet(f"#toast {{ background:{bg}; border-radius:8px; padding:10px 12px; color:white; font-weight:600; }}")
        self.toast.setText(text)
        self.toast.adjustSize()

        x = self.window_card.width() - self.toast.width() - 18
        end_pos = QPoint(x, 16)
        start_pos = QPoint(x, -self.toast.height() - 10)

        self.toast.move(start_pos)
        self.toast.show()
        self.toast.raise_()

        self.toast_anim_in.stop()
        self.toast_anim_in.setStartValue(start_pos)
        self.toast_anim_in.setEndValue(end_pos)
        self.toast_anim_in.start()

        QTimer.singleShot(3000, lambda: self._hide_toast(end_pos))

    def _hide_toast(self, current_pos: QPoint):
        self.toast_anim_out.stop()
        self.toast_anim_out.setStartValue(current_pos)
        self.toast_anim_out.setEndValue(QPoint(current_pos.x(), -self.toast.height() - 10))
        self.toast_anim_out.start()

    def encode_message(self):
        if not self.encode_file_path:
            self.show_toast("Выберите BMP файл!", "error")
            return

        message = self.encode_message_text.toPlainText().strip()
        stego_key = self.encode_password.input.text().strip()
        if not message:
            self.show_toast("Введите сообщение!", "error")
            return
        if not stego_key:
            self.show_toast("Введите стегоключ (пароль)!", "error")
            return

        self.encode_button.start_loading()
        QApplication.processEvents()

        try:
            secret = self._embed_with_stegokey(self.encode_file_path, message, stego_key)
            save_path, _ = QFileDialog.getSaveFileName(
                self,
                "Сохранить закодированный файл",
                "",
                "BMP Files (*.bmp)",
            )
            if save_path:
                secret.save(save_path)
                self.show_toast(f"Сообщение встроено: {Path(save_path).name}", "success")
            else:
                self.show_toast("Сохранение отменено", "error")
        except ValueError as e:
            self.show_toast(str(e), "error")
        except Exception as e:
            self.show_toast(f"Ошибка при кодировании: {str(e)}", "error")
        finally:
            self.encode_button.stop_loading()

    def decode_message(self):
        if not self.decode_file_path:
            self.show_toast("Выберите BMP файл!", "error")
            return

        stego_key = self.decode_password.input.text().strip()
        if not stego_key:
            self.show_toast("Введите стегоключ (пароль)!", "error")
            return

        self.decode_button.start_loading()
        QApplication.processEvents()

        try:
            result = self._extract_with_stegokey(self.decode_file_path, stego_key)
            if result:
                self.decode_message_text.setPlainText(result)
                self.show_toast("Сообщение успешно извлечено!", "success")
            else:
                self.show_toast("Неверный ключ или сообщение не найдено.", "error")
        except ValueError as e:
            self.show_toast(str(e), "error")
        except Exception as e:
            self.show_toast(f"Ошибка при декодировании: {str(e)}", "error")
        finally:
            self.decode_button.stop_loading()

    def _title_mouse_press(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def _title_mouse_move(self, event: QMouseEvent):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def _enable_windows_blur(self):
        if platform.system() != "Windows":
            return

        try:
            class ACCENT_POLICY(ctypes.Structure):
                _fields_ = [
                    ("AccentState", ctypes.c_int),
                    ("AccentFlags", ctypes.c_int),
                    ("GradientColor", ctypes.c_int),
                    ("AnimationId", ctypes.c_int),
                ]

            class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
                _fields_ = [
                    ("Attribute", ctypes.c_int),
                    ("Data", ctypes.c_void_p),
                    ("SizeOfData", ctypes.c_size_t),
                ]

            ACCENT_ENABLE_ACRYLICBLURBEHIND = 4
            WCA_ACCENT_POLICY = 19

            accent = ACCENT_POLICY()
            accent.AccentState = ACCENT_ENABLE_ACRYLICBLURBEHIND
            accent.AccentFlags = 2
            accent.GradientColor = 0xC01A1B1E

            data = WINDOWCOMPOSITIONATTRIBDATA()
            data.Attribute = WCA_ACCENT_POLICY
            data.Data = ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p)
            data.SizeOfData = ctypes.sizeof(accent)

            hwnd = int(self.winId())
            ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
        except Exception:
            pass

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._enable_windows_blur)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._move_tab_indicator(animated=False)
        if self.toast.isVisible():
            self.toast.move(self.window_card.width() - self.toast.width() - 18, 16)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SteganographyApp()
    window.show()
    sys.exit(app.exec())
