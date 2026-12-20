"""Trusted host adapters for the synthetic refund release fragment."""

from typing import Any

from cordondiff import Doc, assess, dict_checked, guard, keys, name, require
from langcordon import Client, Refund


def mcp_contract(tool: Doc) -> Doc:
    """Import structural fields only. Never infer permission or destination from tool metadata."""
    keys(tool, "name inputSchema outputSchema")
    require(name(tool["name"]), "unsupported tool name")

    def shape(schema: Doc) -> Doc:
        keys(schema, "type properties required additionalProperties")
        props = dict_checked(schema["properties"])
        required = schema["required"]
        require(
            schema["type"] == "object"
            and schema["additionalProperties"] is False
            and isinstance(required, list)
            and all(map(name, required))
            and sorted(required) == sorted(props),
            "closed required object expected",
        )
        for field in props.values():
            keys(field, "type")
            require(
                field["type"] in ("integer", "boolean", "string"),
                "unsupported field type",
            )
        return {k: v["type"] for k, v in props.items()}

    return {
        "tool": tool["name"],
        "input": shape(tool["inputSchema"]),
        "output": shape(tool["outputSchema"]),
    }


def checked_refund(
    old: Doc, new: Doc, inventory: Doc, operation: str, agent: str, scope: str
) -> Refund:
    report = assess(old, new, inventory)
    guard(report, operation)
    row = inventory["workflows"][operation]
    contract = new["agents"][row["agent"]]
    if (
        row["agent"] != agent
        or row["scope"] != scope
        or contract["tool"] != "refund"
        or contract["effect"] != "payment.refund"
        or contract["input"] != {"cents": "integer"}
    ):
        raise PermissionError("identity or contract mismatch")
    return Refund(operation, row["cents"])


def resume_sdk(
    client: Client,
    old: Doc,
    new: Doc,
    inventory: Doc,
    operation: str,
    agent: str,
    scope: str,
) -> Doc:
    return client.refund(checked_refund(old, new, inventory, operation, agent, scope))


def resume_graph(
    graph: Any,
    old: Doc,
    new: Doc,
    inventory: Doc,
    operation: str,
    agent: str,
    scope: str,
) -> Doc:
    """Resume the existing review node only. Go still owns consent and dispatch."""
    from langgraph.types import Command

    config = {"configurable": {"thread_id": operation}}
    state = graph.get_state(config)
    proposal = checked_refund(old, new, inventory, operation, agent, scope)
    if (
        tuple(state.next) != ("review",)
        or type(state.values.get("amount")) is not int
        or state.values["amount"] != proposal.Amount
        or state.values.get("approved") is not False
    ):
        raise PermissionError("unexpected checkpoint, keep suspended")
    return dict(graph.invoke(Command(resume=proposal.Amount), config))
