"""Errors raised when a pipeline step cannot produce a real result.

A step that failed must say so. Returning placeholder text instead would let an
article the model never wrote reach the UI looking finished.
"""


class PipelineError(RuntimeError):
    """An LLM pipeline step produced no usable output."""
