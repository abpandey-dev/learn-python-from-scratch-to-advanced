from lib import *

THEORY("Which RL method when?", """
<table>
<tr><th>Situation</th><th>Good choice</th></tr>
<tr><td>One decision repeated, no state (ads, A/B tests)</td><td>bandits: ε-greedy, UCB, Thompson sampling</td></tr>
<tr><td>Small problem, model known</td><td>value or policy iteration</td></tr>
<tr><td>Discrete actions, cheap simulator (Atari, board games)</td><td>DQN variants; AlphaZero-style search for games</td></tr>
<tr><td>Continuous control (robot arms, locomotion)</td><td>PPO in massively parallel simulation; SAC or TD3 when samples are costly</td></tr>
<tr><td>Learning from logged data only</td><td>offline RL (CQL, IQL) or behaviour cloning</td></tr>
<tr><td>Aligning an LLM with preferences</td><td>DPO, or reward model + PPO; GRPO with verifiable rewards for reasoning</td></tr>
</table>
""")

FAQ("What's the difference between on-policy and off-policy?", "<p>On-policy methods (SARSA, PPO) learn from data collected by the current policy and must discard old data. Off-policy methods (Q-learning, DQN, SAC) can learn the greedy or target policy from data any policy collected, so they reuse a replay buffer and are more sample-efficient.</p>")
FAQ("Why does Q-learning with neural networks become unstable?", "<p>The 'deadly triad': function approximation, bootstrapping and off-policy data together can diverge. Replay buffers, slowly updated target networks and Double DQN (which reduces overestimation from the max) keep it stable.</p>")
FAQ("What's the exploration-exploitation trade-off?", "<p>Exploiting picks what looks best now; exploring gathers information that may reveal something better. Too little exploration gets stuck on a poor action; too much wastes reward. ε-greedy, UCB bonuses, entropy bonuses and Thompson sampling balance it.</p>")
FAQ("Why does PPO clip the ratio?", "<p>Policy-gradient estimates are only accurate near the policy that collected the data. Clipping the ratio π_new/π_old to [1−ε, 1+ε] removes the incentive to move further, so the same batch can be reused for several epochs safely.</p>")
FAQ("How do robots trained in simulation work in the real world?", "<p>Sim-to-real transfer: domain randomisation (vary friction, mass, lighting, delays), system identification to match the simulator to the robot, and sometimes fine-tuning on real data. Massively parallel GPU simulators make billions of steps practical.</p>")
FAQ("What is reward hacking?", "<p>The agent finds a way to score highly that the designer didn't intend: looping for points in a game, or an LLM writing long flattering answers a reward model likes. Defences are better reward design, KL penalties to a reference policy, and human review of behaviour.</p>")
