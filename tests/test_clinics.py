# Tests for the clinic search. Small file, small job: make sure the
# filters do what the README says they do.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from clinics import find_clinics, get_all_clinics


def test_directory_is_not_empty():
    assert len(get_all_clinics()) >= 5


def test_no_filters_returns_everything():
    assert len(find_clinics()) == len(get_all_clinics())


def test_filter_by_area():
    results = find_clinics(area="Downtown")
    assert results
    assert all(c["area"] == "Downtown" for c in results)


def test_area_filter_does_not_care_about_case():
    assert find_clinics(area="downtown") == find_clinics(area="Downtown")


def test_filter_telemedicine_only():
    results = find_clinics(telemedicine=True)
    assert results
    assert all(c["telemedicine"] is True for c in results)


def test_filter_in_person_only():
    results = find_clinics(telemedicine=False)
    assert results
    assert all(c["telemedicine"] is False for c in results)


def test_area_and_telemedicine_together():
    results = find_clinics(area="Downtown", telemedicine=True)
    assert len(results) == 1
    assert results[0]["name"] == "Sample Clinic - Downtown"


def test_unknown_area_returns_empty_list_not_an_error():
    assert find_clinics(area="Nowhere Real") == []


def test_sample_data_is_labelled_sample():
    # Every clinic here is made up sample data, and the phone field
    # should keep saying so wherever the data gets shown.
    for clinic in get_all_clinics():
        assert "sample" in clinic["phone"].lower()
