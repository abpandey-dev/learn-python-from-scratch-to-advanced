from lib import *
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "Learning by trial and error", """
<p>In <b>reinforcement learning</b> an <b>agent</b> acts in an <b>environment</b>, gets a <b>reward</b>, and learns a <b>policy</b> that collects as much reward as possible over time. Nobody labels the right action: the agent has to try things and work out which actions led to the reward later. This shows up in:</p>
<table>
<tr><th>Area</th><th>Example</th></tr>
<tr><td>Robotics</td><td>locomotion and grasping trained in simulation (MuJoCo, Isaac Gym), then moved to real hardware</td></tr>
<tr><td>Games</td><td>AlphaGo / AlphaZero, Atari DQN, OpenAI Five, game-testing bots</td></tr>
<tr><td>LLMs</td><td>RLHF and reasoning models trained with rewards from preference models or verifiers</td></tr>
<tr><td>Operations</td><td>ad bidding, recommendations, cooling data centres, chip placement</td></tr>
</table>
<p>The simplest case has one state and many actions: a <b>multi-armed bandit</b>. It already shows the core tension: <b>explore</b> (try arms to learn about them) or <b>exploit</b> (pull the arm that looks best).</p>
<ul>
<li><b>ε-greedy</b>: explore at random with probability ε.</li>
<li><b>UCB</b>: add a bonus for uncertainty, so rarely tried arms get tried.</li>
<li><b>Regret</b>: the reward lost compared with always pulling the best arm. Good strategies make it grow like log t, not t.</li>
</ul>
<p>Bandits power A/B testing that adapts as it goes and many recommendation systems.</p>
""", practice=["ε-Greedy Action Choice", "Update Action Values Incrementally", "Upper Confidence Bound (UCB1)", "Measure Regret"])


@LD
def bandit_regret():
    rng = np.random.default_rng(0)
    means = np.array([0.2, 0.5, 0.7])
    T = 2000
    fig, ax = plt.subplots(figsize=(6, 3))
    for name in ["random", "ε-greedy (0.1)", "UCB1"]:
        q, n, reg, total = np.zeros(3), np.zeros(3), [], 0.0
        for t in range(1, T + 1):
            if name == "random":
                a = rng.integers(3)
            elif name.startswith("ε"):
                a = rng.integers(3) if rng.random() < 0.1 else int(np.argmax(q))
            else:
                a = int(np.argmin(n)) if (n == 0).any() else int(np.argmax(q + np.sqrt(2 * np.log(t) / n)))
            r = float(rng.random() < means[a])
            n[a] += 1
            q[a] += (r - q[a]) / n[a]
            total += means.max() - means[a]
            reg.append(total)
        ax.plot(reg, label=name)
    ax.set_xlabel("pulls"); ax.set_ylabel("cumulative regret"); ax.legend()
    ax.set_title("Exploring cleverly keeps regret low")
    fig.tight_layout()


LESSON("Core", "MDPs and the Bellman equations", """
<p>A <b>Markov decision process</b> has states, actions, transition probabilities P(s'|s,a), rewards and a discount γ. The <b>return</b> G = r₀ + γr₁ + γ²r₂ + … adds up future reward, valuing the near future more.</p>
<ul>
<li><b>V<sup>π</sup>(s)</b>: expected return from s following policy π. <b>Q<sup>π</sup>(s, a)</b>: the same, after first taking action a.</li>
<li>The <b>Bellman equation</b> says a state's value is the immediate reward plus the discounted value of where you land: V(s) = Σ<sub>a</sub> π(a|s) Σ<sub>s'</sub> P(s'|s,a)[r + γV(s')].</li>
<li>When the model is known, <b>dynamic programming</b> solves it: <b>policy evaluation</b> (a linear system), <b>value iteration</b> (repeat the Bellman optimality update) and <b>policy iteration</b> (evaluate, act greedily, repeat).</li>
</ul>
<p>The practice questions use a 4-state slippery corridor: moving right reaches the goal in state 3, but each move slips the other way 10% of the time.</p>
<pre><code class="py">import gymnasium as gym
env = gym.make("FrozenLake-v1", is_slippery=True)
P = env.unwrapped.P          # P[s][a] = [(prob, next_state, reward, done), ...] — the same format
</code></pre>
""", practice=["Discounted Return", "Returns-to-Go for Every Step", "Evaluate a Policy", "Value Iteration", "Policy Iteration", "From Values to Action Values"])


