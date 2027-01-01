from enum import StrEnum
from dataclasses import dataclass
from typing import List
from shared_data_classes import Element

class IssueType(StrEnum):
    DUPLICATE_ID = "duplicate id"

class Issue:
    def __init__(self, issue_type: IssueType, 
                 section_label: str,
                 source_elements: List[Element] = None, 
                 target_elements: List[Element] = None):
        
        if not source_elements and not target_elements:
            raise ValueError("❌ source_elements and target_elements are both None")
        
        self.issue_type = issue_type
        self.source_elements: List[Element] = source_elements
        self.target_elements: List[Element] = target_elements
        self.section_label: str = section_label

