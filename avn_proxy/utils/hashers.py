import hashlib
from hashlib import sha256

# Import Avian hashing algorithms
# Package: avian-x16rt-hash -> import: x16rt_hash
# Package: avian-minotaurx-hash -> import: minotaurx_hash
try:
    import x16rt_hash as x16rt_module
    x16rt_hash_native = x16rt_module.getPoWHash
except ImportError:
    x16rt_hash_native = None

try:
    import minotaurx_hash as minotaurx_module
    minotaurx_hash_native = minotaurx_module.getPoWHash
except ImportError:
    minotaurx_hash_native = None


def dsha256(b: bytes) -> bytes:
    """Double SHA256 hash."""
    return sha256(sha256(b).digest()).digest()


def x16rt_hash(header80: bytes) -> bytes:
    """
    X16RT proof-of-work hash - Avian's GPU mining algorithm.
    Uses the avian-x16rt-hash package.
    """
    if x16rt_hash_native is None:
        raise ImportError("avian-x16rt-hash package not installed. Run: pip install avian-x16rt-hash")
    return x16rt_hash_native(header80)


def minotaurx_hash(header80: bytes) -> bytes:
    """
    MinotaurX proof-of-work hash - Avian's CPU mining algorithm.
    Uses the avian-minotaurx-hash package.
    """
    if minotaurx_hash_native is None:
        raise ImportError("avian-minotaurx-hash package not installed. Run: pip install avian-minotaurx-hash")
    return minotaurx_hash_native(header80)


def avian_pow(header80: bytes, algo: str = "x16rt") -> bytes:
    """
    Avian proof-of-work hash - supports both X16RT (GPU) and MinotaurX (CPU).
    
    Args:
        header80: 80-byte block header
        algo: Algorithm to use - "x16rt" for GPU or "minotaurx" for CPU
    
    Returns:
        32-byte hash digest
    """
    if algo.lower() == "x16rt":
        return x16rt_hash(header80)
    elif algo.lower() == "minotaurx":
        return minotaurx_hash(header80)
    else:
        raise ValueError(f"Unknown algorithm: {algo}. Use 'x16rt' or 'minotaurx'")
