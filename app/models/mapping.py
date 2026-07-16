from dataclasses import dataclass
from typing import Optional

@dataclass
class Mapping:
    id: int
    sheet_id: int
    sheet_name: str
    cell: str
    json_key_id: int | None
    json_key: str | None
    description: str | None
    cell_array: str | None = None
    kotei_koumoku: str | None = None
    array_index: int | None = None
    array_source: str | None = None