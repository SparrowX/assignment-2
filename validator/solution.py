import json

from PIL import Image

from validator.baseline import _ask, judge_data_and_chart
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
