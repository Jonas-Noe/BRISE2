import pygmo as pg
import numpy as np
from matplotlib import pyplot as plt
import yaml
import os

def wfg(prob_id, dim_dvs=2, dim_obj=2, pop_creator=None, do_plot=True):
    wfg = pg.wfg(prob_id=prob_id, dim_dvs=dim_dvs, dim_obj=dim_obj, dim_k=dim_obj-1)
    problem = pg.problem(wfg)
    pop = None

    if pop_creator is None:
        pop = pg.population(problem)

        # Grid Sampling
        scale = 70.0
        scale = 10.0
        for x in range(int(problem.get_bounds()[1][0] * scale)):
            for x2 in range(int(problem.get_bounds()[1][1] * scale)):
                pop.push_back([x * (1 / scale), x2 * (1 / scale)])
    else:
        # Provided algorithm
        pop = pop_creator(problem)

    pf = pg.non_dominated_front_2d(pop.get_f())
    best_front = pop.get_f()[pf]

    #print("Non Dominated:", best_front)
    if do_plot:
        plot(best_front)
    return pop

def plot_best_front(pop, title=None, show=True, save=False):
    pf = pg.non_dominated_front_2d(pop.get_f())
    best_front = pop.get_f()[pf]

    plot(best_front, title=title, show=show, save=save)

def plot(best_front, title=None, show=True, save=False):
    plt.clf()
    plt.scatter([x[0] for x in best_front], [x[1] for x in best_front])

    if title is not None:
        plt.title(title)

    if show:
        plt.show()

    if save and title is not None:
        plt.savefig("Results/" + title + ".png")

def nsga2(problem, gen=500, pop_size=100):
    pop = pg.population(problem, size=pop_size, seed=42)
    algo = pg.algorithm(pg.nsga2(gen=gen))
    return algo.evolve(pop)

def calc_relative_hv():
    baseline = wfg(8, 2, 2, lambda problem: nsga2(problem, 1000), do_plot=False)
    ref_point = np.amax(np.array(baseline.get_f()), axis=0).tolist()
    base_hv = pg.hypervolume(baseline).compute(ref_point)
    print(base_hv)
    grid = wfg(8, 2, 2, do_plot=False)
    ref_point = np.amax(np.array(grid.get_f()), axis=0).tolist()
    grid_hv = pg.hypervolume(grid).compute(ref_point)
    print(grid_hv)
    print(grid_hv / base_hv * 100)

def create_population_from_result(file, problem):
    p = pg.population(problem)
    with open(file, "r") as f:
        data = yaml.full_load(f)
        for config in data["Evaluated Configurations"]:
            params = config["_parameters"]
            p.push_back([x for x in params.values()])

    #print(p)
    return p

def plot_results(problem, prefix=None):
    for filename in os.listdir("Results"):
        if not filename.endswith(".yaml"):
            continue

        if prefix is not None and not filename.startswith(prefix):
            continue

        p = create_population_from_result("Results/" + filename, problem)
        plot_best_front(p, title=filename, show=False, save=True)

def plot_wfg_results(problem_id:int):
    pop = wfg(problem_id, 2, 2, do_plot=False)
    plot_results(pop.problem, "wfg_" + str(problem_id))

#calc_relative_hv()
#pop = wfg(1, 2, 2, lambda problem: nsga2(problem, 5000))
#wfg(8, 2, 2, lambda problem: nsga2(problem, 1000))
#exit()
plot_wfg_results(8)


