from dataclasses import dataclass

@dataclass
class Template:
    id: int
    sekousha_id: int
    file_name: str
    keiyaku_flag: int
    type: str