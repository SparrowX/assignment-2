import base64
import csv
import io
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openai import BadRequestError
from PIL import Image
from pydantic import BaseModel

from validator.baseline import _ask, _context_overflow
from validator.model import complete
from validator.prediction import Error, ErrorFamily
from validator.runner import Run


def judge_execution(run: Run) -> list[Error]:
    if run.figure is None:
        return [Error(
            family=ErrorFamily.EXECUTION_FAILURE,
            evidence="The run produced no figure.png.",
        )]

    try:
        with Image.open(run.figure) as image:
            image.load()
    except OSError as exc:
        return [Error(
            family=ErrorFamily.EXECUTION_FAILURE,
            evidence=f"The submitted figure could not be decoded: {exc}",
        )]

    return []


class _Counter(BaseModel):
    column: str
    resets_after: list[str]


class _WindowPlan(BaseModel):
    row_key: str | None
    windows: list[tuple[str, str]]
    sums: list[str]
    counters: list[_Counter]


class _Findings(BaseModel, extra="forbid"):
    wrong_data: str | None
    wrong_chart: str | None


def _window_totals(source: str, plan: _WindowPlan) -> dict[str, dict[str, str]] | None:
    """Compute (start, end] sums and counter increases using the opening reading."""
    if not plan.row_key or not plan.windows or not (plan.sums or plan.counters):
        return None
    rows = list(csv.DictReader(io.StringIO(source)))
    try:
        positions = {row[plan.row_key]: i for i, row in enumerate(rows)}
        if len(positions) != len(rows):
            return None
        totals = {}
        for start, end in plan.windows:
            left, right = positions[start], positions[end]
            if left >= right:
                return None
            values = {}
            for col in plan.sums:
                values[col] = sum(Decimal(row[col]) for row in rows[left + 1:right + 1])
            for counter in plan.counters:
                resets = set(counter.resets_after)
                if not resets.issubset(positions) or counter.column in values:
                    return None
                increase = Decimal(0)
                for i in range(left, right):
                    a, b = rows[i], rows[i + 1]
                    opening = 0 if a[plan.row_key] in resets else Decimal(a[counter.column])
                    delta = Decimal(b[counter.column]) - opening
                    if delta < 0:
                        return None
                    increase += delta
                values[counter.column] = increase
            if not all(value.is_finite() for value in values.values()):
                return None
            totals[f"({start}, {end}]"] = {k: str(v) for k, v in values.items()}
        return totals
    except (KeyError, InvalidOperation, TypeError):
        return None


def _window_reply(prompt: str, *, figure: Path | None = None, as_json: bool = True) -> str:
    content = [{"type": "text", "text": prompt}]
    if figure is not None:
        encoded = base64.b64encode(figure.read_bytes()).decode()
        content.append({
            "type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}
        })
    options = {"response_format": {"type": "json_object"}} if as_json else {}
    response = complete([{"role": "user", "content": content}], max_tokens=1400, **options)
    choice = response["choices"][0]
    if choice["finish_reason"] != "stop" or not choice["message"]["content"]:
        raise ValueError("Incomplete response from the window chart judge")
    return choice["message"]["content"]


