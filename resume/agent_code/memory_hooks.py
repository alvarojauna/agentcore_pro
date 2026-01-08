"""
Customer Support Memory Hooks - Production Version
Consolidates lab2_memory.py for production deployment

Implements persistent memory using AWS AgentCore Memory:
- Retrieves customer context before processing queries
- Saves interactions after agent responses
- Uses 2 strategies: SEMANTIC + USER_PREFERENCE
"""
import logging
import uuid
from bedrock_agentcore.memory import MemoryClient
from strands.hooks import (
    AfterInvocationEvent,
    HookProvider,
    HookRegistry,
    MessageAddedEvent,
)

logger = logging.getLogger(__name__)


class CustomerSupportMemoryHooks(HookProvider):
    """
    Memory hooks for persistent customer support agent

    This class implements two critical hooks:
    1. retrieve_customer_context() - Runs BEFORE agent processes query
       - Searches 2 namespaces: semantic + preferences
       - Injects context into user prompt

    2. save_support_interaction() - Runs AFTER agent responds
       - Saves user query + agent response to AgentCore Memory
       - Asynchronously processed by LTM to extract patterns/preferences

    Example flow:
        User: "My laptop won't turn on"

        1. MessageAddedEvent triggered
        2. retrieve_customer_context() executes
           - Searches: support/customer/customer_001/semantic
           - Searches: support/customer/customer_001/preferences
           - Finds: "Customer previously had ThinkPad X1 issues"
           - Finds: "Prefers technical explanations"
           - Injects: "Customer Context:\n[SEMANTIC] Previous ThinkPad X1...\n\n"

        3. Agent processes with injected context

        4. AfterInvocationEvent triggered
        5. save_support_interaction() executes
           - create_event(memory_id, actor_id, session_id, messages)
           - Saved to DynamoDB + S3 Vectors
           - LTM will extract: "Customer owns ThinkPad X1"
    """

    def __init__(
        self,
        memory_id: str,
        memory_client: MemoryClient,
        actor_id: str,
        session_id: str,
    ):
        """
        Initialize memory hooks

        Args:
            memory_id: AgentCore Memory resource ID (from SSM)
            memory_client: boto3 client for bedrock-agentcore-memory
            actor_id: Unique customer identifier (e.g., "customer_001")
            session_id: Unique session identifier (e.g., uuid)
        """
        self.memory_id = memory_id
        self.client = memory_client
        self.actor_id = actor_id
        self.session_id = session_id

        # Get namespace patterns from memory strategies
        # Returns: {
        #   "SEMANTIC": "support/customer/{actorId}/semantic",
        #   "USER_PREFERENCE": "support/customer/{actorId}/preferences"
        # }
        self.namespaces = {
            strategy["type"]: strategy["namespaces"][0]
            for strategy in self.client.get_memory_strategies(self.memory_id)
        }

        logger.info(
            f"[MemoryHooks] Initialized for actor={actor_id}, "
            f"session={session_id}, namespaces={list(self.namespaces.keys())}"
        )

    def retrieve_customer_context(self, event: MessageAddedEvent):
        """
        Retrieve customer context BEFORE processing support query

        This hook runs when a new user message is added to the conversation.
        It searches AgentCore Memory for relevant context and injects it into the prompt.

        Flow:
        1. Check if last message is from user (not a tool result)
        2. Extract user query text
        3. For each namespace (SEMANTIC, USER_PREFERENCE):
           a. Call retrieve_memories() with query as search text
           b. Get top_k=3 most relevant memories
        4. Format memories as context strings
        5. Inject context into user prompt

        Example injection:
            Original: "My laptop won't turn on"

            Becomes:
            "Customer Context:
            [SEMANTIC] Customer previously reported ThinkPad X1 power issues
            [SEMANTIC] Last issue resolved by replacing charger
            [USER_PREFERENCE] Prefers detailed technical explanations

            My laptop won't turn on"
        """
        messages = event.agent.messages

        # Only process user messages (not tool results)
        if (
            messages[-1]["role"] == "user"
            and "toolResult" not in messages[-1]["content"][0]
        ):
            user_query = messages[-1]["content"][0]["text"]
            logger.info(f"[MemoryHooks] Retrieving context for query: {user_query[:50]}...")

            try:
                all_context = []

                # Search each namespace for relevant memories
                for context_type, namespace in self.namespaces.items():
                    # Resolve namespace pattern with actual actor_id
                    resolved_namespace = namespace.format(actorId=self.actor_id)

                    logger.debug(
                        f"[MemoryHooks] Searching namespace: {resolved_namespace}"
                    )

                    # Call AgentCore Memory retrieve API
                    memories = self.client.retrieve_memories(
                        memory_id=self.memory_id,
                        namespace=resolved_namespace,
                        query=user_query,  # Semantic search query
                        top_k=3,  # Return top 3 matches
                    )

                    # Format each memory for injection
                    for memory in memories:
                        if isinstance(memory, dict):
                            content = memory.get("content", {})
                            if isinstance(content, dict):
                                text = content.get("text", "").strip()
                                if text:
                                    all_context.append(f"[{context_type.upper()}] {text}")
                                    logger.debug(f"[MemoryHooks] Found: {text[:80]}...")

                # Inject context into user prompt
                if all_context:
                    context_text = "\n".join(all_context)
                    original_text = messages[-1]["content"][0]["text"]
                    messages[-1]["content"][0]["text"] = (
                        f"Customer Context:\n{context_text}\n\n{original_text}"
                    )
                    logger.info(
                        f"[MemoryHooks] Injected {len(all_context)} context items"
                    )
                else:
                    logger.info("[MemoryHooks] No relevant context found")

            except Exception as e:
                logger.error(f"[MemoryHooks ERROR] Failed to retrieve context: {e}")
                # Don't fail the request if memory retrieval fails

    def save_support_interaction(self, event: AfterInvocationEvent):
        """
        Save customer support interaction AFTER agent response

        This hook runs after the agent has generated a response.
        It saves the user query + agent response to AgentCore Memory for future reference.

        Flow:
        1. Check if last message is assistant response
        2. Find the corresponding user query (skip tool results)
        3. Extract both query and response text
        4. Call create_event() to save to memory
        5. AgentCore Memory stores in:
           a. DynamoDB (Short-Term Memory - STM)
           b. S3 Vectors (for semantic search)
        6. Asynchronously, Long-Term Memory (LTM) processes the interaction:
           a. Extracts facts → "Customer owns ThinkPad X1"
           b. Identifies preferences → "Prefers technical language"
           c. Stores in namespaces for future retrieval

        Example saved event:
            {
                "memory_id": "mem-abc123",
                "actor_id": "customer_001",
                "session_id": "uuid-xyz",
                "messages": [
                    ("My laptop won't turn on", "USER"),
                    ("Let me check your warranty...", "ASSISTANT")
                ]
            }
        """
        try:
            messages = event.agent.messages

            # Only process if last message is assistant response
            if len(messages) >= 2 and messages[-1]["role"] == "assistant":
                customer_query = None
                agent_response = None

                # Find last user query and agent response pair
                for msg in reversed(messages):
                    # Get assistant response (first match)
                    if msg["role"] == "assistant" and not agent_response:
                        agent_response = msg["content"][0]["text"]
                    # Get user query (skip tool results)
                    elif (
                        msg["role"] == "user"
                        and not customer_query
                        and "toolResult" not in msg["content"][0]
                    ):
                        customer_query = msg["content"][0]["text"]
                        break

                # Save the interaction if both found
                if customer_query and agent_response:
                    logger.info(
                        f"[MemoryHooks] Saving interaction: "
                        f"query={customer_query[:50]}..., "
                        f"response={agent_response[:50]}..."
                    )

                    # Save to AgentCore Memory
                    self.client.create_event(
                        memory_id=self.memory_id,
                        actor_id=self.actor_id,
                        session_id=self.session_id,
                        messages=[
                            (customer_query, "USER"),
                            (agent_response, "ASSISTANT"),
                        ],
                    )

                    logger.info("[MemoryHooks] Successfully saved interaction to memory")
                else:
                    logger.warning(
                        f"[MemoryHooks] Incomplete interaction: "
                        f"query={bool(customer_query)}, response={bool(agent_response)}"
                    )

        except Exception as e:
            logger.error(f"[MemoryHooks ERROR] Failed to save interaction: {e}")
            # Don't fail the request if memory save fails

    def register_hooks(self, registry: HookRegistry) -> None:
        """
        Register hooks with Strands agent

        This is called automatically when hooks=[memory_hooks] is passed to Agent()

        Registers:
        - MessageAddedEvent → retrieve_customer_context()
        - AfterInvocationEvent → save_support_interaction()
        """
        registry.add_callback(MessageAddedEvent, self.retrieve_customer_context)
        registry.add_callback(AfterInvocationEvent, self.save_support_interaction)
        logger.info("[MemoryHooks] Registered MessageAdded + AfterInvocation hooks")
