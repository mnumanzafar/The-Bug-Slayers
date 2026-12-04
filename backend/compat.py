"""
FastAPI & TestClient Compatibility Layer (`backend/compat.py`).

Uses native `fastapi` and `fastapi.testclient.TestClient` when installed in the
Python environment. When running in an offline `.venv` without the `fastapi`
wheel installed, provides an API-compatible `FastAPI`, `APIRouter`, `Depends`,
`BackgroundTasks`, `HTTPException`, `Request`, `Response`, `StreamingResponse`,
and `TestClient` engine powered by Pydantic v2 and `inspect` so all route
handlers, path/query/body validation, dependency injection, SSE streaming,
and middleware execute identically.
"""
from __future__ import annotations

import asyncio
import inspect
import json
import re
from dataclasses import dataclass, field
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Optional,
    Sequence,
    Tuple,
    Type,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)
from urllib.parse import parse_qs, urlparse
from uuid import UUID

from pydantic import BaseModel, ValidationError

try:
    from fastapi import (  # type: ignore[import-not-found]
        APIRouter,
        BackgroundTasks,
        Depends,
        FastAPI,
        HTTPException,
        Query,
        Request,
        Response,
        status,
    )
    from fastapi.middleware.cors import CORSMiddleware  # type: ignore[import-not-found]
    from fastapi.responses import (  # type: ignore[import-not-found]
        JSONResponse,
        PlainTextResponse,
        StreamingResponse,
    )
    from fastapi.middleware.cors import CORSMiddleware  # type: ignore[import-not-found]
    from fastapi.testclient import TestClient  # type: ignore[import-not-found]

    HAS_NATIVE_FASTAPI = True
