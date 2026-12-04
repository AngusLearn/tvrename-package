# tvrename/episodes.py
"""Reads episode markers out of a file name generically.

The literal pattern list in :mod:`tvrename.core` asks "does this name contain
episode 7?" once per episode and once per hand-written convention, so a release
naming style that was never listed (``[Ep01v2]``, ``[E02]``, ``episode7``) is
simply missed. This module scans the name *once* instead, reports every number
that is presented as an episode marker, and scores how strongly the surrounding
text says so.

Two rules keep that safe:

* technical tags are blanked out first, so ``1080p``, ``x264``, ``10bit``,
  ``5.1``, ``(2019)`` and ``[7422A61D]`` can never look like an episode number;
* a number only counts when a delimiter sets it apart — digits glued to a
  letter are a tag, not an episode.
"""
import re
import unicodedata
from collections import namedtuple

# Replaced by spaces before scanning: these hold numbers that are never episodes.
# The spaces keep every character offset the same, so positions stay comparable.
NOISE = [
    r"\d{4}[-.]\d{1,2}[-.]\d{1,2}",        # 2024-01-13
    r"(?<!\d)\d{1,4}[.-]\d{1,2}[.-]\d{1,4}(?!\d)",   # 24.01.13, 01.13.2024, 03-05-2024
    r"\b(?:19|20)\d{2}\b",                 # a bare year
    r"\b\d{3,4}[pi]\b",                    # 1080p, 720p, 2160i
    r"\b4k\b",
    r"\bx ?26[45]\b", r"\bh[ .]?26[45]\b", r"\bhevc\b", r"\bav1\b", r"\bvp9\b",
    r"\b\d{1,2}[ .]?bit\b",                # 10bit, 8 bit
    r"\bhdr ?10\+?\b", r"\bdolby\b", r"\bbdrip\b", r"\bbluray\b",
    r"\bweb ?dl\b", r"\bwebrip\b", r"\bhdtv\b", r"\bxvid\b", r"\bdivx\b",
    r"\bdvd ?rip\b", r"\bhdrip\b", r"\bremux\b", r"\bsample\b", r"\bcomplete\b",
    r"\bdts(?:[ .-]?hd)?\b",
    # 5.1, 7.1, 2.0 - but not the ".5" of Ep01.5, which is part of the number.
    r"(?<![0-9a-z])\d+[ .]\d(?:[ .]\d)?\b",
    r"\be?[ac]{1,2}3\b", r"\baac\b", r"\bflac\b", r"\bopus\b", r"\bddp?\d\b",
    r"\b\d+[ .]?[mg]b\b",                  # 700MB
    r"\[[0-9a-f]{6,12}\]",                 # par2 / crc hashes
    r"\b\d+[ .]?fps\b",
]

# "v2", "_v2", "ver.10" — a re-download marker, not part of the episode number.
VERSION = r"(?:[ ._-]?v(?:er(?:sion)?)?[ .]?[0-9]{1,2})?"

# A marker never starts right after a letter or digit, so "bad13" or "x264"
# cannot produce a number.
EDGE = r"(?<![0-9a-z])"

# The number itself, tolerating a padding zero, plus the gap after a word.
NUM = r"0*([1-9][0-9]{0,2})"
GAP = r"[ ._-]*"
DELIM_BEFORE = r"(?:[\[({]|^|[-_ .])"
DELIM_AFTER = r"(?:[\])}]|$|[-_ .])"

