from dataclasses import dataclass
import os
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()


@dataclass
class Settings:
    # Initialize with None to force reading from environment in __post_init__
    ip: str = "0.0.0.0"
    port: int = 0
    port_x16rt: int = 0  # GPU mining port
    port_minotaurx: int = 0  # CPU mining port
    rpcip: str = ""
    rpcport: int = 0
    rpcuser: str = ""
    rpcpass: str = ""
    proxy_signature: str = ""
    testnet: bool = False
    jobs: bool = False
    log_level: str = "INFO"
    verbose: bool = False  # Deprecated: use log_level instead
    enable_zmq: bool = False
    avn_zmq_endpoint: str = ""
    static_share_difficulty: float = 1.0
    static_share_difficulty_x16rt: float = 1.0  # With 256x multiplier
    static_share_difficulty_minotaurx: float = 0.001  # CPU default (no multiplier)
    discord_webhook: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    enable_dashboard: bool = False
    dashboard_port: int = 8080
    enable_database: bool = False
    # Variable difficulty (per-miner) settings
    enable_vardiff: bool = False
    vardiff_target_interval: float = 15.0
    # Adjusted defaults for Avian GPU mining (X16RT)
    # X16RT uses 256x multiplier: diff 1.0 = ~0.004 effective Bitcoin diff
    vardiff_min_difficulty: float = 0.1       # Effective ~0.0004 Bitcoin diff
    vardiff_max_difficulty: float = 1000000.0  # For large GPU farms
    vardiff_start_difficulty: float = 1.0     # Good starting point
    # CPU-specific vardiff settings (MinotaurX)
    vardiff_min_difficulty_cpu: float = 0.0001  # Very low for CPU
    vardiff_max_difficulty_cpu: float = 10.0  # CPUs are much slower
    vardiff_start_difficulty_cpu: float = 0.001  # Starting point for CPUs
    vardiff_retarget_shares: int = 20
    vardiff_retarget_time: float = 300.0
    vardiff_up_step: float = 2.0
    vardiff_down_step: float = 0.5
    vardiff_ema_alpha: float = 0.3
    vardiff_inactivity_lower: float = 90.0
    vardiff_inactivity_multiples: float = 6.0
    vardiff_inactivity_drop_factor: float = 0.5
    vardiff_state_path: str = "data/vardiff_state.json"
    vardiff_state_path_x16rt: str = "data/vardiff_state_x16rt.json"
    vardiff_state_path_minotaurx: str = "data/vardiff_state_minotaurx.json"
    vardiff_warm_start_minutes: int = 60
    vardiff_chain_headroom: float = (
        0.9  # fraction of chain difficulty used as upper cap
    )

    def __post_init__(self):
        """Load settings from environment variables at instance creation time"""
        self.port = int(os.getenv("STRATUM_PORT", "54321"))  # Legacy/primary port
        self.port_x16rt = int(os.getenv("STRATUM_PORT_X16RT", "54321"))  # GPU port
        self.port_minotaurx = int(os.getenv("STRATUM_PORT_MINOTAURX", "54322"))  # CPU port
        self.rpcip = os.getenv("AVN_RPC_HOST", os.getenv("AVN_RPC_IP", "avian"))
        self.rpcport = int(os.getenv("AVN_RPC_PORT", "8766"))
        self.rpcuser = os.getenv("AVN_RPC_USER", "")
        self.rpcpass = os.getenv("AVN_RPC_PASS", "")
        self.proxy_signature = os.getenv("PROXY_SIGNATURE", "/avian-stratum-proxy/")
        self.testnet = os.getenv("TESTNET", "false").lower() == "true"
        self.jobs = os.getenv("SHOW_JOBS", "false").lower() == "true"

        # Log level configuration (LOG_LEVEL takes precedence over VERBOSE)
        log_level_env = os.getenv("LOG_LEVEL", "").upper()
        if log_level_env:
            self.log_level = log_level_env
        else:
            # Fallback: check VERBOSE for backwards compatibility
            self.verbose = os.getenv("VERBOSE", "false").lower() == "true"
            self.log_level = "DEBUG" if self.verbose else "INFO"

        # ZMQ Configuration - read at instance creation time
        self.enable_zmq = os.getenv("ENABLE_ZMQ", "true").lower() == "true"
        # Auto-select ZMQ port based on network if not explicitly set
        zmq_endpoint_env = os.getenv("AVN_ZMQ_ENDPOINT", "")
        if zmq_endpoint_env:
            self.avn_zmq_endpoint = zmq_endpoint_env
        else:
            # Use testnet port (28332) or mainnet port (28332) - Avian uses same ZMQ port
            default_zmq_port = "28332"
            self.avn_zmq_endpoint = f"tcp://avian:{default_zmq_port}"
        
        # Static share difficulty (used when VarDiff is disabled)
        # GPU (X16RT): With 256x multiplier, diff 1.0 = ~0.004 Bitcoin diff
        # CPU (MinotaurX): No multiplier, uses standard Bitcoin diff
        self.static_share_difficulty = float(
            os.getenv("STATIC_SHARE_DIFFICULTY", "1.0")
        )
        self.static_share_difficulty_x16rt = float(
            os.getenv("STATIC_SHARE_DIFFICULTY_X16RT", "1.0")
        )
        self.static_share_difficulty_minotaurx = float(
            os.getenv("STATIC_SHARE_DIFFICULTY_MINOTAURX", "0.001")
        )
        
        # Notification settings
        self.discord_webhook = os.getenv("DISCORD_WEBHOOK_URL", "")
        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
        # Dashboard settings
        self.enable_dashboard = os.getenv("ENABLE_DASHBOARD", "false").lower() == "true"
        self.dashboard_port = int(os.getenv("DASHBOARD_PORT", "8080"))
        self.enable_database = os.getenv("ENABLE_DATABASE", "false").lower() == "true"
        # VarDiff settings
        self.enable_vardiff = os.getenv("ENABLE_VARDIFF", "false").lower() == "true"
        try:
            self.vardiff_target_interval = float(
                os.getenv("VARDIFF_TARGET_SHARE_TIME", "15.0")
            )
        except ValueError:
            self.vardiff_target_interval = 15.0
        
        # Extended vardiff tunables - X16RT uses 256x multiplier
        # diff 1.0 = ~0.004 effective Bitcoin diff
        self.vardiff_min_difficulty = float(
            os.getenv("VARDIFF_MIN_DIFFICULTY", "0.1")
        )
        self.vardiff_max_difficulty = float(os.getenv("VARDIFF_MAX_DIFFICULTY", "1000000.0"))
        self.vardiff_start_difficulty = float(
            os.getenv("VARDIFF_START_DIFFICULTY", "1.0")
        )
        
        # CPU-specific vardiff settings (MinotaurX)
        self.vardiff_min_difficulty_cpu = float(
            os.getenv("VARDIFF_MIN_DIFFICULTY_CPU", "0.0001")
        )
        self.vardiff_max_difficulty_cpu = float(
            os.getenv("VARDIFF_MAX_DIFFICULTY_CPU", "10.0")
        )
        self.vardiff_start_difficulty_cpu = float(
            os.getenv("VARDIFF_START_DIFFICULTY_CPU", "0.001")
        )
        
        self.vardiff_retarget_shares = int(os.getenv("VARDIFF_RETARGET_SHARES", "20"))
        self.vardiff_retarget_time = float(os.getenv("VARDIFF_RETARGET_TIME", "300.0"))
        self.vardiff_up_step = float(os.getenv("VARDIFF_UP_STEP", "2.0"))
        self.vardiff_down_step = float(os.getenv("VARDIFF_DOWN_STEP", "0.5"))
        self.vardiff_ema_alpha = float(os.getenv("VARDIFF_EMA_ALPHA", "0.3"))
        self.vardiff_inactivity_lower = float(
            os.getenv("VARDIFF_INACTIVITY_LOWER", "90.0")
        )
        self.vardiff_inactivity_multiples = float(
            os.getenv("VARDIFF_INACTIVITY_MULTIPLES", "6.0")
        )
        self.vardiff_inactivity_drop_factor = float(
            os.getenv("VARDIFF_INACTIVITY_DROP_FACTOR", "0.5")
        )
        
        # Separate state files for each algorithm
        self.vardiff_state_path = os.getenv(
            "VARDIFF_STATE_PATH", "data/vardiff_state.json"
        )
        self.vardiff_state_path_x16rt = os.getenv(
            "VARDIFF_STATE_PATH_X16RT", "data/vardiff_state_x16rt.json"
        )
        self.vardiff_state_path_minotaurx = os.getenv(
            "VARDIFF_STATE_PATH_MINOTAURX", "data/vardiff_state_minotaurx.json"
        )
        
        self.vardiff_warm_start_minutes = int(
            os.getenv("VARDIFF_WARM_START_MINUTES", "60")
        )
        try:
            self.vardiff_chain_headroom = float(
                os.getenv("VARDIFF_CHAIN_HEADROOM", "0.9")
            )
            if self.vardiff_chain_headroom <= 0 or self.vardiff_chain_headroom > 1:
                self.vardiff_chain_headroom = 0.9
        except ValueError:
            self.vardiff_chain_headroom = 0.9

    @property
    def node_url(self) -> str:
        return f"http://{self.rpcuser}:{self.rpcpass}@{self.rpcip}:{self.rpcport}"
