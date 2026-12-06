"""Feature tests: command aliases for click.Group."""

import pytest

import click
from click.shell_completion import ShellComplete
from click.testing import CliRunner


def _get_words(cli, args, incomplete):
    comp = ShellComplete(cli, {}, cli.name, "_CLICK_COMPLETE")
    return [c.value for c in comp.get_completions(args, incomplete)]


@pytest.fixture()
def runner():
    return CliRunner()


def _make_cli():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["srv", "s"])
    def serve():
        """Start the server."""
        click.echo("serving")

    @cli.command()
    def build():
        """Build the project."""
        click.echo("building")

    return cli


def test_alias_dispatch(runner):
    cli = _make_cli()
    result = runner.invoke(cli, ["srv"])
    assert result.exit_code == 0
    assert result.output == "serving\n"


def test_all_aliases_dispatch(runner):
    cli = _make_cli()
    for name in ("serve", "srv", "s"):
        result = runner.invoke(cli, [name])
        assert result.exit_code == 0, name
        assert result.output == "serving\n"


def test_alias_dispatch_with_arguments(runner):
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["hi"])
    @click.argument("name")
    def hello(name):
        click.echo(f"hello {name}")

    result = runner.invoke(cli, ["hi", "world"])
    assert result.exit_code == 0
    assert result.output == "hello world\n"


def test_add_command_aliases(runner):
    cli = click.Group("cli")
    cmd = click.Command("deploy", callback=lambda: click.echo("deployed"))
    cli.add_command(cmd, aliases=["dep", "d"])

    assert cli.get_command(click.Context(cli), "dep") is cmd
    assert cli.get_command(click.Context(cli), "d") is cmd
    result = runner.invoke(cli, ["dep"])
    assert result.exit_code == 0
    assert result.output == "deployed\n"


def test_get_command_unknown_returns_none():
    cli = _make_cli()
    ctx = click.Context(cli)
    assert cli.get_command(ctx, "nope") is None
    assert cli.get_command(ctx, "srv") is cli.commands["serve"]


def test_help_lists_aliases_once(runner):
    cli = _make_cli()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "(aliases: srv, s)" in result.output
    # The command is listed once, under its canonical name.
    assert result.output.count("Start the server.") == 1
    lines = [line for line in result.output.splitlines() if "serve" in line]
    assert any(line.strip().startswith("serve") for line in lines)


def test_help_for_alias_shows_command_help(runner):
    cli = _make_cli()
    result = runner.invoke(cli, ["srv", "--help"])
    assert result.exit_code == 0
    assert "Start the server." in result.output


def test_completion_includes_aliases():
    cli = _make_cli()
    words = _get_words(cli, [], "")
    assert "serve" in words
    assert "srv" in words
    assert "s" in words
    assert "build" in words


def test_completion_prefix_matches_alias():
    cli = _make_cli()
    words = _get_words(cli, [], "sr")
    assert "srv" in words


def test_alias_conflicting_with_command_name():
    cli = click.Group("cli")
    cli.add_command(click.Command("one"))
    with pytest.raises(ValueError):
        cli.add_command(click.Command("two"), aliases=["one"])


def test_alias_conflicting_with_other_alias():
    cli = click.Group("cli")
    cli.add_command(click.Command("one"), aliases=["x"])
    with pytest.raises(ValueError):
        cli.add_command(click.Command("two"), aliases=["x"])


def test_alias_equal_to_own_name():
    cli = click.Group("cli")
    with pytest.raises(ValueError):
        cli.add_command(click.Command("one"), aliases=["one"])


def test_unknown_command_still_errors(runner):
    cli = _make_cli()
    result = runner.invoke(cli, ["serv"])
    assert result.exit_code != 0
    assert "No such command" in result.output
