from __future__ import annotations

from ecosim_common.config.interface_type import InterfaceType
from ecosim_common.simulation.simulator_interface_id import SimulatorInterfaceId
from ecosim_server.config.simulation_config import SimulationConfig

from ecosim.new.input_connections import Connection
from ecosim.new.loops import breaking_connections, loops_of
from ecosim.new.simulation_model_interface_id import SimulationModelInterfaceId
from ecosim.report_lines import and_joined


def loop_problems(simulation_config: SimulationConfig) -> list[str]:
    names = [client.simulator_name for client in simulation_config.clients]
    if len(set(names)) < len(names):
        # simulators that share a name would look like one, and the shared name is a problem of its own
        return []
    return [_problem_of(loop=loop) for loop in loops_of(connections=_connections_without_a_delay(simulation_config=simulation_config), delayed=[])]


def _problem_of(loop: list[Connection]) -> str:
    simulators = sorted({connection.input.model for connection in loop})
    connections = ", ".join(f"{connection.input} <- {connection.output}" for connection in loop)
    delays = and_joined(texts=[str(connection.input) for connection in breaking_connections(loop=loop)])
    return (
        f"{and_joined(texts=simulators)} form a loop, so each waits for an output of another and none can run: {connections}. "
        + f"Break the loop with a logical delay, for example for {delays}."
    )


def _connections_without_a_delay(simulation_config: SimulationConfig) -> tuple[Connection, ...]:
    return tuple(
        Connection(
            input=_interface_id_of(interface=interface.simulator_interface_id),
            output=_interface_id_of(interface=connected_to.simulator_interface_id),
            matched_by_name=False,
        )
        for client in simulation_config.clients
        for interface in client.interfaces
        if interface.type == InterfaceType.INPUT
        for connected_to in interface.connected_to
        if not connected_to.delay_path
    )


def _interface_id_of(interface: SimulatorInterfaceId) -> SimulationModelInterfaceId:
    return SimulationModelInterfaceId(model=interface.simulator_name, name=interface.model_interface_id.interface)
