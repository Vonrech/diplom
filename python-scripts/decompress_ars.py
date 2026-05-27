import os
import sys
import json
import struct
import shutil
from pathlib import Path
from typing import Optional
import zlib
import gzip
import bz2
import lzma
import subprocess
import tempfile

class ARSDecompressor:
    """
    Класс для разжатия ARS файлов.
    Восстанавливает оригинальные файлы из .ars архивов.
    """

    ARS_MAGIC = b'ARS\x00'

    def __init__(self, output_dir: str = None):
        """
        Args:
            output_dir: Директория для разжатых файлов. 
                       Если None, создается "decompressed" рядом с ARS файлом.
        """
        self.output_dir = Path(output_dir) if output_dir else None
        self.tools = self._check_external_tools()

    def _check_external_tools(self) -> dict:
        """Проверка доступности внешних инструментов"""
        tools = {}
        for tool in ['zstd', 'flac']:
            tools[tool] = shutil.which(tool) is not None
        return tools

    def decompress_file(self, ars_path: str or Path, 
                       output_dir: str or Path = None,
                       preserve_structure: bool = True) -> Optional[Path]:
        """
        Разжимает один ARS файл.

        Args:
            ars_path: Путь к .ars файлу
            output_dir: Куда сохранить результат (если None, используется self.output_dir)
            preserve_structure: Сохранять ли структуру директорий

        Returns:
            Path к разжатому файлу или None при ошибке
        """
        ars_path = Path(ars_path)

        if not ars_path.exists():
            print(f"[ОШИБКА] Файл не найден: {ars_path}")
            return None

        if not ars_path.suffix == '.ars':
            print(f"[ОШИБКА] Файл не является ARS архивом: {ars_path}")
            return None

        print(f"\n{'='*60}")
        print(f"Разжатие: {ars_path}")
        print(f"{'='*60}")

        # Определяем выходную директорию
        if output_dir:
            out_dir = Path(output_dir)
        elif self.output_dir:
            out_dir = self.output_dir
        else:
            # По умолчанию: рядом с ARS файлом создаем папку "decompressed"
            out_dir = ars_path.parent / "decompressed"

        out_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Читаем ARS файл
            with open(ars_path, 'rb') as f:
                ars_data = f.read()

            # Парсим заголовок
            if len(ars_data) < 16:
                print("[ОШИБКА] Файл слишком мал для ARS формата")
                return None

            magic, version, method_code, meta_len = struct.unpack('<4sBBH', ars_data[:8])

            if magic != self.ARS_MAGIC:
                print(f"[ОШИБКА] Некорректная сигнатура ARS: {magic}")
                return None

            print(f"  Версия формата: {version}")
            print(f"  Код метода: {method_code}")

            # Извлекаем метаданные
            metadata_json = ars_data[8:8+meta_len].decode('utf-8')
            metadata = json.loads(metadata_json)

            print(f"  Оригинальное имя: {metadata.get('original_filename', 'N/A')}")
            print(f"  Оригинальное расширение: {metadata.get('original_extension', 'N/A')}")
            print(f"  Метод сжатия: {metadata.get('compression_method', 'N/A')}")
            print(f"  Оригинальный размер: {metadata.get('original_size', 'N/A'):,} байт")

            # Извлекаем контрольную информацию
            extra_start = 8 + meta_len
            crc, original_size, compressed_size = struct.unpack('<IQQ', 
                ars_data[extra_start:extra_start+20])

            # Извлекаем сжатые данные
            compressed_data = ars_data[extra_start+20:]

            print(f"  Сжатый размер: {len(compressed_data):,} байт")

            # Проверяем CRC
            actual_crc = zlib.crc32(compressed_data) & 0xffffffff
            if actual_crc != crc:
                print(f"  [ПРЕДУПРЕЖДЕНИЕ] CRC не совпадает!")
                print(f"    Ожидалось: {crc}")
                print(f"    Получено:  {actual_crc}")
            else:
                print(f"  CRC32: OK")

            # Определяем метод разжатия
            method_name = metadata.get('compression_method', 'unknown')

            # Разжимаем
            print(f"\n  Разжатие методом: {method_name}...")
            original_data = self._decompress(compressed_data, method_code, metadata)

            if original_data is None:
                print("[ОШИБКА] Не удалось разжать данные")
                return None

            # Проверяем размер
            if len(original_data) != original_size:
                print(f"  [ПРЕДУПРЕЖДЕНИЕ] Размер не совпадает:")
                print(f"    Ожидалось: {original_size:,} байт")
                print(f"    Получено:  {len(original_data):,} байт")
            else:
                print(f"  Размер после разжатия: {len(original_data):,} байт (OK)")

            # Формируем имя выходного файла
            original_name = metadata.get('original_filename', ars_path.stem)

            # Если имя содержит '/', значит это наш новый формат
            # Восстанавливаем правильное имя
            if '/' in original_name:
                # Например "300mb/txt" -> "300mb.txt"
                parts = original_name.split('/')
                if len(parts) == 2 and not parts[1].endswith('.ars'):
                    original_name = f"{parts[0]}.{parts[1]}"

            output_path = out_dir / original_name

            # Проверяем, не существует ли уже файл
            counter = 1
            original_output = output_path
            while output_path.exists():
                stem = original_output.stem
                suffix = original_output.suffix
                output_path = out_dir / f"{stem}_{counter}{suffix}"
                counter += 1

            # Записываем файл
            with open(output_path, 'wb') as f:
                f.write(original_data)

            print(f"\n  [УСПЕХ] Файл восстановлен:")
            print(f"    {output_path}")
            print(f"    Размер: {len(original_data):,} байт")

            return output_path

        except Exception as e:
            print(f"[ОШИБКА] {e}")
            import traceback
            traceback.print_exc()
            return None

    def _decompress(self, compressed_data: bytes, method_code: int, metadata: dict) -> Optional[bytes]:
        """Разжимает данные указанным методом."""

        # Маппинг кодов методов
        method_map = {
            1: 'zstd',
            2: 'lzma',
            3: 'gzip',
            4: 'bzip2',
            5: 'deflate',
            6: 'png_opt',
            7: 'flac',
            8: 'zip_repack',
            0: 'store'
        }

        method = method_map.get(method_code, 'unknown')

        if method == 'zstd':
            return self._decompress_zstd(compressed_data)
        elif method == 'lzma':
            return self._decompress_lzma(compressed_data)
        elif method == 'gzip':
            return self._decompress_gzip(compressed_data)
        elif method == 'bzip2':
            return self._decompress_bz2(compressed_data)
        elif method == 'deflate':
            return self._decompress_deflate(compressed_data)
        elif method == 'flac':
            return self._decompress_flac(compressed_data, metadata)
        elif method in ['png_opt', 'zip_repack', 'store']:
            # Эти методы хранят данные в готовом формате
            return compressed_data
        else:
            print(f"  [ОШИБКА] Неизвестный метод сжатия: {method} (код {method_code})")
            return None

    def _decompress_zstd(self, data: bytes) -> Optional[bytes]:
        """Разжатие Zstandard"""
        try:
            import pyzstd
            return pyzstd.decompress(data)
        except ImportError:
            pass

        if self.tools.get('zstd'):
            with tempfile.NamedTemporaryFile(delete=False) as tmp_in:
                tmp_in.write(data)
                tmp_in_path = tmp_in.name

            try:
                cmd = ['zstd', '-d', '-c', '-q', tmp_in_path]
                result = subprocess.run(cmd, capture_output=True)
                if result.returncode == 0:
                    return result.stdout
            finally:
                if os.path.exists(tmp_in_path):
                    os.unlink(tmp_in_path)

        print("  [ОШИБКА] Zstandard не доступен для разжатия")
        print("  Установите: pip install pyzstd")
        return None

    def _decompress_lzma(self, data: bytes) -> Optional[bytes]:
        """Разжатие LZMA"""
        try:
            return lzma.decompress(data)
        except Exception as e:
            print(f"  [ОШИБКА] LZMA: {e}")
            return None

    def _decompress_gzip(self, data: bytes) -> Optional[bytes]:
        """Разжатие GZIP"""
        try:
            return gzip.decompress(data)
        except Exception as e:
            print(f"  [ОШИБКА] GZIP: {e}")
            return None

    def _decompress_bz2(self, data: bytes) -> Optional[bytes]:
        """Разжатие BZIP2"""
        try:
            return bz2.decompress(data)
        except Exception as e:
            print(f"  [ОШИБКА] BZIP2: {e}")
            return None

    def _decompress_deflate(self, data: bytes) -> Optional[bytes]:
        """Разжатие Deflate"""
        try:
            return zlib.decompress(data)
        except Exception as e:
            print(f"  [ОШИБКА] Deflate: {e}")
            return None

    def _decompress_flac(self, data: bytes, metadata: dict) -> Optional[bytes]:
        """Разжатие FLAC в WAV"""
        if not self.tools.get('flac'):
            print("  [ОШИБКА] FLAC не доступен. Установите FLAC codec.")
            return None

        with tempfile.NamedTemporaryFile(suffix='.flac', delete=False) as tmp_in:
            tmp_in.write(data)
            tmp_in_path = tmp_in.name

        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_out:
            tmp_out_path = tmp_out.name

        try:
            cmd = ['flac', '-d', '-f', '-o', tmp_out_path, tmp_in_path]
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                with open(tmp_out_path, 'rb') as f:
                    return f.read()
            else:
                print(f"  [ОШИБКА] FLAC decode: {result.stderr}")
                return None
        finally:
            for p in [tmp_in_path, tmp_out_path]:
                if os.path.exists(p):
                    os.unlink(p)


