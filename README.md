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
./modrinth --ask-token create-version --json @version.json --file mod=build/mod.jar
./modrinth --ask-token add-files-to-version VERSION_ID --file extra=build/extra.jar
./modrinth --ask-token change-project-icon my-project --ext png --data icon.png
./modrinth request GET /v3/project/sodium --output sodium.json
```

In the `create-version` example, include `mod` in the `file_parts` array in `version.json`, along with the other required version fields. With `create-project`, attach an icon using `--file icon=icon.png`.

- `--json` accepts inline JSON, `@FILE`, or `@-` to read from standard input.
- Repeat `--file FIELD=FILE` to attach multiple files. For multipart requests, the CLI sends the JSON metadata as the `data` part.
- `--data FILE` sends the file as the raw request body. The CLI infers the MIME type from the extension. Override it with `--content-type`.
- Include the API version in the `request` path where the endpoint uses one. Use `-q NAME=VALUE` for query parameters and repeat it for multiple parameters. Use `--multipart` to send a multipart request without attachments.
- The response body goes to standard output. Use `--output` to write the body to a file and `--include` to print the status and headers to standard error. On HTTP errors, the CLI prints an error and exits with a nonzero status.

[Modrinth API documentation](https://docs.modrinth.com/api/) · [OpenAPI specification](https://docs.modrinth.com/openapi.yaml)

## License

Licensed under the [Apache License 2.0](LICENSE).
