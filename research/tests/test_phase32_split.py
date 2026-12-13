from research.experiments.phase32.vid_split import assert_development, assign_split, label_from_parent, label_of


def test_archive_folder_labels_anonymized_names():
    assert label_from_parent("49_anonymized.mp4", "nv_b_07") == ("nonviolence", "NON_VIOLENT")
    assert label_from_parent("violenceb260_anonymized.mp4", "v_o_b_01")[1] == "VIOLENT"


def test_sealed_split_is_disjoint_and_repeatable():
    ids = [f"VID_{index:04d}" for index in range(100)]
    first = assign_split(ids)
    second = assign_split(ids)
    assert first["sealed_test_ids"] == second["sealed_test_ids"]
    assert not set(first["sealed_test_ids"]) & set(first["development_ids"])
    assert len(first["sealed_test_ids"]) == 20


def test_sealed_and_surveillance_rows_are_refused():
    sealed = set(assign_split([f"VID_{index:04d}" for index in range(10)])["sealed_test_ids"])
    try:
        assert_development([{"sample_id": next(iter(sealed)), "dataset_id": "vid_blurred", "assigned_split": "sealed_test"}], sealed)
    except RuntimeError:
        pass
    else:
        raise AssertionError("sealed row was accepted")
    try:
        assert_development([{"sample_id": "SCFD_fi001", "dataset_id": "surveillance_fight"}], sealed)
    except RuntimeError:
        pass
    else:
        raise AssertionError("surveillance row was accepted")
