from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import StructuredTool
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.core.run_events import publish_run_event
from app.core.state_machine import backoff_seconds, task_failure_decision
from app.core.graph import NodeDef
from app.models import Run, Task, TaskStatus, User, Workflow
from app.workers.tools.web_search import tavily_search
from app.workers.tools.code_executor import run_python_code
from app.workers.tools.email_sender import send_email_smtp
from app.workers.tools.http_request import send_http_request
from app.workers.tools.memory_store import save_to_memory_db, search_memory_db

log = get_logger("flowai.agent_worker")


def _upstream_text(upstream: dict[str, Any]) -> str:
    parts: list[str] = []
    for k, v in upstream.items():
        if isinstance(v, dict) and "text" in v:
            parts.append(f"[{k}]: {v['text']}")
        else:
            parts.append(f"[{k}]: {json.dumps(v, default=str)[:8_000]}")
    return "\n".join(parts)


def _make_tools(
    session: Session,
    user_id: uuid.UUID,
) -> list[StructuredTool]:
    def web_search(query: str, max_results: int = 3) -> str:
        return tavily_search(query, max_results)

    def run_python_code_tool(code: str) -> str:
        return run_python_code(code)

    def send_http_request_tool(
        method: str, url: str, headers_json: str = "{}", body: str = ""
    ) -> str:
        return send_http_request(method, url, headers_json, body)

    def save_to_memory_tool(content: str) -> str:
        return save_to_memory_db(session, user_id, content)

    def search_memory_tool(query: str, k: int = 5) -> str:
        return search_memory_db(session, user_id, query, k)

    def send_email_tool(to_address: str, subject: str, body: str) -> str:
        return send_email_smtp(to_address, subject, body)

    return [
        StructuredTool.from_function(
            web_search,
            name="web_search",
            description="Search the web using Tavily and return summaries and sources.",
        ),
        StructuredTool.from_function(
            run_python_code,
            name="run_python_code",
            description="Run a short, import-free Python snippet in a timeout sandbox. No imports allowed.",
        ),
        StructuredTool.from_function(
            send_http_request_tool,
            name="send_http_request",
            description="Make an HTTP request (GET, POST, etc.) and return status and truncated body text.",
        ),
        StructuredTool.from_function(
            save_to_memory_tool,
            name="save_to_memory",
            description="Store text in the user's RAG memory (pgvector) for later search.",
        ),
        StructuredTool.from_function(
            search_memory_tool,
            name="search_memory",
            description="Search stored memories semantically (when embeddings are configured).",
        ),
        StructuredTool.from_function(
            send_email_tool,
            name="send_email",
            description="Send an email via configured SMTP. Requires server-side SMTP environment variables.",
        ),
    ]


def _select_tools(
    all_tools: Sequence[StructuredTool], selected: list[str] | None
) -> list[StructuredTool]:
    if not selected:
        return list(all_tools)
    names = {t.name: t for t in all_tools}
    return [names[n] for n in selected if n in names]


def _run_trigger(_node: NodeDef, _upstream: dict[str, Any]) -> dict[str, Any]:
    return {
        "text": "Trigger fired",
        "ts": datetime.now(timezone.utc).isoformat(),
    }


def _run_output(
    _node: NodeDef, upstream: dict[str, Any]
) -> dict[str, Any]:
    text = _upstream_text(upstream)
    return {"text": text, "kind": "output"}


def _run_condition(
    node: NodeDef, upstream: dict[str, Any]
) -> dict[str, Any]:
    expr = (node.data or {}).get("expression", "").strip()
    text = _upstream_text(upstream)
    val = False
    if expr:
        # Safe bounded evaluation: only allow "contains:substring" pattern
        if expr.lower().startswith("contains:"):
            needle = expr.split(":", 1)[1].strip()
            val = needle.lower() in text.lower()
        else:
            val = bool(text)
    else:
        val = bool(text and text.lower().strip() not in ("", "null", "false", "0"))
    route = "true" if val else "false"
    return {
        "text": f"condition={val}",
        "value": val,
        "route": route,
    }


def _stream_callback_factory(
    run_id: str, node_id: str, task_id: str
) -> Callable[[str], None]:
    def _on_token(t: str) -> None:
        if not t:
            return
        publish_run_event(
            run_id,
            "log_chunk",
            {
                "task_id": task_id,
                "node_id": node_id,
                "token": t,
            },
        )

    return _on_token


