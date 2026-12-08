from pathlib import Path

root = Path(r"D:\IV3_IMAGES")

extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

count = 0
size = 0

for f in root.rglob("*"):
    if f.is_file() and f.suffix.lower() in extensions:
        count += 1
        size += f.stat().st_size

print(f"Total Images : {count:,}")
print(f"Total Size   : {size/1024/1024/1024:.2f} GB")