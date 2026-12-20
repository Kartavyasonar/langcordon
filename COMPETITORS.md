# Capability matrix
Documented integration points only. The third column identifies what a deployment should test independently. No inference of missing features or comparative performance.

System | Documented boundary | Refund integration question
---|---|---
[LangChain](https://docs.langchain.com/oss/python/langchain/agents) and [LangGraph](https://docs.langchain.com/oss/javascript/langgraph/interrupts) | agent orchestration and persisted interrupts | does replay retain one operation ID?
[NVIDIA OpenShell](https://docs.nvidia.com/openshell/latest/how-it-works/policies/overview) | sandbox policy | can the sandbox contact only the mediator?
[Arcade](https://docs.arcade.dev/en/learn/server-level-vs-tool-level-auth) | API tokens at tool scope | which party checks the amount?
[Ory Keto](https://www.ory.com/docs/network/keto) | relationship permissions | which relation revision governs resume?
[Temporal](https://docs.temporal.io/activities) | workflow activities | can a retried activity query the original effect?
[OPA](https://www.openpolicyagent.org/docs) | policy decisions separate from enforcement | how is the decision tied to the claim?
[Cedar](https://docs.cedarpolicy.com/policies/syntax-grammar.html) | permit and forbid rules | which policy fragment supports complete comparison?
[Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview) | provider-independent agent framework | can every privileged tool path be mediated?
[MCP](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) | HTTP authorization | which authenticated resource may exercise a refund?
LangCordon development slice | serialized single-order claims and positive lookup | can this scale beyond one locked ledger?
