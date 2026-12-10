import logging
import csv, os, time

def test(task: dict):
    import random

    return {
        "Y1": random.random(),
        "Y2": random.random(),
        "Y3": random.random(),
        "Y4": random.random(),
        "Y5": random.random(),
    }


def energy_consumption(task: dict):
    from random import choice

    from worker_tools.splitter import Splitter

    frequency_parameter_mapping = {
        "Context.SearchSpace.frequency.twelve_hundred_hertz": "1200.0",
        "Context.SearchSpace.frequency.thirteen_hundred_hertz": "1300.0",
        "Context.SearchSpace.frequency.fourteen_hundred_hertz": "1400.0",
        "Context.SearchSpace.frequency.sixteen_hundred_hertz": "1600.0",
        "Context.SearchSpace.frequency.seventeen_hundred_hertz": "1700.0",
        "Context.SearchSpace.frequency.eighteen_hundred_hertz": "1800.0",
        "Context.SearchSpace.frequency.nineteen_hundred_hertz": "1900.0",
        "Context.SearchSpace.frequency.twenty_hundred_hertz": "2000.0",
        "Context.SearchSpace.frequency.twenty_two_hundred_hertz": "2200.0",
        "Context.SearchSpace.frequency.twenty_three_hundred_hertz": "2300.0",
        "Context.SearchSpace.frequency.twenty_four_hundred_hertz": "2400.0",
        "Context.SearchSpace.frequency.twenty_five_hundred_hertz": "2500.0",
        "Context.SearchSpace.frequency.twenty_seven_hundred_hertz": "2700.0",
        "Context.SearchSpace.frequency.twenty_eight_hundred_hertz": "2800.0",
        "Context.SearchSpace.frequency.twenty_nine_hundred_hertz": "2900.0",
        "Context.SearchSpace.frequency.turbo": "2901.0",
    }

    threads_parameter_mapping = {
        "Context.SearchSpace.threads.one": "1",
        "Context.SearchSpace.threads.two": "2",
        "Context.SearchSpace.threads.four": "4",
        "Context.SearchSpace.threads.eight": "8",
        "Context.SearchSpace.threads.sixteen": "16",
        "Context.SearchSpace.threads.thirty_two": "32",
    }

    try:
        logging.info(task['parameters']['Context.SearchSpace.frequency'])
        data = Splitter("scenarios/energy_consumption/" + task['Scenario']['ws_file'])
        data.search(frequency_parameter_mapping[task['parameters']['Context.SearchSpace.frequency']],
                    threads_parameter_mapping[task['parameters']['Context.SearchSpace.threads']])
        result = choice(data.new_data)
        return {"energy": float(result["EN"]), "time": float(result["TIM"])}
    except Exception as error:
        logging.getLogger(__name__).error(
            "An error occurred during performing 'energy_consumption' Task with parameters %s: %s"
            % (task["parameters"], error),
            exc_info=True,
        )


def genetic(task: dict):
    import os
    import subprocess
    import sys
    from random import choice

    from worker_tools.splitter import Splitter

    logger = logging.getLogger(__name__)
    try:
        generations = str(task['parameters']['Context.SearchSpace.generations'])
        population_size = str(task['parameters']['Context.SearchSpace.population_size'])
        num_top_level_components = str(task['Scenario']['numTopLevelComponents'])
        avg_num_impl_sub_components = str(task['Scenario']['avgNumImplSubComponents'])
        impl_sub_component_std_derivation = str(task['Scenario']['implSubComponentStdDerivation'])
        avg_num_comp_sub_components = str(task['Scenario']['avgNumCompSubComponents'])
        comp_sub_component_std_derivation = str(task['Scenario']['compSubComponentStdDerivation'])
        component_depth = str(task['Scenario']['componentDepth'])
        num_implementations = str(task['Scenario']['numImplementations'])
        excess_compute_resource_ratio = str(task['Scenario']['excessComputeResourceRatio'])
        num_requests = str(task['Scenario']['numRequests'])
        num_cpus = str(task['Scenario']['numCpus'])
        seed = str(task['Scenario']['seed'])
        timeout_value = str(task['Scenario']['timeoutValue'])
        timeout_unit = str(task['Scenario']['timeoutUnit'])

        lambda_ = str(task['parameters']['Context.SearchSpace.lambda_'])
        crossover_rate = str(task['parameters']['Context.SearchSpace.crossover_rate'])
        mu = str(task['parameters']['Context.SearchSpace.mu'])
        ###
        selector_type = str(task['parameters']['Context.SearchSpace.selector_type']).split(".")[-1]
        mutation_rate = str(task['parameters']['Context.SearchSpace.mutation_rate'])
        resources_mutation_probability = str(task['parameters']['Context.SearchSpace.resources_mutation_probability'])
        evaluator_validity_weight = str(task['parameters']['Context.SearchSpace.evaluator_validity_weight'])
        evaluator_software_validity_weight = str(task['parameters']['Context.SearchSpace.evaluator_software_validity_weight'])
        random_software_assignment_attempts = str(task['parameters']['Context.SearchSpace.random_software_assignment_attempts'])
        populate_software_solution_attempts = str(task['parameters']['Context.SearchSpace.populate_software_solution_attempts'])
        ws_file = "result_v{}_q{}_d{}_r{}.csv". \
            format(num_implementations, num_requests, component_depth, excess_compute_resource_ratio)

        file_name = "results/scenarios/" + ws_file

        command = (
            "java -jar binaries/jastadd-mquat-solver-genetic-2.0.0-SNAPSHOT.jar \
                %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s"
            % (
                num_top_level_components,
                avg_num_impl_sub_components,
                impl_sub_component_std_derivation,
                avg_num_comp_sub_components,
                comp_sub_component_std_derivation,
                component_depth,
                num_implementations,
                excess_compute_resource_ratio,
                num_requests,
                num_cpus,
                seed,
                timeout_value,
                timeout_unit,
                ws_file,
                generations,
                selector_type,
                population_size,
                lambda_,
                crossover_rate,
                mu,
                mutation_rate,
                resources_mutation_probability,
                evaluator_validity_weight,
                evaluator_software_validity_weight,
                random_software_assignment_attempts,
                populate_software_solution_attempts,
            )
        )
        try:
            retcode = subprocess.call(command, shell=True)
            if retcode < 0:
                logger.info(
                    "Java code was terminated by signal", -retcode, file=sys.stderr
                )
            else:
                logger.info("Java code returned", retcode, file=sys.stderr)
        except OSError as error:
            logger.error("Execution failed:", error, file=sys.stderr)

        if os.path.exists(file_name):
            data = Splitter(file_name)
            data.searchGA(file_name)
            result = choice(data.new_data)
            return {"Validity": int(result["Validity"])}
        else:
            logger.error("java command: %s doesnt create result file" % command)
            raise Exception("java command: %s doesnt create result file" % command)
    except Exception as error:
        logger.error(
            f"An error occurred during performing 'genetic' Task with parameters {task['parameters']}: {error}"
        )
    return {"Validity": "NaN"}


