from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPixmap, QPen, QColor, QBrush
from PyQt5.QtCore import Qt, QRectF, QPointF


class ImageCanvas(QWidget):
    """
    交互设计（符合标注工具直觉）：
    - 左键拖拽：画框（绑定 current_class）
    - 左键单击：选中框
    - Delete：删除选中框
    - 滚轮：缩放（以鼠标为中心）
    - 右键/中键拖拽：平移
    - 双击：Fit to window（重置视图）
    """

    def __init__(self, state, config, parent=None):
        super().__init__(parent)
        self.state = state
        self.config = config

        # 图像
        self.orig_pixmap = None
        self.image_path = None

        # 视图变换：img -> screen
        self.scale = 1.0
        self.min_scale = 0.15
        self.max_scale = 8.0
        self.offset = QPointF(0, 0)

        # 标注框：[(cls, x1, y1, x2, y2), ...] 均为原图坐标
        self.boxes = []

        # 画框
        self.drawing = False
        self.start_img = None
        self.temp_end_img = None
        self.drag_threshold = 3  # 防止轻点误判成拖拽

        # 平移
        self.panning = False
        self.last_mouse_pos = None

        # 样式
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)  # 接收键盘事件
        self.setStyleSheet("background-color: #2b2b2b;")

    # -----------------------------
    # 基础：加载 / 适配
    # -----------------------------
    def load(self, path: str):
        self.image_path = path
        self.orig_pixmap = QPixmap(path)

        self.boxes = []
        self.selected_idx = None

        self.fit_to_window()
        self.update()

    def fit_to_window(self):
        if not self.orig_pixmap or self.orig_pixmap.isNull():
            return

        # 让整张图适配窗口（保留边距）
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            return

        img_w = self.orig_pixmap.width()
        img_h = self.orig_pixmap.height()

        # 留出一点边距
        margin = 20
        sw = (w - margin) / img_w
        sh = (h - margin) / img_h
        self.scale = max(self.min_scale, min(self.max_scale, min(sw, sh)))

        # 居中
        draw_w = img_w * self.scale
        draw_h = img_h * self.scale
        self.offset = QPointF((w - draw_w) / 2, (h - draw_h) / 2)

    def resizeEvent(self, event):
        # 不要每次 resize 都强行 fit，否则用户缩放/平移会被打断
        # 只在第一次 load / 双击时 fit
        super().resizeEvent(event)

    # -----------------------------
    # 坐标变换
    # -----------------------------
    def screen_to_img(self, sx, sy):
        # screen -> image (float)
        return ((sx - self.offset.x()) / self.scale,
                (sy - self.offset.y()) / self.scale)

    def img_to_screen(self, ix, iy):
        # image -> screen (float)
        return (ix * self.scale + self.offset.x(),
                iy * self.scale + self.offset.y())

    # -----------------------------
    # 绘制
    # -----------------------------
    def paintEvent(self, event):
        p = QPainter(self)

        # 背景
        p.fillRect(self.rect(), QColor(43, 43, 43))

        if not self.orig_pixmap or self.orig_pixmap.isNull():
            # 无图时提示
            p.setPen(QColor(220, 220, 220))
            p.drawText(20, 30, "No image loaded.")
            return

        # 画图（scaled 需要 int）
        scaled_w = int(self.orig_pixmap.width() * self.scale)
        scaled_h = int(self.orig_pixmap.height() * self.scale)
        if scaled_w <= 0 or scaled_h <= 0:
            return

        scaled = self.orig_pixmap.scaled(
            scaled_w, scaled_h,
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation
        )
        p.drawPixmap(self.offset, scaled)

        # -------- 画已有框 --------
        for i, (cls, x1, y1, x2, y2) in enumerate(self.boxes):
            sx1, sy1 = self.img_to_screen(x1, y1)
            sx2, sy2 = self.img_to_screen(x2, y2)

            # === 从 config 中读取类别信息 ===
            cls_cfg = self.config.class_by_id.get(cls)
            if cls_cfg is not None:
                color = cls_cfg.get("color", (255, 255, 255))
                name = cls_cfg.get("name", str(cls))
            else:
                color = (255, 255, 255)
                name = str(cls)

            pen_w = 3
            pen = QPen(QColor(*color), pen_w)
            p.setPen(pen)

            rect = QRectF(
                min(sx1, sx2),
                min(sy1, sy2),
                abs(sx2 - sx1),
                abs(sy2 - sy1)
            )
            p.drawRect(rect)

            # 框左上角画类别名
            p.setPen(QColor(240, 240, 240))
            p.drawText(rect.topLeft() + QPointF(4, 16), name)

        # -------- 画正在绘制的临时框 --------
        if self.drawing and self.start_img and self.temp_end_img:
            x1, y1 = self.start_img
            x2, y2 = self.temp_end_img
            sx1, sy1 = self.img_to_screen(x1, y1)
            sx2, sy2 = self.img_to_screen(x2, y2)

            cls = self.state.current_class
            cls_cfg = self.config.class_by_id.get(cls)
            if cls_cfg is not None:
                color = cls_cfg.get("color", (255, 255, 255))
            else:
                color = (255, 255, 255)

            pen = QPen(QColor(*color), 2, Qt.DashLine)
            p.setPen(pen)
            rect = QRectF(
                min(sx1, sx2),
                min(sy1, sy2),
                abs(sx2 - sx1),
                abs(sy2 - sy1)
            )
            p.drawRect(rect)

        # -------- HUD 信息 --------
        p.setPen(QColor(230, 230, 230))
        p.drawText(20, 25, f"Zoom: {self.scale:.2f}x")
        p.drawText(20, 45, "Wheel: zoom | Right/Middle drag: pan | DoubleClick: fit")
        p.drawText(20, 65, "Left drag: draw box | Click: select | Del: delete")


    # -----------------------------
    # 交互：缩放 / 平移
    # -----------------------------
    def wheelEvent(self, event):
        if not self.orig_pixmap or self.orig_pixmap.isNull():
            return

        angle = event.angleDelta().y()
        if angle == 0:
            return

        # 缩放倍率：滚轮一格 10%
        factor = 1.1 if angle > 0 else 0.9

        old_scale = self.scale
        new_scale = self.scale * factor
        new_scale = max(self.min_scale, min(self.max_scale, new_scale))
        if abs(new_scale - old_scale) < 1e-9:
            return

        # 以鼠标为中心缩放（关键：保持鼠标指向的图像点不动）
        mouse_pos = event.position()  # QPointF
        before = (mouse_pos - self.offset) / old_scale  # image space
        self.scale = new_scale
        after = before * new_scale
        self.offset = mouse_pos - after

        self.update()

    # -----------------------------
    # 交互：画框 / 选中 / 平移
    # -----------------------------

    def mousePressEvent(self, event):
        if not self.orig_pixmap or self.orig_pixmap.isNull():
            return

        # 右键/中键：平移
        if event.button() in (Qt.RightButton, Qt.MiddleButton):
            self.panning = True
            self.last_mouse_pos = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            return

        if event.button() == Qt.LeftButton:
            ix, iy = self.screen_to_img(event.x(), event.y())
            self.drawing = True
            self.start_img = (ix, iy)
            self.temp_end_img = (ix, iy)
            self.update()


    def mouseMoveEvent(self, event):
        if self.panning and self.last_mouse_pos is not None:
            delta = event.pos() - self.last_mouse_pos
            self.offset += QPointF(delta.x(), delta.y())
            self.last_mouse_pos = event.pos()
            self.update()
            return

        if self.start_img is not None:
            ix, iy = self.screen_to_img(event.x(), event.y())
            self.temp_end_img = (ix, iy)

            # 如果原来是“点选框”的状态，但用户拖动距离很大，则切换为画框
            if not self.drawing:
                sx0, sy0 = self.img_to_screen(self.start_img[0], self.start_img[1])
                dist = abs(event.x() - sx0) + abs(event.y() - sy0)
                if dist > self.drag_threshold:
                    self.drawing = True
                    self.selected_idx = None

            if self.drawing:
                self.update()

    def mouseReleaseEvent(self, event):
        # 结束平移
        if self.panning:
            self.panning = False
            self.last_mouse_pos = None
            self.setCursor(Qt.ArrowCursor)
            return

        if event.button() == Qt.LeftButton and self.drawing and self.start_img and self.temp_end_img:
            x1, y1 = self.start_img
            x2, y2 = self.temp_end_img

            cls = self.state.current_class
            cls_cfg = self.state.config.class_by_id[cls]

            existing = [b for b in self.boxes if b[0] == cls]
            if len(existing) >= cls_cfg.get("max_boxes", 1):
                return  # 超出数量限制，不允许再画

            # 太小的框忽略
            if abs(x2 - x1) >= 3 and abs(y2 - y1) >= 3:
                cls = self.state.current_class
                self.boxes.append((cls, x1, y1, x2, y2))
                self.selected_idx = len(self.boxes) - 1

            self.drawing = False
            self.start_img = None
            self.temp_end_img = None
            self.update()

    def mouseDoubleClickEvent(self, event):
        # 双击重置视图
        self.fit_to_window()
        self.update()

    # -----------------------------
    # 键盘：删除选中框
    # -----------------------------
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete:
            cls = self.state.current_class
            before = len(self.boxes)
            self.boxes = [b for b in self.boxes if b[0] != cls]
            after = len(self.boxes)
            if before != after:
                self.update()
            return

        super().keyPressEvent(event)


    def showEvent(self, event):
        super().showEvent(event)
        if self.orig_pixmap and not self.orig_pixmap.isNull():
            self.fit_to_window()
            self.update()

