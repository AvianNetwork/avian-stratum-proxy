import time, os, base58, logging
from aiohttp import ClientSession
from ..rpc import avn as rpc_avn
from ..consensus.merkle import merkle_root_from_txids_le, merkle_branch_for_index0
from ..consensus.coinbase import build_coinbase
from ..consensus.targets import (
    target_to_diff1,
)

logger = logging.getLogger(__name__)


async def update_once(state, settings, http: ClientSession, algo: str = "x16rt", force_update: bool = False):
    ROLL_SECONDS = getattr(settings, "ntime_roll", 30)

    js = await rpc_avn.getblocktemplate(http, settings.node_url, algo)
    if js.get("error"):
        raise RuntimeError(js["error"])
    r = js["result"]
    version_int = r["version"]
    height_int = r["height"]
    bits_hex = r["bits"]
    prev_hash_hex = r["previousblockhash"]
    txs_list = r["transactions"]
    # Use minerpayment if available (miner's share after founder fee), else coinbasevalue
    miner_value_sats = r.get("minerpayment", r["coinbasevalue"])
    target_hex = r["target"]

    ts = int(time.time())
    state.bits = bits_hex
    state.version = version_int

    # Store prevHash - Avian uses standard Bitcoin-style prevhash
    # The RPC gives us the hash in BE hex format (how hashes are displayed)
    prev_hash_be_bytes = bytes.fromhex(prev_hash_hex)  # Raw BE bytes
    
    # For the actual 80-byte header, we need LE bytes (simple reversal)
    prev_hash_le_bytes = prev_hash_be_bytes[::-1]  # Reverse for header building
    state.prevHash_header = prev_hash_le_bytes  # LE bytes for header building
    
    # For stratum mining.notify: word-swap the LE bytes (Bitcoin stratum protocol)
    prevhash_words_swapped = []
    for i in range(0, 32, 4):  # 32 bytes total, 4 bytes per word
        word = prev_hash_le_bytes[i : i + 4]
        prevhash_words_swapped.append(word[::-1])  # Swap each word's endianness

    state.prevHash_be = prev_hash_be_bytes  # Original BE bytes
    state.prevHash_le = b"".join(prevhash_words_swapped)  # Word-swapped for stratum notification

    new_block = state.height == -1 or state.height != height_int
    if new_block:
        state.height = height_int

    state.target = target_hex

    roll_due = (state.timestamp == -1) or (state.timestamp + ROLL_SECONDS <= ts)
    if new_block or roll_due:
        proxy_sig = (settings.proxy_signature or "/avian-stratum-proxy/").encode(
            "utf-8"
        )
        arbitrary = proxy_sig

        outputs_extra = []
        
        # Avian founder/dev fund payment (required when founder_payments_started is true)
        founder = r.get("founder")
        founder_payments_started = r.get("founder_payments_started", False)
        if founder and founder_payments_started:
            founder_script = bytes.fromhex(founder["script"])
            founder_amount = founder["amount"]
            outputs_extra.append((founder_amount, founder_script))
            logger.info(f"Added founder payment: {founder_amount} sats to {founder.get('payee', 'unknown')}")
        
        # Additional miner fund outputs (if any)
        miner_fund = r.get("minerfund")
        if miner_fund and "outputs" in miner_fund:
            for output in miner_fund["outputs"]:
                if "script" in output and output.get("value", 0) > 0:
                    outputs_extra.append((output["value"], bytes.fromhex(output["script"])))

        if not state.pub_h160:
            return False

        (
            coinbase_tx,
            coinbase_txid,
            coinbase1,
            coinbase2,
            coinbase1_nowit,
            coinbase2_nowit,
        ) = build_coinbase(
            pub_h160=state.pub_h160,
            height=state.height,
            arbitrary=arbitrary,
            miner_value=miner_value_sats,
            outputs_extra=outputs_extra,
        )
        state.coinbase_tx = coinbase_tx
        state.coinbase_txid = coinbase_txid
        state.coinbase1 = coinbase1
        state.coinbase2 = coinbase2
        state.coinbase1_nowit = coinbase1_nowit
        state.coinbase2_nowit = coinbase2_nowit

        incoming_txs = []
        txids = [state.coinbase_txid]
        for tx in txs_list:
            incoming_txs.append(tx["data"])
            txids.append(bytes.fromhex(tx["txid"])[::-1])
        state.externalTxs = incoming_txs

        merkle = merkle_root_from_txids_le(txids)
        state.coinbase_branch = merkle_branch_for_index0(txids)
        state.merkle_branches = [h.hex() for h in state.coinbase_branch]

        state.bits_le = bytes.fromhex(bits_hex)[::-1]
        state.timestamp = ts

        # Use epoch timestamp as job ID
        state.job_counter = ts
        
        # Track which height this job is for (keeps last 20 jobs)
        job_id = hex(ts)[2:]
        state.job_heights[job_id] = state.height
        # Prune old entries to prevent memory growth
        if len(state.job_heights) > 20:
            oldest_keys = sorted(state.job_heights.keys())[:len(state.job_heights) - 20]
            for k in oldest_keys:
                state.job_heights.pop(k, None)

        # Network difficulty (diff1-scaled) based on target
        t_int = int(state.target, 16)
        network_diff = target_to_diff1(t_int)
        state.advertised_diff = network_diff

        # Per-share difficulty we tell miners
        # When VarDiff is enabled, use the start difficulty for new miners
        # When VarDiff is disabled, use the static difficulty
        if settings.enable_vardiff:
            if algo == "minotaurx":
                difficulty = settings.vardiff_start_difficulty_cpu
            else:
                difficulty = settings.vardiff_start_difficulty
        else:
            if algo == "minotaurx":
                difficulty = settings.static_share_difficulty_minotaurx
            else:
                difficulty = settings.static_share_difficulty_x16rt

        clean = not roll_due or new_block
        job_params = [
            hex(state.job_counter)[2:],
            state.prevHash_le.hex(),
            state.coinbase1_nowit.hex(),
            state.coinbase2_nowit.hex(),
            state.merkle_branches,
            version_int.to_bytes(4, "big").hex(),
            bits_hex,
            ts.to_bytes(4, "big").hex(),
            clean,
        ]
        
        job_id = job_params[0]  # Extract job_id for difficulty tracking

        alive = set()
        for sess in list(state.all_sessions):
            try:
                # If VarDiff is enabled, preserve the session's current difficulty
                # Otherwise use the fixed divisor-based difficulty
                from ..stratum import vardiff as _vardiff_mod
                # Check algorithm-specific vardiff managers (dual-algo support)
                vardiff_active = (
                    _vardiff_mod.vardiff_manager_x16rt is not None or
                    _vardiff_mod.vardiff_manager_minotaurx is not None or
                    _vardiff_mod.vardiff_manager is not None
                )
                if vardiff_active:
                    sess_diff = getattr(sess, "_share_difficulty", None)
                    if sess_diff is None or sess_diff <= 0:
                        setattr(sess, "_share_difficulty", difficulty)
                        await sess.send_notification("mining.set_difficulty", (difficulty,))
                    # Don't send set_difficulty - VarDiff manages this
                else:
                    setattr(sess, "_share_difficulty", difficulty)
                    await sess.send_notification("mining.set_difficulty", (difficulty,))
                
                # Track difficulty for this job so share validation uses correct diff
                current_diff = getattr(sess, "_share_difficulty", difficulty)
                job_diffs = getattr(sess, "_job_difficulties", None)
                if job_diffs is not None:
                    job_diffs[job_id] = current_diff
                    # Prune old jobs to prevent memory leak
                    max_jobs = getattr(sess, "_max_job_history", 10)
                    if len(job_diffs) > max_jobs:
                        # Remove oldest entries (dict maintains insertion order in Python 3.7+)
                        keys_to_remove = list(job_diffs.keys())[:-max_jobs]
                        for k in keys_to_remove:
                            job_diffs.pop(k, None)
                
                await sess.send_notification("mining.notify", job_params)
            except Exception as e:
                state.logger.debug("Dropping dead session %r: %s", sess, e)
                try:
                    wid = getattr(sess, "_worker_id", None)
                    if wid:
                        from ..stratum.session import hashrate_tracker

                        hashrate_tracker.remove_worker(wid)
                except Exception as e:
                    logger.debug(
                        "Failed to remove worker %s from hashrate tracker: %s", wid, e
                    )
            else:
                alive.add(sess)
        state.all_sessions = alive

        for sess in list(state.new_sessions):
            try:
                # New sessions get the fixed difficulty initially
                # VarDiff will adjust after first shares
                setattr(sess, "_share_difficulty", difficulty)
                
                # Track difficulty for this job
                job_diffs = getattr(sess, "_job_difficulties", None)
                if job_diffs is not None:
                    job_diffs[job_id] = difficulty
                
                await sess.send_notification("mining.set_difficulty", (difficulty,))
                await sess.send_notification("mining.notify", job_params)
                state.all_sessions.add(sess)
            except Exception as e:
                state.logger.debug("Failed initializing new session %r: %s", sess, e)
        state.new_sessions.clear()

    return True


async def state_updater_loop(state, settings, algo: str = "x16rt"):
    from aiohttp import ClientSession
    import asyncio

    async with ClientSession() as http:
        while True:
            try:
                await update_once(state, settings, http, algo)
            except Exception as e:
                state.logger.critical("State updater error: %s", e)
                await asyncio.sleep(5)

            # Adjust sleep based on ZMQ availability
            if getattr(settings, "enable_zmq", False):
                await asyncio.sleep(10.0)
            else:
                await asyncio.sleep(0.1)
