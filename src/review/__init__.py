"""Fail-closed multi-agent harness for blinded pathologist review.

The harness is intentionally conservative: it organizes and audits a review, but
real pathologists remain the reference standard. It refuses non-dry runs unless
the protocol is APPROVED and signed.
"""
from .protocol import (
    APPROVED,
    PROTOCOL_VERSION,
    Protocol,
    ProtocolError,
    draft_protocol,
    load_protocol,
)
from .pack import CaseSpec, build_pack, load_manifest, verify_blinding
from .stats import (
    bootstrap_ci,
    cohen_kappa,
    delphi_summary,
    fleiss_kappa,
    hierarchical_cluster_consensus,
    icc_2_1,
    paired_reader_effect,
)
from .orchestrator import AuditLog, ReviewOrchestrator

__all__ = [
    "APPROVED",
    "PROTOCOL_VERSION",
    "Protocol",
    "ProtocolError",
    "draft_protocol",
    "load_protocol",
    "CaseSpec",
    "build_pack",
    "load_manifest",
    "verify_blinding",
    "bootstrap_ci",
    "cohen_kappa",
    "delphi_summary",
    "fleiss_kappa",
    "hierarchical_cluster_consensus",
    "icc_2_1",
    "paired_reader_effect",
    "AuditLog",
    "ReviewOrchestrator",
]
