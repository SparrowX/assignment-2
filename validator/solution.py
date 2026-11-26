import json

from PIL import Image

from validator.baseline import _ask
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


def judge_data_and_chart(run: Run) -> list[Error]:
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