def simulatedAnnealing(task: dict):
    import os
    import subprocess
    import sys
    from random import choice

    from worker_tools.splitter import Splitter

    logger = logging.getLogger(__name__)

    map_millisecondsSpentLimit = {
        "Context.SearchSpace.millisecondsSpentLimit.tenthousand": 10000
    }
    map_unimprovedMillisecondsSpentLimit = {
        "Context.SearchSpace.unimprovedMillisecondsSpentLimit.tenthousand": 10000
    }
    try:
        # params
        subComponentUnassignedFactor = str(task['parameters']['Context.SearchSpace.subComponentUnassignedFactor'])
        softwareComponentUnassignedFactor = str(task['parameters']['Context.SearchSpace.softwareComponentUnassignedFactor'])
        hardScoreStartingTemperaturePercentage = str(
            task['parameters']['Context.SearchSpace.hardScoreStartingTemperaturePercentage'])
        softScoreStartingTemperaturePercentage = str(
            task['parameters']['Context.SearchSpace.softScoreStartingTemperaturePercentage'])
        acceptedCountLimit = str(task['parameters']['Context.SearchSpace.acceptedCountLimit'])
        millisecondsSpentLimit = map_millisecondsSpentLimit[
            str(task['parameters']['Context.SearchSpace.millisecondsSpentLimit'])]
        unimprovedMillisecondsSpentLimit = map_unimprovedMillisecondsSpentLimit[
            str(task['parameters']['Context.SearchSpace.unimprovedMillisecondsSpentLimit'])]

        # scenario
        numTopLevelComponents = str(task['Scenario']['numTopLevelComponents'])
        avgNumImplSubComponents = str(task['Scenario']['avgNumImplSubComponents'])
        implSubComponentStdDerivation = str(task['Scenario']['implSubComponentStdDerivation'])
        avgNumCompSubComponents = str(task['Scenario']['avgNumCompSubComponents'])
        compSubComponentStdDerivation = str(task['Scenario']['compSubComponentStdDerivation'])
        componentDepth = str(task['Scenario']['componentDepth'])
        numImplementations = str(task['Scenario']['numImplementations'])
        excessComputeResourceRatio = str(task['Scenario']['excessComputeResourceRatio'])
        numRequests = str(task['Scenario']['numRequests'])
        numCpus = str(task['Scenario']['numCpus'])
        seed = str(task['Scenario']['seed'])
        ws_file = "result_v{}_q{}_d{}_r{}.csv".\
            format(numImplementations, numRequests, componentDepth, excessComputeResourceRatio.replace('.', '_'))
        command = (
            "java -jar binaries/jastadd-mquat-solver-mh-1.0-SNAPSHOT.jar \
                %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s"
            % (
                subComponentUnassignedFactor,
                softwareComponentUnassignedFactor,
                hardScoreStartingTemperaturePercentage,
                softScoreStartingTemperaturePercentage,
                acceptedCountLimit,
                millisecondsSpentLimit,
                unimprovedMillisecondsSpentLimit,
                numTopLevelComponents,
                avgNumImplSubComponents,
                implSubComponentStdDerivation,
                avgNumCompSubComponents,
                compSubComponentStdDerivation,
                componentDepth,
                numImplementations,
                excessComputeResourceRatio,
                numRequests,
                numCpus,
                seed,
            )
        )

        logger.warning("Starting for %s", ws_file)

        try:
            retcode = subprocess.call(command, shell=True)
            if retcode < 0:
                logger.info(
                    "Java code was terminated by signal", -retcode, file=sys.stderr
                )
            else:
                logger.info("Java code returned", retcode, file=sys.stderr)
        except OSError as e:
            logger.error("Execution failed:", e, file=sys.stderr)

        logger.warning(ws_file)
        if os.path.exists(ws_file):
            data = Splitter(ws_file)
            logger.debug("splitter OK")
            data.searchSA(ws_file)
            logger.debug("search sa ok")
            result = choice(data.new_data)
            return {
                "hardScoreImprovement": float(result["hardScoreImprovement"]),
                "softScoreImprovement": float(result["softScoreImprovement"]),
            }
        else:
            raise Exception("java command: %s didn't create result file" % command)
    except Exception:
        logger.error(
            "ERROR IN WORKER during performing SA with parameters: %s"
            % task["parameters"]
        )
    return {"hardScoreImprovement": "NaN", "softScoreImprovement": "NaN"}


def synthetic_problems(task: dict):
    import math
    import random as rd

    func = task["Scenario"]["function_name"]
    if func == "ackley":
        x = task["parameters"]['Context.SearchSpace.x']
        y = task["parameters"]['Context.SearchSpace.y']
        part_1 = -0.2 * math.sqrt(0.5 * (math.pow(x, 2) + math.pow(y, 2)))
        part_2 = 0.5 * (math.cos(2 * math.pi * x) + math.cos(2 * math.pi * y))
        result = -20 * math.exp(part_1) - math.exp(part_2) + math.exp(1) + 20
    elif func == "himmelblau":
        x = task["parameters"]['Context.SearchSpace.x']
        y = task["parameters"]['Context.SearchSpace.y']
        result = math.pow(math.pow(x, 2) + y + 11, 2) + math.pow(x + math.pow(y, 2) - 7, 2)
    else:
        raise TypeError(
            f"Unknown function name specified in scenario: {task['Scenario']}"
        )
    deviation = task["Scenario"]["deviation"]
    result = rd.gauss(mu=result, sigma=result * deviation / 100)
    return {"result": result}


