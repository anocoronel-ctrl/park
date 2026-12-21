"""Reglas compartidas para espacios y reservas de parqueaderos."""

RESERVED = "reserved"
INSIDE = "inside"
COMPLETED = "completed"
CANCELLED = "cancelled"


def reservations_for_parking(reservations, parking_name):
    return [
        reservation
        for reservation in reservations
        if reservation["parking"] == parking_name
        and reservation["status"] != CANCELLED
    ]


def occupied_spot_states(reservations, parking, exclude_reservation_id=None):
    capacity = max(0, parking["capacity"])
    committed_spaces = max(0, min(capacity, capacity - parking["available"]))
    parking_reservations = reservations_for_parking(reservations, parking["name"])
    excluded = next(
        (
            reservation
            for reservation in parking_reservations
            if reservation["id"] == exclude_reservation_id
            and reservation["status"] in (RESERVED, INSIDE)
        ),
        None,
    )
    if excluded:
        committed_spaces = max(0, committed_spaces - 1)
    valid_spots = {f"A-{number:02d}" for number in range(1, capacity + 1)}
    states = {
        reservation["spot_id"]: reservation["status"]
        for reservation in parking_reservations
        if reservation["id"] != exclude_reservation_id
        and reservation["status"] in (RESERVED, INSIDE)
        and reservation["spot_id"] in valid_spots
    }
    for spot_id in sorted(valid_spots):
        if len(states) >= committed_spaces:
            break
        states.setdefault(spot_id, "manual")
    return states


def find_free_spot_id(reservations, parking, exclude_reservation_id=None):
    occupied = occupied_spot_states(
        reservations,
        parking,
        exclude_reservation_id=exclude_reservation_id,
    )
    return next(
        (
            f"A-{number:02d}"
            for number in range(1, parking["capacity"] + 1)
            if f"A-{number:02d}" not in occupied
        ),
        None,
    )
