import asyncio
import time
from .config import Settings
from .logging_setup import setup_logging
from .state.template import TemplateState
from .state.updater import state_updater_loop, update_once
from .stratum.server import start_server
from .zmq.listener import ZMQListener


def run_with_settings(settings: Settings):
    logger = setup_logging(settings.log_level)
    logger.info("Starting Avian (AVN) Dual-Algorithm Stratum Proxy")
    logger.info("  → X16RT  (GPU) on port %d", settings.port_x16rt)
    logger.info("  → MinotaurX (CPU) on port %d", settings.port_minotaurx)

    # Log ZMQ configuration
    if settings.enable_zmq:
        logger.debug("ZMQ enabled - AVN: %s", settings.avn_zmq_endpoint)
    else:
        logger.info("ZMQ disabled - using polling only")

    # Create separate state instances for each algorithm
    state_x16rt = TemplateState()
    state_x16rt.algo = "x16rt"
    state_minotaurx = TemplateState()
    state_minotaurx.algo = "minotaurx"

    async def main():
        from aiohttp import ClientSession

        # Initialize database if enabled
        if settings.enable_database:
            from .db.schema import init_database, cleanup_old_data

            logger.info("Initializing database...")
            await init_database()

            # Start periodic cleanup task (runs every 4 hours)
            async def periodic_cleanup():
                while True:
                    try:
                        await asyncio.sleep(4 * 3600)  # 4 hours
                        await cleanup_old_data()
                    except Exception as e:
                        logger.error("Periodic database cleanup failed: %s", e)

            asyncio.create_task(periodic_cleanup())

            # Start periodic snapshot task (runs every 60 seconds)
            async def periodic_snapshots():
                last_snapshot_time = time.time()
                while True:
                    try:
                        current_time = time.time()

                        # Record difficulty and hashrate snapshot every 60 seconds
                        if current_time - last_snapshot_time >= 60:
                            from .db.schema import (
                                record_difficulty_snapshot,
                                record_hashrate_snapshot,
                            )
                            from .consensus.targets import target_to_diff1

                            # Record difficulty snapshots for both algorithms
                            if state_x16rt.target:
                                try:
                                    x16rt_target_int = int(state_x16rt.target, 16)
                                    x16rt_diff = target_to_diff1(x16rt_target_int)
                                    await record_difficulty_snapshot("AVN", x16rt_diff, "x16rt")
                                except Exception as e:
                                    logger.debug(
                                        f"Failed to record X16RT difficulty snapshot: {e}"
                                    )
                            
                            if state_minotaurx.target:
                                try:
                                    minotaurx_target_int = int(state_minotaurx.target, 16)
                                    minotaurx_diff = target_to_diff1(minotaurx_target_int)
                                    await record_difficulty_snapshot("AVN", minotaurx_diff, "minotaurx")
                                except Exception as e:
                                    logger.debug(
                                        f"Failed to record MinotaurX difficulty snapshot: {e}"
                                    )

                            # Record hashrate snapshot per algorithm
                            try:
                                from .stratum.session import hashrate_tracker

                                if hashrate_tracker:
                                    # Calculate hashrate per algorithm
                                    x16rt_hashrate_hs = 0.0
                                    minotaurx_hashrate_hs = 0.0
                                    
                                    for state_obj in [state_x16rt, state_minotaurx]:
                                        if hasattr(state_obj, "all_sessions"):
                                            for session in state_obj.all_sessions:
                                                worker_name = getattr(
                                                    session, "_worker_name", None
                                                )
                                                session_algo = getattr(session, "_algo", None)
                                                if worker_name:
                                                    hashrate_info = hashrate_tracker.get_hashrate_display(
                                                        worker_name
                                                    )
                                                    instant_hs = float(
                                                        hashrate_info.get("instant", 0.0)
                                                    )
                                                    
                                                    # Add to appropriate algorithm total
                                                    if session_algo == "x16rt":
                                                        x16rt_hashrate_hs += instant_hs
                                                    elif session_algo == "minotaurx":
                                                        minotaurx_hashrate_hs += instant_hs

                                    # Record separate snapshots for each algorithm
                                    logger.debug(
                                        f"Recording hashrate snapshots: X16RT={x16rt_hashrate_hs} H/s, MinotaurX={minotaurx_hashrate_hs} H/s"
                                    )
                                    await record_hashrate_snapshot(x16rt_hashrate_hs, "x16rt")
                                    await record_hashrate_snapshot(minotaurx_hashrate_hs, "minotaurx")
                                else:
                                    logger.debug("hashrate_tracker not initialized")
                            except Exception as e:
                                logger.debug(f"Failed to record hashrate snapshot: {e}")

                            last_snapshot_time = current_time

                        await asyncio.sleep(10)  # Check every 10 seconds
                    except Exception as e:
                        logger.error(f"Periodic snapshot collection failed: {e}")
                        await asyncio.sleep(10)

            asyncio.create_task(periodic_snapshots())

        else:
            logger.debug("Database disabled - snapshots and cleanup skipped")

        # Start block confirmation monitor if database enabled
        confirmation_monitor = None
        if settings.enable_database:
            from .web.block_confirmation_monitor import get_confirmation_monitor

            confirmation_monitor = get_confirmation_monitor()
            confirmation_monitor.set_rpc_url(settings.node_url)

            # Set notification manager if available
            if settings.discord_webhook or (
                settings.telegram_bot_token and settings.telegram_chat_id
            ):
                from .utils.notifications import NotificationManager

                notification_manager = NotificationManager(
                    discord_webhook=settings.discord_webhook,
                    telegram_bot_token=settings.telegram_bot_token,
                    telegram_chat_id=settings.telegram_chat_id,
                )
                confirmation_monitor.set_notification_manager(notification_manager)

            # Start the monitor background task
            await confirmation_monitor.start()
            logger.info("Block confirmation monitor started (5-minute poll interval)")

        # Start periodic price updates (runs regardless of database status)
        async def periodic_price_updates():
            from .utils.price_tracker import get_price_tracker

            while True:
                try:
                    await asyncio.sleep(60 * 60)  # Update every 1 hour
                    price_tracker = get_price_tracker()
                    prices = await price_tracker.get_current_prices()
                    logger.debug(f"Price update: AVN=${prices.get('avn_price_usd')}")
                except Exception as e:
                    logger.debug(f"Periodic price update failed: {e}")

        asyncio.create_task(periodic_price_updates())

        # Start web dashboard if enabled
        dashboard_task = None
        if settings.enable_dashboard:
            import uvicorn
            from .web.api import app, set_states

            logger.info("Starting web dashboard on port %d", settings.dashboard_port)
            # Set both algorithm states for dashboard
            set_states(state_x16rt, state_minotaurx)

            # Create uvicorn config
            config = uvicorn.Config(
                app, host="0.0.0.0", port=settings.dashboard_port, log_level="warning"
            )
            server = uvicorn.Server(config)
            dashboard_task = asyncio.create_task(server.serve())

        async with ClientSession() as http:
            # ZMQ callback for new blocks
            async def on_avn_block(block_hash: str):
                logger.debug("ZMQ: New AVN block %s, updating templates", block_hash)
                try:
                    # Update both algorithm templates
                    await update_once(state_x16rt, settings, http, "x16rt", force_update=True)
                    await update_once(state_minotaurx, settings, http, "minotaurx", force_update=True)
                except Exception as e:
                    logger.error("Failed to update templates on AVN block: %s", e)

            # Create tasks
            tasks = []

            # Start state updaters for both algorithms
            tasks.append(asyncio.create_task(state_updater_loop(state_x16rt, settings, "x16rt")))
            tasks.append(asyncio.create_task(state_updater_loop(state_minotaurx, settings, "minotaurx")))

            # Start dual stratum servers (one for each algorithm)
            logger.info("Starting X16RT (GPU) stratum server...")
            tasks.append(asyncio.create_task(start_server(state_x16rt, settings, "x16rt")))
            
            logger.info("Starting MinotaurX (CPU) stratum server...")
            tasks.append(asyncio.create_task(start_server(state_minotaurx, settings, "minotaurx")))

            # Start ZMQ listener if enabled
            if settings.enable_zmq:
                zmq_listener = ZMQListener(
                    name="AVN",
                    zmq_endpoint=settings.avn_zmq_endpoint,
                    on_block_callback=on_avn_block,
                )
                tasks.append(asyncio.create_task(zmq_listener.start()))

            # Add dashboard task if enabled
            if dashboard_task:
                tasks.append(dashboard_task)

            # Wait for any task to complete or fail
            await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)

    asyncio.run(main())


def run_from_env():
    run_with_settings(Settings())
