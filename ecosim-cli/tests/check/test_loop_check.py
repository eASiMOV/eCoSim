from pathlib import Path
from typing import Any

import pytest
from ecosim_test_common.test_data.building_simulation import skip_unless_fmpy_loads_the_building_fmus, write_building_simulation

from tests.simulation_changes import add_room_simulator, change_json_file, check_of, interface_named, rename_simulator

pytestmark = skip_unless_fmpy_loads_the_building_fmus()

HOUSE_INDEX = "0"
ROOM_INDEX = "3"


@pytest.fixture
def simulation(tmp_path: Path) -> Path:
    """Returns a simulation in which the house and the room need each other's outputs."""
    simulation = write_building_simulation(directory=tmp_path / "building")
    add_room_simulator(simulation=simulation)
    change_json_file(file=simulation / "server" / "simulation.json", change=_connect_the_house_and_the_room)
    return simulation


def _connect_the_house_and_the_room(config: dict[str, Any]) -> None:
    house, room = config["simulators"][int(HOUSE_INDEX)], config["simulators"][int(ROOM_INDEX)]
    interface_named(simulator=house, name="weatherBus_TDryBul").update(connected_to=[{"simulator": ROOM_INDEX, "interface": "temperature"}])
    interface_named(simulator=room, name="heating_power").update(connected_to=[{"simulator": HOUSE_INDEX, "interface": "T_indoor"}])


def _delay_the_input_of_the_room(config: dict[str, Any]) -> None:
    connection = {
        "source_simulator_name": "house",
        "source_interface_name": "T_indoor",
        "destination_simulator_name": "room",
        "destination_interface_name": "heating_power",
        "start_value": 0.0,
    }
    config["logical_delays"].append({"delay": 1, "output_connections": [connection]})
    [connected_to] = interface_named(simulator=config["simulators"][int(ROOM_INDEX)], name="heating_power")["connected_to"]
    connected_to["delay_path"] = [str(len(config["logical_delays"]))]


def test_simulators_that_need_each_others_outputs_are_a_problem_with_the_delay_that_breaks_the_loop(simulation: Path) -> None:
    assert check_of(simulation).findings.problems == [
        f"{simulation / 'server' / 'simulation.json'}: house and room form a loop, so each waits for an output of another and none can run: "
        + "house.weatherBus_TDryBul <- room.temperature, room.heating_power <- house.T_indoor. "
        + "Break the loop with a logical delay, for example for room.heating_power.",
    ]


def test_a_logical_delay_breaks_the_loop(simulation: Path) -> None:
    change_json_file(file=simulation / "server" / "simulation.json", change=_delay_the_input_of_the_room)

    assert check_of(simulation).findings.problems == []


def test_simulators_with_the_same_name_are_not_taken_for_a_loop(simulation: Path) -> None:
    rename_simulator(simulation=simulation, name="occupancy", new_name="house")

    [problem] = check_of(simulation).findings.problems

    assert "2 simulators have the name 'house'" in problem
