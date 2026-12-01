#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "pyyaml>=6.0",
#     "jsonschema>=4.18",
#     "referencing>=0.30",
# ]
# ///
"""Check service OpenAPI contracts against the platform conventions.

Usage (from the repository root):

    uv run scripts/check_contracts.py <service> [<service> ...] [--fixtures]
    uv run scripts/check_contracts.py --all [--fixtures]
    uv run scripts/check_contracts.py --root <dir> <service>

`<service>` is a directory under the root that contains
`contracts/openapi.yaml`. `--all` checks `sdui-service`, `decoding-service`,
and `payment-service`. The exit code is 0 only when every check passes. Each
failure prints one line `<service>: <check>: <detail>`, and a summary line
follows.

Contract checks:

- `parse`: the file parses as YAML into a mapping. Dates and `yes`/`no` stay
  strings (JSON semantics), so examples are validated as JSON data.
- `openapi-version`: `openapi` is exactly `3.2.0`.
- `ref`: every `$ref` is a local JSON Pointer (`#/...`) that resolves. A
  reference to another file is rejected: each contract is self-contained.
- `nullable`: no `nullable` keyword (OpenAPI 3.0 only). Use `type: [x, 'null']`.
- `probe`: `GET /health` and `GET /ready` exist with `security: []`;
  `/health` declares `200`, `/ready` declares `200` and `503`
  (adr-0003-shared-operational-surface, spec-operational-surface).
- `problem-details`: `components.schemas.ProblemDetails` has exactly the
  required members `type`, `title`, `status`, `detail`, `code`,
  `correlationId`; declares `instance` and `errors`; `status` is an integer;
  `correlationId` is a string; `code` (directly or through `$ref`/`allOf`) has
  a `pattern` or an `enum`; `errors` is an array of objects that require
  `field` and `message`; extension members are not forbidden
  (adr-0002-unified-problem-details).
- `error-response`: every `4xx`, `5xx`, `4XX`, `5XX`, or `default` response of
  every operation declares `application/problem+json`, and its schema
  references `ProblemDetails` directly or through `allOf` (also through a named
  schema, for example the SDUI `426` schema that adds `minimumSupportedBuild`).
- `example`: every inline example validates against its schema, with JSON
  Schema Draft 2020-12 (the OpenAPI 3.1+ dialect). This covers `example` and
  `examples.<name>.value`/`dataValue` on media types, parameters, and headers,
  and `example` and the `examples` array on Schema Objects. `$ref`s resolve
  against the whole document. OpenAPI-only keywords (`discriminator`, `xml`,
  `externalDocs`) are annotations and are ignored. Formats are not asserted.

Operations are the path-item methods `get put post delete options head patch
trace query` plus the `additionalOperations` map (OpenAPI 3.2.0), in `paths`,
`webhooks`, and `components.pathItems`. Callbacks are not walked.

Fixture checks (`--fixtures`, `sdui-service` only; a passing no-op for other
services):

- `sdui-service/resources/configuration.json` validates against
  `components.schemas.AppConfiguration`.
- Each Screen in `sdui-service/resources/screens.json` (shape
  `{"contractVersion": n, "screens": [...]}`; a map of screens is also
  accepted) validates against `components.schemas.Screen`, after the
  collection `contractVersion` is attached to the Screen, as the runtime does.
- Every `featureId` found anywhere in a Screen tree resolves to an `id` in the
  `features` array of the Mobile Configuration.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import quote

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match
from referencing import Registry
from referencing.jsonschema import DRAFT202012

ALL_SERVICES = ("sdui-service", "decoding-service", "payment-service")
OPENAPI_VERSION = "3.2.0"
METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace", "query")
PROBLEM_REF = "#/components/schemas/ProblemDetails"
PROBLEM_REQUIRED = {"type", "title", "status", "detail", "code", "correlationId"}
PROBLEM_OPTIONAL = {"instance", "errors"}
DOC_URI = "urn:contract"
ADR_PROBLEM = "adr-0002-unified-problem-details"
ADR_SURFACE = "adr-0003-shared-operational-surface"

SCHEMA_MAPS = ("properties", "patternProperties", "$defs", "dependentSchemas")
SCHEMA_ONE = (
    "items",
    "additionalProperties",
    "not",
    "if",
    "then",
    "else",
    "contains",
    "propertyNames",
    "unevaluatedItems",
    "unevaluatedProperties",
    "contentSchema",
)
SCHEMA_LISTS = ("allOf", "anyOf", "oneOf", "prefixItems")
RFC3339_UTC = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)$"
)


class _JsonLikeLoader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
    """SafeLoader without timestamp and yes/no/on/off booleans.

    Uses the libyaml parser when it is available. The resolvers below apply to
    both parsers, so the parsed tree is the same.
    """


_JsonLikeLoader.yaml_implicit_resolvers = {
    key: [
        (tag, rx)
        for tag, rx in resolvers
        if tag not in ("tag:yaml.org,2002:timestamp", "tag:yaml.org,2002:bool")
    ]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_JsonLikeLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
    list("tTfF"),
)


def pointer(parts: list[Any]) -> str:
    return "#" + "".join(
        "/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts
    )


class Checker:
    def __init__(self, service: str, doc: dict[str, Any]) -> None:
        self.service = service
        self.doc = doc
        self.failures: list[str] = []
        resource = DRAFT202012.create_resource(doc)
        self.registry = Registry().with_resource(DOC_URI, resource)

    def fail(self, check: str, detail: str) -> None:
        self.failures.append(f"{self.service}: {check}: {detail}")

    # -- references -------------------------------------------------------

    def resolve(self, ref: str) -> Any:
        """Resolve a local `#/...` reference, or raise KeyError."""
        if not ref.startswith("#"):
            raise KeyError(f"non-local reference {ref!r}")
        node: Any = self.doc
        for raw in ref[1:].split("/")[1:]:
            key = raw.replace("~1", "/").replace("~0", "~")
            if isinstance(node, list):
                node = node[int(key)]
            elif isinstance(node, dict) and key in node:
                node = node[key]
            else:
                raise KeyError(ref)
        return node

    def deref(self, node: Any) -> Any:
        """Follow Reference Objects; return None when one does not resolve."""
        for _ in range(10):
            if not (isinstance(node, dict) and isinstance(node.get("$ref"), str)):
                return node
            try:
                node = self.resolve(node["$ref"])
            except (KeyError, IndexError, ValueError):
                return None
        return None

    def walk_data(
        self, node: Any, parts: list[Any]
    ) -> Iterator[tuple[list[Any], dict[str, Any]]]:
        """Yield every mapping of the document, but not example payloads."""
        if isinstance(node, dict):
            yield parts, node
            # The keys of a properties map are property names, not keywords.
            names = bool(parts) and parts[-1] in ("properties", "patternProperties")
            for key, value in node.items():
                if key == "example" and not names:
                    continue
                if (
                    key == "examples" and not names
                ):  # a Schema array of payloads, or a map of Example Objects
                    for name, example in (
                        value.items() if isinstance(value, dict) else ()
                    ):
                        if isinstance(example, dict):  # keep its $ref, skip its payload
                            yield parts + [key, name], example
                    continue
                yield from self.walk_data(value, parts + [key])
        elif isinstance(node, list):
            for index, value in enumerate(node):
                yield from self.walk_data(value, parts + [index])

    def check_refs_and_nullable(self) -> None:
        for parts, node in self.walk_data(self.doc, []):
            ref = node.get("$ref")
            if isinstance(ref, str):
                if not ref.startswith("#"):
                    self.fail(
                        "ref",
                        f"{pointer(parts)}: reference to another file {ref!r} is not allowed",
                    )
                else:
                    try:
                        self.resolve(ref)
                    except (KeyError, IndexError, ValueError):
                        self.fail("ref", f"{pointer(parts)}: {ref!r} does not resolve")
            parent = parts[-1] if parts else None
            if "nullable" in node and parent not in (
                "properties",
                "patternProperties",
                "mapping",
            ):
                self.fail(
                    "nullable",
                    f"{pointer(parts)}: 'nullable' is not OpenAPI 3.2.0; use type [x, 'null']",
                )

    # -- operations -------------------------------------------------------

    def path_items(self) -> Iterator[tuple[list[Any], dict[str, Any]]]:
        for section in (["paths"], ["webhooks"], ["components", "pathItems"]):
            container = self.doc
            for key in section:
                container = container.get(key) if isinstance(container, dict) else None
            for name, item in (container or {}).items():
                if isinstance(item, dict) and "$ref" not in item:
                    yield section + [name], item

    def operations(self) -> Iterator[tuple[list[Any], dict[str, Any]]]:
        for parts, item in self.path_items():
            for method in METHODS:
                if isinstance(item.get(method), dict):
                    yield parts + [method], item[method]
            for name, op in (item.get("additionalOperations") or {}).items():
                if isinstance(op, dict):
                    yield parts + ["additionalOperations", name], op

    def check_probes(self) -> None:
        paths = self.doc.get("paths") or {}
        for path, codes in (("/health", ("200",)), ("/ready", ("200", "503"))):
            op = (self.deref(paths.get(path)) or {}).get("get")
            if not isinstance(op, dict):
                self.fail("probe", f"GET {path} is not declared ({ADR_SURFACE})")
                continue
            if op.get("security") != []:
                self.fail(
                    "probe", f"GET {path} must declare 'security: []' ({ADR_SURFACE})"
                )
            declared = {str(code) for code in (op.get("responses") or {})}
            for code in codes:
                if code not in declared:
                    self.fail(
                        "probe",
                        f"GET {path} does not declare response {code} (spec-operational-surface)",
                    )

    # -- Problem Details --------------------------------------------------

    def check_problem_schema(self) -> None:
        schema = ((self.doc.get("components") or {}).get("schemas") or {}).get(
            "ProblemDetails"
        )
        if not isinstance(schema, dict):
            self.fail(
                "problem-details",
                f"components.schemas.ProblemDetails is missing ({ADR_PROBLEM})",
            )
            return
        required = set(schema.get("required") or [])
        if required != PROBLEM_REQUIRED:
            self.fail(
                "problem-details",
                f"required must be exactly {sorted(PROBLEM_REQUIRED)}, "
                f"found {sorted(required)} ({ADR_PROBLEM})",
            )
        props = schema.get("properties") or {}
        for name in sorted((PROBLEM_REQUIRED | PROBLEM_OPTIONAL) - set(props)):
            self.fail(
                "problem-details", f"property {name!r} is missing ({ADR_PROBLEM})"
            )
        if schema.get("additionalProperties") is False:
            self.fail(
                "problem-details",
                "additionalProperties must not be false: extensions use allOf",
            )
        for name, expected in (("status", "integer"), ("correlationId", "string")):
            if (
                name in props
                and (self.deref(props[name]) or {}).get("type") != expected
            ):
                self.fail(
                    "problem-details", f"property {name!r} must have type {expected}"
                )
        if "code" in props and not self.constrains_code(props["code"]):
            self.fail(
                "problem-details",
                f"property 'code' needs a service-owned 'pattern' or 'enum' ({ADR_PROBLEM})",
            )
        if "errors" in props:
            errors = self.deref(props["errors"]) or {}
            item = self.deref(errors.get("items")) or {}
            if errors.get("type") != "array" or not {"field", "message"} <= set(
                item.get("required") or []
            ):
                self.fail(
                    "problem-details",
                    "property 'errors' must be an array of objects that require "
                    f"'field' and 'message' ({ADR_PROBLEM})",
                )

    def constrains_code(self, schema: Any, depth: int = 0) -> bool:
        if depth > 5 or not isinstance(schema, dict):
            return False
        if "pattern" in schema or "enum" in schema:
            return True
        parts = [schema.get("$ref")] if isinstance(schema.get("$ref"), str) else []
        targets = [self.deref({"$ref": ref}) for ref in parts] + list(
            schema.get("allOf") or []
        )
        return any(self.constrains_code(target, depth + 1) for target in targets)

    def references_problem(self, schema: Any, depth: int = 0) -> bool:
        if depth > 5 or not isinstance(schema, dict):
            return False
        ref = schema.get("$ref")
        if ref == PROBLEM_REF:
            return True
        if isinstance(ref, str) and self.references_problem(
            self.deref(schema), depth + 1
        ):
            return True
        return any(
            self.references_problem(s, depth + 1) for s in schema.get("allOf") or []
        )

    def check_error_responses(self) -> None:
        for parts, op in self.operations():
            for status, response in (op.get("responses") or {}).items():
                status = str(status)
                if not (status[0] in "45" or status == "default"):
                    continue
                where = f"{pointer(parts + ['responses', status])}"
                response = self.deref(response)
                if not isinstance(response, dict):
                    continue  # the dangling $ref is reported by the 'ref' check
                media = (response.get("content") or {}).get("application/problem+json")
                if not isinstance(media, dict):
                    self.fail(
                        "error-response",
                        f"{where}: must declare application/problem+json ({ADR_PROBLEM})",
                    )
                elif not self.references_problem(media.get("schema")):
                    self.fail(
                        "error-response",
                        f"{where}: schema must reference {PROBLEM_REF} "
                        f"directly or through allOf ({ADR_PROBLEM})",
                    )

    # -- examples ---------------------------------------------------------

    def validate(
        self, check: str, schema_parts: list[Any], instance: Any, where: str
    ) -> None:
        ref = DOC_URI + quote(pointer(schema_parts), safe="#/~")
        validator = Draft202012Validator({"$ref": ref}, registry=self.registry)
        try:
            error = best_match(validator.iter_errors(instance))
        # Report any failure (unresolvable $ref, broken schema) as a check failure.
        except Exception as exc:  # noqa: BLE001
            self.fail(
                check, f"{where}: cannot validate: {exc.__class__.__name__}: {exc}"
            )
            return
        if error is not None:
            at = "/" + "/".join(str(p) for p in error.absolute_path)
            self.fail(check, f"{where}: invalid at {at}: {error.message}")

    def check_owner_examples(self, owner: dict[str, Any], parts: list[Any]) -> None:
        """Examples of a media type, parameter, or header, against its `schema`."""
        if "schema" not in owner:
            return
        schema_parts = parts + ["schema"]
        if "example" in owner:
            self.validate(
                "example", schema_parts, owner["example"], pointer(parts + ["example"])
            )
        for name, example in (owner.get("examples") or {}).items():
            example = self.deref(example)
            if not isinstance(example, dict):
                continue
            for key in ("value", "dataValue"):
                if key in example:
                    self.validate(
                        "example",
                        schema_parts,
                        example[key],
                        pointer(parts + ["examples", name, key]),
                    )

    def walk_schema(self, schema: Any, parts: list[Any]) -> None:
        if not isinstance(schema, dict):
            return
        if "example" in schema:
            self.validate(
                "example", parts, schema["example"], pointer(parts + ["example"])
            )
        if isinstance(schema.get("examples"), list):
            for index, value in enumerate(schema["examples"]):
                self.validate(
                    "example", parts, value, pointer(parts + ["examples", index])
                )
        for key in SCHEMA_MAPS:
            for name, sub in (
                (schema.get(key) or {}).items()
                if isinstance(schema.get(key), dict)
                else ()
            ):
                self.walk_schema(sub, parts + [key, name])
        for key in SCHEMA_ONE:
            self.walk_schema(schema.get(key), parts + [key])
        for key in SCHEMA_LISTS:
            for index, sub in enumerate(schema.get(key) or []):
                self.walk_schema(sub, parts + [key, index])

    def walk_content(self, content: Any, parts: list[Any]) -> None:
        for name, media in (content or {}).items():
            if isinstance(media, dict) and "$ref" not in media:
                self.walk_schema(media.get("schema"), parts + [name, "schema"])
                self.walk_schema(media.get("itemSchema"), parts + [name, "itemSchema"])
                self.check_owner_examples(media, parts + [name])

    def walk_parameter(self, param: Any, parts: list[Any]) -> None:
        if isinstance(param, dict) and "$ref" not in param:
            self.walk_schema(param.get("schema"), parts + ["schema"])
            self.check_owner_examples(param, parts)
            self.walk_content(param.get("content"), parts + ["content"])

    def walk_response(self, response: Any, parts: list[Any]) -> None:
        if isinstance(response, dict) and "$ref" not in response:
            for name, header in (response.get("headers") or {}).items():
                self.walk_parameter(header, parts + ["headers", name])
            self.walk_content(response.get("content"), parts + ["content"])

    def walk_operation(self, op: dict[str, Any], parts: list[Any]) -> None:
        for index, param in enumerate(op.get("parameters") or []):
            self.walk_parameter(param, parts + ["parameters", index])
        body = op.get("requestBody")
        if isinstance(body, dict) and "$ref" not in body:
            self.walk_content(body.get("content"), parts + ["requestBody", "content"])
        for status, response in (op.get("responses") or {}).items():
            self.walk_response(response, parts + ["responses", status])

    def check_examples(self) -> None:
        components = self.doc.get("components") or {}
        for name, schema in (components.get("schemas") or {}).items():
            self.walk_schema(schema, ["components", "schemas", name])
        for kind in ("parameters", "headers"):
            for name, item in (components.get(kind) or {}).items():
                self.walk_parameter(item, ["components", kind, name])
        for name, response in (components.get("responses") or {}).items():
            self.walk_response(response, ["components", "responses", name])
        for name, body in (components.get("requestBodies") or {}).items():
            if isinstance(body, dict):
                self.walk_content(
                    body.get("content"),
                    ["components", "requestBodies", name, "content"],
                )
        self.walk_content(components.get("mediaTypes"), ["components", "mediaTypes"])
        for parts, item in self.path_items():
            for index, param in enumerate(item.get("parameters") or []):
                self.walk_parameter(param, parts + ["parameters", index])
        for parts, op in self.operations():
            self.walk_operation(op, parts)

    # -- SDUI fixtures ----------------------------------------------------

    def check_fixtures(self, service_dir: Path) -> None:
        resources = service_dir / "resources"
        try:
            configuration = json.loads(
                (resources / "configuration.json").read_text(encoding="utf-8")
            )
            collection = json.loads(
                (resources / "screens.json").read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError) as exc:
            self.fail("fixtures", f"cannot read resources: {exc}")
            return
        self.validate(
            "fixtures",
            ["components", "schemas", "AppConfiguration"],
            configuration,
            "resources/configuration.json",
        )
        feature_ids = {
            f.get("id")
            for f in configuration.get("features") or []
            if isinstance(f, dict)
        }
        screens = collection.get("screens") if isinstance(collection, dict) else None
        if not isinstance(screens, list):
            self.fail(
                "fixtures",
                "resources/screens.json: 'screens' must be an array",
            )
            return
        for index, screen in enumerate(screens):
            label = f"resources/screens.json: screen {screen.get('id', index) if isinstance(screen, dict) else index}"
            if isinstance(screen, dict) and "contractVersion" in collection:
                screen = {"contractVersion": collection["contractVersion"], **screen}
            self.validate(
                "fixtures", ["components", "schemas", "Screen"], screen, label
            )
            for feature_id in sorted(set(find_feature_ids(screen))):
                if feature_id not in feature_ids:
                    self.fail(
                        "fixtures",
                        f"{label}: featureId {feature_id!r} has no Feature in "
                        "resources/configuration.json",
                    )
        screen_ids = [s.get("id") for s in screens if isinstance(s, dict)]
        self.check_policy(resources / "compatibility-policy.json")
        self.check_publication(resources / "publication.json", screen_ids)

    def read_resource(self, path: Path) -> Any:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            self.fail("fixtures", f"cannot read resources/{path.name}: {exc}")
            return None

    def check_policy(self, path: Path) -> None:
        # Shape: SDUI spec, requirement "Published resource documents".
        label = f"resources/{path.name}"
        policy = self.read_resource(path)
        if policy is None:
            return
        platforms = policy.get("platforms") if isinstance(policy, dict) else None
        if not isinstance(platforms, dict):
            self.fail("fixtures", f"{label}: 'platforms' must be an object")
            return
        for name, entry in platforms.items():
            where = f"{label}: platform {name!r}"
            if not isinstance(entry, dict):
                self.fail("fixtures", f"{where} must be an object")
                continue
            build = entry.get("minimumSupportedBuild")
            if isinstance(build, bool) or not isinstance(build, int) or build < 1:
                self.fail(
                    "fixtures",
                    f"{where}: 'minimumSupportedBuild' must be an integer >= 1",
                )
            if "minimumSupportedVersion" in entry and not isinstance(
                entry["minimumSupportedVersion"], str
            ):
                self.fail(
                    "fixtures", f"{where}: 'minimumSupportedVersion' must be a string"
                )
            if "storeUrl" in entry and not (
                isinstance(entry["storeUrl"], str)
                and re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://\S+$", entry["storeUrl"])
            ):
                self.fail("fixtures", f"{where}: 'storeUrl' must be an absolute URI")

    def check_publication(self, path: Path, screen_ids: list[Any]) -> None:
        # Shape: SDUI spec, requirement "Published resource documents".
        label = f"resources/{path.name}"
        publication = self.read_resource(path)
        if publication is None:
            return
        if not isinstance(publication, dict):
            self.fail("fixtures", f"{label}: must be an object")
            return
        self.check_published_at(
            label, "configuration", publication.get("configuration")
        )
        screens = publication.get("screens")
        if not isinstance(screens, dict):
            self.fail("fixtures", f"{label}: 'screens' must be an object")
            return
        for screen_id in screen_ids:
            self.check_published_at(
                label, f"screens.{screen_id}", screens.get(screen_id)
            )

    def check_published_at(self, label: str, where: str, entry: Any) -> None:
        value = entry.get("publishedAt") if isinstance(entry, dict) else None
        if not (isinstance(value, str) and RFC3339_UTC.match(value)):
            self.fail(
                "fixtures",
                f"{label}: '{where}.publishedAt' must be an RFC 3339 UTC date-time",
            )


def find_feature_ids(node: Any) -> Iterator[Any]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "featureId":
                yield value
            yield from find_feature_ids(value)
    elif isinstance(node, list):
        for value in node:
            yield from find_feature_ids(value)


def check_service(root: Path, service: str, fixtures: bool) -> list[str]:
    service_dir = root / service
    contract = service_dir / "contracts" / "openapi.yaml"
    try:
        doc = yaml.load(contract.read_text(encoding="utf-8"), Loader=_JsonLikeLoader)
    except OSError as exc:
        return [f"{service}: parse: cannot read {contract}: {exc.strerror}"]
    except yaml.YAMLError as exc:
        return [f"{service}: parse: invalid YAML: {' '.join(str(exc).split())}"]
    if not isinstance(doc, dict):
        return [f"{service}: parse: the contract is not a YAML mapping"]
    checker = Checker(service, doc)
    version = doc.get("openapi")
    if version != OPENAPI_VERSION:
        checker.fail(
            "openapi-version", f"expected {OPENAPI_VERSION!r}, found {version!r}"
        )
    checker.check_refs_and_nullable()
    checker.check_probes()
    checker.check_problem_schema()
    checker.check_error_responses()
    checker.check_examples()
    if fixtures and service == "sdui-service":
        checker.check_fixtures(service_dir)
    return checker.failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("services", nargs="*", help="service directory names")
    parser.add_argument(
        "--all", action="store_true", help="check " + ", ".join(ALL_SERVICES)
    )
    parser.add_argument(
        "--fixtures", action="store_true", help="also check the sdui-service resources"
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="directory that contains the services (default: repository root)",
    )
    args = parser.parse_args(argv)
    services = list(
        dict.fromkeys([*args.services, *(ALL_SERVICES if args.all else ())])
    )
    if not services:
        parser.error("name at least one service, or use --all")
    failures: list[str] = []
    for service in services:
        failures.extend(check_service(args.root, service, args.fixtures))
    for line in failures:
        print(line)
    failed = sorted({line.split(":", 1)[0] for line in failures})
    if failures:
        print(
            f"FAILED: {len(failures)} failure(s) in {len(failed)} of {len(services)} service(s): "
            + ", ".join(failed)
        )
        return 1
    print(f"PASSED: {len(services)} service(s): " + ", ".join(services))
    return 0


if __name__ == "__main__":
    sys.exit(main())