def tsp_hh(task: dict):
    from worker_tools.hh.llh_runner import LLHRunner

    logging.warning(task)
    framework = "jMetalPy" if "jMetalPy" in task["parameters"]["Context.SearchSpace.LLH"] else "jMetal"

    if framework == "jMetalPy":
        # Trick to force the meta-heuristic use only a default, or tuned parameters.
        if task["Scenario"]["Hyperparameters"] == "default":
            from worker_tools.hh.llh_wrapper_jmetalpy import (
                JMetalPyWrapperDefault as LLH_Wrapper,
            )
        elif task["Scenario"]["Hyperparameters"] == "tuned":
            from worker_tools.hh.llh_wrapper_jmetalpy import (
                JMetalPyWrapperTuned as LLH_Wrapper,
            )
        else:
            # use provided hyperparameters
            from worker_tools.hh.llh_wrapper_jmetalpy import (
                JMetalPyWrapper as LLH_Wrapper,
            )

    elif framework == "jMetal":
        if task["Scenario"]["Hyperparameters"] == "default":
            from worker_tools.hh.llh_wrapper_jmetal import (
                JMetalWrapperDefault as LLH_Wrapper,
            )
        elif task["Scenario"]["Hyperparameters"] == "tuned":
            from worker_tools.hh.llh_wrapper_jmetal import (
                JMetalWrapperTuned as LLH_Wrapper,
            )
        else:
            from worker_tools.hh.llh_wrapper_jmetal import JMetalWrapper as LLH_Wrapper
    else:
        raise TypeError(f"Unknown framework: {framework}")

    llh_runner = LLHRunner(task, LLH_Wrapper())
    llh_runner.build()
    llh_runner.execute()
    return llh_runner.report


def hh(task: dict):
    from worker_tools.hh.llh_runner import LLHRunner

    framework = "jMetalPy" if "jMetalPy" in task["parameters"]["Context.SearchSpace.LLH"] else "jMetal"

    if framework == "jMetalPy":
        if task["Scenario"]["Hyperparameters"] == "default":
            from worker_tools.hh.llh_wrapper_jmetalpy import (
                JMetalPyWrapperDefault as LLH_Wrapper,
            )
        elif task["Scenario"]["Hyperparameters"] == "tuned":
            from worker_tools.hh.llh_wrapper_jmetalpy import (
                JMetalPyWrapperTuned as LLH_Wrapper,
            )
        else:
            # use provided hyperparameters
            from worker_tools.hh.llh_wrapper_jmetalpy import (
                JMetalPyWrapper as LLH_Wrapper,
            )

    elif framework == "jMetal":
        if task["Scenario"]["Hyperparameters"] == "default":
            from worker_tools.hh.llh_wrapper_jmetal import (
                JMetalWrapperDefault as LLH_Wrapper,
            )
        elif task["Scenario"]["Hyperparameters"] == "tuned":
            from worker_tools.hh.llh_wrapper_jmetal import (
                JMetalWrapperTuned as LLH_Wrapper,
            )
        else:
            from worker_tools.hh.llh_wrapper_jmetal import JMetalWrapper as LLH_Wrapper
    else:
        raise TypeError(f"Unknown framework: {framework}")

    llh_runner = LLHRunner(task, LLH_Wrapper(problem_type=task["Scenario"]["ProblemType"]))
    llh_runner.build()
    llh_runner.execute()
    return llh_runner.report


def openml_RF_sklearn(task: dict):
    import numpy as np
    import openml
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import cross_validate
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    # import a dataset from openml
    dataset = openml.datasets.get_dataset(task["Scenario"]["DatasetID"])
    X, y, _, _ = dataset.get_data(
        dataset_format="array", target=dataset.default_target_attribute
    )
    criterion_parameter_mapping = {
        "Context.SearchSpace.criterion.gini": "gini",
        "Context.SearchSpace.criterion.entropy": "entropy",
    }
    max_features_parameter_mapping = {
        "Context.SearchSpace.criterion.gini.max_features.sqrt": "sqrt",
        "Context.SearchSpace.criterion.entropy.max_features.sqrt": "sqrt",
        "Context.SearchSpace.criterion.gini.max_features.log2": "log2",
        "Context.SearchSpace.criterion.entropy.max_features.log2": "log2",
    }
    # the chosen criterion's value is the absolute-path prefix its own children (max_depth, max_features, ...) are named under
    criterion = task["parameters"]["Context.SearchSpace.criterion"]
    # Build sklearn RF pipeline
    clf = make_pipeline(StandardScaler(),
                        RandomForestClassifier(criterion=criterion_parameter_mapping[criterion],
                                               max_depth=task["parameters"][f"{criterion}.max_depth"],
                                               max_features=max_features_parameter_mapping[
                                                   task["parameters"][f"{criterion}.max_features"]],
                                               min_samples_leaf=task["parameters"][f"{criterion}.min_samples_leaf"],
                                               min_samples_split=task["parameters"][f"{criterion}.min_samples_split"],
                                               n_estimators=task["parameters"][f"{criterion}.n_estimators"]))

    # evaluate classifier with cross_validation
    scores = cross_validate(
        clf, X, y, scoring=["f1_macro", "f1_weighted", "roc_auc"], cv=5, n_jobs=-1
    )
    fit_time = np.mean(scores["fit_time"])
    test_f1_macro = np.mean(scores["test_f1_macro"])
    test_f1_weighted = np.mean(scores["test_f1_weighted"])
    test_roc_auc = np.mean(scores["test_roc_auc"])

    result = {
        "fit_time": fit_time,
        "test_f1_macro": test_f1_macro,
        "test_f1_weighted": test_f1_weighted,
        "test_roc_auc": test_roc_auc,
    }
    return result


