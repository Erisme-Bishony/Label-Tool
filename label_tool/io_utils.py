def load_yolo_labels(path, img_w, img_h):
    boxes = []
    with open(path) as f:
        for line in f:
            cls, cx, cy, w, h = map(float, line.split())
            x = cx * img_w - w * img_w / 2
            y = cy * img_h - h * img_h / 2
            boxes.append((int(cls), x, y, x + w * img_w, y + h * img_h))
    return boxes


def save_yolo_labels(path, boxes, img_w, img_h):
    with open(path, "w") as f:
        for cls, x1, y1, x2, y2 in boxes:
            x = min(x1, x2)
            y = min(y1, y2)
            w = abs(x2 - x1)
            h = abs(y2 - y1)

            cx = (x + w / 2) / img_w
            cy = (y + h / 2) / img_h
            f.write(f"{cls} {cx:.6f} {cy:.6f} {w/img_w:.6f} {h/img_h:.6f}\n")
