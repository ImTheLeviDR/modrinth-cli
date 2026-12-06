# Modrinth CLI

The CLI provides a named command for each of the 77 operations in Modrinth's official v2 OpenAPI specification. Use the `request` command to call v3 and other API endpoints directly. Access depends on your personal access token (PAT) scopes and your Modrinth account role.

## Getting started

Requires Python 3.8 or later. Keep `modrinth`, `modrinth.cmd`, and `operations.json` in the same directory.

**Linux**

```bash
./modrinth list
./modrinth search-projects --query sodium --limit 3
./modrinth --ask-token get-user-from-auth
```

If the script loses its executable permission during copying, run `python3 modrinth list`.

**Windows PowerShell**

```powershell
.\modrinth.cmd list
.\modrinth.cmd search-projects --query sodium --limit 3
.\modrinth.cmd --ask-token get-user-from-auth
```

The `.cmd` launcher uses the Windows Python Launcher (`py`). If your Python installation provides the `python` command, you can run `python .\modrinth list`. On Windows, pass complex JSON from a file, as in `--json '@version.json'`, to preserve quotation marks.

## Authentication

Create a PAT in your Modrinth settings with the scopes required by the operation. Use `--ask-token` to enter the token without displaying it, or set the `MODRINTH_TOKEN` environment variable in scripts. Use `--staging` to target the staging server and read `MODRINTH_STAGING_TOKEN`. Use `--anonymous` to call public endpoints without a token. Place these flags before the command name.

Run `list` to see the endpoints. Each command's `--help` shows its parameters and the PAT scopes listed in the OpenAPI specification. You can also use OpenAPI operation IDs as command names, such as `getUserFromAuth`.

## Linux examples

On Windows, use the same commands and flags with the `.\modrinth.cmd` launcher.

```bash
./modrinth get-project sodium
./modrinth get-project-versions sodium --loaders '["fabric"]' --game-versions '["1.21.1"]'
./modrinth --ask-token modify-project my-project --json @project-update.json
./modrinth --ask-token create-version --json @version.json --file mod=build/mod.jar --verify
./modrinth verify-version VERSION_ID build/mod.jar
./modrinth verify-version 1.0.0 build/mod.jar --project my-project
./modrinth --ask-token add-files-to-version VERSION_ID --file extra=build/extra.jar
./modrinth --ask-token change-project-icon my-project --ext png --data icon.png
./modrinth request GET /v3/project/sodium --output sodium.json
```

### Version uploads and verification

For `create-version`, use the project ID (not the slug) in `version.json`. The CLI fills in `file_parts` from the names supplied with `--file`. If you provide `file_parts` yourself, it must contain exactly those names. An optional `primary_file` names a multipart field such as `mod`, not a filename. Only draft versions may omit files.

```json
{
  "project_id": "PROJECT_ID",
  "name": "Version 1.0.0",
  "version_number": "1.0.0",
  "version_type": "release",
  "game_versions": ["1.21.1"],
  "loaders": ["fabric"],
  "dependencies": [],
  "featured": false,
  "primary_file": "mod"
}
```

With `--verify`, the CLI reads back the created version and compares the filenames, sizes, and hashes of the files you uploaded. The creation JSON still goes to stdout (or `--output`); the verification message goes to stderr. If creation succeeds but verification fails, the CLI exits nonzero and preserves the created version ID. Run the read-only `verify-version` command with that ID instead of uploading again. You can also use `verify-version` to check an existing release without uploading. Pass the same environment flags for a staging or private release.

With `create-project`, attach an icon using `--file icon=icon.png`.

- `--json` accepts inline JSON, `@FILE`, or `@-` to read from standard input.
- Repeat `--file FIELD=FILE` to attach multiple files. For multipart requests, the CLI sends the JSON metadata as the `data` part.
- `--data FILE` sends the file as the raw request body. The CLI infers the MIME type from the extension. Override it with `--content-type`.
- Include the API version in the `request` path where the endpoint uses one. Use `-q NAME=VALUE` for query parameters and repeat it for multiple parameters. Use `--multipart` to send a multipart request without attachments.
- The response body goes to standard output. Use `--output` to write the body to a file and `--include` to print the status and headers to standard error. On HTTP errors, the CLI prints an error and exits with a nonzero status.

[Modrinth API documentation](https://docs.modrinth.com/api/) · [OpenAPI specification](https://docs.modrinth.com/openapi.yaml)

## Tests

Run `python3 -m unittest discover -s tests`. The tests use a local mock API and never publish a Modrinth version.

## License

Licensed under the [Apache License 2.0](LICENSE).
