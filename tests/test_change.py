from app.services.change_calculator import exact_change


def test_non_greedy_change():
    assert exact_change(6, {5: 1, 2: 3}) == {2: 3}


def test_no_change():
    assert exact_change(3, {2: 2}) is None


def test_zero_change():
    assert exact_change(0, {}) == {}
