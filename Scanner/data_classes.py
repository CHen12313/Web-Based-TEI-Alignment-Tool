from enum import StrEnum
from dataclasses import dataclass
from typing import List
from shared_data_classes import Element

class IssueType(StrEnum):
    DUPLICATE_ID = "duplicate_id"
    DUPLICATE_NUMBER = "duplicate_number"

class Issue:
    def __init__(self, issue_type: IssueType, 
                 section_label: str | None = None,
                 source_elements: List[Element] = None, 
                 target_elements: List[Element] = None):
        
        if not source_elements and not target_elements:
            raise ValueError("❌ source_elements and target_elements are both empty")
        
        self.issue_type = issue_type
        self.source_elements: List[Element] = source_elements if source_elements is not None else []
        self.target_elements: List[Element] = target_elements if target_elements is not None else []
        self.section_label: str = section_label

