import argparse
import os
import xml.etree.ElementTree as ET
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Parse a GCAM emissions-per-resource XML file.")
    parser.add_argument(
        "xml_file",
        nargs="?",
        type=Path,
        default=os.environ.get("GCAM_EMISSIONS_XML"),
        help="XML path (or set GCAM_EMISSIONS_XML).",
    )
    args = parser.parse_args()
    if args.xml_file is None:
        parser.error("provide xml_file or set GCAM_EMISSIONS_XML")
    ET.parse(args.xml_file)


if __name__ == "__main__":
    main()
