# Export a CLI's structure as JSON Schema with `click.to_json_schema`

Repository: pallets/click at the checked-out base commit. Work in the
repository root; the package source is under `src/click/`.

## Goal

Tools that wrap CLIs (GUIs, agents, docs generators) need a
machine-readable description of a command tree. Add
`click.to_json_schema(command)`, which introspects a `click.Command`
or `click.Group` and returns a JSON Schema (draft 2020-12) document
describing it.

## Required behavior

1. A new module `click/jsonschema.py` providing
   `to_json_schema(command) -> dict`, re-exported as
   `click.to_json_schema`. The returned document must be
   JSON-serializable with the standard `json` module.

2. Every command node is an object with:
   - `"$schema": "https://json-schema.org/draft/2020-12/schema"`
     (top-level node only),
   - `"title"`: the command's name,
   - `"type": "object"`,
   - `"x-cli-kind"`: `"group"` for a `Group`, else `"command"`,
   - `"description"`: the command's help text (stripped), only if it
     has help,
   - `"properties"`: an object mapping each parameter's name to its
     parameter schema (see below),
   - `"required"`: a list of the names of parameters declared
     `required=True`,
   - `"additionalProperties": false`.

3. A group node additionally has `"commands"`: an object mapping each
   registered subcommand's name to its node, recursively (nested
   groups recurse the same way). A plain command node has no
   `"commands"` key.

4. A parameter schema starts from the JSON Schema for its type:

   | Click type            | JSON Schema                                             |
   |-----------------------|---------------------------------------------------------|
   | string / unprocessed  | `{"type": "string"}`                                    |
   | int                   | `{"type": "integer"}`                                   |
   | float                 | `{"type": "number"}`                                    |
   | boolean               | `{"type": "boolean"}`                                   |
   | `Choice`              | `{"type": "string", "enum": [<choices>]}`               |
   | `DateTime`            | `{"type": "string", "format": "date-time"}`             |
   | `UUID`                | `{"type": "string", "format": "uuid"}`                  |
   | `Path` / `File`       | `{"type": "string"}`                                    |
   | `IntRange`/`FloatRange` | the numeric type plus `"minimum"`/`"maximum"` for the bounds that are set |
   | `Tuple`               | `{"type": "array", "items": [<per-element schemas>], "minItems": n, "maxItems": n}` |
   | anything else         | `{"type": "string"}`                                    |

   Enum choices that are `enum.Enum` members are represented by
   their member names.

5. Each parameter schema also carries:
   - `"title"`: the parameter name,
   - `"x-cli-param"`: `"option"` or `"argument"`,
   - `"x-cli-type"`: the Click type's `name` (e.g. `"integer"`,
     `"choice"`, `"text"`),
   - for options, `"x-cli-flags"`: the option's declared flags
     (`opts` followed by `secondary_opts`),
   - `"description"`: the parameter's help text, if it has any,
   - `"default"`: the parameter's default if it is a JSON primitive
     (string/number/boolean/null) or a list/tuple of primitives;
     callable defaults and other non-primitive defaults are omitted,
   - `"x-cli-hidden": true` for hidden parameters (only when hidden).

6. A parameter declared `multiple=True`, and an argument with
   `nargs != 1`, is represented as `{"type": "array", "items":
   <the single-value schema>}` while keeping the metadata keys from
   rule 5 at the array level.

## Non-goals / constraints

- The export is read-only introspection: it must not invoke the CLI
  or require a runtime context.
- No new dependencies; output must round-trip through `json.dumps` /
  `json.loads` unchanged.
- Do not change `Command.to_info_dict`; this is a separate, new
  representation.
