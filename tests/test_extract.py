import json
import zipfile

import pyarrow.parquet as pq
import pytest

from compass.extract import extract, key, language, normalised, to_row


def make_ad(**change):
    ad = {"id": 1, "headline": "Data Engineer", "description": {"text": "Ring Anna Svensson på 070-123 45 67 eller anna@firma.se. Du kan Python och SQL."},
          "employer": {"name": "Firma AB", "phone_number": "070-123 45 67", "email": "anna@firma.se"}, "publication_date": "2024-03-01T00:00:00",
          "occupation": {"label": "Mjukvaruutvecklare"}, "occupation_field": {"label": "Data/IT"}, "number_of_vacancies": 1}
    return ad | change


def zip_of(folder, period, ads):
    with zipfile.ZipFile(folder / f"{period}.zip", "w") as z:
        z.writestr(f"{period}.jsonl", "\n".join(json.dumps(a) for a in ads))


def test_no_personal_data_leaves_the_extract_step():
    stored = json.dumps(to_row(make_ad()), default=str).lower()
    for secret in ("anna", "svensson", "070", "firma", "@"):
        assert secret not in stored


def test_reads_all_three_file_formats():
    now = to_row(make_ad())
    as_list = to_row(make_ad(occupation=[{"label": "Annat"}, {"label": "Mjukvaruutvecklare", "original_value": True}], occupation_field=[{"label": "Data/IT"}]))
    codes_only = to_row(make_ad(headline="Kollega", occupation={"label": None, "legacy_ams_taxonomy_id": "2419"}, occupation_field={"label": None}))
    assert (now["occupation"], now["field"]) == (as_list["occupation"], as_list["field"]) == ("Mjukvaruutvecklare", "Data/IT")
    assert codes_only["field"] == "Data/IT" and codes_only["role"] is not None


def test_same_text_with_other_numbers_gets_the_same_key():
    assert key(normalised("Ref 123, sök senast 2024-05-01!")) == key(normalised("Ref 987 sök senast 2024-06-01"))
    assert key(normalised("Vi söker en kock")) != key(normalised("Vi söker en lärare"))


def test_language():
    assert language("We are looking for a developer to join our team") == "en"
    assert language("Vi söker en utvecklare som vill arbeta med oss och är bra på Java") == "sv"


def test_impossible_dates_are_dropped_and_counted(tmp_path):
    zip_of(tmp_path, "2024", [make_ad(id=i) for i in range(300)] + [make_ad(id=999, publication_date="2099-01-01T00:00:00")])
    stats = extract("2024", tmp_path, tmp_path / "lake")
    assert (stats["read"], stats["kept"], stats["bad_date"]) == (301, 300, 1)
    assert pq.read_metadata(tmp_path / "lake/ads/2024.parquet").num_rows == 300


def test_a_broken_file_never_reaches_the_lake(tmp_path):
    zip_of(tmp_path, "2024", [make_ad(id=i, description={"text": ""}) for i in range(50)])
    with pytest.raises(ValueError, match="no text"):
        extract("2024", tmp_path, tmp_path / "lake")
    assert not (tmp_path / "lake/ads/2024.parquet").exists()
