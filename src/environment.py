import numpy as np
import gymnasium as gym
from gymnasium import spaces

class IrrigationEnv(gym.Env):
    def __init__(self):
        super().__init__()
        # THIS WAS MISSING - This fixes your error
        self.observation_space = spaces.Box(low=0, high=100, shape=(6,), dtype=np.float32)
        self.action_space = spaces.Discrete(4) # 0=No water, 1=Light, 2=Medium, 3=Heavy

        self.soil_moisture = 50
        self.day = 0
        self.max_days = 30

    def reset(self, seed=None):
        super().reset(seed=seed)
        self.soil_moisture = 50
        self.day = 0
        return self._get_state(), {}

    def _get_state(self):
        temp = 28 + np.random.randn()*2
        rain = max(0, np.random.randn()*2)
        humidity = 60 + np.random.randn()*5
        growth = min(100, self.day * 3)
        return np.array([self.soil_moisture, temp, rain, humidity, growth,self.day], dtype=np.float32)

    def step(self, action):
        water_amounts = [0, 3, 6, 10]
        water = water_amounts[action]
        self.soil_moisture = self.soil_moisture + water - 5 + np.random.randn()*1
        self.soil_moisture = np.clip(self.soil_moisture, 0, 100)
        self.day += 1

        # Reward: Keep moisture 40-70, save water
        if 40 <= self.soil_moisture <= 70:
            reward = 10 - water*0.5
        else:
            reward = -10

        done = self.day >= self.max_days
        return self._get_state(), reward, done, False, {}

    def render(self):
        print(f"Day {self.day} Moisture {self.soil_moisture:.1f}")