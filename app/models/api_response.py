from dataclasses import dataclass
from typing import Any


@dataclass
class ApiResponse:

    success: bool

    type: str

    query: str

    response: Any