MARKERS = [
    # season + episode: S01E01, s1e1, S01 ep 03, S01E01v2
    ("sxxexx", 100, EDGE + r"s(\d{1,2})" + GAP + r"e(?:p)?" + GAP + NUM + VERSION),
    # 1x07
    ("nxee", 97, EDGE + r"(\d{1,2})x" + NUM),
    # an explicit word: Ep01, Episode 7, eps.3, E02, #5, No.12
    ("word", 93, EDGE + r"(?:episode|eps|ep|e|num|no|#|＃)" + GAP + NUM + VERSION),
    # CJK counters: 第3话, 第12話, 3巻, 5幕
    ("cjk", 91, EDGE + r"第?" + NUM + r"[話活话章巻卷夜幕回弾節]"),
    # a delimited bare number: [01], (07), - 03 -, _05_, .12. The lookbehind
    # rejects the ".5" of Ep01.5, which is a decimal tail, not a second episode.
    ("bare", 84, DELIM_BEFORE + r"(?<!\d[.])\s*" + NUM + VERSION + r"\s*" + DELIM_AFTER),
]

Token = namedtuple("Token", "number season score kind start")

# A number with no season in front of it means the main season; specials are
# normally written as S00E03, SP01 or "Special".
SPECIAL_MARKERS = re.compile(
    r"\bs0?0\b|\bs0?0e\d+|\bsp ?\d|\bspecial\b|\bextras?\b|\bova\b", re.IGNORECASE)


def season_penalty(season_number, text):
    """Points off for the season a name did not claim.

    A bare ``Ep01`` should mean season 1, not a season of minisodes that happens
    to have eight episodes, so season 0 is discounted unless the name says
    ``S00``/``SP01``/``Special``. The reverse also holds: when the name does say
    so, the numbered seasons are discounted instead. Without this, which season
    wins a tie is decided by dictionary order.
    """
    if SPECIAL_MARKERS.search(text):
        return 0 if season_number == 0 else 25
    return 25 if season_number == 0 else 0


# A release group's own tag often carries a number of its own ([Chihaya-08],
# [SD-Studio-13], [YMD-x]). Inside brackets, digits hanging off a word by a
# dash or underscore belong to the tag, never to the episode.
BRACKETS = re.compile(r"\[[^\]]*\]")
DIGITS_ON_A_WORD = re.compile(r"(?<=[a-z])[-_]\d+")
# ...unless the bracket is spelling out a season and episode, S01-01 or 1x03.
SEASON_FORM = re.compile(r"s\d+\s*[-_. e]+\d+|\d+x\d+", re.IGNORECASE)


def _blank_group_tags(text):
    """Blank the number in a bracketed tag such as [Chihaya-08]."""
    def scrub(bracket):
        if SEASON_FORM.search(bracket.group()):
            return bracket.group()
        return DIGITS_ON_A_WORD.sub(lambda digits: " " * len(digits.group()), bracket.group())

    return BRACKETS.sub(scrub, text)


def blank_noise(text):
    """Blank out technical tags, keeping every character offset in place.

    The replacement is spaces, not removal: positions stay comparable, and a
    blanked tag leaves no digits behind for any matcher to misread.
    """
    blank = lambda match: " " * len(match.group())
    for pattern in NOISE:
        text = re.sub(pattern, blank, text, flags=re.IGNORECASE)
    return _blank_group_tags(text)


def scan(filename):
    """Return the episode markers found in ``filename``, strongest first."""
    text = blank_noise(unicodedata.normalize("NFKC", filename).lower())
    found = {}
    for kind, score, pattern in MARKERS:
        for match in re.finditer(pattern, text):
            groups = match.groups()
            number = int(groups[-1])
            season = int(groups[0]) if kind in ("sxxexx", "nxee") else None
            current = found.get(number)
            if current is None or score > current.score:
                found[number] = Token(number, season, score, kind, match.start())
    return sorted(found.values(), key=lambda token: (-token.score, token.start))


def score_for(tokens, season_number, episode_number):
    """Score for ``episode_number`` in ``season_number``, or 0 when unmarked.

    A marker that names its own season (``S02E05``) only counts for that season,
    so a season 2 file is never pulled into season 1.
    """
    best = 0
    for token in tokens:
        if token.number != episode_number:
            continue
        if token.season is not None and token.season != season_number:
            continue
        best = max(best, token.score)
    return best
