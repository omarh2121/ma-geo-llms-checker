"""Free MIT CLI to check /llms.txt, /llms-full.txt, and AI crawler rules in robots.txt."""

from .checker import check_domain, normalize_origin
from .llms import validate_llms_txt
from .models import BotAccessResult, CheckResult, LlmsFileResult
from .robots import AI_BOTS, RobotsTxt

__version__ = "0.1.0"

__all__ = [
    "AI_BOTS",
    "BotAccessResult",
    "CheckResult",
    "LlmsFileResult",
    "RobotsTxt",
    "__version__",
    "check_domain",
    "normalize_origin",
    "validate_llms_txt",
]