def moo_benchmarks(task: dict):
    import numpy as np
    import pygmo as pg

    logging.warning(task)
    keys = task["Scenario"]["BenchmarkSuite"].keys()
    suite = list(filter(lambda x: x != "problemID", keys))[0]

    problem_id = int(task["Scenario"]["ProblemID"])
    number_of_dimensions = len(task["parameters"])
    number_of_objectives = len(task["result_structure"])
    logging.warning("number_of_dimensions: " + str(number_of_dimensions))
    logging.warning("number_of_objectives: " + str(number_of_objectives))

    if suite == "WFG":
        user_defined_problem = pg.wfg(
            prob_id=problem_id,
            dim_dvs=number_of_dimensions,
            dim_obj=number_of_objectives,
            dim_k=task["Scenario"]["BenchmarkSuite"]["WFG"][
                "PositionRelatedParameters"
            ],
        )

    elif suite == "ZDT":
        user_defined_problem = pg.zdt(prob_id=problem_id, param=number_of_dimensions)
    elif suite == "DTLZ":
        user_defined_problem = pg.dtlz(
            prob_id=problem_id, dim=number_of_dimensions, fdim=number_of_objectives
        )

    problem = pg.problem(user_defined_problem)

    parameters = np.array(list(task["parameters"].values()), dtype=np.float64)
    result = problem.fitness(parameters)
    logging.warning("f1: " + str(result[0]) + "f2: " + str(result[1]))
    return {"f1": result[0], "f2": result[1]}


def neuroevolution(task: dict):
    """
    BRISE worker function for Unity neuroevolution parameter tuning.

    Flow:
    1. Write BRISE-suggested parameters to a JSON config file
    2. Launch Unity headless build via subprocess
    3. Unity reads config, runs simulation, writes fitness to result file
    4. Worker reads fitness from result file and returns it to BRISE
    """
    import json
    import os
    import subprocess
    import sys
    import tempfile
    import time

    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    # Path to the Unity headless build executable
    # Adjust this path to where the Unity build is located / mounted in the worker container
    UNITY_BUILD_PATH = os.environ.get(
        "UNITY_BUILD_PATH",
        "/Users/malte/Develop/neuroevolution_DOTS/UTY_BUILD.app/Contents/MacOS/NeuroEvolution",
    )

    try:
        params = task["parameters"]
        scenario = task["Scenario"]

        # Map NominalHyperparameter category paths to Unity enum values
        # BRISE sends e.g. "Context.SearchSpace.hiddenNeuronActivationFunc.HTanh"
        # Unity expects "Tanh"
        activation_prefix_map = {
            "hiddenNeuronActivationFunc": {
                "HIdentity": "Identity",
                "HTanh": "Tanh",
                "HRelu": "Relu",
            },
            "outputNeuronActivationFunc": {
                "OIdentity": "Identity",
                "OTanh": "Tanh",
                "ORelu": "Relu",
            },
        }

        unity_params = {}
        for key, value in params.items():
            if key in activation_prefix_map:
                # Extract category name from last segment of path (e.g. "Context.SearchSpace.hiddenNeuronActivationFunc.HTanh" -> "HTanh")
                category = str(value).split(".")[-1]
                unity_params[key] = activation_prefix_map[key].get(category, category)
            else:
                unity_params[key] = value

        unity_params["population"] = 4096

        # Fix some parameter that should not be tuned
        unity_params["stepsPerGeneration"] = 2000
        unity_params["stepsPerDispatch"] = unity_params["stepsPerGeneration"]
        unity_params["stopAgentIfReachGoal"] = 1

        unity_params["runSelectionAndReproduction"] = 1
        unity_params["randomGen0ConnectionSize"] = 0

        unity_params["selectFromAllSpawnPoints"] = 1
        unity_params["selectTopSurvivors"] = int(unity_params["population"] * 0.25)

        # Fix eval weights to sensible defaults (not worth tuning with 100-config budget)
        unity_params["evalReachGoal"] = 50000
        unity_params["evalDistanceFromGoal"] = 800
        unity_params["evalRelativeDistanceFromGoal"] = 500
        unity_params["evalTimeToReachGoal"] = 1400
        unity_params["evalGroundsCovered"] = 0
        unity_params["evalNumberOfNodes"] = 0
        unity_params["evalDistanceTraveled"] = -1000

        # Set non-zero lower bounds for speed/sensor params to avoid dead agents
        unity_params["maxAgentSpeed"] = max(
            unity_params.get("maxAgentSpeed", 0.005), 0.001
        )
        unity_params["maxAgentTurn"] = max(unity_params.get("maxAgentTurn", 0.25), 0.01)
        unity_params["pointSensorDistance"] = max(
            unity_params.get("pointSensorDistance", 0.075), 0.01
        )
        unity_params["raySensorDistance"] = max(
            unity_params.get("raySensorDistance", 0.2), 0.01
        )

        # --- Create temp directory for config/result exchange ---
        with tempfile.TemporaryDirectory(prefix="brise_neuro_") as tmpdir:
            config_path = os.path.join(tmpdir, "brise_config.json")
            result_path = os.path.join(tmpdir, "brise_result.json")

            # --- Write config file for Unity ---
            config = {
                "parameters": unity_params,
                "scenario": scenario,
                "resultPath": result_path,
            }
            with open(config_path, "w") as f:
                json.dump(config, f, indent=2)

            logger.info(f"Neuroevolution config written to {config_path}")
            logger.info(f"Parameters: {unity_params}")

            #  Launch Unity headless build
            command = [
                UNITY_BUILD_PATH,
                "-batchmode",
                "--brise-config",
                config_path,
                "--simulation-mode",
                "DotsParallel",
                "--batch-size",
                "64",
            ]

            logger.info(f"Launching Unity: {' '.join(command)}")

            try:
                proc = subprocess.Popen(command)
                retcode = proc.wait(timeout=task.get("MaxTimeToRunTask", 1200))
                if retcode != 0:
                    logger.warning(f"Unity process exited with code {retcode}")
            except subprocess.TimeoutExpired:
                logger.error("Unity process timed out, killing process")
                proc.kill()
                proc.wait()
                return {"fitness": 0}
            except OSError as error:
                logger.error(f"Failed to launch Unity: {error}")
                return {"fitness": 0}

            # --- Read result file ---
            max_fitness = task.get("MaxExpectedValue", 100000)
            if os.path.exists(result_path):
                with open(result_path, "r") as f:
                    result_data = json.load(f)
                fitness = float(result_data.get("fitness", 0))
                # Clamp to expected range — Unity's int-based fitness computation
                # can overflow to ~2^31 with certain parameter combinations
                if fitness > max_fitness:
                    logger.warning(
                        f"Fitness {fitness} exceeds max expected {max_fitness}, clamping"
                    )
                    fitness = max_fitness
                if fitness < 0:
                    logger.warning(
                        f"Fitness {fitness} is negative (likely overflow), clamping to 0"
                    )
                    fitness = 0
                logger.info(f"Neuroevolution result: fitness={fitness}")

                # --- Copy best genome if exported by Unity ---
                genome_path = os.path.join(tmpdir, "best_genome.json")
                if os.path.exists(genome_path):
                    import shutil

                    genome_output_dir = os.path.join(
                        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "results",
                    )
                    os.makedirs(genome_output_dir, exist_ok=True)
                    dest = os.path.join(genome_output_dir, "best_genome.json")
                    shutil.copy2(genome_path, dest)
                    logger.info(f"Best genome copied to: {dest}")

                return {"fitness": fitness}
            else:
                logger.error(f"Result file not found at {result_path}")
                return {"fitness": 0}

    except Exception as error:
        logger.error(
            f"Error in neuroevolution task with parameters "
            f"{task.get('parameters', 'N/A')}: {error}"
        )
        return {"fitness": 0}

