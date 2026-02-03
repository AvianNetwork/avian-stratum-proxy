# Avian blockchain PoW limits
# Note: Avian uses dual PoW - X16RT (GPU) and MinotaurX (CPU) algorithms
# From Avian Core source: consensus.powTypeLimits

# X16RT (GPU) PoW limit - higher difficulty requirement
POW_LIMIT_X16RT = int(
    "00000fffffffffffffffffffffffffffffffffffffffffffffffffffffffffff", 16
)

# MinotaurX (CPU) PoW limit - lower difficulty requirement (easier for CPU)
POW_LIMIT_MINOTAURX = int(
    "000fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff", 16
)

# Legacy single POW_LIMIT for backward compatibility (uses X16RT limit)
POW_LIMIT = POW_LIMIT_X16RT

# Standard Bitcoin-style diff1 for stratum difficulty calculations
DIFF1_TARGET = int(
    "00000000ffff0000000000000000000000000000000000000000000000000000", 16
)

# Algorithm-specific difficulty multipliers
# X16R/X16RT miners (T-Rex, etc.) use a 256x multiplier internally
# When pool sends difficulty D, miner targets DIFF1 / (D * multiplier)
DIFF_MULTIPLIER_X16RT = 256
DIFF_MULTIPLIER_MINOTAURX = 1  # MinotaurX uses standard Bitcoin multiplier

# Algorithm-specific diff1 targets (for reference/future use)
DIFF1_TARGET_BITCOIN = DIFF1_TARGET
DIFF1_TARGET_X16RT = DIFF1_TARGET
DIFF1_TARGET_MINOTAURX = DIFF1_TARGET


def get_diff1_target(algo: str = "x16rt") -> int:
    """Get the diff1 target for a specific algorithm."""
    return DIFF1_TARGET


def get_diff_multiplier(algo: str = "x16rt") -> int:
    """Get the difficulty multiplier for a specific algorithm.
    
    X16RT miners use a 256x internal multiplier, meaning when the pool
    sends difficulty D, the miner produces shares at ~D/256 Bitcoin difficulty.
    
    Args:
        algo: Algorithm name ('x16rt' or 'minotaurx')
        
    Returns:
        The difficulty multiplier for the algorithm
    """
    if algo.lower() == "minotaurx":
        return DIFF_MULTIPLIER_MINOTAURX
    return DIFF_MULTIPLIER_X16RT


def bits_to_target(bits_hex: str) -> int:
    """Convert compact bits representation to full target value."""
    bits = int(bits_hex, 16)
    exp = bits >> 24
    mant = bits & 0xFFFFFF
    if exp <= 3:
        target_int = mant >> (8 * (3 - exp))
    else:
        target_int = mant << (8 * (exp - 3))
    return target_int


def normalize_be_hex(h: str) -> str:
    """Normalize a hex string to 64 characters (32 bytes), zero-padded."""
    return h.lower().zfill(64)


def target_to_diff1(target_int: int, algo: str = "x16rt") -> float:
    """Convert a target value to difficulty (diff1-based).
    
    Args:
        target_int: The target value as an integer
        algo: Algorithm name ('x16rt' or 'minotaurx')
        
    Returns:
        The difficulty as a float
    """
    if target_int == 0:
        return float("inf")
    diff1 = get_diff1_target(algo)
    return diff1 / target_int


def get_pow_limit(algo: str = "x16rt") -> int:
    """Get the PoW limit for a specific algorithm.
    
    Args:
        algo: Algorithm name ('x16rt' or 'minotaurx')
        
    Returns:
        The PoW limit integer for the specified algorithm
    """
    if algo.lower() == "minotaurx":
        return POW_LIMIT_MINOTAURX
    return POW_LIMIT_X16RT


def get_max_target(algo: str = "x16rt") -> int:
    """Alias for get_pow_limit - returns maximum allowed target for algorithm."""
    return get_pow_limit(algo)
