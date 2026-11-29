"""frozenkit: freeze an analysis protocol, run it once, and certify its detectability beforehand.

Two ideas, both model-agnostic:
  1. freeze   : fingerprint (SHA-256) the script, the data and the configuration; refuse to run if anything changed; run once.
  2. certificate : before testing a model, inject a KNOWN signal of increasing size into your REAL data and measure how often
                   the frozen test detects it (power curve and minimum detectable effect). If the test cannot see an effect of
                   plausible size, do not run it: a null result would be uninformative.
"""
from .freeze import freeze, verify, run_once, sha256_file, FrozenProtocolError
from .certificate import run_certificate, summarize, wilson, kmin, cluster_bootstrap, decision

__version__ = "0.1.0"
__all__ = ["freeze", "verify", "run_once", "sha256_file", "FrozenProtocolError",
           "run_certificate", "summarize", "wilson", "kmin", "cluster_bootstrap", "decision"]
