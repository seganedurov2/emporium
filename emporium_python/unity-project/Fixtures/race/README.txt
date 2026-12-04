"""Golden fixtures for the race engine.

`tests/test_race.py` resolves them as
``Path(__file__).resolve().parents[2] / "unity-project" / "Fixtures" / "race"`` — i.e.
``<parent of the project>\\unity-project``. On the author's machine that is the Unity
tree; in a portable checkout it is this directory, which mirrors the reference files
(``tools/import_fixtures.py`` writes them).
"""
