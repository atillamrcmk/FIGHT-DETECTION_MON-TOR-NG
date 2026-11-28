from research.experiments.phase23.protocol import assign_selection


def test_selection_confirm_groups_stay_apart():
    rows = []
    for index in range(20):
        label = "VIOLENT" if index < 12 else "NON_VIOLENT"
        group = f"g{index // 2}"
        rows.append({"incident_group_id": group, "label": label, "split": "train"})
    first = assign_selection(rows, seed=23)
    second = assign_selection(rows, seed=23)
    assert first == second
    selection = set(first["selection_groups"])
    confirm = set(first["confirm_groups"])
    assert selection.isdisjoint(confirm)
    assert selection | confirm == {row["incident_group_id"] for row in rows}
