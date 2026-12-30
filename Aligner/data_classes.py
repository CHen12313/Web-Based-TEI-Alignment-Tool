from enum import StrEnum

from dataclasses import dataclass

class OPCode(StrEnum):
    SPLIT = "split"
    MERGE = "merge"

@dataclass
class FixCommand:
    opcode: OPCode
    first_element_id: str | None = None
    last_element_id: str | None = None
    last_source_id_before_split: str | None = None
    last_target_id_before_split: str | None = None

    def get_string(self, include_opcode: bool = False):
        if self.opcode == OPCode.MERGE:
            return f"{self.opcode if include_opcode else ''}({self.first_element_id}, {self.last_element_id})"
        elif self.opcode == OPCode.SPLIT:
            return f"{self.opcode if include_opcode else ''}({self.last_source_id_before_split}, {self.last_target_id_before_split})"
        else:
            return f"{self.opcode if include_opcode else ''}(first_element_id: {self.first_element_id}, last_element_id: {self.last_element_id}, \
                last_source_id_before_split: {self.last_source_id_before_split}, last_target_id_before_split: {self.last_target_id_before_split})"


class CommandOutcome(StrEnum):
    APPLIED = "applied"
    REJECTED = "rejected"
    ERROR = "error"
