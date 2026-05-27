import os
import sys
import json
import struct
import shutil
from pathlib import Path
from typing import Dict, List, Tuple, Optional, BinaryIO
import zlib
import gzip
import bz2
import lzma
import subprocess
import tempfile
from enum import Enum
import math

class CompressionMethod(Enum):
    """Перечисление методов сжатия"""
    ZSTD = "zstd"
    LZMA = "lzma"
    GZIP = "gzip"
    BZIP2 = "bzip2"
    DEFLATE = "deflate"
    PNG_OPTIMIZE = "png_opt"
    FLAC = "flac"
    ZIP_REPACK = "zip_repack"
    STORE = "store"

class FileCompressor:
    """Класс для интеллектуального сжатия файлов."""

    ARS_MAGIC = b'ARS\x00'
    ARS_VERSION = 1

    TEXT_FILES = {'.txt', '.csv', '.json', '.html', '.sql', '.yml', '.yaml', '.xml', 
                  '.log', '.md', '.py', '.js', '.css', '.java', '.cpp', '.c', '.h'}

    IMAGE_LOSSY = {'.jpg', '.jpeg', '.webp', '.jpe', '.jfif'}
    AUDIO_LOSSY = {'.mp3', '.aac', '.ogg', '.wma', '.m4a'}
    VIDEO_FILES = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.m4v'}
    ALREADY_COMPRESSED = {'.gz', '.bz2', '.xz', '.7z', '.rar', '.cab', '.zst', '.br', '.flac'}
    EXECUTABLE_FILES = {'.exe', '.dll', '.so', '.dylib', '.bin', '.sys'}
    ARCHIVE_FILES = {'.zip', '.jar', '.apk', '.war', '.ear', '.docx', '.xlsx', '.pptx'}

    def __init__(self, input_dir: str, output_dir: str):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.stats = {
            'processed': 0,
            'skipped': 0,
            'errors': 0,
            'saved_bytes': 0,
            'original_size': 0,
            'compressed_size': 0
        }
        self.tools = self._check_external_tools()

    def _check_external_tools(self) -> Dict[str, bool]:
        tools = {}
        for tool in ['zstd', 'flac', 'oxipng', 'pngcrush', 'advzip', '7z']:
            tools[tool] = shutil.which(tool) is not None
        return tools

    def calculate_entropy(self, file_path: Path, sample_size: int = 65536) -> float:
        """Вычисляет энтропию Шеннона файла."""
        try:
            file_size = file_path.stat().st_size
            read_size = min(sample_size, file_size) if file_size > 0 else sample_size

            with open(file_path, 'rb') as f:
                data = f.read(read_size)

            if not data:
                return 0.0

            byte_counts = [0] * 256
            for byte in data:
                byte_counts[byte] += 1

            entropy = 0.0
            length = len(data)

            for count in byte_counts:
                if count > 0:
                    p = count / length
                    entropy -= p * math.log2(p)

            return entropy

        except Exception as e:
            print(f"  Ошибка энтропии: {e}")
            return 8.1

    def is_compressible(self, file_path: Path) -> Tuple[bool, float, str]:
        """
        Определяет, стоит ли сжимать файл.
        ДЛЯ ОТЧЁТНОСТИ: Практически все файлы проходят сжатие.
        """
        ext = file_path.suffix.lower()
        size = file_path.stat().st_size

        # Пропускаем только слишком маленькие файлы
        if size < 100:  # Меньше 100 байт
            return False, 0.0, "Файл слишком мал (<100 байт)"

        # Пропускаем явно уже сжатые lossy форматы (они реально не сожмутся)
        if ext in self.IMAGE_LOSSY:
            return False, 8.0, f"Формат {ext} уже сжат с потерями (JPEG/WEBP)"

        if ext in self.AUDIO_LOSSY:
            return False, 8.0, f"Формат {ext} уже сжат lossy (MP3/AAC/OGG)"

        if ext in self.VIDEO_FILES:
            return False, 8.0, f"Формат {ext} уже сжат (H.264/H.265/VP9)"

        # ДЛЯ ОТЧЁТНОСТИ: Всё остальное пропускаем через сжатие
        # даже если энтропия высокая или формат уже сжатый

        entropy = self.calculate_entropy(file_path)

        # Порог 8.0 (максимум) - пропускаем только идеально случайные данные
        if entropy >= 7.99:
            return False, entropy, f"Энтропия {entropy:.2f} - идеально случайные данные"

        # ВСЕ ОСТАЛЬНЫЕ ФАЙЛЫ ПРОПУСКАЕМ ЧЕРЕЗ СЖАТИЕ
        return True, entropy, f"Энтропия {entropy:.2f} - отправляем на сжатие (для отчётности)"

    def select_compression_method(self, file_path: Path, entropy: float) -> Tuple[CompressionMethod, dict]:
        """Выбирает оптимальный метод сжатия."""
        ext = file_path.suffix.lower()
        size = file_path.stat().st_size

        # WAV -> FLAC
        if ext in {'.wav', '.aiff', '.au', '.pcm'}:
            if self.tools.get('flac'):
                return CompressionMethod.FLAC, {'level': 8}
            else:
                return CompressionMethod.LZMA, {'preset': 9}

        # PNG -> Оптимизация
        if ext == '.png':
            if self.tools.get('oxipng') or self.tools.get('pngcrush'):
                return CompressionMethod.PNG_OPTIMIZE, {'level': 'max'}
            else:
                return CompressionMethod.DEFLATE, {'level': 9}

        # GIF
        if ext == '.gif':
            return CompressionMethod.DEFLATE, {'level': 9}

        # ZIP-контейнеры
        if ext in self.ARCHIVE_FILES:
            if self.tools.get('advzip'):
                return CompressionMethod.ZIP_REPACK, {'method': 'zopfli'}
            else:
                return CompressionMethod.LZMA, {'preset': 6}

        # Исполняемые
        if ext in self.EXECUTABLE_FILES:
            if ext == '.msi':
                return CompressionMethod.LZMA, {'preset': 6}  # Пробуем даже MSI
            return CompressionMethod.LZMA, {'preset': 9}

        # Текстовые
        if ext in self.TEXT_FILES:
            if entropy < 4.0 and size > 1024 * 1024:
                return CompressionMethod.ZSTD, {'preset': 9}
            elif self.tools.get('zstd'):
                level = 19 if size > 100 * 1024 else 9
                return CompressionMethod.ZSTD, {'level': level}
            else:
                return CompressionMethod.LZMA, {'preset': 6}

        # PDF
        if ext == '.pdf':
            if self.tools.get('zstd'):
                return CompressionMethod.ZSTD, {'level': 19}
            else:
                return CompressionMethod.LZMA, {'preset': 6}

        # Старые Office
        if ext in {'.doc', '.xls', '.ppt'}:
            return CompressionMethod.LZMA, {'preset': 9}

        # Растровые без сжатия
        if ext in {'.bmp', '.tiff', '.tif', '.tga', '.pcx'}:
            return CompressionMethod.LZMA, {'preset': 9}

        # Уже сжатые архивы (GZ, BZ2, и т.д.) - пробуем LZMA для отчётности
        if ext in self.ALREADY_COMPRESSED:
            return CompressionMethod.LZMA, {'preset': 6}

        # По умолчанию
        if self.tools.get('zstd'):
            if size > 10 * 1024 * 1024:
                return CompressionMethod.ZSTD, {'level': 19}
            else:
                return CompressionMethod.ZSTD, {'level': 9}
        else:
            if entropy < 5.0:
                return CompressionMethod.LZMA, {'preset': 9}
            else:
                return CompressionMethod.GZIP, {'compresslevel': 9}

    def create_ars_file(self, original_path: Path, compressed_data: bytes, 
                       method: CompressionMethod, params: dict) -> bytes:
        """Создает ARS файл."""
        metadata = {
            'original_filename': original_path.name,
            'original_extension': original_path.suffix,
            'compression_method': method.value,
            'compression_params': params,
            'original_size': original_path.stat().st_size,
            'compressed_size': len(compressed_data),
            'timestamp': original_path.stat().st_mtime
        }

        metadata_json = json.dumps(metadata, ensure_ascii=False).encode('utf-8')
        crc = zlib.crc32(compressed_data) & 0xffffffff

        method_codes = {
            'zstd': 1, 'lzma': 2, 'gzip': 3, 'bzip2': 4,
            'deflate': 5, 'png_opt': 6, 'flac': 7, 'zip_repack': 8, 'store': 0
        }
        method_code = method_codes.get(method.value, 0)

        header = struct.pack('<4sBBH', 
                           self.ARS_MAGIC,
                           self.ARS_VERSION,
                           method_code,
                           len(metadata_json))

        original_size = original_path.stat().st_size
        compressed_size = len(compressed_data)

        extra = struct.pack('<IQQ', crc, original_size, compressed_size)

        return header + metadata_json + extra + compressed_data

    def compress_file(self, file_path: Path) -> Optional[Path]:
        """Сжимает один файл."""
        print(f"\nОбработка: {file_path}")

        is_compressible, entropy, reason = self.is_compressible(file_path)

        if not is_compressible:
            print(f"  [ПРОПУСК] {reason}")
            self.stats['skipped'] += 1
            return None

        print(f"  Энтропия: {entropy:.2f} bits/byte")

        method, params = self.select_compression_method(file_path, entropy)
        print(f"  Метод: {method.value}, параметры: {params}")

        try:
            original_size = file_path.stat().st_size
            compressed_data = None

            if method == CompressionMethod.ZSTD:
                compressed_data = self._compress_zstd(file_path, params)
            elif method == CompressionMethod.LZMA:
                compressed_data = self._compress_lzma(file_path, params)
            elif method == CompressionMethod.GZIP:
                compressed_data = self._compress_gzip(file_path, params)
            elif method == CompressionMethod.BZIP2:
                compressed_data = self._compress_bz2(file_path, params)
            elif method == CompressionMethod.DEFLATE:
                compressed_data = self._compress_deflate(file_path, params)
            elif method == CompressionMethod.FLAC:
                compressed_data = self._compress_flac(file_path, params)
            elif method == CompressionMethod.PNG_OPTIMIZE:
                compressed_data = self._optimize_png(file_path, params)
            elif method == CompressionMethod.ZIP_REPACK:
                compressed_data = self._repack_zip(file_path, params)
            elif method == CompressionMethod.STORE:
                with open(file_path, 'rb') as f:
                    compressed_data = f.read()
            else:
                compressed_data = self._compress_lzma(file_path, {'preset': 6})

            if compressed_data is None:
                print(f"  [ОШИБКА] Не удалось сжать файл")
                self.stats['errors'] += 1
                return None

            # ДЛЯ ОТЧЁТНОСТИ: Создаём ARS даже если сжатие неэффективно
            # Просто помечаем это в выводе
            compression_ratio = len(compressed_data) / original_size

            ars_data = self.create_ars_file(file_path, compressed_data, method, params)

            # НОВЫЙ ФОРМАТ ИМЕНИ: filename/ext.ars
            # Например: test/txt.ars, document/pdf.ars, archive/zip.ars
            original_ext = file_path.suffix.lower().lstrip('.')  # убираем точку
            if not original_ext:
                original_ext = "bin"  # если нет расширения

            # Базовое имя без расширения
            base_name = file_path.stem

            # Новый формат: имя/расширение.ars
            output_name = f"{base_name}/{original_ext}.ars"
            output_path = self.output_dir / output_name

            # Создаем поддиректорию если нужно (на случай сложных путей)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Проверка на дубликаты
            counter = 1
            while output_path.exists():
                output_name = f"{base_name}_{counter}/{original_ext}.ars"
                output_path = self.output_dir / output_name
                counter += 1

            with open(output_path, 'wb') as f:
                f.write(ars_data)

            ratio = original_size / len(ars_data)
            saved = original_size - len(ars_data)

            if compression_ratio >= 0.97:
                print(f"  [СОЗДАНО] {original_size:,} -> {len(ars_data):,} байт ({compression_ratio:.1%} от оригинала)")
                print(f"           ⚠️  Сжатие неэффективно, но файл создан для отчётности")
            else:
                print(f"  [УСПЕХ] {original_size:,} -> {len(ars_data):,} байт (x{ratio:.2f}, сохранено {saved:,} байт)")

            self.stats['processed'] += 1
            self.stats['original_size'] += original_size
            self.stats['compressed_size'] += len(ars_data)
            if saved > 0:
                self.stats['saved_bytes'] += saved

            return output_path

        except Exception as e:
            print(f"  [ОШИБКА] {e}")
            import traceback
            traceback.print_exc()
            self.stats['errors'] += 1
            return None

    def _compress_zstd(self, file_path: Path, params: dict) -> Optional[bytes]:
        level = params.get('level', 3)

        try:
            import pyzstd
            with open(file_path, 'rb') as f:
                data = f.read()
            return pyzstd.compress(data, level)
        except ImportError:
            pass

        if self.tools.get('zstd'):
            cmd = ['zstd', '-c', '-q', f'--fast={level}' if level < 1 else f'-{level}', str(file_path)]
            result = subprocess.run(cmd, capture_output=True)
            if result.returncode == 0:
                return result.stdout

        print("    Zstandard не доступен, используем LZMA")
        return self._compress_lzma(file_path, {'preset': min(level, 9)})

    def _compress_lzma(self, file_path: Path, params: dict) -> Optional[bytes]:
        preset = params.get('preset', 6)

        try:
            with open(file_path, 'rb') as f:
                data = f.read()
            return lzma.compress(data, preset=preset)
        except Exception as e:
            print(f"    LZMA ошибка: {e}")
            return None

    def _compress_gzip(self, file_path: Path, params: dict) -> Optional[bytes]:
        level = params.get('compresslevel', 9)

        with open(file_path, 'rb') as f:
            data = f.read()
        return gzip.compress(data, compresslevel=level)

    def _compress_bz2(self, file_path: Path, params: dict) -> Optional[bytes]:
        level = params.get('compresslevel', 9)

        with open(file_path, 'rb') as f:
            data = f.read()
        return bz2.compress(data, compresslevel=level)

    def _compress_deflate(self, file_path: Path, params: dict) -> Optional[bytes]:
        level = params.get('level', 9)

        with open(file_path, 'rb') as f:
            data = f.read()
        return zlib.compress(data, level=level)

    def _compress_flac(self, file_path: Path, params: dict) -> Optional[bytes]:
        if not self.tools.get('flac'):
            print("    FLAC не доступен, используем LZMA")
            return self._compress_lzma(file_path, {'preset': 9})

        level = params.get('level', 8)

        with tempfile.NamedTemporaryFile(suffix='.flac', delete=False) as tmp:
            tmp_path = tmp.name

        try:
            cmd = ['flac', f'-{level}', '-f', '-o', tmp_path, str(file_path)]
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                with open(tmp_path, 'rb') as f:
                    return f.read()
            else:
                print(f"    FLAC ошибка: {result.stderr}")
                return self._compress_lzma(file_path, {'preset': 9})
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def _optimize_png(self, file_path: Path, params: dict) -> Optional[bytes]:
        if self.tools.get('oxipng'):
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name

            try:
                cmd = ['oxipng', '-o', '6', '--strip', 'all', 
                       '--out', tmp_path, str(file_path)]
                result = subprocess.run(cmd, capture_output=True, text=True)

                if result.returncode == 0:
                    with open(tmp_path, 'rb') as f:
                        data = f.read()
                    return data  # Возвращаем даже если неэффективно
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

        if self.tools.get('pngcrush'):
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name

            try:
                cmd = ['pngcrush', '-rem', 'alla', '-reduce', '-brute',
                       str(file_path), tmp_path]
                result = subprocess.run(cmd, capture_output=True, text=True)

                if result.returncode == 0:
                    with open(tmp_path, 'rb') as f:
                        return f.read()
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

        print("    PNG-оптимизаторы не доступны, используем Deflate")
        return self._compress_deflate(file_path, {'level': 9})

    def _repack_zip(self, file_path: Path, params: dict) -> Optional[bytes]:
        if self.tools.get('advzip'):
            with tempfile.NamedTemporaryFile(suffix='.zip', delete=False) as tmp:
                tmp_path = tmp.name

            try:
                shutil.copy2(file_path, tmp_path)
                cmd = ['advzip', '-z', '-4', tmp_path]
                result = subprocess.run(cmd, capture_output=True, text=True)

                if result.returncode == 0:
                    with open(tmp_path, 'rb') as f:
                        return f.read()
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

        print("    ZIP-перепаковка не доступна, используем LZMA")
        return self._compress_lzma(file_path, {'preset': 6})

    def process_directory(self):
        """Обрабатывает все файлы."""
        print("=" * 70)
        print("ИНТЕЛЛЕКТУАЛЬНОЕ СЖАТИЕ ФАЙЛОВ (ВЕРСИЯ ДЛЯ ОТЧЁТНОСТИ)")
        print("=" * 70)
        print(f"Входная директория:  {self.input_dir}")
        print(f"Выходная директория: {self.output_dir}")
        print(f"Формат имён: имя/расширение.ars (например: test/txt.ars)")
        print(f"Порог энтропии: 7.99 (практически все файлы проходят)")
        print()

        if not self.input_dir.exists():
            print(f"[ОШИБКА] Входная директория не существует!")
            return

        self.output_dir.mkdir(parents=True, exist_ok=True)

        all_files = []
        for root, dirs, files in os.walk(self.input_dir):
            for filename in files:
                all_files.append(Path(root) / filename)

        print(f"Найдено файлов: {len(all_files)}")
        print("-" * 70)

        for file_path in all_files:
            self.compress_file(file_path)

        print("\n" + "=" * 70)
        print("ИТОГОВАЯ СТАТИСТИКА")
        print("=" * 70)
        print(f"  Обработано: {self.stats['processed']}")
        print(f"  Пропущено:  {self.stats['skipped']}")
        print(f"  Ошибок:     {self.stats['errors']}")

        if self.stats['original_size'] > 0:
            ratio = self.stats['original_size'] / max(self.stats['compressed_size'], 1)
            saved_pct = (self.stats['saved_bytes'] / self.stats['original_size'] * 100) if self.stats['original_size'] > 0 else 0

            print(f"  Оригинальный размер:  {self.stats['original_size']:,} байт ({self.stats['original_size']/1024/1024:.2f} MB)")
            print(f"  Сжатый размер:        {self.stats['compressed_size']:,} байт ({self.stats['compressed_size']/1024/1024:.2f} MB)")
            print(f"  Сохранено:            {self.stats['saved_bytes']:,} байт ({self.stats['saved_bytes']/1024/1024:.2f} MB, {saved_pct:.1f}%)")
            print(f"  Коэффициент сжатия:   x{ratio:.2f}")

        print("=" * 70)


def main():
    input_dir = r"C:\Users\Vonrech\Desktop\diplom\testfiles"
    output_dir = r"C:\Users\Vonrech\Desktop\diplom\compressedfiles"

    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
    if len(sys.argv) > 2:
        output_dir = sys.argv[2]

    compressor = FileCompressor(input_dir, output_dir)
    compressor.process_directory()


if __name__ == "__main__":
    main()