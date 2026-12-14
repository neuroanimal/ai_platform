from ai_platform.backend.service_layer.ai_algorithms import QLearningAgent

agent = QLearningAgent("FrozenLake-v1", is_slippery=False, seed=0)
agent.train(episodes=1000)
print("mean return (greedy), std:", agent.evaluate(episodes=20))
