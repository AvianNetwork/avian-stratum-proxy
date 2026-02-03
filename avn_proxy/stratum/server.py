from aiorpcx import serve_rs
from functools import partial
from .session import StratumSession
from ..utils.notifications import NotificationManager
from . import vardiff as _vardiff_mod
from .vardiff import VarDiffManager


async def start_server(state, settings, algo="x16rt"):
    """
    Start a stratum server for a specific algorithm.
    
    Args:
        state: Shared TemplateState instance
        settings: Settings object with configuration
        algo: Algorithm type - "x16rt" for GPU or "minotaurx" for CPU
    """
    import os, logging

    logger = logging.getLogger(f"Stratum-Proxy-{algo.upper()}")
    
    # Determine port and difficulty based on algorithm
    if algo == "x16rt":
        port = settings.port_x16rt
        static_diff = settings.static_share_difficulty_x16rt
        vardiff_state_path = settings.vardiff_state_path_x16rt
        min_diff = settings.vardiff_min_difficulty
        max_diff = settings.vardiff_max_difficulty
        start_diff = settings.vardiff_start_difficulty
    elif algo == "minotaurx":
        port = settings.port_minotaurx
        static_diff = settings.static_share_difficulty_minotaurx
        vardiff_state_path = settings.vardiff_state_path_minotaurx
        min_diff = settings.vardiff_min_difficulty_cpu
        max_diff = settings.vardiff_max_difficulty_cpu
        start_diff = settings.vardiff_start_difficulty_cpu
    else:
        raise ValueError(f"Unknown algorithm: {algo}")
    
    # Early diagnostic for VarDiff configuration
    env_val = os.getenv("ENABLE_VARDIFF")
    logger.debug(
        "VarDiff config (%s): settings.enable_vardiff=%s (ENV ENABLE_VARDIFF=%r)",
        algo.upper(),
        settings.enable_vardiff,
        env_val,
    )
    if not settings.enable_vardiff:
        logger.debug(
            "VarDiff disabled for %s. To enable set ENABLE_VARDIFF=true in your runtime environment (and restart).",
            algo.upper()
        )
    
    # Create notification manager
    notification_manager = NotificationManager(
        discord_webhook=settings.discord_webhook,
        telegram_bot_token=settings.telegram_bot_token,
        telegram_chat_id=settings.telegram_chat_id,
    )

    # Create algorithm-specific vardiff manager if enabled
    if settings.enable_vardiff:
        # Create separate vardiff manager instance for this algorithm
        vardiff_manager = VarDiffManager(
            target_share_time=settings.vardiff_target_interval,
            min_difficulty=min_diff,
            max_difficulty=max_diff,
            start_difficulty=start_diff,
            retarget_shares=settings.vardiff_retarget_shares,
            retarget_time=settings.vardiff_retarget_time,
            down_step=settings.vardiff_down_step,
            up_step=settings.vardiff_up_step,
            ema_alpha=settings.vardiff_ema_alpha,
            inactivity_lower=settings.vardiff_inactivity_lower,
            inactivity_drop_factor=settings.vardiff_inactivity_drop_factor,
            inactivity_multiples=settings.vardiff_inactivity_multiples,
            state_path=vardiff_state_path,
            warm_start_minutes=settings.vardiff_warm_start_minutes,
        )
        # Store headroom on manager for clamp usage
        vardiff_manager.chain_headroom = settings.vardiff_chain_headroom

        # Force an initial tick so the (empty) state file is created promptly
        try:
            await vardiff_manager.tick()
        except Exception as e:
            logger.debug("Initial vardiff tick failed for %s: %s", algo.upper(), e)

        # Periodic tick task
        async def _vardiff_tick_loop():
            import asyncio

            while True:
                try:
                    await asyncio.sleep(30)
                    await vardiff_manager.tick()
                except Exception as e:
                    logger.debug("Periodic vardiff tick failed for %s: %s", algo.upper(), e)

        import asyncio
        asyncio.create_task(_vardiff_tick_loop())
        
        # Store vardiff manager reference for this algorithm
        if algo == "x16rt":
            _vardiff_mod.vardiff_manager_x16rt = vardiff_manager
        else:
            _vardiff_mod.vardiff_manager_minotaurx = vardiff_manager
    else:
        vardiff_manager = None

    factory = partial(
        StratumSession,
        state,
        settings.testnet,
        settings.node_url,
        static_diff,
        notification_manager,
        algo,  # Pass algorithm to session
        vardiff_manager,  # Pass algorithm-specific vardiff manager
    )
    server = await serve_rs(factory, settings.ip, port, reuse_address=True)
    
    logger.info(
        "Serving %s mining on %s:%d", algo.upper(), settings.ip, port
    )
    if settings.testnet:
        logger.info("Using testnet for %s", algo.upper())
    await server.serve_forever()