def _format(v):
    if isinstance(v, float):
        return f"{v:.4f}".replace(".", ",")
    return v

def _append_log(spawn_point, run, params, metrics, score):
    new_file = not os.path.exists(LOG_PATH)
    row = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
           "spawnPoint": spawn_point, "run": run,
           **params, **metrics, "score": score}
    row = {k: _format(v) for k, v in row.items()}

    with open(LOG_PATH, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, delimiter=";", extrasaction="ignore")
        if new_file:
            writer.writeheader()
        writer.writerow(row)
ros_client = None

def _get_ros_client():
    import roslibpy
    global ros_client

    if ros_client is None or not ros_client.is_connected:
            ros_client = roslibpy.Ros(host='localhost', port=9090)
            ros_client.run()
    print('Is ROS connected?', ros_client.is_connected)
    return ros_client



def neuroevolution_online(task: dict):
    """
    BRISE worker function for Unity neuroevolution online parameter tuning.

    Flow:
    1. Send parameters to the running Unity simulation (/na_params)
    2. Launch Unity headless build via subprocess
    3. Unity reads config, runs simulation, publisher sends metrics of the next generation 
    4. Worker returns a score to BRISE
    """
    import json
    import roslibpy
    import time
    import threading


    params = task["parameters"]
    generation_id = task["task_id"]

    print("incoming params: ", params)
   
    
    client = _get_ros_client()

    # wait() is blocked until flag is set by on_metrics()
    received = threading.Event()
    result = {}

    # callback: roslibpy calls when a message arrives on /na_metrics 
    # stores delivered (from a unity generation) metrics in result and sets received
    def on_metrics(msg):
        data = json.loads(msg["data"])
        if data.get("generationId") != generation_id:
            return
        result["metrics"] = data
        received.set()

    listener = roslibpy.Topic(client, "/na_metrics", "std_msgs/msg/String")
    listener.subscribe(on_metrics)

    talker = roslibpy.Topic(client, "/na_params", "std_msgs/msg/String")
    talker.advertise()
    time.sleep(1)
    # send id of current generation to the optimizer
    talker.publish(roslibpy.Message({"data": json.dumps({**params, "generationId": generation_id })}))
    print("sent to /na_params")

    # waiting for the received flag 
    ok = received.wait(timeout=task.get("time_for_run", 600)) 
    listener.unsubscribe()
    talker.unadvertise()

    if not ok:
        print("Timeput: no metrics received")
        return {"fitness": 0}

    metrics = result["metrics"]
    print("received:", metrics)
    score = metrics["successRate"]
    # call the recording function
    scenario = task.get("Scenario", {})
    try:
        _append_log(scenario.get("spawnPoint", "?"), scenario.get("run", "?"), params, metrics, score)
    except Exception as e:
        print("CSV logging failed:", e)
    return {"fitness": score, "parameter_control_info": metrics}


