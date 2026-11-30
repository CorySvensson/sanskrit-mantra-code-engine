import os
import socket
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, HERE)


def _no_network(*args, **kwargs):
    raise RuntimeError("network access attempted during tests")


# Guard: the package and its tests must not touch the network.
socket.socket.connect = _no_network
socket.create_connection = _no_network


# ---------------------------------------------------------------- engine benchmark helpers
import pytest  # noqa: E402

from sanskrit_mantra_codes.engine import data as _smc_data  # noqa: E402

needs_mw = pytest.mark.skipif(not _smc_data.have_mw(),
                              reason="Monier-Williams headwords not installed: run `python tools/fetch_mw.py` (or set SMC_MW)")
needs_vidyut = pytest.mark.skipif(not _smc_data.have_vidyut(),
                                  reason="vidyut 0.4.0 + data not installed: `pip install vidyut==0.4.0` and `python tools/fetch_vidyut_data.py`")
needs_dcs = pytest.mark.skipif(not _smc_data.have_dcs(),
                               reason="DCS CoNLL-U files not found: run `python tools/fetch_dcs.py` (or set SMC_DCS)")
slow = pytest.mark.skipif(not os.environ.get("SMC_SLOW"),
                          reason="long benchmark (minutes): set SMC_SLOW=1 to run")
