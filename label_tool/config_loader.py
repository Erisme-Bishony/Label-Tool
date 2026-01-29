import yaml
from pathlib import Path


class LabelToolConfig:
    def __init__(self, cfg: dict):
        self.raw = cfg
        self.classes = cfg["classes"]
        self.keys = cfg["keys"]

        self.class_by_id = {c["id"]: c for c in self.classes}
        self.class_by_key = {c["key"]: c["id"] for c in self.classes}

    @classmethod
    def load(cls, path: str):
        path = Path(path)

        # 1️⃣ 如果是相对路径：以“项目根目录”为基准解析
        if not path.is_absolute():
            # config_loader.py -> label_tool/
            package_dir = Path(__file__).resolve().parent
            # label_tool/label_tool -> label_tool/
            project_root = package_dir.parent
            path = project_root / path

        if not path.exists():
            raise RuntimeError(f"Config file not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        cls._basic_validate(data)
        return cls(data)

    @staticmethod
    def _basic_validate(cfg: dict):
        if "classes" not in cfg:
            raise ValueError("Config missing 'classes'")
        if "keys" not in cfg:
            raise ValueError("Config missing 'keys'")

        ids = [c["id"] for c in cfg["classes"]]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate class id in config")

        keys = [c["key"] for c in cfg["classes"]]
        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate class key in config")