def main():
    """
    Использование из командной строки:

    1. Разжать один файл:
       python decompress_ars.py "C:\path\to\file.ars"

    2. Разжать в указанную папку:
       python decompress_ars.py "C:\path\to\file.ars" "C:\output\folder"

    3. Разжать все ARS файлы в директории:
       python decompress_ars.py "C:\path\to\folder\*.ars"
    """

    if len(sys.argv) < 2:
        print("Использование:")
        print("  python decompress_ars.py <путь_к_ars_файлу> [выходная_папка]")
        print()
        print("Примеры:")
        print('  python decompress_ars.py "compressedfiles/300mb/txt.ars"')
        print('  python decompress_ars.py "compressedfiles/300mb/txt.ars" "decompressed_files"')
        print('  python decompress_ars.py "compressedfiles/**/*.ars"')
        sys.exit(1)

    input_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None

    decompressor = ARSDecompressor(output_dir)

    # Проверяем, это один файл или маска
    if '*' in input_path:
        # Маска файлов
        import glob
        files = glob.glob(input_path, recursive=True)
        print(f"Найдено файлов: {len(files)}")

        for file_path in files:
            decompressor.decompress_file(file_path)
    else:
        # Один файл
        decompressor.decompress_file(input_path)


if __name__ == "__main__":
    main()