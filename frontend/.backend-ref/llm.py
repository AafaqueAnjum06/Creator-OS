from dataclasses import dataclass, field


@dataclass
class LLMResult:
    provider: str
    model: str
    content: str
    tokens_input: int = 0
    tokens_output: int = 0
    latency_ms: int = 0
