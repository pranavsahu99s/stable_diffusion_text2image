import os
import math

class ModelScanner:
    @staticmethod
    def format_size(size_bytes):
        if size_bytes == 0:
            return "0B"
        size_name = ("B", "KB", "MB", "GB", "TB")
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return "%s %s" % (s, size_name[i])

    @staticmethod
    def identify_type_by_size(size_bytes):
        # Heuristics based on common file sizes
        # SD 1.5 Pruned: ~2GB
        # SD 1.5 Full: ~4GB to 7GB
        # SDXL: ~6GB to 7GB
        # This is not perfect but a good estimation without loading the file
        
        size_gb = size_bytes / (1024**3)
        
        if 1.8 <= size_gb <= 2.5:
            return "SD 1.5 (Pruned)", "Low (~4GB VRAM)"
        elif 3.5 <= size_gb <= 4.5:
            return "SD 1.5 (Full)", "Medium (~6GB VRAM)"
        elif 5.5 <= size_gb <= 8.0:
            return "SDXL / High-Res", "High (~8GB+ VRAM)"
        elif size_gb < 1.0:
            return "LoRA / Embedding", "Low"
        else:
            return "Unknown Base", "Unknown"

    @staticmethod
    def scan_file(file_path):
        try:
            stats = os.stat(file_path)
            size_bytes = stats.st_size
            model_type, ram_est = ModelScanner.identify_type_by_size(size_bytes)
            
            return {
                "filename": os.path.basename(file_path),
                "size_formatted": ModelScanner.format_size(size_bytes),
                "size_bytes": size_bytes,
                "model_type": model_type,
                "ram_estimation": ram_est
            }
        except Exception as e:
            print(f"Error scanning {file_path}: {e}")
            return None
