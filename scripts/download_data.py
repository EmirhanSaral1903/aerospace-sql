"""Ham veri dosyalarını data/raw altına indirir."""
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
OPENFLIGHTS = "https://raw.githubusercontent.com/jpatokal/openflights/master/data/"

FILES = {f"{n}.dat": OPENFLIGHTS + f"{n}.dat"
         for n in ("airports", "airlines", "routes", "planes", "countries")}
FILES["satcat.csv"] = "https://celestrak.org/pub/satcat.csv"
FILES["flights.csv"] = "https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/flights.csv"  # 33 MB
FILES["airlines.csv"] = "https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/airlines.csv"
FILES["planes.csv"] = "https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/planes.csv"  # 0,25 MB
FILES["weather.csv"] = "https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/weather.csv"  # 2,4 MB
# nycflights23 (2023): R biçiminde (.rda); CSV'ye çevirmek için scripts/convert_rda.py (pyreadr + pandas gerekir)
NF23 = "https://raw.githubusercontent.com/moderndive/nycflights23/main/data/"
for _n in ("flights", "planes", "weather", "airlines"):
    FILES[f"rda/{_n}.rda"] = NF23 + f"{_n}.rda"   # flights 6 MB
# McDowell GCAT, 13,8 MB, sunucu yavaş: birkaç dakika sürebilir
FILES["launch.tsv"] = "https://planet4589.org/space/gcat/tsv/launch/launch.tsv"
for _t in ("sites", "lv", "orgs"):   # üs, roket ve kurum tabloları (küçük)
    FILES[f"{_t}.tsv"] = f"https://planet4589.org/space/gcat/tsv/tables/{_t}.tsv"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        print(f"indiriliyor: {name}")
        (RAW / name).parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, RAW / name)
    print("Tamam.")


if __name__ == "__main__":
    main()
