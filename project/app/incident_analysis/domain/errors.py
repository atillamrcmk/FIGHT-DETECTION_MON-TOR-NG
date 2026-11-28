class IncidentError(Exception):
    """Operatöre gösterilebilecek, yutulan bir hata değildir."""


class TrackerUnavailable(IncidentError):
    pass


class ModelMissing(IncidentError):
    pass


class SyncNotConfirmed(IncidentError):
    pass


class IntegrityMismatch(IncidentError):
    pass
