import os
from PyQt5.QtWidgets import (
    QWidget, QPushButton, QVBoxLayout, QHBoxLayout,
    QLabel, QMessageBox
)
from PyQt5.QtCore import Qt

from .canvas import ImageCanvas
from .io_utils import load_yolo_labels, save_yolo_labels
from .state import LabelState
from .config import CLASSES


class LabelTool(QWidget):
    def __init__(self, img_dir, label_dir):
        super().__init__()
        self.setWindowTitle("Container Label Tool v6")
        self.resize(1600, 900)

        self.decisions_dir = os.path.join(os.path.dirname(label_dir), "decisions")
        os.makedirs(self.decisions_dir, exist_ok=True)

        self.img_dir = img_dir
        self.label_dir = label_dir
        os.makedirs(label_dir, exist_ok=True)

        # 图片列表
        self.files = sorted([
            f for f in os.listdir(img_dir)
            if f.lower().endswith((".jpg", ".png", ".jpeg"))
        ])

        if not self.files:
            raise RuntimeError("No images found in images directory.")

        self.idx = 0

        # 状态
        self.state = LabelState()
        self.canvas = ImageCanvas(self.state, self)

        # ===== UI =====
        main_layout = QVBoxLayout(self)

        # 顶部信息栏
        self.info_label = QLabel(self)
        main_layout.addWidget(self.info_label, 0)

        # 画布
        main_layout.addWidget(self.canvas, 1)

        # 底部按钮栏
        btn_layout = QHBoxLayout()

        self.btn_prev = QPushButton("Prev (A)", self)
        self.btn_next = QPushButton("Next (D)", self)

        self.btn_prev.clicked.connect(self.prev_image)
        self.btn_next.clicked.connect(self.next_image)

        btn_layout.addWidget(self.btn_prev)
        btn_layout.addWidget(self.btn_next)

        main_layout.addLayout(btn_layout, 0)

        # 加载第一张
        self.load_image()


    # -----------------------------
    # 图像加载 / 保存
    # -----------------------------
    def load_image(self):
        img_name = self.files[self.idx]
        img_path = os.path.join(self.img_dir, img_name)
        label_path = os.path.join(
            self.label_dir,
            os.path.splitext(img_name)[0] + ".txt"
        )

        # 加载图片
        self.canvas.load(img_path)

        # 加载已有标注
        self.canvas.boxes.clear()
        if os.path.exists(label_path):
            img = self.canvas.orig_pixmap
            self.canvas.boxes = load_yolo_labels(
                label_path, img.width(), img.height()
            )

        self.update_info()

    def save_current(self):
        img = self.canvas.orig_pixmap
        if img is None:
            return

        img_name = self.files[self.idx]
        label_path = os.path.join(
            self.label_dir,
            os.path.splitext(img_name)[0] + ".txt"
        )

        save_yolo_labels(
            label_path,
            self.canvas.boxes,
            img.width(),
            img.height()
        )

    # -----------------------------
    # 前后切换
    # -----------------------------
    def next_image(self):
        self.save_current()
        if self.idx < len(self.files) - 1:
            self.idx += 1
            self.load_image()
        else:
            QMessageBox.information(self, "Done", "All images labeled!")

    def prev_image(self):
        if self.idx == 0:
            return
        self.save_current()
        self.idx -= 1
        self.load_image()

    # -----------------------------
    # 信息显示
    # -----------------------------
    def update_info(self):
        cls_name = CLASSES[self.state.current_class]

        img_name = self.files[self.idx]
        rejected = os.path.exists(self.decision_path(img_name))
        reject_flag = " | REJECTED" if rejected else ""

        self.info_label.setText(
            f"Image {self.idx + 1} / {len(self.files)} | "
            f"Current Class: {cls_name} "
            f"(1:Number  2:Type  3:Meta)"
            f"{reject_flag}"
        )

        self.setWindowTitle(
            f"Container Label Tool v6 | "
            f"{self.idx + 1}/{len(self.files)} | "
            f"CLASS={cls_name}"
            f"{reject_flag}"
        )


    # -----------------------------
    # 快捷键
    # -----------------------------
    def keyPressEvent(self, e):
        if e.key() == Qt.Key_A:
            self.prev_image()
        elif e.key() == Qt.Key_D:
            self.next_image()
        elif e.key() == Qt.Key_1:
            self.state.current_class = 0
            self.update_info()
        elif e.key() == Qt.Key_2:
            self.state.current_class = 1
            self.update_info()
        elif e.key() == Qt.Key_3:
            self.state.current_class = 2
            self.update_info()
        elif e.key() == Qt.Key_X:
            self.toggle_reject_current()


    # -----------------------------
    # 小工具函数
    # -----------------------------
    def decision_path(self, img_name):
        base = os.path.splitext(img_name)[0]
        return os.path.join(self.decisions_dir, base + ".reject")


    # -----------------------------
    # 切换裁决状态
    # -----------------------------
    def toggle_reject_current(self):
        img_name = self.files[self.idx]
        path = self.decision_path(img_name)

        if os.path.exists(path):
            os.remove(path)   # 取消 reject
        else:
            with open(path, "w") as f:
                f.write("reject\n")

        self.update_info()

