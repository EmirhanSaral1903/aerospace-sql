"""Ham veri dosyalarını data/raw altına indirir."""
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
OPENFLIGHTS = "https://raw.githubusercontent.com/jpatokal/openflights/master/data/"

FILES = {f"{n}.dat": OPENFLIGHTS + f"{n}.dat"
         for n in ("airports", "airlines", "routes", "planes", "countries")}
FILES["satcat.csv"] = "https://celestrak.org/pub/satcat.csv"
# McDowell GCAT, 13,8 MB, sunucu yavaş: birkaç dakika sürebilir
FILES["flights.csv"] = "https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/flights.csv"  # 33 MB
FILES["planes.csv"] = "https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/planes.csv"  # 0,25 MB
FILES["weather.csv"] = "https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/weather.csv"  # 2,4 MB
FILES["launch.tsv"] ="https://planet4589.org/space/gcat/tsv/launch/launch.tsv"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        print(f"indiriliyor: {name}")
        urllib.request.urlretrieve(url, RAW / name)
    print("Tamam.")


if __name__ == "__main__":
    main()
