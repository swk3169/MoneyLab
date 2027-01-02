"""Live-transition preparation (LIVE-PREP-01, docs/live_execution_upbit_design.md).

Pure logic only. Nothing in this package places, signs or sends an order, reads an API key or
calls an exchange. `live_readiness` stays NOT_LIVE_READY in this scope (the real adapter does
not exist). Money and quantities are Decimal; floats are refused.
"""
