import numpy as np
import matplotlib.pyplot as plt
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from environment import IrrigationEnv
from dqn_agent import DQNAgent

# Make folders if not exist
os.makedirs("models", exist_ok=True)
os.makedirs("results", exist_ok=True)

env = IrrigationEnv()
state_size = 6  # 6 values in state
action_size = 4  # 0,1,2,3
agent = DQNAgent(state_size, action_size)

EPISODES = 200
rewards_per_episode = []
water_per_episode = []
stress_per_episode = []

print("Training Started... This will take 1-2 minutes")

for episode in range(EPISODES):
    state = env.reset()
    total_reward = 0

    for day in range(30):  # 30 days per episode
        action = agent.act(state)
        next_state, reward, done, _ = env.step(action)
        agent.remember(state, action, reward, next_state, done)
        agent.replay()
        state = next_state
        total_reward += reward
        if done:
            break

    agent.update_target()
    rewards_per_episode.append(total_reward)
    water_per_episode.append(env.total_water_used)
    stress_per_episode.append(env.stress_days)

    if (episode+1) % 20 == 0:
        avg_reward = np.mean(rewards_per_episode[-20:])
        avg_water = np.mean(water_per_episode[-20:])
        print(f"Episode {episode+1}/{EPISODES} | Avg Reward: {avg_reward:.1f} | Avg Water: {avg_water:.1f}mm | Epsilon: {agent.epsilon:.2f}")

# Save trained model
agent.save("models/dqn_model.pth")
print("Model Saved to models/dqn_model.pth")

# Save results for your PPT Graph
np.save("results/rewards.npy", np.array(rewards_per_episode))
np.save("results/water.npy", np.array(water_per_episode))

# Plot Graph - This graph you will put in PPT
plt.figure(figsize=(10, 4))
plt.plot(rewards_per_episode)
plt.title("DQN Learning Curve - Reward Increases Over Time")
plt.xlabel("Episode")
plt.ylabel("Total Reward")
plt.grid(True)
plt.savefig("results/training_curve.png")
print("Graph Saved to results/training_curve.png")
plt.show()