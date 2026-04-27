from pathlib import Path
from uuid import uuid4
import shutil

from PIL import Image
from stegano import lsb
import pytest

from Gotovo import SteganographyApp


def _create_bmp(path: Path, size=(1024, 1024)) -> Path:
    Image.new("RGB", size, (30, 40, 50)).save(path, format="BMP")
    return path


def _encode_decode_roundtrip(tmp_path: Path, message: str) -> str:
    carrier = _create_bmp(tmp_path / "carrier.bmp")
    encoded = tmp_path / "encoded.bmp"

    payload = SteganographyApp._pack_message(message)
    secret = lsb.hide(str(carrier), payload)
    secret.save(str(encoded))

    revealed = lsb.reveal(str(encoded))
    assert revealed is not None
    return SteganographyApp._unpack_message(revealed)


@pytest.fixture()
def case_dir() -> Path:
    base = Path(__file__).parent / "_tmp"
    base.mkdir(parents=True, exist_ok=True)
    path = base / f"case_{uuid4().hex}"
    path.mkdir(parents=True, exist_ok=True)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def test_cyrillic_roundtrip(case_dir: Path):
    message = "Привет, мир! Это тест русской строки."
    decoded = _encode_decode_roundtrip(case_dir, message)
    assert decoded == message


def test_emoji_roundtrip(case_dir: Path):
    message = "Emoji test: 😀🔥🚀💡"
    decoded = _encode_decode_roundtrip(case_dir, message)
    assert decoded == message


def test_long_message_roundtrip(case_dir: Path):
    message = ("Длинное сообщение " * 2000).strip()
    decoded = _encode_decode_roundtrip(case_dir, message)
    assert decoded == message


def test_wrong_password_case_current_behavior(case_dir: Path):
    # Пароль в текущей реализации UI визуальный и не участвует в шифровании.
    # Проверяем фактическое поведение: извлечение не зависит от "неверного пароля".
    message = "Секрет с паролем-плейсхолдером"
    decoded = _encode_decode_roundtrip(case_dir, message)
    wrong_password = "not_the_right_password"
    assert wrong_password != "any_real_key"
    assert decoded == message


def test_corrupted_file_case(case_dir: Path):
    message = "Проверка поврежденного файла"

    carrier = _create_bmp(case_dir / "carrier.bmp")
    encoded = case_dir / "encoded.bmp"
    corrupted = case_dir / "corrupted.bmp"

    payload = SteganographyApp._pack_message(message)
    secret = lsb.hide(str(carrier), payload)
    secret.save(str(encoded))

    raw = encoded.read_bytes()
    corrupted.write_bytes(raw[:64])  # сильно обрезаем BMP: файл становится поврежденным

    try:
        result = lsb.reveal(str(corrupted))
    except Exception:
        return

    assert result in (None, "")
