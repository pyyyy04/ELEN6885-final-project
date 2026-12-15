def run_fixed(env, seed, green=30):
    env.reset(seed)
    done = False
    while not done:
        a = (1 - env.g) if env.green_t >= green else env.g  # alternate phases every `green` seconds
        _, _, done, _ = env.step(a)
    return env.metrics()


def mp_action(env):
    """Compare the archived float32 sums. Only an exact tie favors north–south."""
    counts = env.last_cv[0:8:2]  # normalized visible counts, including moving vehicles
    ns, ew = counts[0] + counts[1], counts[2] + counts[3]
    return 0 if ns >= ew else 1


def run_mp(env, seed, *, policy=mp_action):
    """Run the published Max-Pressure rule or a supplied sensitivity check."""
    env.reset(seed)
    done = False
    while not done:
        _, _, done, _ = env.step(policy(env))
    return env.metrics()
