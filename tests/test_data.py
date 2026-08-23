import json

import pandas as pd

from flower_tools import clean_categories, read_glob_pd, string_to_bool


def test_read_glob_pd_adds_source_metadata(tmp_path):
    (tmp_path / "part_1.json").write_text(json.dumps([{"value": 1}]))
    (tmp_path / "part_2.json").write_text(json.dumps([{"value": 2}]))
    result = read_glob_pd(tmp_path, "part_*.json")
    assert result["value"].tolist() == [1, 2]
    assert result["file_index"].tolist() == [0, 1]
    assert result["source_file"].tolist() == ["part_1.json", "part_2.json"]


def test_clean_categories_accepts_string_and_list():
    assert clean_categories(" one, two ,, ") == ["one", "two"]
    assert clean_categories([" one ", "", "two"]) == ["one", "two"]


def test_string_to_bool_normalizes_case_and_space():
    result = string_to_bool(pd.Series([" TRUE ", "false"]))
    assert result.tolist() == [True, False]
