"""Test the word filter matching logic.

These tests verify the PURE LOGIC of filter matching without Discord.
Expected behaviors derived from old py-cord source (commit 3f74b60).
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from data.model.filterword import FilterWord


def make_filter_word(word, notify=False, bypass=0, false_positive=False, silent_filter=False):
    fw = MagicMock(spec=FilterWord)
    fw.word = word
    fw.notify = notify
    fw.bypass = bypass
    fw.false_positive = false_positive
    fw.silent_filter = silent_filter
    return fw


@pytest.fixture
def mock_gatekeeper():
    gk = MagicMock()
    # Default: user has no bypass
    gk.has = MagicMock(return_value=False)
    return gk


@pytest.fixture
def mock_member():
    member = MagicMock()
    member.guild = MagicMock()
    return member


@pytest.mark.asyncio
async def test_exact_match_triggers_filter(mock_gatekeeper, mock_member):
    """A message containing an exact filtered word should trigger."""
    words = [make_filter_word("badword")]

    with patch('utils.framework.filter.gatekeeper', mock_gatekeeper), \
         patch('utils.framework.filter.guild_service') as mock_gs:
        mock_gs.get_filtered_words = AsyncMock(return_value=words)

        from utils.framework.filter import find_triggered_filters
        result = await find_triggered_filters("this has badword in it", mock_member)
        assert len(result) == 1
        assert result[0].word == "badword"


@pytest.mark.asyncio
async def test_case_insensitive_match(mock_gatekeeper, mock_member):
    """Filter should match case-insensitively."""
    words = [make_filter_word("badword")]

    with patch('utils.framework.filter.gatekeeper', mock_gatekeeper), \
         patch('utils.framework.filter.guild_service') as mock_gs:
        mock_gs.get_filtered_words = AsyncMock(return_value=words)

        from utils.framework.filter import find_triggered_filters
        result = await find_triggered_filters("BADWORD here", mock_member)
        assert len(result) == 1


@pytest.mark.asyncio
async def test_empty_input_returns_empty(mock_gatekeeper, mock_member):
    """Empty input should return empty list."""
    words = [make_filter_word("badword")]

    with patch('utils.framework.filter.gatekeeper', mock_gatekeeper), \
         patch('utils.framework.filter.guild_service') as mock_gs:
        mock_gs.get_filtered_words = AsyncMock(return_value=words)

        from utils.framework.filter import find_triggered_filters
        result = await find_triggered_filters("", mock_member)
        assert result == []


@pytest.mark.asyncio
async def test_bypass_level_respected(mock_member):
    """A user with sufficient bypass level should not trigger the filter."""
    words = [make_filter_word("badword", bypass=2)]
    gk = MagicMock()
    gk.has = MagicMock(return_value=True)  # User has bypass level

    with patch('utils.framework.filter.gatekeeper', gk), \
         patch('utils.framework.filter.guild_service') as mock_gs:
        mock_gs.get_filtered_words = AsyncMock(return_value=words)

        from utils.framework.filter import find_triggered_filters
        result = await find_triggered_filters("this has badword in it", mock_member)
        assert len(result) == 0


@pytest.mark.asyncio
async def test_notify_word_returns_immediately(mock_gatekeeper, mock_member):
    """A notify word should return a single-item list immediately."""
    words = [
        make_filter_word("normalword"),
        make_filter_word("urgentword", notify=True),
    ]

    with patch('utils.framework.filter.gatekeeper', mock_gatekeeper), \
         patch('utils.framework.filter.guild_service') as mock_gs:
        mock_gs.get_filtered_words = AsyncMock(return_value=words)

        from utils.framework.filter import find_triggered_filters
        result = await find_triggered_filters("urgentword normalword", mock_member)
        # notify word causes immediate return with just that word
        assert len(result) == 1
        assert result[0].word == "urgentword"


@pytest.mark.asyncio
async def test_false_positive_requires_whole_word(mock_gatekeeper, mock_member):
    """false_positive words should only match as whole words."""
    words = [make_filter_word("ass", false_positive=True)]

    with patch('utils.framework.filter.gatekeeper', mock_gatekeeper), \
         patch('utils.framework.filter.guild_service') as mock_gs:
        mock_gs.get_filtered_words = AsyncMock(return_value=words)

        from utils.framework.filter import find_triggered_filters
        # "class" contains "ass" but shouldn't trigger with false_positive=True
        result = await find_triggered_filters("class assignment", mock_member)
        assert len(result) == 0

        # But "ass" as a standalone word should still trigger
        result = await find_triggered_filters("what an ass", mock_member)
        assert len(result) == 1


def test_silent_filter_detection():
    """has_only_silent_filtered_words should detect all-silent filters."""
    from utils.framework.filter import has_only_silent_filtered_words

    silent = make_filter_word("word1", silent_filter=True)
    loud = make_filter_word("word2", silent_filter=False)

    assert has_only_silent_filtered_words([silent]) is True
    assert has_only_silent_filtered_words([silent, loud]) is False
    assert has_only_silent_filtered_words([loud]) is False
