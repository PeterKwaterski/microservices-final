class UpstreamSQLError(Exception):
    def __init__(self, message: str, status_code: int):
        self.message = message
        self.status_code = status_code


class UpstreamLlmError(Exception):
    def __init__(self, message: str, status_code: int):
        self.message = message
        self.status_code = status_code
