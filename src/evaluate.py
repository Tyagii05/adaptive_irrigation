import numpy as np
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from environment import IrrigationEnv
from dqn_agent import DQNAgent

env = IrrigationEnv()
agent = DQNAgent(6, 4)
agent.load("models/dqn_model.pth")
agent.epsilon = 0  # No exploration, only best action

def run_policy(policy_name, episodes=20):
    total_water = 0
    total_stress = 0
    total_reward = 0
    for _ in range(episodes):
        state = env.reset()
        for day in range(30):
            if policy_name == "DQN":
                action = agent.act(state)
            elif policy_name == "Traditional":
                action = 2  # Farmer always gives Medium water every day
            elif policy_name == "Threshold":
                # Sensor rule: if moisture < 40, irrigate medium
                action = 2 if env.soil_moisture < 40 else 0
            next_state, reward, done, _ = env.step(action)
            state = next_state
            total_reward += reward
            if done:
                break
        total_water += env.total_water_used
        total_stress += env.stress_days
    return total_water/episodes, total_stress/episodes, total_reward/episodes

print("Evaluating... Comparing 3 Methods (20 episodes each)")
dqn_water, dqn_stress, dqn_reward = run_policy("DQN")
trad_water, trad_stress, trad_reward = run_policy("Traditional")
thresh_water, thresh_stress, thresh_reward = run_policy("Threshold")

print("\n========== FINAL RESULTS FOR PPT ==========")
print(f"DQN Agent      : Water {dqn_water:.1f}mm | Stress Days {dqn_stress:.1f} | Reward {dqn_reward:.1f}")
print(f"Traditional    : Water {trad_water:.1f}mm | Stress Days {trad_stress:.1f} | Reward {trad_reward:.1f}")
print(f"Threshold Rule : Water {thresh_water:.1f}mm | Stress Days {thresh_stress:.1f} | Reward {thresh_reward:.1f}")
saving = (trad_water - dqn_water) / trad_water * 100
print(f"\n>>> DQN SAVES {saving:.1f}% WATER vs Traditional Farmer! <<<")
print("============================================")