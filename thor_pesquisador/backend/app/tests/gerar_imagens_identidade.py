"""Synthetic image fixtures for browser tests; does not access application data."""
import argparse
from pathlib import Path
from PIL import Image
from app.schemas.portal import IMAGE_SIZES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destino", required=True)
    root = Path(parser.parse_args().destino)
    root.mkdir(parents=True, exist_ok=True)
    for scope, color in (("portal", "#9c441b"), ("interna", "#235347")):
        for key, size in IMAGE_SIZES.items():
            Image.new("RGB", size, color).save(root / f"{scope}-{key}.png")
    Image.new("RGB", (24, 16), "red").save(root / "invalid.png")


if __name__ == "__main__":
    main()
