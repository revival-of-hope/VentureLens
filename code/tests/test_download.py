from venturelens.download import discover,quarters,user_agent
import pytest

def test_official_links_not_guessed():
    assert discover('<a href="/files/actual.zip">2026 Q3 CF</a>')=={'2026Q3':'https://www.sec.gov/files/actual.zip'}
    assert discover('<a href="/files/2026q4.zip">No quarter label</a>')=={}
    assert len(quarters('2022Q1','2026Q3'))==19
