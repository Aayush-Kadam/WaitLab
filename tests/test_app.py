from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_all_five_tabs_render_without_exceptions():
    app = Path(__file__).resolve().parents[1] / "app.py"
    test = AppTest.from_file(str(app), default_timeout=60).run()
    assert not test.exception
    assert len(test.tabs) == 5
    assert len(test.metric) >= 10


def test_app_widgets_rerun_and_bootstrap():
    app = Path(__file__).resolve().parents[1] / "app.py"
    test = AppTest.from_file(str(app), default_timeout=60).run()
    test.slider[1].set_value(1.8).run()
    assert not test.exception
    test.button[0].click().run(timeout=90)
    assert not test.exception
