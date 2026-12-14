from ai_platform.backend.service_layer.ai_algorithms import GeneticAlgorithm

ga = GeneticAlgorithm(lambda v: sum(x * x for x in v), bounds=[(-5, 5)] * 3,
                      generations=40, seed=1)             # minimise the sphere function
res = ga.run()
print("best:", [round(v, 3) for v in res.best], "fitness:", round(res.best_fitness, 5))