def _judge_window_bars(run: Run) -> list[Error] | None:
    instructions = run.instructions.lower()
    if not all(re.search(pattern, instructions) for pattern in (
        r"\bbars?\b", r"\b(?:windows?|intervals?)\b", r"\b(?:cumulative|counters?)\b",
    )):
        return None
    if len(run.inputs) != 1 or run.figure is None:
        return None
    csv_path = next(iter(run.inputs.values()))
    if csv_path.suffix.lower() != ".csv":
        return None
    source = csv_path.read_text(errors="replace")
    plan_prompt = (
        "Translate the requested time-window aggregation into a machine-readable plan. "
        "Do not calculate the answer. Use exactly this JSON format:\n"
        '{"row_key":"name of the ordered column","windows":[["opening row key",'
        '"closing row key"]],"sums":["column to sum"],"counters":[{"column":"cumulative '
        'column","resets_after":["row key immediately BEFORE a stated reset to zero"]}]}.\n'
        "Specify the opening sample itself as the start, even though its value is excluded "
        "from the sum. For consecutive windows the next opening is the previous closing. "
        "A reset within a window does not start a new window. Use exact column names and "
        "existing row keys. Use empty lists for unused measures. If the task cannot be "
        "described by (start, end] intervals with sums and/or cumulative increases, "
        "return null for row_key and empty lists."
    )
    try:
        plan = _WindowPlan.model_validate_json(
            _window_reply(f"{plan_prompt}\nTask:\n{run.instructions}\nCSV:\n{source}")
        )
        totals = _window_totals(source, plan)
        if totals is None:
            return None
        observed = _window_reply(
            "Transcribe the chart from left to right, group by group. List the visible "
            "bars, their colors and the numbers actually printed on each. Include the "
            "axes and legend. Record a blank position as blank. Do not infer a height "
            "or label for an invisible bar.",
            figure=run.figure, as_json=False,
        )
        findings = _Findings.model_validate_json(_window_reply(
            "Compare the following chart observations with the task and the computed "
            "reference values. Return JSON with keys wrong_data and wrong_chart. For "
            "each give null if correct or one short sentence with concrete evidence. "
            "For data, cite a visible value and its expected value in the same group. "
            "For design, match the visible marks, labels and legend to explicit "
            "requirements. If a required per-bar annotation is missing, state how many "
            "labels are visible versus required, including positions with no visible bar. "
            "For a mark with no matching legend entry describe its color. Accept equivalent "
            "wording and numeric formats. Do not assign a value to an unseen bar.\n"
            f"Task: {run.instructions}\nReference: {json.dumps(totals)}\nVisible: {observed}"
        ))
    except BadRequestError as error:
        if _context_overflow(error):
            return None  # The general judge below can compact large inputs and figures.
        raise
    return [
        Error(family=family, evidence=text)
        for family, text in findings.model_dump().items() if text is not None
    ]


def judge_data_and_chart(run: Run) -> list[Error]:
    window_errors = _judge_window_bars(run)
    if window_errors is not None:
        return window_errors
    data_question = """
Does the saved figure show incorrect data?

Use the task and its inputs to determine what each requested series or
group represents. When a calculation is required, derive the expected
value using the requested grouping, aggregation, and units.

Compare that expectation with the corresponding mark in the saved figure.
If its exact value is hard to read, the final plotting code can help
establish what was plotted. A missing value label alone does not establish
that the underlying value is wrong. Treat numerically equivalent values
as equal, allowing for the precision requested by the task.

Answer YES only if you can name the affected group or series and state
what was expected and what was actually plotted. Otherwise answer NO.
"""
    chart_question = """
Does the saved figure violate an explicit chart-design requirement?

Identify the requirements stated in the task and inspect the final PNG
against them. If a requirement applies to every panel or mark, check each
one. For example, match required value labels to their individual marks,
and match legend entries to the series they identify. Accept alternative
styling when the task leaves that choice open.

Answer YES only if you can identify the requirement and point to a
specific missing or conflicting feature in the figure. Otherwise answer NO.
"""
    data_errors = _ask(run, ErrorFamily.WRONG_DATA, data_question)
    chart_errors = _ask(run, ErrorFamily.WRONG_CHART, chart_question)
    return data_errors + chart_errors


def _recent_figure_command(run: Run) -> str:
    for message in reversed(run.messages):
        for call in reversed(message.get("tool_calls") or []):
            function = call.get("function", {})
            if function.get("name") != "bash":
                continue
            args = function.get("arguments")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    continue
            command = args.get("command") if isinstance(args, dict) else None
            if isinstance(command, str) and "savefig" in command and "figure.png" in command:
                return command
    return ""


def judge_readability(run: Run) -> list[Error]:
    question = (
        "Does a concrete defect make the saved figure difficult to read? Check text "
        "clipping and overlap, obscured data, and invisible or illegible marks. "
        "Use the PNG and the code that actually generated it. Resolve earlier drafts "
        "using later edits and execution results. For a color complaint, identify the "
        "series and panel. Establish the color of the surrounding axes or underlying "
        "layer independently of the mark, using the final style or what is visible "
        "just outside the mark. Check any contrasting outline. For a marker on a filled "
        "shape, compare it to that shape. For the shape itself, compare its silhouette "
        "to its surroundings. Visible summary lines can coexist with an invisible body. "
        "Answer YES only for a specific supported defect and give its location and "
        "evidence. Answer NO if no such defect is supported."
    )
    command = _recent_figure_command(run)
    # Keep long commands in the trajectory, where _ask can compact them if needed.
    if command and len(command) <= 4000:
        question += (
            "\nMost recent recorded command containing savefig and figure.png. "
            "Check whether it ran and whether later steps changed its output:\n" + command
        )
    return _ask(run, ErrorFamily.HARD_TO_READ, question)


def validate(run: Run) -> list[Error]:
    execution_errors = judge_execution(run)
    if execution_errors:
        return execution_errors
    return judge_data_and_chart(run) + judge_readability(run)
