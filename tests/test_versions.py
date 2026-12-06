from contextlib import contextmanager
from email import policy
from email.parser import BytesParser
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

CLI = Path(__file__).resolve().parents[1] / "modrinth"
HARNESS = """
import runpy, sys
app = runpy.run_path(sys.argv[1])
app["main"].__globals__["PRODUCTION"] = sys.argv[2]
app["main"].__globals__["STAGING"] = sys.argv[2]
sys.argv = [sys.argv[1], *sys.argv[3:]]
sys.exit(app["main"]())
"""
DATA = b"example jar bytes\x00\xff"
VERSION = "abcd1234"


def version_payload(data=DATA, algorithm="sha512"):
    return {"id": VERSION, "project_id": "project1", "version_number": "1.2.3",
            "files": [{"filename": "test.jar", "size": len(data),
                       "hashes": {algorithm: hashlib.new(algorithm, data).hexdigest()}}]}


@contextmanager
def mock_api():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def handle_request(self):
            data = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            self.server.requests.append((self.command, self.path, self.headers, data))
            status, result = self.server.responses.get((self.command, self.path), (404, {}))
            response = json.dumps(result).encode() if status != 204 else b""
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            if response:
                self.wfile.write(response)

        do_GET = handle_request
        do_POST = handle_request

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.requests = []
        server.responses = {
            ("POST", "/v2/version"): (200, version_payload()),
            ("GET", "/v2/version/" + VERSION): (200, version_payload()),
        }
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        try:
            yield server, f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def parse_parts(request):
    headers, body = request[2:]
    assert int(headers["Content-Length"]) == len(body)
    assert not headers.get("Transfer-Encoding")
    message = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + body)
    assert message.is_multipart()
    return [(part.get_param("name", header="content-disposition"), part.get_filename(), part.get_payload(decode=True))
            for part in message.iter_parts()]


class VersionTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.jar = self.work / "test.jar"
        self.jar.write_bytes(DATA)
        self.metadata = {"project_id": "project1", "name": "Version 1.2.3", "version_number": "1.2.3",
                         "version_type": "release", "dependencies": [], "game_versions": ["1.21.1"],
                         "loaders": ["fabric"], "featured": False}

    def cli(self, url, *args, input=None):
        env = dict(os.environ, MODRINTH_TOKEN="fake-local-token", MODRINTH_STAGING_TOKEN="fake-staging-token",
                   NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
        return subprocess.run([sys.executable, "-c", HARNESS, str(CLI), url, *args],
                              capture_output=True, input=input, env=env, timeout=10)

    def test_create_infers_file_parts_and_streams_correct_multipart(self):
        with mock_api() as (api, url):
            reply = self.cli(url, "create-version", "--json", json.dumps(self.metadata),
                             "--file", f"mod={self.jar}")
        self.assertEqual(reply.returncode, 0, reply.stderr)
        self.assertEqual(json.loads(reply.stdout)["id"], VERSION)
        request, = api.requests
        self.assertEqual(request[:2], ("POST", "/v2/version"))
        self.assertEqual(request[2]["Authorization"], "fake-local-token")
        metadata, mod = parse_parts(request)
        self.assertEqual(metadata[:2], ("data", None))
        self.assertEqual(json.loads(metadata[2])["file_parts"], ["mod"])
        self.assertEqual(mod, ("mod", "test.jar", DATA))

    def test_explicit_primary_file_and_types_are_kept_for_multiple_files(self):
        extra = self.work / "extra.jar"
        extra.write_bytes(b"second file")
        data = {**self.metadata, "file_parts": ["main", "source"], "primary_file": "main",
                "file_types": {"source": "sources-jar"}}
        with mock_api() as (api, url):
            reply = self.cli(url, "create-version", "--json", json.dumps(data),
                             "-F", f"main={self.jar}", "-F", f"source={extra}")
        self.assertEqual(reply.returncode, 0, reply.stderr)
        metadata, main, source = parse_parts(api.requests[0])
        self.assertEqual(json.loads(metadata[2]), data)
        self.assertEqual(main, ("main", "test.jar", DATA))
        self.assertEqual(source, ("source", "extra.jar", b"second file"))

    def test_output_must_not_overwrite_artifact(self):
        with mock_api() as (api, url):
            reply = self.cli(url, "verify-version", VERSION, self.jar, "--output", self.jar)
        self.assertEqual(reply.returncode, 1)
        self.assertIn(b"cannot overwrite an input file", reply.stderr)
        self.assertEqual(self.jar.read_bytes(), DATA)
        self.assertFalse(api.requests)

    def test_create_reads_stdin_and_verifies_using_same_staging_credentials(self):
        with mock_api() as (api, url):
            reply = self.cli(url, "--staging", "create-version", "--verify", "--json", "@-",
                             "--file", f"mod={self.jar}", input=json.dumps(self.metadata).encode())
        self.assertEqual(reply.returncode, 0, reply.stderr)
        self.assertEqual(json.loads(reply.stdout)["id"], VERSION)
        self.assertIn(b"Verified 1 file(s)", reply.stderr)
        self.assertEqual([x[:2] for x in api.requests], [("POST", "/v2/version"), ("GET", f"/v2/version/{VERSION}")])
        self.assertEqual([x[2]["Authorization"] for x in api.requests], ["fake-staging-token"] * 2)
        self.assertIsNone(api.requests[1][2].get("Content-Length"))
        self.assertIsNone(api.requests[1][2].get("Content-Type"))

    def test_create_verification_failure_preserves_created_id_without_reposting(self):
        with mock_api() as (api, url):
            wrong = bytes([DATA[0] ^ 1]) + DATA[1:]
            api.responses[("GET", f"/v2/version/{VERSION}")] = (200, version_payload(wrong))
            reply = self.cli(url, "create-version", "--verify", "--json", json.dumps(self.metadata),
                             "--file", f"mod={self.jar}")
        self.assertEqual(reply.returncode, 1)
        self.assertEqual(json.loads(reply.stdout)["id"], VERSION)
        self.assertIn(b"do not retry create-version", reply.stderr)
        self.assertIn(b"sha512 hash differs", reply.stderr)
        self.assertEqual([x[0] for x in api.requests], ["POST", "GET"])

    def test_create_rejects_bad_metadata_and_missing_nondraft_files_before_network(self):
        with mock_api() as (api, url):
            variants = [
                ({"file_parts": ["missing"]}, [f"mod={self.jar}"], b"file_parts"),
                ({"primary_file": "missing"}, [f"mod={self.jar}"], b"primary_file"),
                ({"file_types": {"missing": "sources-jar"}}, [f"mod={self.jar}"], b"file_types"),
                ({}, [f"mod={self.jar}", f"mod={self.jar}"], b"fields must be unique"),
                ({}, [], b"at least one file"),
            ]
            for patch, files, expected in variants:
                args = [value for part in files for value in ("--file", part)]
                reply = self.cli(url, "create-version", "--json", json.dumps({**self.metadata, **patch}), *args)
                self.assertEqual(reply.returncode, 1)
                self.assertIn(expected, reply.stderr)
            self.assertEqual(api.requests, [])

    def test_draft_can_have_no_files(self):
        with mock_api() as (api, url):
            reply = self.cli(url, "create-version", "--json", json.dumps({**self.metadata, "status": "draft"}))
        self.assertEqual(reply.returncode, 0, reply.stderr)
        metadata, = parse_parts(api.requests[0])
        self.assertEqual(json.loads(metadata[2])["file_parts"], [])

    def test_verify_project_version_number_by_sha1_and_anon_get_only(self):
        with mock_api() as (api, url):
            route = "/v2/project/example/version/build%2F1%20beta"
            api.responses[("GET", route)] = (200, version_payload(algorithm="sha1"))
            reply = self.cli(url, "--anonymous", "verify-version", "build/1 beta", self.jar,
                             "--project", "example")
        self.assertEqual(reply.returncode, 0, reply.stderr)
        self.assertIn(b"Verified", reply.stderr)
        request, = api.requests
        self.assertEqual(request[:2], ("GET", route))
        self.assertIsNone(request[2].get("Authorization"))

    def test_add_files_remains_compatible(self):
        with mock_api() as (api, url):
            route = f"/v2/version/{VERSION}/file"
            api.responses[("POST", route)] = (204, {})
            reply = self.cli(url, "add-files-to-version", VERSION, "--file", f"extra={self.jar}")
        self.assertEqual(reply.returncode, 0, reply.stderr)
        self.assertFalse(reply.stdout)
        self.assertEqual(parse_parts(api.requests[0]), [
            ("data", None, b"{}"), ("extra", "test.jar", DATA)])
