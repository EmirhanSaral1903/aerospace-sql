"""nycflights23 .rda dosyalarını (R biçimi) data/raw altına *_2023.csv olarak çevirir.

Yalnızca bu adım için gerekir; ana proje dış kütüphane kullanmaz. Gereksinim:
    pip install pyreadr pandas
Kullanım:
    python scripts/convert_rda.py
"""
from pathlib import Path

import pyreadr

ROOT = Path(__file__).resolve().parent.parent
RDA = ROOT / "data" / "raw" / "rda"
RAW = ROOT / "data" / "raw"
TABLES = ("flights", "planes", "weather", "airlines")


def main() -> None:
    for name in TABLES:
        frame = next(iter(pyreadr.read_r(str(RDA / f"{name}.rda")).values()))
        frame = frame.convert_dtypes()   # tam sayı sütunları "203.0" yerine "203" olarak yazılsın
        out = RAW / f"{name}_2023.csv"
        frame.to_csv(out, index=False)
        print(f"{out.name}: {len(frame):,} satır")


if __name__ == "__main__":
    main()