def neuroevolution_2(task: dict):
    """
    BRISE worker function for Unity neuroevolution parameter tuning.

    Flow:
    1. Write BRISE-suggested parameters to a JSON config file
    2. Launch Unity headless build via subprocess
    3. Unity reads config, runs simulation, writes fitness to result file
    4. Worker reads fitness from result file and returns it to BRISE
    """
    import json
    import os
    import subprocess
    import sys
    import tempfile
    import time

    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    # Path to the Unity headless build executable
    # Adjust this path to where the Unity build is located / mounted in the worker container
    UNITY_BUILD_PATH = os.environ.get(
        "UNITY_BUILD_PATH",
        "/Users/malte/Develop/neuroevolution_DOTS/UTY_BUILD.app/Contents/MacOS/NeuroEvolution",
    )

    try:
        params = task["parameters"]
        scenario = task["Scenario"]

        # --- Map NominalHyperparameter category paths to Unity enum values ---
        # BRISE sends e.g. "Context.SearchSpace.hiddenNeuronActivationFunc.HTanh"
        # Unity expects "Tanh"
        activation_prefix_map = {
            "hiddenNeuronActivationFunc": {
                "HIdentity": "Identity",
                "HTanh": "Tanh",
                "HRelu": "Relu",
            },
            "outputNeuronActivationFunc": {
                "OIdentity": "Identity",
                "OTanh": "Tanh",
                "ORelu": "Relu",
            },
        }

        unity_params = {}
        for key, value in params.items():
            if key in activation_prefix_map:
                # Extract category name from FQN path (last segment)
                category = str(value).split(".")[-1]
                unity_params[key] = activation_prefix_map[key].get(category, category)
            else:
                unity_params[key] = value

        # Fix some parameter that should not be tuned
        unity_params["population"] = 4096

        # Fix some parameter that should not be tuned
        unity_params["stepsPerGeneration"] = 2000
        unity_params["stepsPerDispatch"] = unity_params["stepsPerGeneration"]
        unity_params["stopAgentIfReachGoal"] = 1

        unity_params["runSelectionAndReproduction"] = 1
        unity_params["randomGen0ConnectionSize"] = 0
        unity_params["maxGen0ConnectionSize"] = 16

        unity_params["selectFromAllSpawnPoints"] = 1
        unity_params["selectTopSurvivors"] = int(unity_params["population"] * 0.25)

        # Fix eval weights to sensible defaults (not worth tuning with 100-config budget)
        unity_params["evalReachGoal"] = 50000
        unity_params["evalDistanceFromGoal"] = 800
        unity_params["evalRelativeDistanceFromGoal"] = 500
        unity_params["evalTimeToReachGoal"] = 1400
        unity_params["evalGroundsCovered"] = 0
        unity_params["evalNumberOfNodes"] = 0
        unity_params["evalDistanceTraveled"] = -1000

        # Set non-zero lower bounds for speed/sensor params to avoid dead agents
        unity_params["maxAgentSpeed"] = max(
            unity_params.get("maxAgentSpeed", 0.005), 0.001
        )
        unity_params["maxAgentTurn"] = max(unity_params.get("maxAgentTurn", 0.25), 0.01)
        unity_params["pointSensorDistance"] = max(
            unity_params.get("pointSensorDistance", 0.075), 0.01
        )
        unity_params["raySensorDistance"] = max(
            unity_params.get("raySensorDistance", 0.2), 0.01
        )

        # Fix activation function to best
        unity_params["hiddenNeuronActivationFunc"] = "Tanh"
        unity_params["outputNeuronActivationFunc"] = "Tanh"

        # --- Create temp directory for config/result exchange ---
        with tempfile.TemporaryDirectory(prefix="brise_neuro_") as tmpdir:
            config_path = os.path.join(tmpdir, "brise_config.json")
            result_path = os.path.join(tmpdir, "brise_result.json")

            config = {
                "parameters": unity_params,
                "scenario": scenario,
                "resultPath": result_path,
            }
            with open(config_path, "w") as f:
                json.dump(config, f, indent=2)

            logger.info(f"Neuroevolution config written to {config_path}")
            logger.info(f"Parameters: {unity_params}")

            command = [
                UNITY_BUILD_PATH,
                "-batchmode",
                "--brise-config",
                config_path,
                "--simulation-mode",
                "DotsParallel",
                "--batch-size",
                "64",
            ]

            logger.info(f"Launching Unity: {' '.join(command)}")

            try:
                proc = subprocess.Popen(command)
                retcode = proc.wait(timeout=task.get("MaxTimeToRunTask", 1200))
                if retcode != 0:
                    logger.warning(f"Unity process exited with code {retcode}")
            except subprocess.TimeoutExpired:
                logger.error("Unity process timed out, killing process")
                proc.kill()
                proc.wait()
                return {"fitness": 0}
            except OSError as error:
                logger.error(f"Failed to launch Unity: {error}")
                return {"fitness": 0}

            # --- Read result file ---
            max_fitness = task.get("MaxExpectedValue", 100000)
            if os.path.exists(result_path):
                with open(result_path, "r") as f:
                    result_data = json.load(f)
                fitness = float(result_data.get("fitness", 0))
                diagnostics = {
                    key: value for key, value in result_data.items() if key != "fitness"
                }
                # Clamp to expected range — Unity's int-based fitness computation
                # can overflow to ~2^31 with certain parameter combinations
                if fitness > max_fitness:
                    logger.warning(
                        f"Fitness {fitness} exceeds max expected {max_fitness}, clamping"
                    )
                    # fitness = max_fitness
                if fitness < 0:
                    logger.warning(
                        f"Fitness {fitness} is negative (likely overflow), clamping to 0"
                    )
                    # fitness = 0
                logger.info(f"Neuroevolution result: fitness={fitness}")

                # --- Copy best genome if exported by Unity ---
                genome_path = os.path.join(tmpdir, "best_genome.json")
                if os.path.exists(genome_path):
                    import shutil

                    genome_output_dir = os.path.join(
                        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "results",
                    )
                    os.makedirs(genome_output_dir, exist_ok=True)
                    dest = os.path.join(genome_output_dir, "best_genome.json")
                    shutil.copy2(genome_path, dest)
                    logger.info(f"Best genome copied to: {dest}")

                return {"fitness": fitness, "parameter_control_info": diagnostics}
            else:
                raise RuntimeError(f"Result file not found at {result_path}")

    except Exception as error:
        logger.error(
            f"Error in neuroevolution task with parameters "
            f"{task.get('parameters', 'N/A')}: {error}"
        )
        return {"fitness": 0}


