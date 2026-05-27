<?php

namespace App\Http\Controllers;

use App\Models\CompressedFile;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Facades\Validator;

class FileController extends Controller
{
    private $pythonDir = '/var/www/python-scripts';

    public function compress(Request $request)
    {
		\Log::info('COMPRESS START');
    
        $validator = Validator::make($request->all(), [
            'file' => 'required|file|max:524288',
        ]);

        if ($validator->fails()) {
            return response()->json(['errors' => $validator->errors()], 422);
        }

        $uploadedFile = $request->file('file');
        $originalName = $uploadedFile->getClientOriginalName();
        $originalSize = $uploadedFile->getSize();

        $uploadPath = $uploadedFile->store('uploads');
        $fullUploadPath = storage_path('app/' . $uploadPath);

        $outputDir = storage_path('app/temp_compressed');
        if (!is_dir($outputDir)) {
            mkdir($outputDir, 0775, true);
        }

        $scriptPath = $this->pythonDir . '/compress_single.py';
        $cmd = sprintf(
            'python3 %s %s %s',
            escapeshellarg($scriptPath),
            escapeshellarg($fullUploadPath),
            escapeshellarg($outputDir)
        );

		\Log::info('Running command: ' . $cmd);
		exec($cmd . ' 2>&1', $output, $returnCode);
		\Log::info('Command result: ' . $returnCode . ' | output: ' . implode("\n", $output));

        if ($returnCode !== 0) {
            return response()->json([
                'error' => 'Ошибка сжатия файла',
                'details' => implode("\n", $output)
            ], 500);
        }

        $arsPath = trim(end($output));
        if (!file_exists($arsPath)) {
            return response()->json(['error' => 'Сжатый файл не найден'], 500);
        }

        $compressedSize = filesize($arsPath);
        $ratio = $originalSize / max($compressedSize, 1);
        $method = $this->detectMethod($arsPath);

        $storedName = uniqid() . '.ars';
        $permanentPath = 'compressed/' . $storedName;
        Storage::put($permanentPath, file_get_contents($arsPath));

        @unlink($arsPath);
        @unlink($fullUploadPath);

        $record = CompressedFile::create([
            'user_id' => Auth::id(),
            'original_name' => $originalName,
            'original_path' => $uploadPath,
            'compressed_path' => $permanentPath,
            'original_size' => $originalSize,
            'compressed_size' => $compressedSize,
            'compression_method' => $method,
            'compression_ratio' => round($ratio, 2),
        ]);

        return response()->json([
            'message' => 'Файл успешно сжат',
            'file' => $record,
            'ratio' => round($ratio, 2),
        ]);
    }

    public function decompress(Request $request)
    {
        $validator = Validator::make($request->all(), [
            'file' => 'required|file|max:524288',
        ]);

        if ($validator->fails()) {
            return response()->json(['errors' => $validator->errors()], 422);
        }

        $uploadedFile = $request->file('file');
        $uploadPath = $uploadedFile->store('uploads');
        $fullUploadPath = storage_path('app/' . $uploadPath);

        $outputDir = storage_path('app/temp_decompressed');
        if (!is_dir($outputDir)) {
            mkdir($outputDir, 0775, true);
        }

        $scriptPath = $this->pythonDir . '/decompress_single.py';
        $cmd = sprintf(
            'python3 %s %s %s',
            escapeshellarg($scriptPath),
            escapeshellarg($fullUploadPath),
            escapeshellarg($outputDir)
        );

        exec($cmd . ' 2>&1', $output, $returnCode);

        @unlink($fullUploadPath);

        if ($returnCode !== 0) {
            return response()->json([
                'error' => 'Ошибка разжатия файла',
                'details' => implode("\n", $output)
            ], 500);
        }

        $decompressedFile = trim(end($output));
        if (!file_exists($decompressedFile)) {
            return response()->json(['error' => 'Разжатый файл не найден'], 500);
        }

        $originalName = $this->getOriginalNameFromArs($uploadedFile->getClientOriginalName());

        return response()->download($decompressedFile, $originalName, [
            'Content-Type' => 'application/octet-stream',
        ])->deleteFileAfterSend(true);
    }

    public function myFiles()
    {
        $files = CompressedFile::where('user_id', Auth::id())
            ->orderBy('created_at', 'desc')
            ->get();

        return response()->json($files);
    }

    public function downloadCompressed($id)
    {
        $file = CompressedFile::where('id', $id)
            ->where('user_id', Auth::id())
            ->firstOrFail();

        $path = storage_path('app/' . $file->compressed_path);

        if (!file_exists($path)) {
            return response()->json(['error' => 'Файл не найден на сервере'], 404);
        }

        return response()->download($path, $file->original_name . '.ars');
    }

    public function downloadDecompressed($id)
    {
        $file = CompressedFile::where('id', $id)
            ->where('user_id', Auth::id())
            ->firstOrFail();

        $path = storage_path('app/' . $file->compressed_path);

        if (!file_exists($path)) {
            return response()->json(['error' => 'Файл не найден на сервере'], 404);
        }

        $outputDir = storage_path('app/temp_decompressed');
        if (!is_dir($outputDir)) {
            mkdir($outputDir, 0775, true);
        }

        $scriptPath = $this->pythonDir . '/decompress_single.py';
        $cmd = sprintf(
            'python3 %s %s %s',
            escapeshellarg($scriptPath),
            escapeshellarg($path),
            escapeshellarg($outputDir)
        );

        exec($cmd . ' 2>&1', $output, $returnCode);

        if ($returnCode !== 0) {
            return response()->json([
                'error' => 'Ошибка разжатия файла',
                'details' => implode("\n", $output)
            ], 500);
        }

        $decompressedFile = trim(end($output));
        if (!file_exists($decompressedFile)) {
            return response()->json(['error' => 'Разжатый файл не найден'], 500);
        }

        return response()->download($decompressedFile, $file->original_name, [
            'Content-Type' => 'application/octet-stream',
        ])->deleteFileAfterSend(true);
    }

    public function destroy($id)
    {
        $file = CompressedFile::where('id', $id)
            ->where('user_id', Auth::id())
            ->firstOrFail();

        $path = storage_path('app/' . $file->compressed_path);
        if (file_exists($path)) {
            @unlink($path);
        }

        $file->delete();

        return response()->json(['message' => 'Файл успешно удалён']);
    }

    private function detectMethod($arsPath)
    {
        $fp = fopen($arsPath, 'rb');
        $header = fread($fp, 8);
        fclose($fp);

        if (strlen($header) >= 8) {
            $methodCode = ord($header[5] ?? "\x00");
            $methods = [
                1 => 'zstd', 2 => 'lzma', 3 => 'gzip', 4 => 'bzip2',
                5 => 'deflate', 6 => 'png_opt', 7 => 'flac',
                8 => 'zip_repack', 0 => 'store'
            ];
            return $methods[$methodCode] ?? 'unknown';
        }

        return 'unknown';
    }

    private function getOriginalNameFromArs($arsName)
    {
        $arsName = str_replace('.ars', '', $arsName);
        if (strpos($arsName, '/') !== false) {
            $parts = explode('/', $arsName);
            if (count($parts) === 2) {
                return $parts[0] . '.' . $parts[1];
            }
        }
        return $arsName;
    }
}