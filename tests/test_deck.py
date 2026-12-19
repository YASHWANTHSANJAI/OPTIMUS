import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

pytest.importorskip("PySide6")


def test_subtitle_hide_is_never_pushed_later():
    import optimus_deck as D
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    D.load_bundled_fonts()
    window = D.MainWindow(D.Style(), demo=True)
    window.show()
    overlay = window.overlay
    overlay.show_text("hello there", 0.2)
    start = time.time()
    while time.time() - start < 4:
        overlay.hide_text(800)          # the assistant used to repeat this
        end = time.time() + 0.2
        while time.time() < end:
            app.processEvents()
        if not overlay.isVisible():
            break
    assert not overlay.isVisible()
    assert time.time() - start < 3
