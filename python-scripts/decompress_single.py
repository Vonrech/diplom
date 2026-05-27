import sys
import os
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from decompress_ars import ARSDecompressor

def decompress_single(ars_path, output_dir):
    ars_path = Path(ars_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    decompressor = ARSDecompressor(output_dir)
    result = decompressor.decompress_file(ars_path, output_dir)
    
    if result is None:
        print("Decompression failed", file=sys.stderr)
        sys.exit(1)
    
    print(result)

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python3 decompress_single.py <ars_file> <output_dir>", file=sys.stderr)
        sys.exit(1)
    decompress_single(sys.argv[1], sys.argv[2])