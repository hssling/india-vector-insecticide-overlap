import pandas as pd

from vio import places

MOVES = pd.DataFrame([("Dhanbad", "Bihar", "Jharkhand", 2000, "Bihar Reorganisation Act 2000")],
                     columns=["district", "old_state", "new_state", "split_year", "source"])


def test_split_states():
    assert places.current_state("Bihar", "Dhanbad", 1998, MOVES) == "Jharkhand"
    assert places.current_state("bihar", " dhanbad ", None, MOVES) == "Jharkhand"
    assert places.current_state("Bihar", "Patna", 1998, MOVES) == "Bihar"
    assert places.current_state("Orissa", None, None, MOVES) == "Odisha"
    assert places.current_state("Uttaranchal", "", 2003, MOVES) == "Uttarakhand"
    assert places.current_state("Pondicherry", None, None, MOVES) == "Puducherry"


def test_unknown_names_are_kept_as_printed():
    assert places.current_state("Narnia", None, None, MOVES) == "Narnia"
    assert places.current_state("", None, None, MOVES) == ""


def test_states_cell_maps_each_part():
    assert places.current_states("Orissa;Bihar", "Dhanbad", 1998, MOVES) == "Jharkhand;Odisha"


def test_pooled_districts_map_each_district():
    moves = pd.concat([MOVES, pd.DataFrame([("Warangal", "Andhra Pradesh", "Telangana", 2014, "AP Act 2014")],
                                           columns=MOVES.columns)])
    assert places.current_states("Bihar", "Dhanbad;Patna", 1995, moves) == "Bihar;Jharkhand"
    assert places.current_states("Andhra Pradesh", "Warangal; East Godavari", 2005, moves) == "Andhra Pradesh;Telangana"
    assert places.current_states("Andhra Pradesh", "Warangal", 2005, moves) == "Telangana"
