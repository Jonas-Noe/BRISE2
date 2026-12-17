from copy import deepcopy
from random import shuffle
from typing import Dict, List

from core_entities.configuration import Configuration
from transfer_learning.multi_task_learning.multi_task_learning_abs import MultiTaskLearning
from transfer_learning.multi_task_learning.mtl_decorator import MultiTaskLearningDecorator


class FixedDecorator(MultiTaskLearningDecorator):
    def __init__(self, experiment_description: Dict, experiment_id, base_mtl: MultiTaskLearning):
        super().__init__(experiment_description, experiment_id, base_mtl)
        self.config_amount = self.experiment_description["TransferLearning"]["MultiTaskLearning"]["Filters"][
                    "Fixed"].get("ConfigAmount", -1)

    def _filter_configurations(self, configurations: List[Configuration]) -> List[Configuration]:
        """
        Ensures the amount of transfered configs is as expected and allows all potential configs.
        :return: shuffled list of configurations.
        """
        if len(configurations) < self.config_amount or self.config_amount == -1:
            return []
        
        return deepcopy(configurations)[:self.config_amount]
