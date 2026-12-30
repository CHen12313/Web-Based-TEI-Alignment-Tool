from typing import List
from shared_data_classes import AlignedPair, Element, DocumentSide
from data_classes import FixCommand, OPCode, CommandOutcome
import logging


logger = logging.getLogger(__name__)

class SuggestedFixApplier:
    def __init__(self, list_of_pairs: List[AlignedPair]):
        self.list_of_pairs = list_of_pairs
        self.element_pair_index_lookup: dict[str, int] = {}
        self.applied_command_count = 0
        self.rejected_command_count = 0
        self.errored_command_count = 0
        self._build_or_update_lookup()
            
    def apply_fix(self, command: FixCommand) -> CommandOutcome:
        try:
            if command.opcode == OPCode.SPLIT:
                output = self._do_split(command.last_source_id_before_split, command.last_target_id_before_split)
                if output == CommandOutcome.APPLIED: self.applied_command_count += 1 
                elif output == CommandOutcome.REJECTED: self.rejected_command_count += 1
                return output
                
            elif command.opcode == OPCode.MERGE:
                output = self._do_merge(command.first_element_id, command.last_element_id)
                if output == CommandOutcome.APPLIED: self.applied_command_count += 1
                elif output == CommandOutcome.REJECTED: self.rejected_command_count += 1
                return output

            else: 
                logger.warning(f"⚠️ Unrecognized opcode: {command.opcode}")
                self.rejected_command_count += 1
                return CommandOutcome.REJECTED
        except KeyError:
            logger.exception(f"❌ Invalid operand: {command.get_string(False)}")
            self.errored_command_count += 1
            return CommandOutcome.ERROR
        except ValueError:
            logger.exception(f"❌ Value Error in command: {command.get_string()}")
            self.errored_command_count += 1
            return CommandOutcome.ERROR
        except Exception:
            self.errored_command_count += 1
            logger.exception(f"❌ Unexpected exception in command: {command.get_string(True)}")
            return CommandOutcome.ERROR

    def _do_split(self, last_source_id_before_split: str | None, last_target_id_before_split: str | None) -> CommandOutcome:
        if last_target_id_before_split is None and last_source_id_before_split is None:
            raise ValueError("❌ No operands are supplied")

        if (last_source_id_before_split is not None and last_source_id_before_split[0] != DocumentSide.SOURCE) or \
            (last_target_id_before_split is not None and last_target_id_before_split[0] != DocumentSide.TARGET):
                raise ValueError(f"Split operands are on the wrong side: ({last_source_id_before_split}, {last_target_id_before_split})")

        #for null id on one side, it means to make an orphan pair with everything the last id before split only
        # example: [S1 | T1, T2] Split(null, T1) -> [null|T1] [S1|T2]
        lookup_key = last_source_id_before_split if last_source_id_before_split is not None else last_target_id_before_split
        source_pair = self.list_of_pairs[self.element_pair_index_lookup[lookup_key]] #gives [S1 | T1, T2]
        lookup_key = last_target_id_before_split if last_target_id_before_split is not None else last_source_id_before_split
        target_pair = self.list_of_pairs[self.element_pair_index_lookup[lookup_key]] #gives [S1 | T1, T2]

        if source_pair is not target_pair:
            #if the 2 operands are in different AlignedPair objects, we cannot do it deterministically while keeping the ordering.
            #example: pair1 = ([s1, s2 | s3, s4][t1, t2, t3, t4]) pair2 = ([s5, s6, s7, s8][t5, t6 | t7, t8]), | means split
            #we get pair1 = ([s1, s2][t1,t2,t3, t4]) pair2 = ([s5, s6, s7, s8][t5, t6]) new_pair = ([s3, s4][t7, t8])
            #but then we can't put them back into list_of_pairs, we either get:
            # [s1, s2 | s3, s4 | s5, s6, s7, s8] [t1, t2, t3, t4 | t7, t8 | t5, t6] where the target elements doesn't line up
            #or we get: [s1, s2 | s5, s6, s7, s8 | s3, s4] [t1, t2, t3, t4 | t5, t6 | t7, t8] where the target doesn't lineup
            logger.warning(f"⚠️ Split operands are in different pairs: ({last_source_id_before_split}, {last_target_id_before_split})")
            return CommandOutcome.REJECTED

        #-1 for the null side, so that _split_elements moves the whole side to the second pair
        source_element_index = -1 if last_source_id_before_split is None else \
                                self._find_element_index_in_pair_linear(source_pair, last_source_id_before_split) #index -1
        target_element_index = -1 if last_target_id_before_split is None else \
                                self._find_element_index_in_pair_linear(target_pair, last_target_id_before_split) #index 0

        #and because the second pair can have an empty side, just not both
        if source_element_index == len(source_pair.source_elements) - 1 and target_element_index == len(target_pair.target_elements) - 1:
            logger.warning(f"⚠️ Split would leave the second pair empty: ({last_source_id_before_split}, {last_target_id_before_split})")
            return CommandOutcome.REJECTED

        left_source_segment, right_source_segment = self._split_elements(source_pair.source_elements, source_element_index)
        left_target_segment, right_target_segment = self._split_elements(target_pair.target_elements, target_element_index)

        left_pair = AlignedPair(left_source_segment, left_target_segment, source_pair.section_label)
        right_pair = AlignedPair(right_source_segment, right_target_segment, source_pair.section_label)
        pair_index = self.element_pair_index_lookup[lookup_key] #both operands are in the same pair here, so either key works
        self.list_of_pairs[pair_index : pair_index + 1] = [left_pair, right_pair]
        self._build_or_update_lookup()
        return CommandOutcome.APPLIED

    @staticmethod
    def _split_elements(elements: List[Element], last_index: int) -> tuple[List[Element], List[Element]]:
        """splits `elements` into everything up to and including `last_index`, and the rest"""
        return elements[:last_index + 1], elements[last_index + 1:]

    def _find_element_index_in_pair_linear(self, pair: AlignedPair, element_id: str) -> int:
        list_to_loop: List[Element] = pair.source_elements if element_id[0] == "S" else pair.target_elements

        for i, element in enumerate(list_to_loop):
            if str(element.order_index) == element_id[1:]:
                return i

        return -1

    def _do_merge(self, first_element_id: str, last_element_id: str) -> CommandOutcome:
        """merges all the elements from `first_element_id` to `last_element_id` into one pair"""
        first_element_pair_index = self.element_pair_index_lookup[first_element_id]
        last_element_pair_index = self.element_pair_index_lookup[last_element_id]

        if first_element_pair_index > last_element_pair_index:
            logger.warning(f"⚠️ Merge operands are reversed: ({first_element_id}, {last_element_id})")
            return CommandOutcome.REJECTED

        pairs_list_segment: List[AlignedPair] = self.list_of_pairs[first_element_pair_index : last_element_pair_index + 1]
        
        merged_pair = AlignedPair([], [])
        for pair in pairs_list_segment:
            merged_pair.source_elements += pair.source_elements
            merged_pair.target_elements += pair.target_elements

            merged_pair.section_label = pair.section_label if merged_pair.section_label is None else merged_pair.section_label

        self.list_of_pairs[first_element_pair_index : last_element_pair_index + 1] = [merged_pair]
        self._build_or_update_lookup() #rebuilding it is more computationally expensive than patching it, I do this to make the code simpler
        #at this scale the command should still run reasonably fast at O(N + n) where N is the number of pairs in self.list_of_pairs,
                                                                                    # and n is total amount of elements
        return CommandOutcome.APPLIED

    def _build_or_update_lookup(self) -> None:
        for index, pair in enumerate(self.list_of_pairs):
            for element in pair.source_elements:
                element_id = element.serialize(DocumentSide.SOURCE).get("id")
                self.element_pair_index_lookup[element_id] = index
            
            for element in pair.target_elements:
                element_id = element.serialize(DocumentSide.TARGET).get("id")
                self.element_pair_index_lookup[element_id] = index