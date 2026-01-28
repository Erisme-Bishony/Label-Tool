# label_tool/main.py
import argparse
import os
from PyQt5.QtWidgets import QApplication
from .ui import LabelTool
import sys

def main():
    parser = argparse.ArgumentParser("container label tool")
    parser.add_argument(
        "--images", "-i",
        default="images",
        help="image directory (default: ./images)"
    )
    parser.add_argument(
        "--labels", "-l",
        default="labels",
        help="label directory (default: ./labels)"
    )

    args = parser.parse_args()

    images_dir = os.path.abspath(args.images)
    labels_dir = os.path.abspath(args.labels)

    app = QApplication(sys.argv)
    w = LabelTool(images_dir, labels_dir)
    w.show()
    sys.exit(app.exec_())
