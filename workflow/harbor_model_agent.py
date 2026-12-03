"""Host-side model requests with bash actions executed only in the Harbor sandbox."""

import asyncio
import json

import modal
from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

STEP_LIMIT = 20
SUBMIT = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"
BASH = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": "Run a shell command in /app inside the task container.",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}


class HarborModelAgent(BaseAgent):
    @staticmethod
    def name() -> str:
        return "course-bash"

    def version(self) -> str:
        return "1"

    async def setup(self, environment: BaseEnvironment) -> None:
        self.gateway = modal.Function.from_name("hw2-generation-gateway", "complete")

    async def _bash(self, call: dict, environment: BaseEnvironment) -> tuple[str, bool]:
        try:
            fn = call["function"]
            args = json.loads(fn["arguments"])
            if fn["name"] != "bash" or not isinstance(args, dict):
                raise ValueError
            command = args["command"]
            if not isinstance(command, str):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return 'Invalid tool call. Use bash with {"command": "<shell command>"}.', False
        try:
            result = await environment.exec(command=command, cwd="/app", timeout_sec=120)
        except asyncio.TimeoutError:
            return "Command timed out after 120 seconds.", False
        output = "\n".join(s for s in (result.stdout, result.stderr) if s)
        if len(output) > 6000:
            output = output[:3000] + "\n[output truncated]\n" + output[-3000:]
        return f"Exit code: {result.return_code}\n{output}", command.strip() == SUBMIT and result.return_code == 0

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        messages = [
            {"role": "system", "content": (
                "Solve the user's plotting task in /app using the bash tool. Files persist between "
                "commands. Create and run your plotting script and leave all requested files. "
                f"When finished, submit by calling bash with exactly: {SUBMIT}"
            )},
            {"role": "user", "content": instruction},
        ]
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        context.metadata = {"stop_reason": "running", "steps": 0}
        generation = {"temperature": 0.0, "max_tokens": 4096}
        # The deployed gateway handles Qwen's required-tool JSON fallback.
        if self.model_name and self.model_name.startswith("Qwen/Qwen2.5-Coder-"):
            generation["tool_choice"] = "required"
        with (self.logs_dir / "model-messages.jsonl").open("w", buffering=1) as trace:
            def record(message):
                trace.write(json.dumps(message, ensure_ascii=False) + "\n")

            for message in messages:
                record(message)
            for step in range(1, STEP_LIMIT + 1):
                context.metadata["steps"] = step
                raw = await self.gateway.remote.aio({
                    "model": self.model_name,
                    "messages": messages,
                    "tools": [BASH],
                    "generation": generation,
                })
                reply = raw["choices"][0]["message"]
                assistant = {key: reply[key] for key in ("role", "content", "reasoning_content", "tool_calls")
                             if key in reply}
                messages.append(assistant)
                record(assistant)
                calls = assistant.get("tool_calls") or []
                if not calls:
                    reminder = {"role": "user", "content": "Use the bash tool to act or submit."}
                    messages.append(reminder)
                    record(reminder)
                for call in calls:
                    observation, submitted = await self._bash(call, environment)
                    message = {"role": "tool", "tool_call_id": call["id"], "content": observation}
                    messages.append(message)
                    record(message)
                    if submitted:
                        context.metadata["stop_reason"] = "submitted"
                        return
            context.metadata["stop_reason"] = "step_limit"
