"""Feature tests: Choice prefix matching."""

import pytest

import click
from click.testing import CliRunner


def _cli(**choice_kwargs):
    @click.command()
    @click.argument("color", type=click.Choice(["red", "green", "blue"], **choice_kwargs))
    def cli(color):
        click.echo(color)

    return cli


def test_unambiguous_prefix_resolves():
    ctype = click.Choice(["apple", "banana", "cherry"], prefix_matching=True)
    assert ctype.convert("app", None, None) == "apple"
    assert ctype.convert("b", None, None) == "banana"
    assert ctype.convert("cher", None, None) == "cherry"


def test_exact_match_still_wins():
    ctype = click.Choice(["go", "gopher"], prefix_matching=True)
    assert ctype.convert("go", None, None) == "go"
    assert ctype.convert("goph", None, None) == "gopher"


def test_ambiguous_prefix_fails():
    ctype = click.Choice(["start", "stop", "status"], prefix_matching=True)
    with pytest.raises(click.BadParameter) as excinfo:
        ctype.convert("st", None, None)
    message = str(excinfo.value)
    assert "ambiguous" in message
    assert "start" in message
    assert "status" in message
    assert "stop" in message


def test_non_matching_value_fails_with_standard_message():
    ctype = click.Choice(["red", "green"], prefix_matching=True)
    with pytest.raises(click.BadParameter) as excinfo:
        ctype.convert("purple", None, None)
    assert "not one of" in str(excinfo.value)


def test_prefix_matching_disabled_by_default():
    ctype = click.Choice(["apple", "banana"])
    assert ctype.prefix_matching is False
    with pytest.raises(click.BadParameter):
        ctype.convert("app", None, None)


def test_empty_value_does_not_prefix_match():
    ctype = click.Choice(["apple", "apricot"], prefix_matching=True)
    with pytest.raises(click.BadParameter):
        ctype.convert("", None, None)


def test_case_insensitive_prefix_matching():
    ctype = click.Choice(
        ["Apple", "Banana"], case_sensitive=False, prefix_matching=True
    )
    assert ctype.convert("APP", None, None) == "Apple"
    assert ctype.convert("ban", None, None) == "Banana"


def test_case_sensitive_prefix_matching():
    ctype = click.Choice(["Apple", "apricot"], prefix_matching=True)
    assert ctype.convert("App", None, None) == "Apple"
    assert ctype.convert("apr", None, None) == "apricot"
    with pytest.raises(click.BadParameter):
        ctype.convert("app", None, None)


def test_cli_end_to_end():
    runner = CliRunner()
    cli = _cli(prefix_matching=True)
    result = runner.invoke(cli, ["gre"])
    assert result.exit_code == 0
    assert result.output == "green\n"

    result = runner.invoke(cli, ["blue"])
    assert result.exit_code == 0
    assert result.output == "blue\n"


def test_cli_ambiguous_prefix_errors():
    runner = CliRunner()

    @click.command()
    @click.argument(
        "action",
        type=click.Choice(["start", "stop"], prefix_matching=True),
    )
    def cli(action):
        click.echo(action)

    result = runner.invoke(cli, ["st"])
    assert result.exit_code == 2
    assert "ambiguous" in result.output
