# label_tool/main.py
import argparse
import os
import sys
from PyQt5.QtWidgets import QApplication

from .ui import LabelTool
from .config_loader import LabelToolConfig
from .config import DEFAULT_CONFIG_PATH


def main():
    parser = argparse.ArgumentParser("container label tool")
    parser.add_argument("--images", "-i", default="images")
    parser.add_argument("--labels", "-l", default="labels")
    parser.add_argument(
        "--config",
        "-c",
        default=DEFAULT_CONFIG_PATH,
        help="path to config.yaml"
    )
    args = parser.parse_args()

    config = LabelToolConfig.load(args.config)

    app = QApplication(sys.argv)
    w = LabelTool(args.images, args.labels, config)
    w.show()
    sys.exit(app.exec_())

