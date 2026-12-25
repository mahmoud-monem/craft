import pytest

from tests.run_report.repositories import GIT_SETTINGS


@pytest.fixture
def own_git_settings(monkeypatch):
    for name, value in GIT_SETTINGS.items():
        monkeypatch.setenv(name, value)
