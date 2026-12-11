import pytest

from core_entities.experiment import Experiment
from configuration_selection.configuration_selection import ConfigurationSelection

from reconfiguration.reconfiguration_module import ReconfigurationModule
from reconfiguration.effector import Effector


@pytest.fixture(scope='function')
def make_reconf_module(get_experiment):
    """
    A function that builds the reconfiguration module of a test case and the ConfigurationSelection whose components it
    changes, and returns both. The fixture holds every ConfigurationSelection it built until the test ends, so that their
    effectors stay registered.
    """
    configuration_selections = []

    def _make_reconf_module(experiment_num: int = 0):
        Effector.clear_all()

        experiment_description, search_space = get_experiment(experiment_num)
        experiment = Experiment(experiment_description, search_space)
        cs = ConfigurationSelection(experiment)
        configuration_selections.append(cs)
        return ReconfigurationModule(experiment), cs

    yield _make_reconf_module


@pytest.fixture(scope='function')
def reconfiguration_of_test_case_0(make_reconf_module):
    """The reconfiguration module of test case 0 and its ConfigurationSelection, built by one call"""
    return make_reconf_module(0)


@pytest.fixture(scope='function')
def reconf_module(reconfiguration_of_test_case_0):
    return reconfiguration_of_test_case_0[0]


@pytest.fixture(scope='function')
def cs(reconfiguration_of_test_case_0):
    return reconfiguration_of_test_case_0[1]
