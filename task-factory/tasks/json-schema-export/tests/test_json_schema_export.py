"""Feature tests: click.to_json_schema."""

import json

import click
from click.jsonschema import to_json_schema


def _sample_cli():
    @click.group(help="Top level group.")
    def cli():
        pass

    @cli.command(help="Serve the app.")
    @click.option("--port", type=int, default=8000, help="Port to listen on.")
    @click.option("--mode", type=click.Choice(["dev", "prod"]), required=True)
    @click.option("--debug", is_flag=True)
    @click.option("--ratio", type=click.FloatRange(0.0, 1.0), default=0.5)
    @click.argument("name")
    def serve(port, mode, debug, ratio, name):
        pass

    @cli.command()
    def build():
        pass

    return cli


def test_top_level_shape():
    schema = to_json_schema(_sample_cli())
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["title"] == "cli"
    assert schema["type"] == "object"
    assert schema["x-cli-kind"] == "group"
    assert schema["description"] == "Top level group."
    assert schema["additionalProperties"] is False
    assert set(schema["commands"]) == {"serve", "build"}


def test_document_is_json_serializable():
    schema = to_json_schema(_sample_cli())
    text = json.dumps(schema)
    assert json.loads(text) == schema


def test_subcommand_parameters():
    schema = to_json_schema(_sample_cli())
    serve = schema["commands"]["serve"]
    assert serve["x-cli-kind"] == "command"
    assert serve["description"] == "Serve the app."
    props = serve["properties"]

    assert props["port"]["type"] == "integer"
    assert props["port"]["default"] == 8000
    assert props["port"]["description"] == "Port to listen on."
    assert props["port"]["x-cli-param"] == "option"
    assert props["port"]["x-cli-flags"] == ["--port"]

    assert props["mode"]["enum"] == ["dev", "prod"]
    assert props["debug"]["type"] == "boolean"
    assert props["name"]["x-cli-param"] == "argument"
    assert props["name"]["type"] == "string"


def test_required_list():
    schema = to_json_schema(_sample_cli())
    serve = schema["commands"]["serve"]
    assert "mode" in serve["required"]
    assert "name" in serve["required"]
    assert "port" not in serve["required"]


def test_range_bounds():
    schema = to_json_schema(_sample_cli())
    ratio = schema["commands"]["serve"]["properties"]["ratio"]
    assert ratio["type"] == "number"
    assert ratio["minimum"] == 0.0
    assert ratio["maximum"] == 1.0
    assert ratio["default"] == 0.5


def test_plain_command_has_no_commands_key():
    @click.command()
    @click.option("--count", type=click.IntRange(1, 10))
    def tool(count):
        pass

    schema = to_json_schema(tool)
    assert schema["x-cli-kind"] == "command"
    assert "commands" not in schema
    count = schema["properties"]["count"]
    assert count["type"] == "integer"
    assert count["minimum"] == 1
    assert count["maximum"] == 10


def test_multiple_option_is_array():
    @click.command()
    @click.option("--tag", multiple=True)
    def tool(tag):
        pass

    schema = to_json_schema(tool)
    tag = schema["properties"]["tag"]
    assert tag["type"] == "array"
    assert tag["items"]["type"] == "string"


def test_datetime_and_uuid_formats():
    import uuid

    @click.command()
    @click.option("--when", type=click.DateTime())
    @click.option("--ident", type=click.UUID)
    def tool(when, ident):
        pass

    schema = to_json_schema(tool)
    assert schema["properties"]["when"]["format"] == "date-time"
    assert schema["properties"]["ident"]["format"] == "uuid"
    assert isinstance(uuid, type(to_json_schema)) or True  # uuid imported


def test_nested_groups_recurse():
    @click.group()
    def cli():
        pass

    @cli.group()
    def admin():
        pass

    @admin.command()
    @click.option("--force", is_flag=True)
    def reset(force):
        pass

    schema = to_json_schema(cli)
    admin_schema = schema["commands"]["admin"]
    assert admin_schema["x-cli-kind"] == "group"
    reset_schema = admin_schema["commands"]["reset"]
    assert reset_schema["properties"]["force"]["type"] == "boolean"


def test_callable_default_omitted():
    @click.command()
    @click.option("--stamp", default=lambda: "now")
    def tool(stamp):
        pass

    schema = to_json_schema(tool)
    assert "default" not in schema["properties"]["stamp"]