def _langchain_tool_loop(
    run_id: str,
    node_id: str,
    task_id: str,
    system_prompt: str,
    user_content: str,
    tools: list[StructuredTool],
    model_id: str,
) -> str:
    s = get_settings()
    if not s.has_anthropic:
        return "Error: ANTHROPIC_API_KEY is not configured on the server."

    llm = ChatAnthropic(
        model=model_id,
        temperature=0.2,
        api_key=s.anthropic_api_key,
        max_tokens=8_000,
    )
    on_token = _stream_callback_factory(run_id, node_id, task_id)
    model_with_tools = llm.bind_tools(tools)

    messages: list = [
        SystemMessage(content=system_prompt or "You are a helpful agent."),
        HumanMessage(content=user_content),
    ]

    final_text_parts: list[str] = []
    for _ in range(24):
        last = model_with_tools.invoke(messages)
        if not isinstance(last, AIMessage):
            break
        if last.tool_calls:
            messages.append(last)
            for call in last.tool_calls:
                name = str(call.get("name", ""))
                args = call.get("args", {}) or {}
                tool_map = {t.name: t for t in tools}
                t = tool_map.get(name)
                if not t:
                    out = f"Unknown tool: {name}"
                else:
                    out = t.invoke(args)
                publish_run_event(
                    run_id,
                    "log_chunk",
                    {
                        "task_id": task_id,
                        "node_id": node_id,
                        "tool": name,
                        "result_preview": (out or "")[:2_000],
                    },
                )
                messages.append(
                    ToolMessage(
                        content=str(out),
                        tool_call_id=str(
                            call.get("id", name),
                        ),
                    )
                )
            continue
        if last.content:
            if isinstance(last.content, str):
                on_token(last.content)
                final_text_parts.append(last.content)
            else:
                for block in last.content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        t = str(block.get("text", ""))
                        on_token(t)
                        final_text_parts.append(t)
        break
    return "".join(final_text_parts).strip() or "No output."


def _run_ai_agent(
    session: Session,
    run: Run,
    node: NodeDef,
    task: Task,
    upstream: dict[str, Any],
) -> dict[str, Any]:
    s = get_settings()
    data = node.data or {}
    system_prompt = str(data.get("systemPrompt", "You are a FlowAI agent."))
    model_id = str(data.get("model", s.anthropic_model) or s.anthropic_model)
    selected_tools = data.get("tools")
    st_list: list[str] = []
    if isinstance(selected_tools, list):
        st_list = [str(x) for x in selected_tools]

    w = session.get(Workflow, run.workflow_id)
    if w is None:
        raise ValueError("workflow not found for run")
    user = session.get(User, w.user_id)
    if user is None:
        raise ValueError("user not found for workflow")
    all_tools = _make_tools(session, user.id)
    tools = _select_tools(all_tools, st_list)
    user_content = _upstream_text(upstream) or "No upstream context. Begin."
    if data.get("userInstruction"):
        user_content = str(data.get("userInstruction")) + "\n\n" + user_content

    text = _langchain_tool_loop(
        str(run.id),
        node.id,
        str(task.id),
        system_prompt,
        user_content,
        tools,
        model_id,
    )
    return {
        "text": text,
        "model": model_id,
    }


def run_node(
    session: Session,
    run: Run,
    node: NodeDef,
    task: Task,
    upstream: dict[str, Any],
) -> dict[str, Any]:
    ntype = (node.type or "aiAgent").lower()
    if ntype in ("triggernode", "trigger", "input"):
        return _run_trigger(node, upstream)
    if ntype in ("output", "outputnode"):
        return _run_output(node, upstream)
    if ntype in ("condition", "conditionnode"):
        return _run_condition(node, upstream)
    if ntype in ("aiagent", "default"):
        return _run_ai_agent(session, run, node, task, upstream)
    return {
        "text": f"Unsupported node type: {node.type}",
    }


def execute_with_retries(
    session: Session,
    run: Run,
    g_node: NodeDef,
    task: Task,
    upstream: dict[str, Any],
) -> None:
    data = g_node.data or {}
    max_retries = int(data.get("maxRetries", 3) or 3)
    attempt = 0
    while True:
        attempt += 1
        task.attempt_count = attempt
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(timezone.utc)
        task.last_error = None
        session.add(task)
        session.commit()
        publish_run_event(
            str(run.id),
            "task_status",
            {
                "task_id": str(task.id),
                "node_id": g_node.id,
                "status": task.status.value,
                "attempt": attempt,
            },
        )
        out: dict[str, Any] | None = None
        try:
            out = run_node(session, run, g_node, task, upstream)
        except Exception as e:  # noqa: BLE001
            out = None
            task.last_error = str(e)
            log.exception("node_failed", extra={"node_id": g_node.id})
        if out is not None and task.last_error is None:
            task.output = out
            task.status = TaskStatus.COMPLETED
            task.finished_at = datetime.now(timezone.utc)
            session.add(task)
            session.commit()
            publish_run_event(
                str(run.id),
                "task_status",
                {
                    "task_id": str(task.id),
                    "node_id": g_node.id,
                    "status": task.status.value,
                    "attempt": attempt,
                },
            )
            return

        if task_failure_decision(attempt, max_retries).next_status == TaskStatus.RETRYING:
            task.status = TaskStatus.RETRYING
            task.finished_at = None
            session.add(task)
            session.commit()
            publish_run_event(
                str(run.id),
                "task_status",
                {
                    "task_id": str(task.id),
                    "node_id": g_node.id,
                    "status": task.status.value,
                    "attempt": attempt,
                },
            )
            time.sleep(backoff_seconds(attempt - 1))
            continue
        task.status = TaskStatus.DEAD_LETTER
        task.output = {"error": task.last_error or "failed"}
        task.finished_at = datetime.now(timezone.utc)
        session.add(task)
        session.commit()
        publish_run_event(
            str(run.id),
            "task_status",
            {
                "task_id": str(task.id),
                "node_id": g_node.id,
                "status": task.status.value,
                "attempt": attempt,
            },
        )
        from app.core import task_queue as tq

        tq.enqueue_dlx(
            {
                "run_id": str(run.id),
                "task_id": str(task.id),
                "node_id": g_node.id,
            }
        )
        return
