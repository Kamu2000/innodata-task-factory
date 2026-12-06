"""Feature tests: click.toml_config_option."""

import click
from click.testing import CliRunner


def _write(tmp_path, text):
    path = tmp_path / "config.toml"
    path.write_text(text)
    return str(path)


def _serve_cli():
    @click.command()
    @click.toml_config_option()
    @click.option("--port", default=8000, type=int)
    @click.option("--host", default="localhost")
    def serve(port, host):
        click.echo(f"{host}:{port}")

    return serve


def test_defaults_from_toml(tmp_path):
    cli = _serve_cli()
    cfg = _write(tmp_path, '[serve]\nport = 9000\nhost = "example.org"\n')
    result = CliRunner().invoke(cli, ["--config", cfg])
    assert result.exit_code == 0, result.output
    assert result.output == "example.org:9000\n"


def test_cli_value_overrides_toml(tmp_path):
    cli = _serve_cli()
    cfg = _write(tmp_path, "[serve]\nport = 9000\n")
    result = CliRunner().invoke(cli, ["--config", cfg, "--port", "7000"])
    assert result.exit_code == 0
    assert result.output == "localhost:7000\n"


def test_no_config_uses_option_defaults():
    cli = _serve_cli()
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "localhost:8000\n"


def test_custom_section(tmp_path):
    @click.command()
    @click.toml_config_option(section="server")
    @click.option("--port", default=8000, type=int)
    def serve(port):
        click.echo(str(port))

    cfg = _write(tmp_path, "[server]\nport = 9100\n")
    result = CliRunner().invoke(serve, ["--config", cfg])
    assert result.exit_code == 0
    assert result.output == "9100\n"


def test_unknown_keys_ignored(tmp_path):
    cli = _serve_cli()
    cfg = _write(tmp_path, "[serve]\nport = 9001\nnonexistent = 3\n")
    result = CliRunner().invoke(cli, ["--config", cfg])
    assert result.exit_code == 0
    assert result.output == "localhost:9001\n"


def test_missing_section_is_not_an_error(tmp_path):
    cli = _serve_cli()
    cfg = _write(tmp_path, "[other]\nport = 1\n")
    result = CliRunner().invoke(cli, ["--config", cfg])
    assert result.exit_code == 0
    assert result.output == "localhost:8000\n"


def test_missing_file_errors(tmp_path):
    cli = _serve_cli()
    result = CliRunner().invoke(cli, ["--config", str(tmp_path / "nope.toml")])
    assert result.exit_code == 2
    assert "does not exist" in result.output


def test_malformed_toml_errors(tmp_path):
    cli = _serve_cli()
    cfg = _write(tmp_path, "[serve\nport == 9\n")
    result = CliRunner().invoke(cli, ["--config", cfg])
    assert result.exit_code == 2
    assert "Could not read TOML config file" in result.output


def test_types_are_cast(tmp_path):
    @click.command()
    @click.toml_config_option()
    @click.option("--count", default=1, type=int)
    @click.option("--ratio", default=0.5, type=float)
    @click.option("--verbose", is_flag=True)
    @click.option("--tag", multiple=True)
    def run(count, ratio, verbose, tag):
        click.echo(f"{count} {ratio} {verbose} {','.join(tag)}")

    cfg = _write(
        tmp_path,
        '[run]\ncount = 3\nratio = 1.25\nverbose = true\ntag = ["a", "b"]\n',
    )
    result = CliRunner().invoke(run, ["--config", cfg])
    assert result.exit_code == 0, result.output
    assert result.output == "3 1.25 True a,b\n"


def test_group_subcommand_section(tmp_path):
    @click.group()
    def cli():
        pass

    @cli.command()
    @click.toml_config_option()
    @click.option("--port", default=8000, type=int)
    def serve(port):
        click.echo(str(port))

    cfg = _write(tmp_path, "[serve]\nport = 9200\n")
    result = CliRunner().invoke(cli, ["serve", "--config", cfg])
    assert result.exit_code == 0
    assert result.output == "9200\n"


def test_custom_option_name(tmp_path):
    @click.command()
    @click.toml_config_option("--settings")
    @click.option("--port", default=8000, type=int)
    def serve(port):
        click.echo(str(port))

    cfg = _write(tmp_path, "[serve]\nport = 9300\n")
    result = CliRunner().invoke(serve, ["--settings", cfg])
    assert result.exit_code == 0
    assert result.output == "9300\n"
