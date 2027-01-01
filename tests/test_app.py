from streamlit.testing.v1 import AppTest


def test_find_and_confirm():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    app.button[0].click().run()
    assert not app.exception and app.subheader
    confirm = [b for b in app.button if b.label == "Confirm swap"]
    if confirm:
        confirm[0].click().run()
        assert not app.exception and app.success