def neuroevolution_hie_activation(task: dict):
    """
    BRISE worker function for Unity neuroevolution parameter tuning.

    Flow:
    1. Write BRISE-suggested parameters to a JSON config file
    2. Launch Unity headless build via subprocess
    3. Unity reads config, runs simulation, writes fitness to result file
    4. Worker reads fitness from result file and returns it to BRISE
    """
    import json
    import os
    import subprocess
    import sys
    import tempfile
    import time

    logger = logging.getLogger(__name__)

    # Path to the Unity headless build executable
    # Adjust this path to where the Unity build is located / mounted in the worker container
    UNITY_BUILD_PATH = os.environ.get(
        "UNITY_BUILD_PATH",
        "/Users/malte/Develop/neuroevolution_DOTS/UTY_BUILD.app/Contents/MacOS/NeuroEvolution",
    )

    try:
        params = task["parameters"]
        scenario = task["Scenario"]

        unity_params = {k: v for k, v in params.items()}

        # Fix some parameter that should not be tuned
        unity_params["population"] = 4096
        unity_params["stepsPerGeneration"] = 2000
        unity_params["stepsPerDispatch"] = unity_params["stepsPerGeneration"]
        unity_params["stopAgentIfReachGoal"] = 1

        unity_params["runSelectionAndReproduction"] = 1
        unity_params["randomGen0ConnectionSize"] = 0

        unity_params["selectFromAllSpawnPoints"] = 1
        unity_params["selectTopSurvivors"] = int(unity_params["population"] * 0.25)

        # Fix eval weights to sensible defaults (not worth tuning with 100-config budget)
        unity_params["evalReachGoal"] = 50000
        unity_params["evalDistanceFromGoal"] = 800
        unity_params["evalRelativeDistanceFromGoal"] = 500
        unity_params["evalTimeToReachGoal"] = 1400
        unity_params["evalGroundsCovered"] = 0
        unity_params["evalNumberOfNodes"] = 0
        unity_params["evalDistanceTraveled"] = -1000

        # Set non-zero lower bounds for speed/sensor params to avoid dead agents
        unity_params["maxAgentSpeed"] = max(
            unity_params.get("maxAgentSpeed", 0.005), 0.001
        )
        unity_params["maxAgentTurn"] = max(unity_params.get("maxAgentTurn", 0.25), 0.01)
        unity_params["pointSensorDistance"] = max(
            unity_params.get("pointSensorDistance", 0.075), 0.01
        )
        unity_params["raySensorDistance"] = max(
            unity_params.get("raySensorDistance", 0.2), 0.01
        )

        def category_name(value):
            return str(value).rsplit(".", 1)[-1]

        activation_map = {
            "SIdentity": "Identity",
            "STanh": "Tanh",
            "SRelu": "Relu",
            "HIdentity": "Identity",
            "HTanh": "Tanh",
            "HRelu": "Relu",
            "OIdentity": "Identity",
            "OTanh": "Tanh",
            "ORelu": "Relu",
        }

        activation_mode = category_name(params["controllerActivationMode"])

        if activation_mode == "Shared":
            activation = activation_map[
                category_name(params["sharedControllerActivation"])
            ]
            unity_params["hiddenNeuronActivationFunc"] = activation
            unity_params["outputNeuronActivationFunc"] = activation

        elif activation_mode == "Separate":
            unity_params["hiddenNeuronActivationFunc"] = activation_map[
                category_name(params["separateHiddenActivation"])
            ]
            unity_params["outputNeuronActivationFunc"] = activation_map[
                category_name(params["separateOutputActivation"])
            ]

        else:
            raise ValueError(f"Unknown activation mode: {activation_mode}")

        # --- Create temp directory for config/result exchange ---
        with tempfile.TemporaryDirectory(prefix="brise_neuro_") as tmpdir:
            config_path = os.path.join(tmpdir, "brise_config.json")
            result_path = os.path.join(tmpdir, "brise_result.json")

            # --- Write config file for Unity ---
            config = {
                "parameters": unity_params,
                "scenario": scenario,
                "resultPath": result_path,
            }
            with open(config_path, "w") as f:
                json.dump(config, f, indent=2)

            logger.info(f"Neuroevolution config written to {config_path}")
            logger.info(f"Parameters: {unity_params}")

            # Launch Unity headless build
            command = [
                UNITY_BUILD_PATH,
                "-batchmode",
                "--brise-config",
                config_path,
                "--simulation-mode",
                "DotsParallel",
                "--batch-size",
                "64",
            ]

            logger.info(f"Launching Unity: {' '.join(command)}")

            try:
                proc = subprocess.Popen(command)
                retcode = proc.wait(timeout=task.get("MaxTimeToRunTask", 1200))
                if retcode != 0:
                    logger.warning(f"Unity process exited with code {retcode}")
            except subprocess.TimeoutExpired:
                logger.error("Unity process timed out, killing process")
                proc.kill()
                proc.wait()
                return {"fitness": 0}
            except OSError as error:
                logger.error(f"Failed to launch Unity: {error}")
                return {"fitness": 0}

            # --- Read result file ---
            max_fitness = task.get("MaxExpectedValue", 100000)
            if os.path.exists(result_path):
                with open(result_path, "r") as f:
                    result_data = json.load(f)
                fitness = float(result_data.get("fitness", 0))
                diagnostics = {
                    key: value for key, value in result_data.items() if key != "fitness"
                }
                # Clamp to expected range — Unity's int-based fitness computation
                # can overflow to ~2^31 with certain parameter combinations
                if fitness > max_fitness:
                    logger.warning(
                        f"Fitness {fitness} exceeds max expected {max_fitness}, clamping"
                    )
                #    fitness = max_fitness
                if fitness < 0:
                    logger.warning(
                        f"Fitness {fitness} is negative (likely overflow), clamping to 0"
                    )
                #     fitness = 0
                logger.info(f"Neuroevolution result: fitness={fitness}")

                # --- Copy best genome if exported by Unity ---
                genome_path = os.path.join(tmpdir, "best_genome.json")
                if os.path.exists(genome_path):
                    import shutil

                    genome_output_dir = os.path.join(
                        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "results",
                    )
                    os.makedirs(genome_output_dir, exist_ok=True)
                    dest = os.path.join(genome_output_dir, "best_genome.json")
                    shutil.copy2(genome_path, dest)
                    logger.info(f"Best genome copied to: {dest}")

                return {"fitness": fitness, "parameter_control_info": diagnostics}
            else:
                raise RuntimeError(f"Result file not found at {result_path}")

    except Exception as error:
        logger.error(
            f"Error in neuroevolution task with parameters "
            f"{task.get('parameters', 'N/A')}: {error}"
        )
        return {"fitness": 0}


