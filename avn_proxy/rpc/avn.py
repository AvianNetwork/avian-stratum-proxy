"""
Avian blockchain RPC interface.
"""
import json


async def getblocktemplate(session, node_url: str, algo: str = "x16rt"):
    """
    Get a block template from the Avian node.
    Avian supports both X16RT and MinotaurX algorithms.
    
    Args:
        session: HTTP session
        node_url: RPC endpoint URL
        algo: Algorithm to use ("x16rt" or "minotaurx")
    """
    data = {
        "jsonrpc": "1.0",
        "id": "stratum",
        "method": "getblocktemplate",
        "params": [{"powalgo": algo}],
    }
    async with session.post(node_url, data=json.dumps(data)) as resp:
        return await resp.json()


async def submitblock(session, node_url: str, block_hex: str):
    """Submit a solved block to the Avian network."""
    data = {
        "jsonrpc": "1.0",
        "id": "stratum",
        "method": "submitblock",
        "params": [block_hex],
    }
    async with session.post(node_url, data=json.dumps(data)) as resp:
        return await resp.json()


async def getblock(session, node_url: str, block_hash: str):
    """Query a block for confirmation status."""
    data = {
        "jsonrpc": "1.0",
        "id": "stratum",
        "method": "getblock",
        "params": [block_hash],
    }
    async with session.post(node_url, data=json.dumps(data)) as resp:
        return await resp.json()


async def getblockchaininfo(session, node_url: str):
    """Get blockchain info including chain tip."""
    data = {
        "jsonrpc": "1.0",
        "id": "stratum",
        "method": "getblockchaininfo",
        "params": [],
    }
    async with session.post(node_url, data=json.dumps(data)) as resp:
        return await resp.json()


async def getmininginfo(session, node_url: str):
    """Get mining-related information."""
    data = {
        "jsonrpc": "1.0",
        "id": "stratum",
        "method": "getmininginfo",
        "params": [],
    }
    async with session.post(node_url, data=json.dumps(data)) as resp:
        return await resp.json()
