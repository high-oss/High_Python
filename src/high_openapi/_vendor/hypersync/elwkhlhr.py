from .hsenums import SessionStatus

class XgCFpmtd:
    def __init__(self):
        self._mBkmicTQ = -1
        self._OWyvYlvG = SessionStatus.DEFAULT
        self._HxKNCCGf = -1
        self._FHFuLwaT = 0

    def req_id(self, req_id=None):
        if req_id is not None:
            self._HxKNCCGf = req_id
        return self._HxKNCCGf

    def get_and_increment_req_id(self):
        val = self._HxKNCCGf
        self._HxKNCCGf += 1
        return val

    def increment_and_get_req_id(self):
        self._HxKNCCGf += 1
        return self._HxKNCCGf

    def session_id(self, session_id=None):
        if session_id is not None:
            self._mBkmicTQ = session_id
        return self._mBkmicTQ

    def ack_count(self, ack_count=None):
        if ack_count is not None:
            self._FHFuLwaT = ack_count
        return self._FHFuLwaT

    def session_status(self, status=None):
        if status is not None:
            self._OWyvYlvG = status
        return self._OWyvYlvG
