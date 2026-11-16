"""Tests for profile sync."""

from unittest import mock

import sync


def test_push_returns_ok():
    m = mock.Mock()
    m.return_value = True
    with mock.patch.object(sync, "db_update", m):
        result = sync.push_profile("u1", {"email": "x@y.z"})
    assert result is True


def test_valid_profile_accepts_normal_email():
    assert sync.valid_profile({"email": "a@b.c"}) is True
