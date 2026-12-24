"""Command-line entry point for the project."""

import argparse
from importlib.metadata import version


def main() -> None:
    parser = argparse.ArgumentParser(description="Document Intelligence Pipeline")
    parser.add_argument(
        "--version", action="version",
        version=version("document-intelligence-pipeline"),
    )
    parser.parse_args()
    parser.print_help()
