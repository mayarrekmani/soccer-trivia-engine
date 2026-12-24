import pandas as pd

from fame.score import EASY, MEDIUM, fame
from photos.__main__ import record
from photos.licenses import is_free


def test_R414_tiers_and_the_photo_rule() -> None:
    n = 2000
    players = pd.DataFrame(
        {
            "player_id": range(n),
            "peak_value": [float(n - i) for i in range(n)],
            "caps": [float(n - i) for i in range(n)],
            "career": [5] * n,
            "views": [float(n - i) for i in range(n)],
            "photo": [i != 0 for i in range(n)],  # the most famous one has no free photo
        }
    )
    out = fame(players).set_index("player_id")
    assert (out.tier == "easy").sum() == EASY
    assert out.tier[0] == "medium"
    assert out.tier[1] == "easy"
    assert (out.tier == "medium").sum() == MEDIUM + 1
    assert out.tier[n - 1] == "hard"


def _info(
    license_: str, author: str, url: str = "https://upload.wikimedia.org/a/500px-a.jpg"
) -> dict:
    return {
        "thumburl": url,
        "descriptionurl": "https://commons.wikimedia.org/wiki/File:a.jpg",
        "extmetadata": {"LicenseShortName": {"value": license_}, "Artist": {"value": author}},
    }


def test_R415_only_free_credited_wikimedia_photos() -> None:
    row = record(_info("CC BY-SA 4.0", '<a href="x">Jo Doe</a> jo@example.org'))
    assert row is not None and row["author"] == "Jo Doe"
    assert record(_info("CC BY-NC 2.0", "Jo")) is None
    assert record(_info("Fair use", "Jo")) is None
    assert record(_info("CC BY 4.0", "")) is None
    assert record(_info("CC0", "", "https://img.example.com/a.jpg")) is None
    assert record(_info("CC0", ""))["author"] == "Unknown author"  # type: ignore[index]
    assert is_free("Public domain")
    assert record(_info("CC0", "", "https://thumb.wikimedia.org/a/500px-a.jpg"))


def test_R414_tiers_work_without_pageviews() -> None:
    n = 400
    players = pd.DataFrame(
        {
            "player_id": range(n),
            "peak_value": [float(n - i) for i in range(n)],
            "caps": [float(n - i) for i in range(n)],
            "career": [5] * n,
            "views": [float("nan")] * n,
            "photo": [True] * n,
        }
    )
    out = fame(players)
    assert (out.tier == "easy").sum() == EASY
    assert out.fame_score.max() > 80  # not scaled down by the missing views
