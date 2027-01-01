from data_classes import IssueType, Issue
from in_file_scanner_module_abc import InFileScannerModule

from bs4 import BeautifulSoup, Tag
from shared_data_classes import DocumentSide, Element

from typing import List, Dict, Tuple

class DuplicateNumberScanner(InFileScannerModule):
    #default list will be overridden by custom inputs
    def __init__(self, ignored_tags: set[str] = {"pb", "lb", "mls"}):
        self.ignored_tags: set[str] = ignored_tags

    def scan(self, document_tree: BeautifulSoup, document_side: DocumentSide) -> List[Issue]:
        list_of_tags: List[Tag] = document_tree.find_all(recursive=True)
        tag_number_lookup: Dict[tuple[int, str, str], list[Tag]] = {}
        tag_order_index_lookup: Dict[int, int] = {}
        
        #BS4 Tags need to be wrapped in id() 
        # because otherwise two tags of the same content gets the same hash, this keeps them unique
                    
        for i, tag in enumerate(list_of_tags):
            tag_order_index_lookup[id(tag)] = i
            if not tag.has_attr("n") or tag.name in self.ignored_tags:
                continue

            key: Tuple[int, str, str] = (id(tag.parent), tag.name , tag.get("n"))
            tag_number_lookup.setdefault(key, []).append(tag)

        issue_list: List[Issue] = []
        for key, value in tag_number_lookup.items():
            if len(value) > 1:
                elements_list = self._make_elements_list(value, tag_order_index_lookup)
                issue_list.append(Issue(IssueType.DUPLICATE_NUMBER,
                                        source_elements = elements_list if document_side == DocumentSide.SOURCE else None,
                                        target_elements = elements_list if document_side == DocumentSide.TARGET else None))

        return issue_list
    def _make_elements_list(self, tags_list: List[Tag], tag_order_index_lookup: Dict[int, int]) -> List[Element]:
        out_list: List[Element] = []
        for tag in tags_list:
            out_list.append(Element(tag, tag_order_index_lookup[id(tag)]))

        return out_list