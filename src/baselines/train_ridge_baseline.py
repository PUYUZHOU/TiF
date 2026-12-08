"""Run ridge with the same rolling origins and preprocessing as TiF."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_tif_bounded import main

if __name__ == "__main__":
    main(default="ridge")
