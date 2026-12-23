"""Portable string enums shared across ORM models and schemas."""

from enum import StrEnum


class HabitPillar(StrEnum):
    """The five core wellness pillars supported by the habit tracker."""

    SLEEP = "sleep"
    SUNLIGHT = "sunlight"
    FOOD = "food"
    SKIN = "skin"
    MOVEMENT = "movement"


class TrackingType(StrEnum):
    """Supported daily tracking modes for habits."""

    BOOLEAN = "boolean"
    COUNTER = "counter"
    TIME = "time"