def neuroevolution_hie_topology(task: dict):
    """
    BRISE worker function for Unity neuroevolution parameter tuning.

    Flow:
    1. Write BRISE-suggested parameters to a JSON config file
    2. Launch Unity headless build via subprocess
    3. Unity reads config, runs simulation, writes fitness to result file
    4. Worker reads fitness from result file and returns it to BRISE
    """
    import json
    import os
    import subprocess
    import sys
    import tempfile
    import time

    logger = logging.getLogger(__name__)

    # Path to the Unity headless build executable
    # Adjust this path to where the Unity build is located / mounted in the worker container
    UNITY_BUILD_PATH = os.environ.get(
        "UNITY_BUILD_PATH",
        "/Users/malte/Develop/neuroevolution_DOTS/UTY_BUILD.app/Contents/MacOS/NeuroEvolution",
    )

    try:
        params = task["parameters"]
        scenario = task["Scenario"]

        # --- Map NominalHyperparameter category paths to Unity enum values ---
        # BRISE sends e.g. "Context.SearchSpace.hiddenNeuronActivationFunc.HTanh"
        # Unity expects "Tanh"

        unity_params = {k: v for k, v in params.items()}

        # Fix some parameter that should not be tuned
        unity_params["population"] = 4096
        unity_params["stepsPerGeneration"] = 2000
        unity_params["stepsPerDispatch"] = unity_params["stepsPerGeneration"]
        unity_params["stopAgentIfReachGoal"] = 1

        unity_params["runSelectionAndReproduction"] = 1
        unity_params["randomGen0ConnectionSize"] = 0

        unity_params["selectFromAllSpawnPoints"] = 1
        unity_params["selectTopSurvivors"] = int(unity_params["population"] * 0.25)

        # Fix eval weights to sensible defaults (not worth tuning with 100-config budget)
        unity_params["evalReachGoal"] = 50000
        unity_params["evalDistanceFromGoal"] = 800
        unity_params["evalRelativeDistanceFromGoal"] = 500
        unity_params["evalTimeToReachGoal"] = 1400
        unity_params["evalGroundsCovered"] = 0
        unity_params["evalNumberOfNodes"] = 0
        unity_params["evalDistanceTraveled"] = -1000

        # Set non-zero lower bounds for speed/sensor params to avoid dead agents
        unity_params["maxAgentSpeed"] = max(
            unity_params.get("maxAgentSpeed", 0.005), 0.001
        )
        unity_params["maxAgentTurn"] = max(unity_params.get("maxAgentTurn", 0.25), 0.01)
        unity_params["pointSensorDistance"] = max(
            unity_params.get("pointSensorDistance", 0.075), 0.01
        )
        unity_params["raySensorDistance"] = max(
            unity_params.get("raySensorDistance", 0.2), 0.01
        )

        def category_name(value):
            return str(value).rsplit(".", 1)[-1]

        topology_strategy = category_name(params["initialTopologyStrategy"])

        if topology_strategy == "Fixed":
            unity_params["randomGen0ConnectionSize"] = 0
            unity_params["maxGen0ConnectionSize"] = int(
                params["fixedInitialConnectionCount"]
            )

        elif topology_strategy == "Random":
            unity_params["randomGen0ConnectionSize"] = 1
            unity_params["maxGen0ConnectionSize"] = int(
                params["randomMaximumConnectionCount"]
            )

        else:
            raise ValueError(f"Unknown initial topology strategy: {topology_strategy}")

        # Fix activation function to best
        unity_params["hiddenNeuronActivationFunc"] = "Tanh"
        unity_params["outputNeuronActivationFunc"] = "Tanh"

        # --- Create temp directory for config/result exchange ---
        with tempfile.TemporaryDirectory(prefix="brise_neuro_") as tmpdir:
            config_path = os.path.join(tmpdir, "brise_config.json")
            result_path = os.path.join(tmpdir, "brise_result.json")

            # --- Write config file for Unity ---
            config = {
                "parameters": unity_params,
                "scenario": scenario,
                "resultPath": result_path,
            }
            with open(config_path, "w") as f:
                json.dump(config, f, indent=2)

            logger.info(f"Neuroevolution config written to {config_path}")
            logger.info(f"Parameters: {unity_params}")

            # --- Launch Unity headless build ---
            # -batchmode: run without GUI interaction
            # Do NOT use -nographics: compute shaders require a GPU context
            command = [
                UNITY_BUILD_PATH,
                "-batchmode",
                "--brise-config",
                config_path,
                "--simulation-mode",
                "DotsParallel",
                "--batch-size",
                "64",
            ]

            logger.info(f"Launching Unity: {' '.join(command)}")

            try:
                proc = subprocess.Popen(command)
                retcode = proc.wait(timeout=task.get("MaxTimeToRunTask", 1200))
                if retcode != 0:
                    logger.warning(f"Unity process exited with code {retcode}")
            except subprocess.TimeoutExpired:
                logger.error("Unity process timed out, killing process")
                proc.kill()
                proc.wait()
                return {"fitness": 0}
            except OSError as error:
                logger.error(f"Failed to launch Unity: {error}")
                return {"fitness": 0}

            # --- Read result file ---
            max_fitness = task.get("MaxExpectedValue", 100000)
            if os.path.exists(result_path):
                with open(result_path, "r") as f:
                    result_data = json.load(f)
                fitness = float(result_data.get("fitness", 0))
                diagnostics = {
                    key: value for key, value in result_data.items() if key != "fitness"
                }
                # Clamp to expected range — Unity's int-based fitness computation
                # can overflow to ~2^31 with certain parameter combinations
                if fitness > max_fitness:
                    logger.warning(
                        f"Fitness {fitness} exceeds max expected {max_fitness}, clamping"
                    )
                #    fitness = max_fitness
                if fitness < 0:
                    logger.warning(
                        f"Fitness {fitness} is negative (likely overflow), clamping to 0"
                    )
                #     fitness = 0
                logger.info(f"Neuroevolution result: fitness={fitness}")

                # --- Copy best genome if exported by Unity ---
                genome_path = os.path.join(tmpdir, "best_genome.json")
                if os.path.exists(genome_path):
                    import shutil

                    genome_output_dir = os.path.join(
                        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "results",
                    )
                    os.makedirs(genome_output_dir, exist_ok=True)
                    dest = os.path.join(genome_output_dir, "best_genome.json")
                    shutil.copy2(genome_path, dest)
                    logger.info(f"Best genome copied to: {dest}")

                return {"fitness": fitness, "parameter_control_info": diagnostics}
            else:
                raise RuntimeError(f"Result file not found at {result_path}")

    except Exception as error:
        logger.error(
            f"Error in neuroevolution task with parameters "
            f"{task.get('parameters', 'N/A')}: {error}"
        )
        return {"fitness": 0}