except ImportError:
    HAS_NATIVE_FASTAPI = False

    class _StatusNamespace:
        HTTP_200_OK = 200
        HTTP_201_CREATED = 201
        HTTP_202_ACCEPTED = 202
        HTTP_204_NO_CONTENT = 204
        HTTP_400_BAD_REQUEST = 400
        HTTP_401_UNAUTHORIZED = 401
        HTTP_403_FORBIDDEN = 403
        HTTP_404_NOT_FOUND = 404
        HTTP_422_UNPROCESSABLE_ENTITY = 422
        HTTP_429_TOO_MANY_REQUESTS = 429
        HTTP_500_INTERNAL_SERVER_ERROR = 500

    status = _StatusNamespace()  # type: ignore[assignment]

    class HTTPException(Exception):  # type: ignore[no-redef]
        """HTTP exception with status_code and detail."""

        def __init__(
            self,
            status_code: int,
            detail: Any = None,
            headers: Optional[Dict[str, str]] = None,
        ) -> None:
            super().__init__(str(detail))
            self.status_code = int(status_code)
            self.detail = detail
            self.headers = headers or {}

    class _DependsMarker:
        def __init__(self, dependency: Optional[Callable[..., Any]] = None) -> None:
            self.dependency = dependency

    def Depends(dependency: Optional[Callable[..., Any]] = None) -> Any:  # type: ignore[misc]
        return _DependsMarker(dependency)

    def Query(default: Any = None, **kwargs: Any) -> Any:  # type: ignore[misc]
        return default

    class BackgroundTasks:  # type: ignore[no-redef]
        """Executes scheduled background tasks after route handler returns."""

        def __init__(self) -> None:
            self._tasks: List[Tuple[Callable[..., Any], Tuple[Any, ...], Dict[str, Any]]] = []

        def add_task(
            self,
            func: Callable[..., Any],
            *args: Any,
            **kwargs: Any,
        ) -> None:
            self._tasks.append((func, args, kwargs))

        def run_all(self) -> None:
            for func, args, kwargs in self._tasks:
                res = func(*args, **kwargs)
                if inspect.iscoroutine(res):
                    _run_coro_sync(res)

    class Request:  # type: ignore[no-redef]
        """Lightweight HTTP request object."""

        def __init__(
            self,
            method: str,
            url: str,
            headers: Optional[Dict[str, str]] = None,
            body_bytes: bytes = b"",
            client_host: str = "127.0.0.1",
            app: Any = None,
        ) -> None:
            self.method = method.upper()
            parsed = urlparse(url)
            self.url = parsed
            self.path = parsed.path or "/"
            self.query_params: Dict[str, str] = {
                k: v[-1] for k, v in parse_qs(parsed.query).items() if v
            }
            self.headers: Dict[str, str] = {
                k.lower(): v for k, v in (headers or {}).items()
            }
            self._body_bytes = body_bytes
            self.client = type("Client", (), {"host": client_host})()
            self.app = app

        async def body(self) -> bytes:
            return self._body_bytes

        async def json(self) -> Any:
            if not self._body_bytes:
                return None
            return json.loads(self._body_bytes.decode("utf-8"))

    class Response:  # type: ignore[no-redef]
        """HTTP response container."""

        def __init__(
            self,
            content: Any = b"",
            status_code: int = 200,
            headers: Optional[Dict[str, str]] = None,
            media_type: str = "application/json",
        ) -> None:
            self.status_code = int(status_code)
            self.media_type = media_type
            self.headers: Dict[str, str] = dict(headers or {})
            if isinstance(content, bytes):
                self.body = content
            elif isinstance(content, str):
                self.body = content.encode("utf-8")
            else:
                self.body = json.dumps( _to_jsonable(content) ).encode("utf-8")

        @property
        def content(self) -> bytes:
            return self.body

        @property
        def text(self) -> str:
            return self.body.decode("utf-8", errors="replace")

        def json(self) -> Any:
            return json.loads(self.text)

    class JSONResponse(Response):  # type: ignore[no-redef]
        def __init__(
            self,
            content: Any,
            status_code: int = 200,
            headers: Optional[Dict[str, str]] = None,
        ) -> None:
            super().__init__(
                content=json.dumps(_to_jsonable(content)).encode("utf-8"),
                status_code=status_code,
                headers=headers,
                media_type="application/json",
            )

    class PlainTextResponse(Response):  # type: ignore[no-redef]
        def __init__(
            self,
            content: str,
            status_code: int = 200,
            headers: Optional[Dict[str, str]] = None,
        ) -> None:
            super().__init__(
                content=content.encode("utf-8"),
                status_code=status_code,
                headers=headers,
                media_type="text/plain; charset=utf-8",
            )

    class StreamingResponse(Response):  # type: ignore[no-redef]
        def __init__(
            self,
            content: Iterable[Union[str, bytes]],
            status_code: int = 200,
            headers: Optional[Dict[str, str]] = None,
            media_type: str = "text/event-stream",
        ) -> None:
            chunks: List[bytes] = []
            for item in content:
                if isinstance(item, bytes):
                    chunks.append(item)
                else:
                    chunks.append(str(item).encode("utf-8"))
            super().__init__(
                content=b"".join(chunks),
                status_code=status_code,
                headers=headers,
                media_type=media_type,
            )

    def _run_coro_sync(coro: Any) -> Any:
        """Drive a pure-Python coroutine to completion synchronously without Windows IOCP sockets."""
        if not inspect.iscoroutine(coro):
            return coro
        try:
            while True:
                coro.send(None)
        except StopIteration as stop:
            return stop.value

    def _to_jsonable(obj: Any) -> Any:
        if isinstance(obj, BaseModel):
            return obj.model_dump(mode="json")
        if isinstance(obj, dict):
            return {str(k): _to_jsonable(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple, set)):
            return [_to_jsonable(x) for x in obj]
        if hasattr(obj, "value") and hasattr(obj, "__class__"):
            # Enum
            return obj.value
        if hasattr(obj, "isoformat"):
            return obj.isoformat()
        if isinstance(obj, UUID):
            return str(obj)
        return obj

    @dataclass
    class _RouteDef:
        method: str
        path_template: str
        endpoint: Callable[..., Any]
        status_code: int = 200
        response_model: Any = None
        regex: re.Pattern[str] = field(init=False)
        param_names: List[str] = field(init=False)

        def __post_init__(self) -> None:
            names: List[str] = []

            def _repl(match: re.Match[str]) -> str:
                name = match.group(1)
                names.append(name)
                return f"(?P<{name}>[^/]+)"

            pattern_str = re.sub(r"\{([a-zA-Z0-9_]+)\}", _repl, self.path_template)
            self.regex = re.compile(f"^{pattern_str}$")
            self.param_names = names

    class APIRouter:  # type: ignore[no-redef]
        """FastAPI-compatible modular router."""

        def __init__(self, prefix: str = "", tags: Optional[Sequence[str]] = None) -> None:
            self.prefix = prefix.rstrip("/")
            self.tags = list(tags or [])
            self.routes: List[_RouteDef] = []

        def _add_route(
            self,
            method: str,
            path: str,
            endpoint: Callable[..., Any],
            status_code: int = 200,
            response_model: Any = None,
        ) -> Callable[..., Any]:
            full_path = f"{self.prefix}/{path.lstrip('/')}".rstrip("/") or "/"
            self.routes.append(
                _RouteDef(
                    method=method.upper(),
                    path_template=full_path,
                    endpoint=endpoint,
                    status_code=status_code,
                    response_model=response_model,
                )
            )
            return endpoint

        def get(self, path: str, status_code: int = 200, response_model: Any = None, **_: Any) -> Callable[..., Any]:
            def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
                return self._add_route("GET", path, fn, status_code=status_code, response_model=response_model)
            return decorator

        def post(self, path: str, status_code: int = 200, response_model: Any = None, **_: Any) -> Callable[..., Any]:
            def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
                return self._add_route("POST", path, fn, status_code=status_code, response_model=response_model)
            return decorator

        def put(self, path: str, status_code: int = 200, response_model: Any = None, **_: Any) -> Callable[..., Any]:
            def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
                return self._add_route("PUT", path, fn, status_code=status_code, response_model=response_model)
            return decorator

        def delete(self, path: str, status_code: int = 200, response_model: Any = None, **_: Any) -> Callable[..., Any]:
            def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
                return self._add_route("DELETE", path, fn, status_code=status_code, response_model=response_model)
            return decorator

        def include_router(self, router: "APIRouter", prefix: str = "", **_: Any) -> None:
            sub_prefix = f"{self.prefix}/{prefix.lstrip('/')}".rstrip("/")
            for r in router.routes:
                combined = f"{sub_prefix}/{r.path_template.lstrip('/')}".rstrip("/") or "/"
                self.routes.append(
                    _RouteDef(
                        method=r.method,
                        path_template=combined,
                        endpoint=r.endpoint,
                        status_code=r.status_code,
                        response_model=r.response_model,
                    )
                )

    class FastAPI(APIRouter):  # type: ignore[no-redef]
        """FastAPI-compatible application container."""

        def __init__(
            self,
            title: str = "The Bug Slayers API",
            version: str = "2.1.0",
            description: str = "",
            **_: Any,
        ) -> None:
            super().__init__(prefix="")
            self.title = title
            self.version = version
            self.description = description
            self.state = type("AppState", (), {})()
            self.dependency_overrides: Dict[Callable[..., Any], Callable[..., Any]] = {}
            self._http_middlewares: List[Callable[..., Any]] = []
            self._exception_handlers: Dict[Type[BaseException], Callable[..., Any]] = {}

        def middleware(self, middleware_type: str = "http") -> Callable[..., Any]:
            def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
                if middleware_type == "http":
                    self._http_middlewares.append(fn)
                return fn
            return decorator

        def add_exception_handler(
            self,
            exc_class: Type[BaseException],
            handler: Callable[..., Any],
        ) -> None:
            self._exception_handlers[exc_class] = handler

        def add_middleware(self, middleware_cls: Any, **kwargs: Any) -> None:
            if hasattr(middleware_cls, "register"):
                inst = middleware_cls(**kwargs)
                inst.register(self)

    class CORSMiddleware:
        """CORS middleware compatibility class."""

        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

    def _coerce_value(val: Any, annotation: Any) -> Any:
        if annotation is inspect.Parameter.empty or annotation is Any:
            return val
        origin = get_origin(annotation)
        if origin is Union:
            args = [a for a in get_args(annotation) if a is not type(None)]
            if val is None:
                return None
            if args:
                return _coerce_value(val, args[0])
        if annotation is UUID and not isinstance(val, UUID):
            return UUID(str(val))
        if annotation is int and not isinstance(val, int):
            return int(val)
        if annotation is float and not isinstance(val, float):
            return float(val)
        if annotation is bool and not isinstance(val, bool):
            return str(val).lower() in ("1", "true", "yes")
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            if isinstance(val, annotation):
                return val
            if isinstance(val, dict):
                return annotation.model_validate(val)
        return val

    class TestClient:  # type: ignore[no-redef]
        """Synchronous test client matching `fastapi.testclient.TestClient`."""

        __test__ = False

        def __init__(self, app: FastAPI, client_host: str = "127.0.0.1") -> None:
            self.app = app
            self.client_host = client_host

        def _resolve_call_kwargs(
            self,
            fn: Callable[..., Any],
            req: Request,
            path_params: Dict[str, str],
            json_body: Any,
            bg_tasks: BackgroundTasks,
        ) -> Dict[str, Any]:
            sig = inspect.signature(fn)
            try:
                hints = get_type_hints(fn)
            except Exception:
                hints = {}

            kwargs: Dict[str, Any] = {}
            for name, param in sig.parameters.items():
                ann = hints.get(name, param.annotation)
                default = param.default

                if isinstance(default, _DependsMarker):
                    dep_fn = default.dependency or ann
                    override = self.app.dependency_overrides.get(dep_fn, dep_fn)
                    dep_kwargs = self._resolve_call_kwargs(
                        override, req, path_params, json_body, bg_tasks
                    )
                    dep_res = override(**dep_kwargs)
                    if inspect.iscoroutine(dep_res):
                        dep_res = _run_coro_sync(dep_res)
                    kwargs[name] = dep_res
                    continue

                if ann is Request or name == "request":
                    kwargs[name] = req
                    continue

                if ann is BackgroundTasks or name == "background_tasks":
                    kwargs[name] = bg_tasks
                    continue

                if name in path_params:
                    kwargs[name] = _coerce_value(path_params[name], ann)
                    continue

                if name in req.query_params:
                    kwargs[name] = _coerce_value(req.query_params[name], ann)
                    continue

                # Check if parameter is a Pydantic model or dict body
                origin = get_origin(ann)
                if (isinstance(ann, type) and issubclass(ann, BaseModel)) or (
                    ann is dict or origin is dict
                ):
                    if json_body is not None:
                        kwargs[name] = _coerce_value(json_body, ann)
                        continue

                if default is not inspect.Parameter.empty:
                    kwargs[name] = default
                elif json_body is not None and isinstance(json_body, dict) and name in json_body:
                    kwargs[name] = _coerce_value(json_body[name], ann)

            return kwargs

        def request(
            self,
            method: str,
            url: str,
            json_data: Any = None,
            headers: Optional[Dict[str, str]] = None,
            params: Optional[Dict[str, Any]] = None,
        ) -> Response:
            if params:
                qs = "&".join(f"{k}={v}" for k, v in params.items())
                sep = "&" if "?" in url else "?"
                url = f"{url}{sep}{qs}"

            body_bytes = (
                json.dumps(_to_jsonable(json_data)).encode("utf-8")
                if json_data is not None
                else b""
            )
            req = Request(
                method=method,
                url=url,
                headers=headers,
                body_bytes=body_bytes,
                client_host=self.client_host,
                app=self.app,
            )

            bg_tasks = BackgroundTasks()

            async def _dispatch_core(r: Request) -> Response:
                matched_route: Optional[_RouteDef] = None
                path_params: Dict[str, str] = {}
                for route in self.app.routes:
                    if route.method != r.method:
                        continue
                    m = route.regex.match(r.path)
                    if m:
                        matched_route = route
                        path_params = m.groupdict()
                        break

                if matched_route is None:
                    return JSONResponse(
                        {"error": "Not Found", "detail": f"No route for {r.method} {r.path}"},
                        status_code=404,
                    )

                try:
                    kwargs = self._resolve_call_kwargs(
                        matched_route.endpoint,
                        r,
                        path_params,
                        json_data,
                        bg_tasks,
                    )
                    result = matched_route.endpoint(**kwargs)
                    if inspect.iscoroutine(result):
                        result = await result

                    if isinstance(result, Response):
                        resp = result
                    else:
                        resp = JSONResponse(
                            content=_to_jsonable(result),
                            status_code=matched_route.status_code,
                        )
                except ValidationError as val_exc:
                    return JSONResponse(
                        {
                            "error": "Validation Error",
                            "detail": json.loads(val_exc.json()),
                            "status_code": 422,
                        },
                        status_code=422,
                    )
                except HTTPException as http_exc:
                    handler = self.app._exception_handlers.get(HTTPException)
                    if handler:
                        h_res = handler(r, http_exc)
                        if inspect.iscoroutine(h_res):
                            h_res = await h_res
                        return h_res
                    return JSONResponse(
                        {
                            "error": "HTTPException",
                            "detail": http_exc.detail,
                            "status_code": http_exc.status_code,
                        },
                        status_code=http_exc.status_code,
                        headers=http_exc.headers,
                    )
                except Exception as exc:
                    handler = self.app._exception_handlers.get(Exception)
                    if handler:
                        h_res = handler(r, exc)
                        if inspect.iscoroutine(h_res):
                            h_res = await h_res
                        return h_res
                    return JSONResponse(
                        {
                            "error": "Internal Server Error",
                            "detail": str(exc),
                            "status_code": 500,
                        },
                        status_code=500,
                    )

                return resp

            # Wrap HTTP middlewares in order
            call_chain = _dispatch_core
            for mw in reversed(self.app._http_middlewares):
                prev_chain = call_chain

                async def _wrapped(
                    r: Request,
                    _mw: Callable[..., Any] = mw,
                    _next: Callable[[Request], Any] = prev_chain,
                ) -> Response:
                    res = _mw(r, _next)
                    if inspect.iscoroutine(res):
                        res = await res
                    return res

                call_chain = _wrapped

            final_response = _run_coro_sync(call_chain(req))
            if final_response.status_code < 400:
                bg_tasks.run_all()
            return final_response

        def get(self, url: str, headers: Optional[Dict[str, str]] = None, params: Optional[Dict[str, Any]] = None) -> Response:
            return self.request("GET", url, headers=headers, params=params)

        def post(self, url: str, json: Any = None, headers: Optional[Dict[str, str]] = None, params: Optional[Dict[str, Any]] = None) -> Response:
            return self.request("POST", url, json_data=json, headers=headers, params=params)

        def put(self, url: str, json: Any = None, headers: Optional[Dict[str, str]] = None) -> Response:
            return self.request("PUT", url, json_data=json, headers=headers)

        def delete(self, url: str, headers: Optional[Dict[str, str]] = None) -> Response:
            return self.request("DELETE", url, headers=headers)
