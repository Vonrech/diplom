import sys
import os
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from file_compressor import FileCompressor, CompressionMethod

def compress_single(input_path, output_dir):
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    temp_input_dir = tempfile.mkdtemp()
    temp_output_dir = tempfile.mkdtemp()
    
    try:
        temp_file = Path(temp_input_dir) / input_path.name
        shutil.copy2(input_path, temp_file)
        
        compressor = FileCompressor(temp_input_dir, temp_output_dir)
        result = compressor.compress_file(temp_file)
        
        if result is None:
            print("Compression failed", file=sys.stderr)
            sys.exit(1)
        
        ars_files = list(temp_output_dir.rglob('*.ars'))
        if not ars_files:
            print("No ARS file generated", file=sys.stderr)
            sys.exit(1)
        
        final_path = output_dir / ars_files[0].name
        final_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(ars_files[0]), str(final_path))
        print(final_path)
        
    finally:
        shutil.rmtree(temp_input_dir, ignore_errors=True)
        shutil.rmtree(temp_output_dir, ignore_errors=True)

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python3 compress_single.py <input_file> <output_dir>", file=sys.stderr)
        sys.exit(1)
    compress_single(sys.argv[1], sys.argv[2])