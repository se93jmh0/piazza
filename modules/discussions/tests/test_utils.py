from datetime import datetime
from unittest.mock import Mock

from modules.discussions import utils


def test_get_current_time(monkeypatch):
    datetime_mock = Mock(spec_set=datetime)
    whatevs = datetime(1975, 3, 27)
    datetime_mock.now.return_value = whatevs
    monkeypatch.setattr(utils, "datetime", datetime_mock)

    current_time = utils.get_current_time()

    assert current_time is whatevs
