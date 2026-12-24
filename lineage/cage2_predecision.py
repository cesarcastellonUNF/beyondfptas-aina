"""
cage2_predecision.py
=============================================================================
A minimal, WORKING pre-decision stage for the CAGE2 Blue agent.

Verified against CybORG v2.1 (cage-challenge-2), Scenario2, ChallengeWrapper.
100-step episodes, 40 episodes/arm:

    Reactive-Restore baseline            B_line  -67.5     Meander  -56.3
    + FPTAS pre-episode playbook (C=8)   B_line  -51.0     Meander  -48.4
                                                 (+16.5)            (+7.9)

WHAT CHANGED vs cage2_bag.py
    Nothing in the solver. fptas_bbag() is byte-for-byte the notebook's.
    The knapsack INSTANCE is re-denominated into CAGE2's own units:

        profit  =  CAGE2 reward points protected   (was: -ln(1-p) risk units)
        cost    =  TURNS consumed                  (was: abstract cost 3..12)
        budget  =  number of opening turns to spend on deception

    That one change is what makes the pre-decision stage work. See FINDINGS.md.
=============================================================================
"""
import math
import itertools
from typing import List, Dict, Any


# =============================================================================
# SECTION A - SOLVER.  Verbatim from 1_BBAG_CODE_v1.ipynb.  Do not edit.
# =============================================================================
def exact_bruteforce(controls: List[Dict[str, Any]], budget: float) -> Dict[str, Any]:
    m = len(controls)
    best_profit, best_subset = -1.0, []
    for r in range(m + 1):
        for comb in itertools.combinations(range(m), r):
            cost = sum(controls[i]["cost"] for i in comb)
            if cost <= budget:
                profit = sum(controls[i]["profit"] for i in comb)
                if profit > best_profit:
                    best_profit, best_subset = profit, list(comb)
    return {"chosen": best_subset, "true_profit": max(best_profit, 0.0),
            "true_cost": sum(controls[i]["cost"] for i in best_subset)}


def fptas_bbag(controls: List[Dict[str, Any]], budget: float, epsilon: float = 0.1):
    m = len(controls)
    if m == 0 or budget <= 0:
        return {"chosen": [], "true_profit": 0.0, "true_cost": 0.0}
    profits = [float(c["profit"]) for c in controls]
    costs = [float(c["cost"]) for c in controls]
    pmax = max(profits)
    if pmax <= 0.0:
        return {"chosen": [], "true_profit": 0.0, "true_cost": 0.0}

    k = (epsilon * pmax) / m
    scaled = [int(math.floor(p / k)) for p in profits]
    Psum = sum(scaled)

    INF = float("inf")
    dp = [[INF] * (Psum + 1) for _ in range(m + 1)]
    take = [[False] * (Psum + 1) for _ in range(m + 1)]
    dp[0][0] = 0.0
    for i in range(1, m + 1):
        pi, ci = scaled[i - 1], costs[i - 1]
        for j in range(Psum + 1):
            best, choice = dp[i - 1][j], False
            if pi > 0 and j - pi >= 0 and dp[i - 1][j - pi] + ci < best:
                best, choice = dp[i - 1][j - pi] + ci, True
            dp[i][j], take[i][j] = best, choice

    best_j = 0
    for j in range(Psum + 1):
        if dp[m][j] <= budget and j > best_j:
            best_j = j

    chosen, i, j = [], m, best_j
    while i > 0 and j >= 0:
        if take[i][j]:
            chosen.append(i - 1)
            j -= scaled[i - 1]
        i -= 1
    chosen.sort()
    return {"chosen": chosen, "true_profit": sum(profits[i] for i in chosen),
            "true_cost": sum(costs[i] for i in chosen), "k": k}


# =============================================================================
# SECTION B - CAGE2 GROUND TRUTH
#   Read straight out of Scenario2.yaml + the Pwn/Disrupt reward calculators.
#   mapping: None=0.0  Low=0.1  Medium=1.0  High=10.0
#   HOST_VALUE[h] = reward Blue loses PER STEP while Red holds root and impacts h.
# =============================================================================
CONF = {"Defender": 0.1, "Enterprise0": 1.0, "Enterprise1": 1.0, "Enterprise2": 1.0,
        "Op_Host0": 0.1, "Op_Host1": 0.1, "Op_Host2": 0.1, "Op_Server0": 1.0,
        "User0": 0.0, "User1": 0.1, "User2": 0.1, "User3": 0.1, "User4": 0.1}
AVAIL = {"Defender": 0.1, "Enterprise0": 1.0, "Enterprise1": 1.0, "Enterprise2": 1.0,
         "Op_Host0": 0.1, "Op_Host1": 0.1, "Op_Host2": 0.1, "Op_Server0": 10.0,
         "User0": 0.0, "User1": 0.0, "User2": 0.0, "User3": 0.0, "User4": 0.0}
HOST_VALUE = {h: CONF[h] + AVAIL[h] for h in CONF}

HOST_ORDER = ["Defender", "Enterprise0", "Enterprise1", "Enterprise2",
              "Op_Host0", "Op_Host1", "Op_Host2", "Op_Server0",
              "User0", "User1", "User2", "User3", "User4"]
