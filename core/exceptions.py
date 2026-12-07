"""Custom exception hierarchy for the actuarial engine."""


class ActuarialError(Exception):
    """Base exception for the actuarial engine."""


class DataValidationError(ActuarialError):
    """Raised when input data violates business or schema rules."""


class DataLoadError(ActuarialError):
    """Raised when source data cannot be loaded."""
