from fastapi import status

code_status_map = {
    503: status.HTTP_503_SERVICE_UNAVAILABLE,
    504: status.HTTP_504_GATEWAY_TIMEOUT,
    404: status.HTTP_404_NOT_FOUND,
    502: status.HTTP_502_BAD_GATEWAY,
}

class UpstreamEmailError(Exception):
    def __init__(self, message: str, status_code: int):
        self.message = message
        self.status_code = status_code
