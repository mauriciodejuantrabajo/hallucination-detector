"""
Capa de acceso a Ollama: chat (el detector pide juicios al modelo).

Único punto que toca la red. La extracción de claims, los métodos de detección y
el reporte son Python puro y se testean con mocks. Modelo por defecto
`minimax-m3:cloud`, un juez confiable, configurable por variables de entorno.

Una sola particularidad respecto de otros proyectos de la categoría: la
self-consistency necesita muestrear la MISMA pregunta varias veces con algo de
temperatura, así que `chat` acepta `temperature` y agregamos un `seed` opcional
para que las muestras no salgan idénticas.
"""

from __future__ import annotations

import os
from typing import Any, Protocol

import requests


class LLMError(RuntimeError):
    """Error al comunicarse con Ollama."""


class ChatModel(Protocol):
    """Cualquier objeto capaz de generar texto a partir de mensajes."""

    def chat(
        self,
        messages: list[dict[str, Any]],
        temperature: float = ...,
        seed: int | None = ...,
    ) -> str:
        ...


class OllamaClient:
    """Cliente Ollama para chat (local o cloud)."""

    def __init__(
        self,
        host: str | None = None,
        model: str | None = None,
        timeout: int = 180,
    ) -> None:
        self.host = (host or os.getenv("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.model = model or os.getenv("OLLAMA_MODEL", "minimax-m3:cloud")
        self.timeout = timeout

    def chat(
        self,
        messages: list[dict[str, Any]],
        temperature: float = 0.0,
        seed: int | None = None,
    ) -> str:
        """Envía la conversación y devuelve el texto de la respuesta.

        `temperature=0` por defecto: para los juicios queremos el modelo lo más
        determinista posible. La self-consistency sube la temperatura a propósito
        y varía `seed` para obtener muestras distintas de la misma pregunta.
        """
        url = f"{self.host}/api/chat"
        options: dict[str, Any] = {"temperature": temperature}
        if seed is not None:
            options["seed"] = seed
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": options,
        }
        try:
            resp = requests.post(url, json=payload, timeout=self.timeout)
            resp.raise_for_status()
        except requests.exceptions.ConnectionError as exc:
            raise LLMError(
                f"No se pudo conectar a Ollama en {self.host}. "
                "¿Está corriendo `ollama serve`?"
            ) from exc
        except requests.exceptions.HTTPError as exc:
            raise LLMError(f"Ollama respondió con error: {exc}") from exc
        data = resp.json()
        try:
            return data["message"]["content"].strip()
        except (KeyError, TypeError) as exc:
            raise LLMError(f"Respuesta inesperada de Ollama: {data}") from exc


def get_client() -> OllamaClient:
    """Devuelve el cliente Ollama configurado por variables de entorno."""
    return OllamaClient()
