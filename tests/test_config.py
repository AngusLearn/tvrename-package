"""Episode shift resolution: --shift beats .config, and a broken .config is an error."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tvrename.config import load_config


@pytest.fixture
def config_with(tmp_path):
    def make(body):
        path = tmp_path / ".config"
        path.write_text(body)
        return path
    return make


def test_default_is_no_shift(tmp_path):
    assert load_config(tmp_path / ".config") == 0


def test_config_file_shift(config_with):
    assert load_config(config_with("[ShiftConfig]\nepisode_shift = 1\n")) == 1


def test_shift_flag_wins_over_config(config_with):
    path = config_with("[ShiftConfig]\nepisode_shift = 1\n")
    assert load_config(path, 3) == 3


def test_shift_zero_is_an_override_not_an_unset(config_with):
    path = config_with("[ShiftConfig]\nepisode_shift = 1\n")
    assert load_config(path, 0) == 0


def test_negative_shift(config_with):
    assert load_config(config_with("[ShiftConfig]\nepisode_shift = -1\n")) == -1


def test_config_path_being_a_directory_is_ignored(tmp_path):
    path = tmp_path / ".config"
    path.mkdir()
    assert load_config(path) == 0
    assert load_config(path, 4) == 4


def test_missing_section_header_is_an_error(config_with):
    with pytest.raises(ValueError):
        load_config(config_with("episode_shift = 1\n"))


def test_non_integer_shift_is_an_error(config_with):
    with pytest.raises(ValueError):
        load_config(config_with("[ShiftConfig]\nepisode_shift = two\n"))
