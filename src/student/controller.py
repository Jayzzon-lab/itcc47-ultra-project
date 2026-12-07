
"""TODO: select one public action from each immutable world observation."""

from src.api import WorldAction, WorldSnapshot, WorldActionType, Position
from collections import deque  # type: ignore


class AgentController:

    def __init__(self) -> None:
        pass

    def choose_action(self, state: WorldSnapshot, agent_id: str) -> WorldAction:

        # CURRENT POSITION
        current_position = state.agent_position
        exit_position = state.exit_position

        # PATROL ENEMY CODE
        patrol_positions_now = set()
        patrol_positions_next = set()

        for patrol in state.level.patrols:
            for enemy in state.enemy_observations:
                if enemy.enemy_id == patrol.enemy_id and enemy.phase is not None:

                    if enemy.position is not None:
                        patrol_positions_now.add(enemy.position)

                    next_phase = (enemy.phase + 1) % patrol.period
                    patrol_positions_next.add(patrol.positions[next_phase])

        patrol_blocked_positions = patrol_positions_now | patrol_positions_next

        # ARTIFACT PICKUP CODE
        for artifact in state.level.artifacts:
            if artifact.position == current_position and artifact.artifact_id not in state.collected_artifact_ids:
                if WorldActionType.COLLECT in state.allowed_actions:
                    return WorldAction(WorldActionType.COLLECT, target_id=artifact.artifact_id)

        # EXIT CODE
        if current_position == exit_position:
            return WorldAction(WorldActionType.EXIT)

        # BFS INITIALIZATION
        queue = deque([current_position])
        visited = {current_position}

        came_from = {
            current_position: None,
        }

        # STATIC ENEMY DETECTION
        static_enemy_positions = {}

        for enemy in state.enemy_observations:
            if enemy.phase is None and enemy.position is not None:
                static_enemy_positions[enemy.position] = enemy.enemy_id

        encountered_static_enemies = []

        # BFS QUEUE AND MOVEMENT SYSTEM
        while queue:
            current = queue.popleft()

            if current == exit_position:
                break

            # SOUTH NEIGHBOR CHECK
            south_neighbor = Position(current.row + 1, current.column)

            if south_neighbor in static_enemy_positions and south_neighbor not in encountered_static_enemies:
                encountered_static_enemies.append(south_neighbor)

            if (state.is_traversable(south_neighbor) or south_neighbor in static_enemy_positions) and south_neighbor not in visited and south_neighbor not in patrol_blocked_positions:
                visited.add(south_neighbor)
                queue.append(south_neighbor)
                came_from[south_neighbor] = current

            # NORTH NEIGHBOR CHECK
            north_neighbor = Position(current.row - 1, current.column)

            if north_neighbor in static_enemy_positions and north_neighbor not in encountered_static_enemies:
                encountered_static_enemies.append(north_neighbor)

            if (state.is_traversable(north_neighbor) or north_neighbor in static_enemy_positions) and north_neighbor not in visited and north_neighbor not in patrol_blocked_positions:
                visited.add(north_neighbor)
                queue.append(north_neighbor)
                came_from[north_neighbor] = current

            # EAST NEIGHBOR CHECK
            east_neighbor = Position(current.row, current.column + 1)

            if east_neighbor in static_enemy_positions and east_neighbor not in encountered_static_enemies:
                encountered_static_enemies.append(east_neighbor)

            if (state.is_traversable(east_neighbor) or east_neighbor in static_enemy_positions) and east_neighbor not in visited and east_neighbor not in patrol_blocked_positions:
                visited.add(east_neighbor)
                queue.append(east_neighbor)
                came_from[east_neighbor] = current

            # WEST NEIGHBOR CHECK
            west_neighbor = Position(current.row, current.column - 1)

            if west_neighbor in static_enemy_positions and west_neighbor not in encountered_static_enemies:
                encountered_static_enemies.append(west_neighbor)

            if (state.is_traversable(west_neighbor) or west_neighbor in static_enemy_positions) and west_neighbor not in visited and west_neighbor not in patrol_blocked_positions:
                visited.add(west_neighbor)
                queue.append(west_neighbor)
                came_from[west_neighbor] = current

        # PATH RECONSTRUCTION
        if exit_position in came_from:

            trace_back_path = exit_position
            path = []

            while trace_back_path != current_position:
                path.append(trace_back_path)
                trace_back_path = came_from[trace_back_path]

            path.append(current_position)
            path.reverse()

            next_position = path[1]

            # STATIC ENEMY ENGAGEMENT
            if next_position in static_enemy_positions:
                enemy_id = static_enemy_positions[next_position]

                if WorldActionType.ENGAGE in state.allowed_actions:
                    return WorldAction(WorldActionType.ENGAGE, target_id=enemy_id)

                elif WorldActionType.WAIT in state.allowed_actions:
                    return WorldAction(WorldActionType.WAIT)

            # MOVEMENT DECISIONS
            if next_position.row < current_position.row and WorldActionType.MOVE_NORTH in state.allowed_actions:
                return WorldAction(WorldActionType.MOVE_NORTH)

            elif next_position.row > current_position.row and WorldActionType.MOVE_SOUTH in state.allowed_actions:
                return WorldAction(WorldActionType.MOVE_SOUTH)

            elif next_position.column < current_position.column and WorldActionType.MOVE_WEST in state.allowed_actions:
                return WorldAction(WorldActionType.MOVE_WEST)

            elif next_position.column > current_position.column and WorldActionType.MOVE_EAST in state.allowed_actions:
                return WorldAction(WorldActionType.MOVE_EAST)

            # WAIT IF MOVEMENT IS UNAVAILABLE
            elif WorldActionType.WAIT in state.allowed_actions:
                return WorldAction(WorldActionType.WAIT)

        # NO PATH FOUND
        else:
            if WorldActionType.WAIT in state.allowed_actions:
                return WorldAction(WorldActionType.WAIT)
