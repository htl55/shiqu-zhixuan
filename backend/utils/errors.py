"""业务异常：携带业务码与 HTTP 状态码，由全局异常处理器统一输出 JSON。"""


class ApiError(Exception):
    def __init__(self, message: str, code: int = 40001, http_status: int = 400, data=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status
        self.data = data
