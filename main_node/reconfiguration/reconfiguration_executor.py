from typing import Dict, List, Optional, Union

from reconfiguration.effector import Effector

class ReconfigurationExecutor():
    """Handle reconfiguration requests with the use of effectors"""

    def __init__(self):
        self.effectors = {}

        self.update_effectors()

    def update_effectors(self, do_cleanup: bool = True):
        """Load all effectors in the `effectors`dict. Key is the variability point and the value is the instance of the effector"""
        self.effectors = {}

        # Remove all unused instances
        if do_cleanup:
            Effector.cleanup()

        # Init the effectors dict
        for effector in Effector.get_all():
            vp = effector.vp
            if vp in self.effectors:
                self.effectors[vp].append(effector)
                continue

            self.effectors[vp] = [effector]

    def change(self, variability_point: str, new_description: Union[List[Dict], Dict], full_description: Dict, identifiers: Optional[List]):
        """Change the component for the given variability point according to the ``new_description``"""
        if variability_point not in self.effectors:
            raise KeyError("No effector for the variability point " + variability_point + " found!")

        for e in self.effectors[variability_point]:
            if self._identifiers_match(e, identifiers):
                e.change(full_description if e.full_description else new_description)

    def has_effector(self, variability_point: str, identifiers: Optional[List]) -> bool:
        """Return True if an effector of the variability point matches the identifiers (none given: any effector of it).
        Reads the registry of the effectors (`Effector.get_all()`)."""
        return any(self._identifiers_match(e, identifiers) for e in Effector.get_all() if e.vp == variability_point)

    @staticmethod
    def _identifiers_match(effector: Effector, identifiers: Optional[List]) -> bool:
        """Allow all effectors if no identifiers are specified. Otherwise the identifiers of the effector must be the same"""
        if identifiers is None or len(identifiers) == 0:
            return True

        return len(effector.identifiers) != 0 and set(effector.identifiers) == set(identifiers)
