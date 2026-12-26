"""Fills the private donor folder with everything the other tools read about stock vehicles, straight from the game's archives.
  stock.py CAR... | all      model files and skeleton, ray-tracing files, vehicle info, component catalogue
tools/setup.sh must have run before (archive reader and packlist.txt). The game is only read; nothing here may be published."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(cars):
    for tool in ("copymodels.py", "rtcopy.py"):
        subprocess.run([sys.executable, "-B", HERE/tool, *cars], check=True)
    import donorfacts
    for car in cars:
        donorfacts.facts(car)  # writes CAR-info.bin
        (donorfacts.DONORS/f"{car}-catalog.pso").write_bytes(donorfacts.catalog(car)[2])
        print(car, "info and catalogue")


if __name__ == "__main__":
    from car import CARS, TYPES
    main([*CARS, *TYPES] if sys.argv[1:] == ["all"] else sys.argv[1:] or sys.exit(__doc__))