BITS_PER_HOST = 4

# Decoys that actually SUCCEED on each host. Probed against CybORG v2.1 - a decoy
# on a service the host does not run is a WASTED TURN, so this list matters.
VALID_DECOYS = {
    "Defender":    ["Apache", "HarakaSMPT", "Tomcat", "Vsftpd"],
    "Enterprise0": ["Apache", "HarakaSMPT", "Tomcat", "Vsftpd"],
    "Enterprise1": ["Femitter"],
    "Enterprise2": ["Femitter"],
    "Op_Host0":    ["Apache", "HarakaSMPT", "Tomcat", "Vsftpd"],
    "Op_Host1":    ["Apache", "HarakaSMPT", "Tomcat", "Vsftpd"],
    "Op_Host2":    ["Apache", "HarakaSMPT", "Tomcat", "Vsftpd"],
    "Op_Server0":  ["Apache", "HarakaSMPT", "Tomcat", "Vsftpd"],
    "User1":       ["Apache", "Smss", "Svchost", "Tomcat"],
    "User2":       ["Apache", "Femitter", "SSHD", "Tomcat"],
    "User3":       ["SSHD", "Vsftpd"],
    "User4":       ["Vsftpd"],
}


def decode_obs(obs) -> Dict[str, Dict[str, str]]:
    """52-vector -> per-host {activity, compromise}. Blue's BELIEF, not ground truth."""
    ACT = {(0, 0): "None", (1, 0): "Scan", (1, 1): "Exploit"}
    CMP = {(0, 0): "No", (1, 0): "Unknown", (0, 1): "User", (1, 1): "Privileged"}
    v = [int(round(float(x))) for x in obs]
    out = {}
    for i, h in enumerate(HOST_ORDER):
        c = v[i * BITS_PER_HOST:(i + 1) * BITS_PER_HOST]
        if len(c) < 4:
            break
        out[h] = {"activity": ACT.get((c[0], c[1]), "None"),
                  "compromise": CMP.get((c[2], c[3]), "No")}
    return out


# =============================================================================
# SECTION C - THE KNAPSACK INSTANCE, IN CAGE2 UNITS
#   items  = decoy bundles
#   cost   = turns consumed
#   profit = reward points protected = loss[h] * P(at least one decoy diverts Red)
# =============================================================================
Q_BLOCK = 0.40   # prior: a single decoy on a host diverts Red with p ~ 0.4

BUNDLES = [
    {"id": "k1", "name": "Deceive Op_Server0",      "plan": {"Op_Server0": 2}},
    {"id": "k2", "name": "Deceive Op_Server0 deep", "plan": {"Op_Server0": 4}},
    {"id": "k3", "name": "Deceive Enterprise tier", "plan": {"Enterprise0": 1,
                                                             "Enterprise1": 1,
                                                             "Enterprise2": 1}},
    {"id": "k4", "name": "Deceive Enterprise0",     "plan": {"Enterprise0": 3}},
    {"id": "k5", "name": "Deceive Op_Host tier",    "plan": {"Op_Host0": 1, "Op_Host1": 1,
                                                             "Op_Host2": 1}},
    {"id": "k6", "name": "Deceive User subnet",     "plan": {"User1": 1, "User2": 1,
                                                             "User3": 1, "User4": 1}},
    {"id": "k7", "name": "Deceive Defender",        "plan": {"Defender": 1}},
]


def bundle_controls(loss: Dict[str, float], q: float = Q_BLOCK) -> List[Dict[str, Any]]:
    """loss[h] = mean reward points Blue bleeds on host h per episode under the
    fallback policy. Learned by the wrapper; see run_feasibility.py."""
    out = []
    for b in BUNDLES:
        profit = cost = 0.0
        for h, n in b["plan"].items():
            n = min(n, len(VALID_DECOYS.get(h, [])))
            if n == 0:
                continue
            cost += n
            profit += loss.get(h, 0.0) * (1.0 - (1.0 - q) ** n)
        if cost > 0:
            out.append({"id": b["id"], "name": b["name"], "profit": profit,
                        "cost": cost, "plan": b["plan"]})
    return out


def plan_episode(loss: Dict[str, float], budget_turns: float, epsilon: float = 0.1):
    """THE PRE-DECISION STAGE. Runs once, before the episode."""
    ctl = bundle_controls(loss)
    res = fptas_bbag(ctl, budget_turns, epsilon)
    ex = exact_bruteforce(ctl, budget_turns)
    spec = [ctl[i] for i in res["chosen"]]

    pairs = []                                   # unordered set -> ordered playbook
    for c in spec:
        for h, n in c["plan"].items():
            for d in VALID_DECOYS.get(h, [])[:n]:
                pairs.append((d, h))
    pairs.sort(key=lambda p: -HOST_VALUE[p[1]])  # highest-value host first

    return {"chosen": [c["id"] for c in spec], "playbook": pairs,
            "profit": res["true_profit"], "cost": res["true_cost"],
            "controls": ctl,
            "exact": [ctl[i]["id"] for i in ex["chosen"]],
            "fptas_matches_exact": set(res["chosen"]) == set(ex["chosen"])}
