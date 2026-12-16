from dataclasses import dataclass
from math import isclose


@dataclass(frozen=True)
class Driver:
    name: str
    budget: float
    actual: float
    decimals: int = 2


MODELS = {
    "Fully insured · PMPM": (
        Driver("Member months", 100000, 110000, 0),
        Driver("Earned premium PMPM", 30, 31),
        Driver("Services per member month", .4, .5, 4),
        Driver("Plan cost per service", 55, 50),
        Driver("Admin expense PMPM", 5, 5),
    ),
    "PPO · Procedure mix": (
        Driver("Member months", 100000, 105000, 0),
        Driver("Earned premium PMPM", 55, 56),
        Driver("Services per member month", .4, .43, 4),
        Driver("Filling share (%)", 30, 32),
        Driver("Crown share (%)", 5, 8),
        Driver("Cleaning network fee", 80, 82),
        Driver("Filling network fee", 150, 155),
        Driver("Crown network fee", 750, 780),
        Driver("Cleaning plan share (%)", 100, 100),
        Driver("Filling plan share (%)", 80, 80),
        Driver("Crown plan share (%)", 50, 50),
        Driver("Admin expense PMPM", 6, 6),
    ),
    "DHMO · Capitation": (
        Driver("Assigned member months", 100000, 105000, 0),
        Driver("Earned premium PMPM", 30, 30.5),
        Driver("Capitation rate PMPM", 16, 16.5),
        Driver("Extra-pay services per member month", .04, .06, 4),
        Driver("Additional payment per service", 100, 105),
        Driver("Admin expense PMPM", 5, 5),
    ),
    "ASO · Self-funded": (
        Driver("Member months", 100000, 100000, 0),
        Driver("ASO fee PMPM", 4, 4),
        Driver("Services per member month", .4, .5, 4),
        Driver("Processing cost per service", 1.2, 1.2),
        Driver("Fixed administration cost", 150000, 150000),
        Driver("Employer claim cost per service", 55, 55),
    ),
}

GROUPS = {
    "Fully insured · PMPM": (
        ("Enrollment", 1), ("Premium rate", 1), ("Claims utilization", 1),
        ("Claim cost per service", 1), ("Admin expense PMPM", 1),
    ),
    "PPO · Procedure mix": (
        ("Enrollment", 1), ("Premium rate", 1), ("Service utilization", 1),
        ("Procedure mix", 2), ("Network fees", 3), ("Plan coverage", 3),
        ("Admin expense PMPM", 1),
    ),
    "DHMO · Capitation": (
        ("Enrollment", 1), ("Premium rate", 1), ("Capitation rate", 1),
        ("Extra-pay utilization", 1), ("Additional payment rate", 1),
        ("Admin expense PMPM", 1),
    ),
    "ASO · Self-funded": (
        ("Enrollment", 1), ("ASO fee rate", 1), ("Processing workload", 1),
        ("Processing unit cost", 1), ("Fixed administration", 1),
        ("Employer claim cost", 1),
    ),
}


def profit_and_loss(product, values):
    members, rate, *costs = values
    revenue = members * rate
    if product == "Fully insured · PMPM":
        utilization, claim_cost, admin = costs
        return {"Earned premium": revenue, "Incurred claims": -members * utilization * claim_cost,
                "Administration": -members * admin}
    if product == "PPO · Procedure mix":
        utilization, fillings, crowns, *contract = costs
        if fillings + crowns > 100:
            raise ValueError("Filling and crown shares must sum to 100% or less.")
        mix = (100 - fillings - crowns, fillings, crowns)
        weighted_claim = sum(share * fee * coverage / 10000
                             for share, fee, coverage in zip(mix, contract[:3], contract[3:6]))
        return {"Earned premium": revenue, "Plan-paid claims": -members * utilization * weighted_claim,
                "Administration": -members * contract[-1]}
    if product == "DHMO · Capitation":
        capitation, utilization, fee, admin = costs
        return {"Earned premium": revenue, "Capitation": -members * capitation,
                "Additional provider payments": -members * utilization * fee,
                "Administration": -members * admin}
    utilization, processing_cost, fixed, _ = costs
    return {"ASO fee revenue": revenue, "Variable processing": -members * utilization * processing_cost,
            "Fixed administration": -fixed}


def bridge(product, budget, actual):
    current = list(budget)
    start = sum(profit_and_loss(product, current).values())
    end = sum(profit_and_loss(product, actual).values())
    effects = []
    offset = 0
    previous = start
    for name, width in GROUPS[product]:
        next_offset = offset + width
        current[offset:next_offset] = actual[offset:next_offset]
        updated = sum(profit_and_loss(product, current).values())
        effects.append((name, updated - previous, offset, next_offset))
        previous = updated
        offset = next_offset
    if not isclose(start + sum(effect[1] for effect in effects), end, abs_tol=.005):
        raise ArithmeticError("The operating gain bridge did not reconcile.")
    return start, end, effects
