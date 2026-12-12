"""The demo script prints the settlement for the spec example."""

import app.demo


def test_demo_prints_the_spec_settlement(capsys):
    app.demo.main()
    captured = capsys.readouterr()
    assert "Dev pays Asha ₹34.00" in captured.out
    assert "Rhea pays Asha ₹33.00" in captured.out
