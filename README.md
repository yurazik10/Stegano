# Stegano

Python desktop app (PyQt6) for LSB steganography in BMP images.

## Features
- Hide and extract text in `.bmp` images.
- Stego key controls embedding/extraction order.
- Order is derived from `MD5(stego_key)` and applied per 256-LSB-bit blocks.
- Supports Unicode text (including Cyrillic and emoji).
- Dark UI with two tabs: Embed / Extract.

## Project Files
- `Gotovo.py` - main application.
- `tests/test_steganography.py` - mini test suite.
- `123.bmp`, `555.bmp`, `blue-bmp-24-bit.bmp` - sample images.

## Install
```bash
py -m pip install -r requirements.txt
```

## Run
```bash
py Gotovo.py
```

## Tests
```bash
py -m pytest -q tests/test_steganography.py -p no:cacheprovider
```

## License
MIT (see `LICENSE`).
