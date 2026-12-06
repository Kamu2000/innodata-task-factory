"""Feature tests: click.Duration parameter type."""

from datetime import timedelta

import pytest

import click
from click.testing import CliRunner


@pytest.fixture()
def dtype():
    return click.Duration()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("45s", timedelta(seconds=45)),
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("2d", timedelta(days=2)),
        ("1w", timedelta(weeks=1)),
        ("500ms", timedelta(milliseconds=500)),
        ("90m", timedelta(minutes=90)),
        ("1.5h", timedelta(hours=1.5)),
        ("1w2d12h", timedelta(weeks=1, days=2, hours=12)),
        ("1h 30m", timedelta(hours=1, minutes=30)),
        ("30", timedelta(seconds=30)),
        ("0s", timedelta(0)),
    ],
)
def test_convert_valid(dtype, raw, expected):
    assert dtype.convert(raw, None, None) == expected


def test_convert_timedelta_passthrough(dtype):
    value = timedelta(minutes=5)
    assert dtype.convert(value, None, None) is value


def test_convert_number_is_seconds(dtype):
    assert dtype.convert(12, None, None) == timedelta(seconds=12)
    assert dtype.convert(1.5, None, None) == timedelta(seconds=1.5)


@pytest.mark.parametrize(
    "raw", ["", "abc", "1x", "h30m", "1h30", "-5s", "1 h x", "1.2.3h", "10y"]
)
def test_convert_invalid(dtype, raw):
    with pytest.raises(click.BadParameter) as excinfo:
        dtype.convert(raw, None, None)
    assert "not a valid duration" in str(excinfo.value)


def test_error_message_shows_example(dtype):
    with pytest.raises(click.BadParameter) as excinfo:
        dtype.convert("soon", None, None)
    message = str(excinfo.value)
    assert "'1h30m'" in message or "1h30m" in message


def test_type_name_and_metavar(runner=None):
    assert click.Duration.name == "duration"

    @click.command()
    @click.option("--wait", type=click.Duration())
    def cli(wait):
        click.echo(repr(wait))

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "DURATION" in result.output


def test_cli_option_end_to_end():
    @click.command()
    @click.option("--timeout", type=click.Duration(), default="30s")
    def cli(timeout):
        click.echo(str(timeout.total_seconds()))

    runner = CliRunner()
    result = runner.invoke(cli, ["--timeout", "1m30s"])
    assert result.exit_code == 0
    assert result.output == "90.0\n"

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "30.0\n"


def test_cli_argument_end_to_end():
    @click.command()
    @click.argument("delay", type=click.Duration())
    def cli(delay):
        click.echo(str(delay))

    result = CliRunner().invoke(cli, ["2d"])
    assert result.exit_code == 0
    assert result.output == "2 days, 0:00:00\n"


def test_cli_invalid_value_errors():
    @click.command()
    @click.option("--timeout", type=click.Duration())
    def cli(timeout):
        click.echo("never")

    result = CliRunner().invoke(cli, ["--timeout", "tomorrow"])
    assert result.exit_code == 2
    assert "not a valid duration" in result.output
