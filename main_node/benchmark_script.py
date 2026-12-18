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
            print("Experiment (" + str(name) + ") finished with code", code)
            if code != 0:
                self.error_count += 1

                self.send_msg("Ein Experiment ist fehlgeschlagen!" + ("Name: " + name if name is not None else ""),
                              title="Benchmark fehlgeschlagen!", type="error")
                os.remove("temp_exp.json")
                exit()

            # Send result
            ed_id = hashlib.sha1(json.dumps(description, sort_keys=True).encode("utf-8")).hexdigest()
            filename = f"exp_{description['Context']['TaskConfiguration']['TaskName']}_{ed_id}.yaml"

            # Send files
            rep = "_" + str(r)
            file_list = []

            if self.args.send_desc:
                file_list.append(("temp_exp.json", "description_" + str(name) + rep + ".json"))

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

    def wfg_benchmarks(self):
        config_amount = 1000 if self.args.configs is None else self.args.configs
        init_samples = 100 if self.args.init_samples is None else self.args.init_samples

        objectives = 2
        reps = 1
        problem_id = 8
        name = "wfg_" + str(problem_id) + "_" + str(config_amount)

        start_msg_prefix = "Starte WFG8:"

        gpr_desc = {
            "Instance": {
                "GaussianProcessRegressor": {
                    "MultiObjective": True,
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

        optimizer = {
            "Instance": {
                "MOEA": {
                    "Generations": 5,
                    "PopulationSize": 126,
                    "Algorithms": {
                        "MOEAD": {
                            "MultiObjective": True
                        }
                    },
                    "Type": "moea"
                }
            }
        }

        optimizer_sgl_obj = {
            "Instance": {
                "MOEA": {
                    "Generations": 5,
                    "PopulationSize": 126,
                    "Algorithms": {
                        "SGA": {
                            "MultiObjective": False
                        }
                    },
                    "Type": "moea"
                }
            }
        }

        tr = {
            "TransferExpediencyDetermination": {
                "SamplingLandmarkBased": {
                    "MinNumberOfSamples": 1,
                    "Type": "sampling_landmark_based",
                    "Comparator": {
                        "NormDifference": {
                            "Type": "norm_difference_comparator"
                        }
                    },
                    "ExperimentsQuantity": {
                        "FixedQuantity": {
                            "NumberOfSimilarExperiments": 1
                        }
                    }
                }
            },
            "MultiTaskLearning": {
                "Filters": {
                    "Fixed": {
                        "Type": "fixed",
                        "ConfigAmount": init_samples
                    }
                }
            }
        }

        validator_descriptions = [("nds", {"external": mock_validator}), ("ds", {"external": quality_validator})]
        validator_descriptions_in_ex = [("nds", {"external": mock_validator, "internal": quality_validator_kfold}),
                                        ("ds", {"external": quality_validator, "internal": quality_validator_kfold})]

        self.send_msg("--- Starte WFG8 Benchmark! --- \nConfigs: " + str(config_amount) + " Reps: " + str(reps))

        # Initial Sampling
        self.database.cleanup_database()

        self._base_experiment_description, self._base_search_space = \
                    load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_init_sampling.json")
        desc = self._setup_config(self.base_experiment_description, init_samples, [])
        self.execute_experiment(desc, number_of_repetitions=1, clear_db=False, store_for_transfer=True, disable_monitoring=True)

        # It is possible to check if everything went right:
        # - 100/AMOUNT evaluated configurations
        # - All of them have an empty array under 'prediction_info' -> 'Model'
        
        # Pure Multi Objective
        self._base_experiment_description, self._base_search_space = \
                    load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_pure.json")
        desc = self._setup_config(self.base_experiment_description, config_amount, [optimizer])
        desc["ConfigurationSelection"]["Predictor"]["Model"]["Surrogate"] = gpr_desc
        self._execute_with_validator_variants(desc, validator_descriptions,
                                            name + "_pure", problem_id, reps, tr)
        
        # Compositional
        self._base_experiment_description, self._base_search_space = \
            load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_compo.json")
        desc = self._setup_config(self.base_experiment_description, config_amount, [optimizer_sgl_obj, optimizer_sgl_obj])

        for validator_name, validator in validator_descriptions:
            cur_desc = deepcopy(desc)
            for key, d in validator.items():
                self._set_validator(cur_desc, d, external=key == "external")

            # Activate transfer learning
            if validator_name == "nds":
                cur_desc["TransferLearning"] = tr

            for variant, surrogate_desc in [("gpr", gpr_desc), ("ml", ml_desc), ("svr", svr_desc)]:
                s_desc = deepcopy(surrogate_desc)
                if variant == "gpr":
                    s_desc["Instance"]["GaussianProcessRegressor"]["MultiObjective"] = False

                for i in range(objectives):
                    cur_desc["ConfigurationSelection"]["Predictor"]\
                        ["Model"]["Surrogate_" + str(i)] = s_desc

                exp_name = name + "_compo_" + variant + "_" + validator_name

                self.send_msg(start_msg_prefix + exp_name)
                self.execute_experiment(cur_desc, number_of_repetitions=reps, name=exp_name)
        
        # Portfolio and Dynamic Compositional
        for t in ["portfolio", "dynamic"]:
            self._base_experiment_description, self._base_search_space = \
                        load_experiment_setup("./Resources/moo_benchmarks/test/wfg_8_" + t + ".json")
            
            desc = self._setup_config(self.base_experiment_description, config_amount, [optimizer])
            for i, surrogate_desc in enumerate([gpr_desc, svr_desc, ml_desc, gpr_desc]):
                desc["ConfigurationSelection"]["Predictor"]\
                    ["Model"]["Surrogate_" + str(i)] = surrogate_desc

            self._execute_with_validator_variants(desc, validator_descriptions_in_ex,
                                                name + "_" + t, problem_id, reps, tr)

        self._export_wfg_plots(problem_id)
        return self.counter

    def _export_wfg_plots(self, problem_id:int):
        bc.plot_wfg_results(problem_id)

        files = [("Results/" + f, f) for f in os.listdir("Results") if f.startswith("wfg_" + str(problem_id)) and f.endswith(".png")]
        if len(files) == 0:
            print("No plot files available!")
            return
        
        self.send_files(files, "Plots")

    def _execute_with_validator_variants(self, description, validator_descriptions, name, problem_id=8, reps=1, tr=None):
        for validator_name, validator in validator_descriptions:
            desc = deepcopy(description)

            for key, d in validator.items():
                self._set_validator(desc, d, external=key == "external")

            # Activate TransferLearning (init sampling) for no dynamic sampling options
            if tr is not None and validator_name == "nds":
                desc["TransferLearning"] = tr

            exp_name = name + "_" + validator_name
            self.send_msg("Starte WFG" + str(problem_id) + ": " + exp_name)
            self.execute_experiment(desc, number_of_repetitions=reps, name=exp_name,
                                    store_for_transfer=False, clear_db=False) # Dont clear since the transfer learning needs the inital sampling

    def _setup_config(self, desc:dict, config_amount:int, optimizer:list[dict], tr:dict|None=None):
        desc["StopCondition"]["Instance"]["QuantityBasedSC"]["Parameters"]["MaxConfigs"] = config_amount

        if len(optimizer) == 1:
            desc["ConfigurationSelection"]["Predictor"]["Model"]["Optimizer"] = optimizer[0]
        else:
            for i, opti in enumerate(optimizer):
                desc["ConfigurationSelection"]["Predictor"]["Model"]["Optimizer_" + str(i)] = opti
        
        if tr is not None:
            desc["TransferLearning"] = tr

        return desc

    def _set_validator(self, desc:dict, validator_desc:dict, external:True):
        if "Validator" not in desc["ConfigurationSelection"]["Predictor"]["Model"]:
            desc["ConfigurationSelection"]["Predictor"]["Model"]["Validator"] = {}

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
    parser.add_argument("-s", "--init-samples", type=int)
    parser.add_argument("-c", "--configs", type=int,
                        help="Sets the amount of configs to be measured for benchmark that supports this.")

    runner = Runner(parser.parse_args())
    runner.clear_results()
    runner.wfg_benchmarks()
    runner.show_results()

    runner.send_msg("Der Benchmark wurde erfolgreich beendet!", title="Benchmark beendet", type="success")
