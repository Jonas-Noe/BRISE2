import os
import json
import requests
import hashlib
import shutil
import argparse

from copy import deepcopy
from time import sleep

from tools.initial_config import load_experiment_setup
from tools.mongo_dao import MongoDB

import benchmark_comp as bc

class Runner:

    def __init__(self, args):
        self._base_experiment_description = None
        self._base_search_space = None

        self.counter = 0 # Mocked
        self.error_count = 0
        self.distinct_experiements = 0

        self.args = args
        self.web_hook = os.environ.get("WEB_HOOK", args.webhook)

        self.database = MongoDB(
            os.getenv("BRISE_DATABASE_HOST"),
            int(os.getenv("BRISE_DATABASE_PORT")),
            os.getenv("BRISE_DATABASE_NAME"),
            os.getenv("BRISE_DATABASE_USER"),
            os.getenv("BRISE_DATABASE_PASS")
        )

    @property
    def base_experiment_description(self):
        return deepcopy(self._base_experiment_description)

    @base_experiment_description.setter
    def base_experiment_description(self, description):
        if not self._base_experiment_description:
            self._base_experiment_description = deepcopy(description)
        else:
            print("Unable to update Experiment Description: Read-only property.")

    def send_msg(self, msg, title="Benchmark Update", type="default"):
        """Implement your callback here!"""
        if self.args.disable_msgs or self.web_hook is None:
            return

        data = {
            "username" : "BRISE Webhook",
            "embeds": [
                {
                    "description" : msg,
                    "title" : title
                }
            ]
        }

        if type == "success":
            data["embeds"][0]["color"] = 5763719
        elif type == "error":
            data["embeds"][0]["color"] = 15548997

        try:
            requests.post(self.web_hook, json=data)
        except Exception:
            pass

    def send_files(self, file_list:list, msg=""):
        if self.args.disable_files or self.web_hook is None:
            return

        # Split file message
        if len(file_list) > 10:
            self.send_files(file_list[9:])
            file_list = file_list[:9]

        files = {}
        for index, (filepath, filename) in enumerate(file_list):
            f = open(filepath, "rb")
            files["files[" + str(index) + "]"] = (filename, f, "text/plain")

        if len(files) == 0:
            return

        payload = {
            "payload_json": '{"content": "' + msg + '", "username": "BRISE Webhook"}'
        }

        try:
            requests.post(self.web_hook, data=payload, files=files)
        except Exception:
            pass

        for _, f, _ in files.values():
            f.close()

    def execute_experiment(self, description, number_of_repetitions=1, name=None, clear_db=True, store_for_transfer=True, disable_monitoring=False):
        # Write to file
        with open("temp_exp.json", "w", encoding="utf-8") as file:
            file.write(json.dumps(description))

        self.distinct_experiements += 1

        for r in range(number_of_repetitions):
            code = os.system("python3.12 main.py temp_exp.json"\
                             + (" -dts" if not store_for_transfer else "")\
                             + (" -dm" if disable_monitoring else ""))
            print("Experiment finished with code", code)
            if code != 0:
                self.error_count += 1

                self.send_msg("Ein Experiment ist fehlgeschlagen!", title="Benchmark fehlgeschlagen!", type="error")
                os.remove("temp_exp.json")
                exit()

            # Send result
            ed_id = hashlib.sha1(json.dumps(description, sort_keys=True).encode("utf-8")).hexdigest()
            filename = f"exp_{description['Context']['TaskConfiguration']['TaskName']}_{ed_id}.yaml"

            # Send files
            rep = "_" + str(r)
            file_list = []

            if self.args.send_desc:
                file_list.append(("temp_exp.json", "description_" + name + rep + ".json"))

            file_list.append((
                "./Results/" + filename,
                filename if name is None else name + rep + ".yaml"))
            
            self.send_files(file_list)

            # Copy to provided name
            if name is not None:
                shutil.copyfile("./Results/" + filename,
                                "./Results/" + name + rep + ".yaml")

            if self.args.request_next:
                k = input("Press c to cancel the benchmark, press ANY other key to start next experiement...")
                if k == "c":
                    print("Cancel benchmark...")
                    self._exp_clean_up()
                    exit()

        self._exp_clean_up(clear_db)

    def _exp_clean_up(self, clear_db=True):
        print("Clean up")
        os.remove("temp_exp.json")

        # To avoid crashes when too many configurations are stored
        if clear_db:
            print("Cleanup database...")
            self.database.cleanup_database()

    def clear_results(self):
        for file in os.listdir("./Results"):
            if os.path.isfile("./Results/" + file):
                os.remove("./Results/" + file)

        print("Removed all previous results")

    def show_results(self):
        print("Ran experiments:", self.distinct_experiements)
        print("Errors:", self.error_count)

    def dynamic_reconf_stresstest(self):
        """Test that no crashes or failures happen due to the reconfiguration"""

        reconf_sampling_and_candidate = {
                "Reconfiguration": {
                    "AfterXConfigurations_0": {
                        "amount": 5,
                        "performAmount": 1,
                        "vp": "SamplingStrategy",
                        "description": {"Sobol": {"Seed": 1, "Type": "sobol"}}
                    },
                    "AfterXConfigurations_1": {
                        "amount": 10,
                        "performAmount": 1,
                        "vp": "CandidateSelector",
                        "description": {"RandomMultiPointProposal": {"NumberOfPoints": 1, "Type": "random_multi_point"}}
                    }
                }
            }

        reconf_stop_condition = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 5,
                    "performAmount": 1,
                    "vp": "StopCondition",
                    "description": {"Instance": {
                        "TimeBasedSC": {
                            "Parameters": {
                                    "MaxRunTime": 10,
                                    "TimeUnit": "seconds"
                                },
                                "Type": "time_based",
                                "Name": "t"
                            }
                        },
                        "StopConditionTriggerLogic": {
                            "Expression": "t",
                            "InspectionParameters": {
                                "RepetitionPeriod": 1,
                                "TimeUnit": "seconds"
                            }
                        }
                    }
                }
            }
        }

        reconf_optimizer = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 5,
                    "performAmount": 1,
                    "vp": "Optimizer",
                    "description": {"Instance": { "RandomSearch": {
                        "SamplingSize": 96,
                        "MultiObjective": False,
                        "Type": "random_search"
                    }}}
                }
            }
        }

        reconf_validator = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 5,
                    "performAmount": 1,
                    "vp": "Validator",
                    "description": {
                        "ExternalValidator": {
                            "QualityValidator": {
                                "Split": {
                                    "HoldOut": {
                                        "TrainingSet": 0.6
                                    }
                                },
                                "QualityThreshold": 0.3,
                                "Type": "quality_validator"
                            }
                        }
                    }
                }
            }
        }

        reconf_surrogate = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 5,
                    "performAmount": 1,
                    "vp": "Surrogate",
                    "description":{
                        "Instance": {
                            "LinearRegression": {
                                "MultiObjective": False,
                                "Type": "sklearn_model_wrapper",
                                "Class": "sklearn.linear_model.LinearRegression"
                            }
                        }
                    }
                }
            }
        }

        reconf_rep_manager = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 5,
                    "performAmount": 1,
                    "vp": "RepetitionManager",
                    "description":{
                        "MaxFailedTasksPerConfiguration": 2,
                        "Instance": {
                            "QuantityBased": {
                                "MaxTasksPerConfiguration": 2,
                                "Type": "quantity_based"
                            }
                        }
                    }
                }
            }
        }

        reconf_transfer_learning = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 2,
                    "performAmount": 1,
                    "vp": "TransferLearning",
                    "description": {}
                }
            }
        }

        reconf_single_optimizer = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 2,
                    "performAmount": 1,
                    "vp": "Optimizer",
                    "identifiers": ["Model_1"],
                    "description": {
                        "Instance": {
                            "RandomSearch": {
                            "SamplingSize": 300,
                            "MultiObjective": True,
                            "Type": "random_search"
                            }
                        }
                    }
                }
            }
        }

        reconf_single_surrogate = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 2,
                    "performAmount": 1,
                    "vp": "Surrogate_0",
                    "identifiers": ["Model_1"],
                    "description": {
                        "Instance": {
                            "ModelMock": {
                                "MultiObjective": True,
                                "Type": "model_mock"
                            }
                        }
                    }
                }
            }
        }

        reconf_model = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 2,
                    "performAmount": 1,
                    "vp": "Model_0",
                    "description": {
                        "MultiObjectiveHandling": {
                                "SurrogateType": {
                                    "Scalar": {}
                                }
                            },
                            "Surrogate": {
                                "ValueTransformers": {
                                    "ValueScalarizator": {
                                        "WeightedSum": {
                                            "Weights": [1, 2],
                                            "Type": "weighted_sum"
                                        }
                                    }
                                },
                                "Instance": {
                                    "MultiArmedBandit": {
                                        "MultiObjective": False,
                                        "CType": "std",
                                        "CFloat": 1.0,
                                        "Parameters": {
                                            "c": "std"
                                        },
                                        "Type": "multi_armed_bandit"
                                    }
                                }
                            },
                            "Optimizer": {
                                "Instance": {
                                    "RandomSearch": {
                                        "SamplingSize": 500,
                                        "MultiObjective": True,
                                        "Type": "random_search"
                                    }
                                }
                            },
                            "Validator": {
                                "ExternalValidator": {
                                    "MockValidator": {
                                        "Type": "mock_validator"
                                    }
                                }
                            },
                            "CandidateSelector": {
                                "BestMultiPointProposal": {
                                    "NumberOfPoints": 1,
                                    "Type": "best_multi_point"
                                }
                            }
                    }
                }
            }
        }

        reconf_predictor = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 2,
                    "performAmount": 1,
                    "vp": "Predictor",
                    "description": {"WindowSize": 1,
                        "Model": {
                            "Surrogate": {
                                "ConfigurationTransformers": {
                                    "FloatTransformer": {
                                        "SklearnFloatMinMaxScaler": {
                                            "Type": "sklearn_float_transformer",
                                            "Class": "sklearn.MinMaxScaler"
                                        }
                                    }
                                },
                                "Instance": {
                                    "TreeParzenEstimator": {
                                        "MultiObjective": False,
                                        "Parameters": {
                                            "top_n_percent": 30,
                                            "random_fraction": 0.1,
                                            "bandwidth_factor": 3.0,
                                            "min_bandwidth": 0.001
                                        },
                                        "Type": "tree_parzen_estimator"
                                    }
                                }
                            },
                            "Optimizer": {
                                "ConfigurationTransformers": {
                                    "FloatTransformer": {
                                        "SklearnFloatMinMaxScaler": {
                                            "Type": "sklearn_float_transformer",
                                            "Class": "sklearn.MinMaxScaler"
                                        }
                                    }
                                },
                                "ValueTransformers": {
                                    "AcquisitionFunction": {
                                        "TPE_EI": {
                                            "Type": "tpe_ei"
                                        }
                                    }
                                },
                                "Instance": {
                                    "MOEA": {
                                        "Generations": 10,
                                        "PopulationSize": 100,
                                        "Algorithms": {
                                            "GACO": {
                                                "MultiObjective": False
                                            }
                                        },
                                        "Type": "moea"
                                    }
                                }
                            },
                            "Validator": {
                                "ExternalValidator": {
                                    "MockValidator": {
                                        "Type": "mock_validator"
                                    }
                                }
                            },
                            "CandidateSelector": {
                                "RandomMultiPointProposal": {
                                    "NumberOfPoints": 1,
                                    "Type": "random_multi_point"
                                }
                            }
                        }
                    }
                }
            }
        }

        one_min_stop = {"StopCondition": {
                "Instance": {
                    "TimeBasedSC": {
                        "Parameters": {
                            "MaxRunTime": 60,
                            "TimeUnit": "seconds"
                        },
                        "Type": "time_based",
                        "Name": "t"
                    }
                },
                "StopConditionTriggerLogic": {
                    "Expression": "t",
                    "InspectionParameters": {
                        "RepetitionPeriod": 1,
                        "TimeUnit": "seconds"
                    }
                }
            }
        }

        # Only run using docker!!

        # Change optimizer, validator, surrogate, etc. during experiment - Passed
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/tests/test_cases_product_configurations/test_case_dynamic.json")
        experiment_description = self.base_experiment_description
        
        for reconf_skeleton in [reconf_optimizer, reconf_validator, reconf_surrogate, reconf_rep_manager]:
            experiment_description.update(deepcopy(reconf_skeleton))
            self.execute_experiment(experiment_description, number_of_repetitions=1)
        
        # Change sampling strategy, candidate selector and stop condition during the experiment for all test cases - Passed
        for reconf_skeleton in [reconf_sampling_and_candidate, reconf_stop_condition]:
            for exp_num in [1, 5]:
                self._base_experiment_description, self._base_search_space = \
                    load_experiment_setup("./Resources/tests/test_cases_product_configurations/test_case_" + str(exp_num) + ".json")
                experiment_description = self.base_experiment_description
                experiment_description.update(deepcopy(reconf_skeleton))
                self.execute_experiment(experiment_description, number_of_repetitions=1)
        
        # Turn of transfer learning, and predictor - Passed
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/tests/test_cases_product_configurations/test_case_0.json")
        experiment_description = self.base_experiment_description
        experiment_description.update(deepcopy(one_min_stop))
        
        for reconf_skeleton in [reconf_transfer_learning, reconf_predictor]:
            experiment_description.update(deepcopy(reconf_skeleton))
            self.execute_experiment(experiment_description, number_of_repetitions=1)
        
        # Change single optimizer
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/tests/test_cases_product_configurations/test_case_8.json")
        experiment_description = self.base_experiment_description
        experiment_description.update(deepcopy(reconf_single_optimizer))
        experiment_description.update(deepcopy(one_min_stop))
        self.execute_experiment(experiment_description, number_of_repetitions=1)
        
        # Change entire model and single surrogate - Passed
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/tests/test_cases_product_configurations/test_case_8.json")
        experiment_description = self.base_experiment_description
        experiment_description.update(deepcopy(one_min_stop))

        for reconf_skeleton in [reconf_model, reconf_single_surrogate]:
            experiment_description.update(deepcopy(reconf_skeleton))
            self.execute_experiment(experiment_description, number_of_repetitions=1)

        return self.counter

    def dynamic_reconf_scaling_benchmark(self):
        """Benchmark the scaling of the dynamic reconfiguration"""

        config_amount = 100
        exp_rep_amount = 5
        scalings = [1, 10, 20, 40, 50, 60, 80, 100]

        reconf_sampling_strategy = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 1,
                    "performAmount": 1,
                    "vp": "SamplingStrategy",
                    "description": {"Sobol": {"Seed": 1, "Type": "sobol"}}
                }
            }
        }

        reconf_candidate = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 1,
                    "performAmount": 1,
                    "vp": "CandidateSelector",
                    "description": {"RandomMultiPointProposal": {"NumberOfPoints": 1, "Type": "random_multi_point"}}
                }
            }
        }

        reconf_single_surrogate = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 1,
                    "performAmount": 1,
                    "vp": "Surrogate_0",
                    "identifiers": ["Model_1"],
                    "description": {
                        "Instance": {
                            "ModelMock": {
                                "MultiObjective": True,
                                "Type": "model_mock"
                            }
                        }
                    }
                }
            }
        }

        reconf_model = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 1,
                    "performAmount": 1,
                    "vp": "Model",
                    "description": {
                        "Surrogate": {
                            "Instance": {
                                "GaussianProcessRegressor": {
                                    "MultiObjective": True,
                                    "Parameters": {
                                        "n_restarts_optimizer": 2
                                    },
                                    "Type": "sklearn_model_wrapper",
                                    "Class": "sklearn.gaussian_process.GaussianProcessRegressor"
                                }
                            }
                        },
                        "Optimizer": {
                            "Instance": {
                                "MOEA": {
                                    "Generations": 10,
                                    "PopulationSize": 100,
                                    "Algorithms": {
                                        "GACO": {
                                            "MultiObjective": {}
                                        }
                                    },
                                    "Type": "moea"
                                }
                            }
                        },
                        "Validator": {
                            "ExternalValidator": {
                                "QualityValidator": {
                                    "Split": {
                                        "HoldOut": {
                                            "TrainingSet": 0.7
                                        }
                                    },
                                    "QualityThreshold": 0.5,
                                    "Type": "quality_validator"
                                }
                            }
                        },
                        "CandidateSelector": {
                            "BestMultiPointProposal": {
                                "NumberOfPoints": 1,
                                "Type": "best_multi_point"
                            }
                        }
                    }
                }
            }
        }

        reconf_model_multi_surrogates = {
            "Reconfiguration": {
                "AfterXConfigurations": {
                    "amount": 1,
                    "performAmount": 1,
                    "vp": "Model_1",
                    "description": {
                        "MultiObjectiveHandling": {
                            "SurrogateType": {
                                "Portfolio": {}
                            }
                        },
                        "Optimizer": {
                            "Instance": {
                                "RandomSearch": {
                                    "SamplingSize": 500,
                                    "MultiObjective": True,
                                    "Type": "random_search"
                                }
                            }
                        },
                        "Validator": {
                            "ExternalValidator": {
                                "QualityValidator": {
                                    "Split": {
                                        "HoldOut": {
                                            "TrainingSet": 0.5
                                        }
                                    },
                                    "QualityThreshold": -10000,
                                    "Type": "quality_validator"
                                }
                            },
                            "InternalValidator": {
                                "QualityValidator": {
                                    "Split": {
                                        "KFold": {
                                            "NumberOfFolds": 4
                                        }
                                    },
                                    "QualityThreshold": -10000,
                                    "Type": "quality_validator"
                                }
                            }
                        },
                        "CandidateSelector": {
                            "RandomMultiPointProposal": {
                                "NumberOfPoints": 1,
                                "Type": "random_multi_point"
                            }
                        },
                        "Surrogate_0": {
                            "ConfigurationTransformers": {
                                "OrdinalTransformer": {
                                    "SklearnOrdinalEncoder": {
                                        "Type": "sklearn_ordinal_transformer",
                                        "Class": "sklearn.OrdinalEncoder"
                                    }
                                },
                                "NominalTransformer": {
                                    "BinaryEncoder": {
                                        "Type": "binary_transformer",
                                        "Class": "brise.BinaryEncoder"
                                    }
                                },
                                "IntegerTransformer": {
                                    "SklearnIntMinMaxScaler": {
                                        "Type": "sklearn_integer_transformer",
                                        "Class": "sklearn.MinMaxScaler"
                                    }
                                },
                                "FloatTransformer": {
                                    "SklearnFloatMinMaxScaler": {
                                        "Type": "sklearn_float_transformer",
                                        "Class": "sklearn.MinMaxScaler"
                                    }
                                }
                            },
                            "Instance": {
                                "LinearRegression": {
                                    "MultiObjective": False,
                                    "Type": "sklearn_model_wrapper",
                                    "Class": "sklearn.linear_model.LinearRegression"
                                }
                            }
                        },
                        "Surrogate_1": {
                            "ConfigurationTransformers": {
                                "OrdinalTransformer": {
                                    "SklearnOrdinalEncoder": {
                                        "Type": "sklearn_ordinal_transformer",
                                        "Class": "sklearn.OrdinalEncoder"
                                    }
                                },
                                "NominalTransformer": {
                                    "BinaryEncoder": {
                                        "Type": "binary_transformer",
                                        "Class": "brise.BinaryEncoder"
                                    }
                                },
                                "IntegerTransformer": {
                                    "SklearnIntMinMaxScaler": {
                                        "Type": "sklearn_integer_transformer",
                                        "Class": "sklearn.MinMaxScaler"
                                    }
                                },
                                "FloatTransformer": {
                                    "SklearnFloatMinMaxScaler": {
                                        "Type": "sklearn_float_transformer",
                                        "Class": "sklearn.MinMaxScaler"
                                    }
                                }
                            },
                            "Instance": {
                                "GradientBoostingRegressor": {
                                    "MultiObjective": False,
                                    "Parameters": {
                                        "n_estimators": 4
                                    },
                                    "Type": "sklearn_model_wrapper",
                                    "Class": "sklearn.ensemble.GradientBoostingRegressor"
                                }
                            }
                        },
                        "Surrogate_2": {
                            "ConfigurationTransformers": {
                                "OrdinalTransformer": {
                                    "SklearnOrdinalEncoder": {
                                        "Type": "sklearn_ordinal_transformer",
                                        "Class": "sklearn.OrdinalEncoder"
                                    }
                                },
                                "NominalTransformer": {
                                    "BinaryEncoder": {
                                        "Type": "binary_transformer",
                                        "Class": "brise.BinaryEncoder"
                                    }
                                },
                                "IntegerTransformer": {
                                    "SklearnIntMinMaxScaler": {
                                        "Type": "sklearn_integer_transformer",
                                        "Class": "sklearn.MinMaxScaler"
                                    }
                                },
                                "FloatTransformer": {
                                    "SklearnFloatMinMaxScaler": {
                                        "Type": "sklearn_float_transformer",
                                        "Class": "sklearn.MinMaxScaler"
                                    }
                                }
                            },
                            "Instance": {
                                "BayesianRidgeRegression": {
                                    "MultiObjective": False,
                                    "Parameters": {
                                        "max_iter": 10,
                                        "tol": 1.0
                                    },
                                    "Type": "sklearn_model_wrapper",
                                    "Class": "sklearn.linear_model.BayesianRidge"
                                }
                            }
                        },
                        "Surrogate_3": {
                            "Instance": {
                                "ModelMock": {
                                    "MultiObjective": True,
                                    "Type": "model_mock"
                                }
                            }
                        }
                    }
                }
            }
        }

        quanity_based_stop = {"StopCondition": {
                "Instance": {
                    "QuantityBasedSC": {
                        "Parameters": {
                            "MaxConfigs": config_amount
                        },
                        "Type": "quantity_based",
                        "Name": "Q"
                    }
                },
                "StopConditionTriggerLogic": {
                    "Expression": "Q",
                    "InspectionParameters": {
                        "RepetitionPeriod": 1,
                        "TimeUnit": "seconds"
                    }
                }
            }
        }

        # Create experiment descriptions #
        # Change sampling strategy and candidiate selector
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/tests/test_cases_product_configurations/test_case_dynamic.json")
        experiment_description_1 = self.base_experiment_description
        
        #del experiment_description_1["TransferLearning"]
        #experiment_description_1["RepetitionManager"]["Instance"]["QuantityBased"]["MaxTasksPerConfiguration"] = 4
        experiment_description_1.update(deepcopy(quanity_based_stop))

        # Change single surrogate in multiple models
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/tests/test_cases_product_configurations/test_case_8.json")
        experiment_description_2 = self.base_experiment_description
        experiment_description_2.update(deepcopy(quanity_based_stop))

        # Data structure to define which descriptions are used to test what scalings
        reconf_data = [(experiment_description_1, [reconf_sampling_strategy, reconf_candidate, reconf_model]),
                       (experiment_description_2, [reconf_single_surrogate, reconf_model_multi_surrogates])]

        for experiment_description, reconf_skeletons in reconf_data:
            for reconf_skeleton in reconf_skeletons:
                for s in scalings:
                    # Update how often the reconfiguration occurs
                    new_amount = int(config_amount / s) if s != 1 else int(config_amount / 2)
                    reconf_skeleton["Reconfiguration"]["AfterXConfigurations"]["amount"] = new_amount
                    reconf_skeleton["Reconfiguration"]["AfterXConfigurations"]["performAmount"] = s

                    print("")
                    print("New amount:", reconf_skeleton["Reconfiguration"]["AfterXConfigurations"]["amount"])
                    print("PeformAmount:", reconf_skeleton["Reconfiguration"]["AfterXConfigurations"].get("performAmount"))
                    print("")
                    
                    experiment_description.update(deepcopy(reconf_skeleton))
                    self.execute_experiment(experiment_description, number_of_repetitions=exp_rep_amount)

        return self.counter

    def wfg_benchmarks(self):
        config_amount = 1000 if self.args.configs is None else self.args.configs
        objectives = 2
        reps = 1
        problem_id = 8
        name = "wfg_" + str(problem_id) + "_" + str(config_amount)

        start_msg_prefix = "Starte WFG8:"

        gpr_desc = {
            "Instance": {
                "GaussianProcessRegressor": {
                    "MultiObjective": False,
                    "Parameters": {
                        "n_restarts_optimizer": 20
                    },
                    "Type": "sklearn_model_wrapper",
                    "Class": "sklearn.gaussian_process.GaussianProcessRegressor"
                }
            }
        }

        ml_desc = {
            "Instance": {
                "MultiLayerPerceptronRegressor": {
                    "MultiObjective": False,
                    "Parameters": {
                        "hidden_layer_sizes": [
                            100
                        ],
                        "activation": "tanh",
                        "solver": "sgd",
                        "alpha": 0.0001
                    },
                    "Type": "sklearn_model_wrapper",
                    "Class": "sklearn.neural_network.MLPRegressor"
                }
            }
        }

        svr_desc = {
            "Instance": {
                "SupportVectorRegression": {
                    "MultiObjective": False,
                    "GammaType": "auto",
                    "GammaFloat": 1.0,
                    "Parameters": {
                        "kernel": "rbf",
                        "C": 1.0,
                        "gamma": "auto",
                        "epsilon": 0.1
                    },
                    "Type": "sklearn_model_wrapper",
                    "Class": "sklearn.svm.SVR"
                }
            }
        }

        quality_validator = {
            "QualityValidator": {
                "Split": {
                    "HoldOut": {
                        "TrainingSet": 0.7
                    }
                },
                "QualityThreshold": 0.5,
                "Type": "quality_validator"
            }
        }

        mock_validator = {
            "MockValidator": {
                "Type": "mock_validator"
            }
        }

        quality_validator_kfold = {
            "QualityValidator": {
                "Split": {
                    "KFold": {
                        "NumberOfFolds": 4
                    }
                },
                "QualityThreshold": 0.65,
                "Type": "quality_validator"
            }
        }

        validator_descriptions = [("nds", {"external": mock_validator}), ("ds", {"external": quality_validator})]
        validator_descriptions_in_ex = [("nds", {"external": mock_validator, "internal": mock_validator}),
                                        ("ds", {"external": quality_validator, "internal": quality_validator_kfold})]

        self.send_msg("--- Starte WFG8 Benchmark! --- \nConfigs: " + str(config_amount) + " Reps: " + str(reps))

        # Initial Sampling
        self.database.cleanup_database()

        self._base_experiment_description, self._base_search_space = \
                    load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_init_sampling.json")
        desc = self._set_config_amount(self.base_experiment_description, 10)
        self.execute_experiment(desc, number_of_repetitions=1, clear_db=False, store_for_transfer=True, disable_monitoring=True)

        self._base_experiment_description, self._base_search_space = \
                    load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_compo_with_transfer.json")
        desc = self._set_config_amount(self.base_experiment_description, 10)
        self.execute_experiment(desc, number_of_repetitions=1, clear_db=False, store_for_transfer=False, disable_monitoring=True)

        return self.counter

        # It is possible to check if everything went right:
        # - 100/AMOUNT evaluated configurations
        # - All of them have an empty array under 'prediction_info' -> 'Model'
        
        # Pure Multi Objective
        self._base_experiment_description, self._base_search_space = \
                    load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_pure.json")
        desc = self._set_config_amount(self.base_experiment_description, config_amount)
        self._execute_with_validator_variants(desc, validator_descriptions,
                                            name + "_pure", problem_id, reps)
        return self.counter
        # Compositional
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_compo.json")
        desc = self._set_config_amount(self.base_experiment_description, config_amount)

        for validator_name, validator in validator_descriptions:
            self._set_validator(desc, validator, external=True)
            for variant, surrogate_desc in [("gpr", gpr_desc), ("ml", ml_desc), ("svr", svr_desc)]:
                for i in range(objectives):
                    desc["ConfigurationSelection"]["Predictor"]\
                        ["Model"]["Surrogate_" + str(i)] = surrogate_desc

                exp_name = name + "_compo_" + variant + "_" + validator_name

                self.send_msg(start_msg_prefix + exp_name)
                self.execute_experiment(desc, number_of_repetitions=reps, name=exp_name)
        
        # Portfolio and Dynamic Compositional
        for t in ["portfolio", "dynamic"]:
            self._base_experiment_description, self._base_search_space = \
                        load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_" + t + ".json")
            
            desc = self._set_config_amount(self.base_experiment_description, config_amount)
            for i, surrogate_desc in enumerate([gpr_desc, svr_desc, ml_desc, gpr_desc]):
                desc["ConfigurationSelection"]["Predictor"]\
                    ["Model"]["Surrogate_" + str(i)] = surrogate_desc

            self._execute_with_validator_variants(desc, validator_descriptions_in_ex,
                                                name + "_" + t, problem_id, reps)

        self._export_wfg_plots(problem_id)
        return self.counter

    def _export_wfg_plots(self, problem_id:int):
        bc.plot_wfg_results(problem_id)

        files = [("Results/" + f, f) for f in os.listdir("Results") if f.startswith("wfg_" + str(problem_id)) and f.endswith(".png")]
        if len(files) == 0:
            print("No plot files available!")
            return
        
        self.send_files(files, "Plots")

    def _execute_with_validator_variants(self, desc, validator_descriptions, name, problem_id=8, reps=1):
        for validator_name, validator in validator_descriptions:
            for key, d in validator.items():
                self._set_validator(desc, d, external=key == "external")

            exp_name = name + "_" + validator_name
            self.send_msg("Starte WFG" + str(problem_id) + ": " + exp_name)
            self.execute_experiment(desc, number_of_repetitions=reps, name=exp_name)

    def _set_config_amount(self, desc:dict, config_amount:int):
        desc["StopCondition"]["Instance"]["QuantityBasedSC"]["Parameters"]["MaxConfigs"] = config_amount
        return desc

    def _set_validator(self, desc:dict, validator_desc:dict, external:True):
        desc["ConfigurationSelection"]["Predictor"]["Model"]["Validator"]["ExternalValidator" if external else "InternalValidator"] = validator_desc
        return desc

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-rn", "--request-next",
                        help="Request the user to start the next experiement"\
                        "(or cancel the benchmark) by pressing a button.",
                        action="store_true", default=False)
    parser.add_argument("--webhook", action="append_const", const=str)
    parser.add_argument("-df", "--disable-files", action="store_true", default=False)
    parser.add_argument("-dm", "--disable-msgs", action="store_true", default=False)
    parser.add_argument("-sd", "--send-desc", action="store_true", default=False)
    parser.add_argument("-c", "--configs", type=int,
                        help="Sets the amount of configs to be measured for benchmark that supports this.")

    runner = Runner(parser.parse_args())
    runner.clear_results()
    #runner.dynamic_reconf_stresstest()
    #runner.dynamic_reconf_scaling_benchmark()
    runner.wfg_benchmarks()
    runner.show_results()

    runner.send_msg("Der Benchmark wurde erfolgreich beendet!", title="Benchmark beendet", type="success")