LESSON("Core", "Learning without a model: Monte Carlo, TD and Q-learning", """
<p>Usually you don't know P. <b>Model-free</b> methods learn from experience:</p>
<table>
<tr><th>Method</th><th>Update target</th><th>Notes</th></tr>
<tr><td>Monte Carlo</td><td>the full return G</td><td>unbiased, high variance, waits for the episode to end</td></tr>
<tr><td>TD(0)</td><td>r + γV(s')</td><td>learns every step by <b>bootstrapping</b> from its own estimate</td></tr>
<tr><td>SARSA</td><td>r + γQ(s', a') with the action actually taken</td><td>on-policy: learns the value of the exploring policy, so it's more careful near cliffs</td></tr>
<tr><td>Q-learning</td><td>r + γ max<sub>a'</sub> Q(s', a')</td><td>off-policy: learns the greedy policy while exploring</td></tr>
</table>
<p><b>DQN</b> replaces the Q table with a neural network (Atari from pixels). Two tricks make it stable: an <b>experience replay buffer</b> (train on random past transitions, not correlated consecutive ones) and a <b>target network</b> that is updated slowly. Double DQN, dueling heads and prioritised replay improve it further.</p>
<pre><code class="py">from stable_baselines3 import DQN
model = DQN("MlpPolicy", "CartPole-v1", buffer_size=50_000, learning_starts=1_000, verbose=0)
model.learn(total_timesteps=50_000)
</code></pre>
""", practice=["Monte Carlo Value Estimates", "TD(0) Learning", "Q-Learning", "SARSA vs Q-Learning", "An Experience Replay Buffer"])


LESSON("Advanced", "Policy gradients, actor-critic and PPO", """
<p>Instead of learning values and acting greedily, <b>policy-gradient</b> methods adjust the policy directly. REINFORCE pushes up the log-probability of each action in proportion to how good it turned out: ∇J = E[∇log π(a|s) · G]. This handles continuous actions (robot joints) and stochastic policies naturally.</p>
<ul>
<li>Raw returns are noisy. Subtracting a <b>baseline</b> V(s) gives the <b>advantage</b> A = G − V(s), lowering variance without biasing the gradient. A learned V is the <b>critic</b>; the policy is the <b>actor</b>.</li>
<li><b>GAE</b> blends one-step TD errors and full returns with λ, trading bias for variance (λ ≈ 0.95 is common).</li>
<li><b>PPO</b> clips the probability ratio between new and old policy, so each batch can be reused for several epochs without the policy jumping too far. It is the default for robotics simulation, games and RLHF. <b>SAC</b> (off-policy, entropy-regularised) is the usual pick for continuous control when samples are expensive.</li>
</ul>
<pre><code class="py">from stable_baselines3 import PPO
model = PPO("MlpPolicy", "Pendulum-v1", n_steps=2048, gae_lambda=0.95, clip_range=0.2)
model.learn(total_timesteps=200_000)
</code></pre>
""", practice=["The Policy-Gradient Step", "Advantages With a Baseline", "Generalised Advantage Estimation", "PPO's Clipped Objective"])


LESSON("Advanced", "RLHF and RL for language models", """
<p>RLHF turns human preferences into a reward signal for an LLM:</p>
<ol>
<li><b>Supervised fine-tune</b> on good demonstrations.</li>
<li>Train a <b>reward model</b> on pairs where people picked the better answer (Bradley–Terry loss −log σ(r<sub>chosen</sub> − r<sub>rejected</sub>)).</li>
<li>Optimise the policy with <b>PPO</b> against that reward, minus a <b>KL penalty</b> to the reference model so it doesn't drift into reward hacking or gibberish.</li>
</ol>
<p><b>DPO</b> skips the reward model and RL loop, optimising the preference pairs directly; it is simpler and widely used. <b>GRPO</b> and RL from verifiable rewards (unit tests, maths answers) train today's reasoning models.</p>
<pre><code class="py">from trl import DPOConfig, DPOTrainer
trainer = DPOTrainer(model=model, ref_model=None, args=DPOConfig(beta=0.1, output_dir="dpo"),
                     train_dataset=pairs, processing_class=tokenizer)   # columns: prompt, chosen, rejected
trainer.train()
</code></pre>
<p>Watch for <b>reward hacking</b> in every RL system: the agent maximises the reward you wrote, not the goal you meant.</p>
""", practice=["Train a Reward Model for RLHF"])
