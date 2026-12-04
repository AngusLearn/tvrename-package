"""Episode-marker tests: naming conventions that must resolve, and tags that must not."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tvrename.core import process_file
from tvrename.episodes import blank_noise, scan, score_for

TITLES = {1: "One", 2: "Two", 3: "Three", 5: "Five", 7: "Seven", 12: "Twelve", 23: "Twenty Three"}
SEASONS = {
    # a specials season, so an unqualified number must not drift into it
    0: {"episodes": [{"episode_number": n, "name": "Extra " + TITLES[n]} for n in (1, 2, 5, 7)]},
    1: {"episodes": [{"episode_number": n, "name": t} for n, t in TITLES.items()]},
    2: {"episodes": [{"episode_number": n, "name": "S2 " + t} for n, t in TITLES.items()]},
}
ARGS = SimpleNamespace(format=None)


def resolve(filename):
    """Return the "SxxExx" the matcher picks for ``filename``, or None."""
    matched, path = process_file(Path(filename), "Show", SEASONS, 0, ARGS, None)
    if not matched:
        return None
    import re
    match = re.search(r"S(\d{2})E(\d{2,3})", path.name)
    return f"S{match.group(1)}E{int(match.group(2)):02d}" if match else None


NAMING_CASES = [
    # S/E forms
    ("Show - S01E01.mkv", "S01E01"),
    ("Show S01E12 720p x264.mkv", "S01E12"),
    ("Show [S01E01v2][1080p].mkv", "S01E01"),
    ("Show S01E12v10.mkv", "S01E12"),
    ("Show [S2E5][720p].mkv", "S02E05"),
    ("Show - 1x07 [720p].mkv", "S01E07"),
    ("Show [2x03][720p].mkv", "S02E03"),
    # episode words, in brackets, with or without a version tag
    ("[Group][Show][Ep01v2][1080p].mkv", "S01E01"),
    ("[Group][Show][Ep01][1080p].mkv", "S01E01"),
    ("[Group] Show - Ep07v2 [1080p].mkv", "S01E07"),
    ("[Group][Show][E02][1080p].mkv", "S01E02"),
    ("[Group][Show][#05][1080p].mkv", "S01E05"),
    ("Show - episode7.mkv", "S01E07"),
    ("Show - Episode 05.mkv", "S01E05"),
    ("Show - EP.03.mkv", "S01E03"),
    ("Show.Ep01.mkv", "S01E01"),
    # CJK counters
    ("Show - 第3话.mkv", "S01E03"),
    ("Show - 第1話.mkv", "S01E01"),
    ("Show - 第01夜.mkv", "S01E01"),
    ("Show - 第2巻.mkv", "S01E02"),
    # bare delimited numbers
    ("[Group][Show][01v2][1080p].mkv", "S01E01"),
    ("Show - 03 (v2) [1080p].mkv", "S01E03"),
    ("Show (07).mkv", "S01E07"),
    ("Show _12_.mkv", "S01E12"),
    ("Show - Part 02.mkv", "S01E02"),
    ("Show - 23 [1080p].mkv", "S01E23"),
    ("Show [01END].mkv", "S01E01"),
    ("Show Vol.05.mkv", "S01E05"),
    ("Show - 01 - 03 [1080p].mkv", "S01E01"),
    # a specials season must only be used when the name says so
    ("Show [S00E01].mkv", "S00E01"),
    ("Show [SP01].mkv", "S00E01"),
    ("Show - Special 01.mkv", "S00E01"),
    # a run of episodes is named by the episode it starts with
    ("Show - 01-03 [1080p].mkv", "S01E01"),
    ("Show - S01E01-03 [1080p].mkv", "S01E01"),
    ("[Group][Show][01-03][1080p].mkv", "S01E01"),
    # a release group whose own tag carries a number of its own
    ("[Chihaya-08] Show - 03 [1080p].mkv", "S01E03"),
    ("[GJS-UBW] Show - 12 [1080p].mkv", "S01E12"),
    ("[LoliHouse] Show - 07 [1080p-WebRip][8bit].mkv", "S01E07"),
    # fractional numbering belongs to the episode it is written on
    ("Show - Ep01.5 [1080p].mkv", "S01E01"),
    # trailing notes some release groups append
    ("Show - 01 (终) [1080p].mkv", "S01E01"),
    ("Show - 01 of 24 [1080p].mkv", "S01E01"),
]

NOISE_CASES = [
    "Show 1080p.mkv",
    "Show [1080p][HEVC][FLAC].mkv",
    "Show [720p][x264][AAC][DTS].mkv",
    "Show S01 COMPLETE [1080p].mkv",
    "Show - 2019 [1080p].mkv",
    "Show (2019) [1080p][x264].mkv",
    "Show 5.1 AAC.mkv",
    "Show 10bit x265.mkv",
    "Show 2160p HDR10.mkv",
    "Show - 700MB sample.mkv",
    "Show CRC-[7422A61D].mkv",
    "Show [2024-01-13][1080p].mkv",
    "Show [v2][1080p].mkv",
    "Show - 2nd Episode.mkv",
    "Show - 24.01.13 [1080p].mkv",
    "Show - 01.13.2024 [1080p].mkv",
    "Show - 13.01.2024.mkv",
    "Show [10-bits][1080p].mkv",
    "Show [Hi-10p] [1080p].mkv",
    # a group tag's own number, when the name carries no episode number
    "[Chihaya-08] Show [1080p].mkv",
    "[Group-2024] Show [1080p].mkv",
]


@pytest.mark.parametrize("filename,expected", NAMING_CASES)
def test_naming_conventions(filename, expected):
    assert resolve(filename) == expected


@pytest.mark.parametrize("filename", NOISE_CASES)
def test_technical_tags_are_not_episodes(filename):
    assert resolve(filename) is None


def test_noise_blanking_keeps_offsets():
    text = "Show [1080p][05].mkv"
    assert len(blank_noise(text)) == len(text)
    assert "1080" not in blank_noise(text)


def test_a_groups_own_number_is_blank_but_a_season_is_not():
    """[Chihaya-08] is a tag; [S01-01] is a season and episode."""
    assert "08" not in blank_noise("[Chihaya-08] Show - 03 [1080p].mkv")
    assert "01-01" in blank_noise("[S01-01] Show [1080p].mkv")


def test_dates_are_blank_whatever_order_the_parts_are_in():
    for text in ("Show - 24.01.13.mkv", "Show - 01.13.2024.mkv", "Show [2024-01-13].mkv"):
        assert not any(t.number in (24, 13, 2024) for t in scan(text)), text


def test_version_tag_is_separate_from_the_episode_number():
    assert [t.number for t in scan("Show [Ep01v2][1080p].mkv")] == [1]


def test_marker_naming_a_season_only_counts_for_that_season():
    tokens = scan("Show [S02E05][1080p].mkv")
    assert score_for(tokens, 2, 5) > 0
    assert score_for(tokens, 1, 5) == 0


def test_specials_need_to_say_so():
    """A bare marker prefers the main season; S00/SP still reach season 0."""
    from tvrename.episodes import season_penalty
    assert season_penalty(0, "Show [Ep01][1080p].mkv") > 0
    assert season_penalty(1, "Show [Ep01][1080p].mkv") == 0
    assert season_penalty(0, "Show [S00E01].mkv") == 0
    assert season_penalty(1, "Show [S00E01].mkv") > 0
