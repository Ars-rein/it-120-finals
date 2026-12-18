class ServiceError(Exception):
    """A problem the user can read and act on."""


class NotFound(ServiceError):
    pass


class NotAllowed(ServiceError):
    pass
