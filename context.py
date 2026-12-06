from PySide6.QtCore import QObject, Signal

from board import BoardWidget
from themes import LICHESS, THEMES


class AppContext(QObject):
    theme_changed = Signal(object)
    settings_changed = Signal()

    def __init__(self, store):
        super().__init__()
        self.store = store
        self.theme = THEMES.get(store.get("theme", "lichess"), LICHESS)
        self.boards = []
        from sounds import SoundPlayer
        self.sound = SoundPlayer(store)
        import icons
        icons.bind(self)

    def set_theme(self, key):
        self.theme = THEMES[key]
        self.store.set("theme", key)
        self.theme_changed.emit(self.theme)

    @property
    def show_coords(self):
        return self.store.get("coords", "1") == "1"

    @property
    def analysis_seconds(self):
        return float(self.store.get("analysis_seconds", "0.3"))

    def make_board(self):
        b = BoardWidget(self.theme)
        b.show_coords = self.show_coords
        self.theme_changed.connect(b.set_theme)
        self.boards.append(b)
        return b

    def apply_coords(self, on):
        self.store.set("coords", "1" if on else "0")
        for b in self.boards:
            b.show_coords = on
            b.update()
