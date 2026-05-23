from typing import Any

from pydantic import BaseModel, Field


class AnalyzeTextPayload(BaseModel):
    spec_text: str
    format: str | None = 'yaml'


class RunConfig(BaseModel):
    baseUrl: str = ''
    timeoutMs: int = 8000
    authHeader: str = ''
    includeEdgeCases: bool = True
    includeErrorCases: bool = True


class GeneratePayload(BaseModel):
    spec: dict[str, Any] | AnalyzeTextPayload | None = None
    config: RunConfig


class TestCase(BaseModel):
    id: str
    method: str
    endpoint: str
    type: str
    expectedStatus: int
    description: str = ''
    timeoutMs: int = 8000


class ExecutePayload(BaseModel):
    testCases: list[TestCase] = Field(default_factory=list)
    config: RunConfig
