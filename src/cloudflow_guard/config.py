"""Closed, data-only scenario format. No network dependencies."""

from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

MAX_BYTES = 16 * 1024
Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]


class ScenarioError(ValueError):
    pass


class _Loader(yaml.SafeLoader):
    """Reject ambiguous YAML before constructing any Python values."""

    def compose_node(self, parent, index):
        event = self.peek_event()
        if event.anchor is not None or event.tag is not None:
            raise ScenarioError(
                f"Line {event.start_mark.line + 1}: remove aliases, anchors and explicit tags"
            )
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        result = {}
        for key, value in node.value:
            if (
                key.tag != "tag:yaml.org,2002:str"
                or key.value == "<<"
                or key.value in result
            ):
                raise ScenarioError(
                    f"Line {key.start_mark.line + 1}: expected unique text keys without merges"
                )
            result[key.value] = self.construct_object(value, deep=deep)
        return result


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Order(_Model):
    order_id: Identifier
    amount_cents: int = Field(ge=1, le=100_000_000)


class Expectations(_Model):
    payment_count: int = Field(ge=0, le=10)
    total_cents: int = Field(ge=0, le=1_000_000_000)

    @model_validator(mode="after")
    def consistent_zero(self) -> Self:
        if (self.payment_count == 0) != (self.total_cents == 0):
            raise ValueError("count and total must both be zero or both positive")
        return self


class Scenario(_Model):
    version: int = Field(ge=1, le=1)
    name: Identifier
    service: Literal["sqs"]
    payload: Order
    copies: int = Field(ge=2, le=10)
    expect: Expectations
    timeout_seconds: int = Field(ge=1, le=60)


def load_scenario(path: Path) -> Scenario:
    try:
        if not path.is_file():
            raise ScenarioError("Expected a regular scenario file")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ScenarioError(f"Cannot read scenario: {exc.strerror}") from exc
    if len(raw) > MAX_BYTES:
        raise ScenarioError("Scenario exceeds 16 KiB")
    try:
        data = yaml.load(raw.decode("utf-8"), Loader=_Loader)
    except ScenarioError:
        raise
    except (yaml.YAMLError, ValueError, OverflowError, RecursionError) as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" at line {mark.line + 1}" if mark else ""
        raise ScenarioError(
            f"Invalid YAML{where}. Use one UTF-8 mapping document"
        ) from exc
    try:
        return Scenario.model_validate(data)
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        # Extra keys are arbitrary user input. Only print the enclosing model path.
        fields = error["loc"]
        if error["type"] == "extra_forbidden":
            fields = fields[:-1]
        location = ".".join(map(str, fields)) or "scenario"
        raise ScenarioError(f"{location!a}: {error['msg']}") from exc
