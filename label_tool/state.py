class LabelState:
    def __init__(self, config):
        self.config = config
        # 默认选中第一个 class
        self.current_class = config.classes[0]["id"]

