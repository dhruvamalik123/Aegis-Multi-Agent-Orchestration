import http.client
import json
import os
import socket
from pathlib import Path
from urllib.request import HTTPSHandler, Request, build_opener
from urllib.error import HTTPError, URLError
from typing import Any

from dotenv import load_dotenv


class IPv4HTTPSConnection(http.client.HTTPSConnection):
    """
    HTTPS connection that explicitly resolves IPv4 addresses.

    This preserves the connection behavior validated with TokenRouter.
    """

    def connect(self):
        addresses = socket.getaddrinfo(
            self.host,
            self.port,
            socket.AF_INET,
            socket.SOCK_STREAM,
        )

        last_error = None

        for family, socktype, protocol, _, address in addresses:
            sock = socket.socket(family, socktype, protocol)

            try:
                if self.timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                    sock.settimeout(self.timeout)

                if self.source_address:
                    sock.bind(self.source_address)

                sock.connect(address)

            except OSError as error:
                sock.close()
                last_error = error
                continue

            self.sock = sock
            break

        else:
            if last_error:
                raise last_error

            raise OSError(f"No IPv4 address found for {self.host}")

        if self._tunnel_host:
            self._tunnel()

        server_hostname = self._tunnel_host or self.host

        self.sock = self._context.wrap_socket(
            self.sock,
            server_hostname=server_hostname,
        )


class IPv4HTTPSHandler(HTTPSHandler):
    def https_open(self, request):
        return self.do_open(
            IPv4HTTPSConnection,
            request,
            context=self._context,
        )


class ModelClient:
    """
    Initial Aegis model client.

    Provider: TokenRouter
    Interface: OpenAI-compatible Chat Completions

    Agent code interacts through generate().
    It does not need to know about HTTP, DNS, IPv4 or API authentication.
    """

    def __init__(self):
        project_root = Path(__file__).resolve().parents[2]
        env_path = project_root / ".env"

        load_dotenv(env_path, override=False)

        self.api_key = os.getenv("TOKENROUTER_API_KEY")
        self.api_url = os.getenv("TOKENROUTER_API_URL")
        self.model = os.getenv("TOKENROUTER_MODEL")
        self.timeout = int(os.getenv("TOKENROUTER_TIMEOUT", "60"))

        self.provider = "TokenRouter"

        missing = [
            name
            for name, value in [
                ("TOKENROUTER_API_KEY", self.api_key),
                ("TOKENROUTER_API_URL", self.api_url),
                ("TOKENROUTER_MODEL", self.model),
            ]
            if not value
        ]

        if missing:
            raise RuntimeError(
                "Missing configuration in .env: " + ", ".join(missing)
            )

        if not self.api_url.startswith("https://"):
            raise ValueError(
                "TOKENROUTER_API_URL must use HTTPS."
            )

        if self.timeout <= 0:
            raise ValueError("TOKENROUTER_TIMEOUT must be positive.")

        self.opener = build_opener(IPv4HTTPSHandler())

    def chat_completion(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = None,
    ) -> dict[str, Any]:
        """
        Send a Chat Completions request and return the complete
        assistant message, including any requested tool calls.
        """

        if not messages:
            raise ValueError("At least one message is required.")

        payload = {
            "model": self.model,
            "messages": messages,
        }

        if tools is not None:
            payload["tools"] = tools

        if tool_choice is not None:
            payload["tool_choice"] = tool_choice

        request = Request(
            self.api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with self.opener.open(
                request,
                timeout=self.timeout,
            ) as response:
                result = json.loads(
                    response.read().decode("utf-8")
                )

        except HTTPError as error:
            details = error.read().decode(
                "utf-8",
                errors="replace",
            )

            raise RuntimeError(
                f"TokenRouter HTTP error {error.code}: {details}"
            ) from error

        except URLError as error:
            raise RuntimeError(
                f"TokenRouter connection error: {error.reason}"
            ) from error

        except (TimeoutError, socket.timeout) as error:
            raise RuntimeError(
                f"TokenRouter request timed out after {self.timeout}s."
            ) from error

        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise RuntimeError(
                "TokenRouter returned an invalid JSON response."
            ) from error

        try:
            message = result["choices"][0]["message"]

            if not isinstance(message, dict):
                raise TypeError("Assistant message is not an object.")

            return message

        except (KeyError, IndexError, TypeError) as error:
            raise RuntimeError(
                f"Unexpected TokenRouter response: {result}"
            ) from error

    def generate(self, messages: list[dict[str, Any]]) -> str:
        """
        Backward-compatible text generation interface.
        """

        message = self.chat_completion(messages)
        content = message.get("content")

        if not isinstance(content, str):
            raise RuntimeError(
                "TokenRouter did not return a text response."
            )

        return content
