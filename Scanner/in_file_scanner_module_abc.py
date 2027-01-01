from abc import ABC, abstractmethod
from typing import List

from bs4 import BeautifulSoup

from data_classes import Issue
from shared_data_classes import DocumentSide


class InFileScannerModule(ABC):
    """Base class for every scanner that finds issues inside a single file, without needing the aligned pairs.

    Each subclass looks for one kind of issue, e.g. section `<div>`s with a missing or duplicate `n`.
    Settings (e.g. which tags to check) belong in the subclass `__init__`, not in `scan`, so that
    `scan` has one signature that all subclasses share.
    """

    @abstractmethod
    def scan(self, document_tree: BeautifulSoup, document_side: DocumentSide) -> List[Issue]:
        """Scan one parsed file and return the issues found, in document order.

        Takes the whole tree because each scanner picks the tags it needs. Returns an empty list
        when nothing is wrong. Must not modify the tree, since the other scanners share it.
        """
        ...