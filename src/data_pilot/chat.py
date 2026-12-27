"""Conversa via OpenRouter com ferramentas que consultam as métricas.

O modelo escolhe a ferramenta e explica o resultado. Todos os números são
calculados em Python pelas funções de ``metrics.py``, e somente valores
agregados são enviados ao serviço externo.
"""

from __future__ import annotations

import json
import os
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

import pandas as pd
from dotenv import load_dotenv

from data_pilot.data import PROJECT_ROOT, UNKNOWN_STATUS, normalize_status
from data_pilot.metrics import (
    CATEGORY_RANKING_CRITERIA,
    DELIVERED_STATUS,
    MIN_ORDERS_FOR_RATE,
    calculate_average_ticket,
    calculate_cancellation_rate,
    calculate_revenue,
    count_customers,
    count_orders,
    monthly_revenue,
    orders_by_status,
    rank_categories,
)


OPENROUTER_BASE_URL: Final = "https://openrouter.ai/api/v1"
DEFAULT_MODEL: Final = "openrouter/free"
ALL_STATUSES: Final = "todos"
MAX_TOOL_ROUNDS: Final = 4
RANKING_TOOL: Final = "consultar_ranking_categorias"
DEFAULT_RANKING_SIZE: Final = 5
MAX_RANKING_SIZE: Final = 10

STATUS_CHOICES: Final = (
    "entregue",
    "cancelado",
    "indisponível",
    "enviado",
    "faturado",
    "em processamento",
    "aprovado",
    "criado",
    UNKNOWN_STATUS,
    ALL_STATUSES,
)


class ChatError(Exception):
    """Falha da conversa com mensagem pronta para exibição."""


@dataclass(frozen=True)
class ToolExecution:
    """Registro de uma ferramenta executada durante a resposta."""

    name: str
    arguments: dict[str, Any]
    result: dict[str, Any]


@dataclass(frozen=True)
class ChatAnswer:
    """Texto final e ferramentas que forneceram os números."""

    text: str
    tools: list[ToolExecution] = field(default_factory=list)


def _comparable(value: str) -> str:
    """Remove acentos, caixa e separadores para comparar textos."""

    decomposed = unicodedata.normalize("NFKD", value.casefold())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(plain.replace("_", " ").replace("-", " ").split())


def available_categories(data: pd.DataFrame) -> list[str]:
    """Lista as categorias existentes na base."""

    return sorted(str(value) for value in data["categoria"].dropna().unique())


def _resolve_status(value: str | None) -> str | None:
    """Converte o status pedido; ``None`` representa todos os status."""

    if value is None:
        return DELIVERED_STATUS
    if _comparable(value) == ALL_STATUSES:
        return None
    if _comparable(value) == _comparable(UNKNOWN_STATUS):
        return UNKNOWN_STATUS
    status = normalize_status(value)
    if status == UNKNOWN_STATUS:
        raise ValueError(
            f"Status inexistente: {value}. Use um destes: {', '.join(STATUS_CHOICES)}."
        )
    return status


def _resolve_category(data: pd.DataFrame, value: str | None) -> str | None:
    """Localiza a categoria sem adivinhar nomes parecidos."""

    if value is None:
        return None
    categories = available_categories(data)
    for category in categories:
        if _comparable(category) == _comparable(value):
            return category
    raise ValueError(
        f"Categoria inexistente: {value}. Use uma destas: {', '.join(categories)}."
    )


def format_currency(value: float) -> str:
    """Formata um valor em reais para o modelo apenas reproduzir."""

    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def format_percentage(value: float) -> str:
    """Formata uma proporção como percentual."""

    return f"{value * 100:.2f}%".replace(".", ",")


def _revenue(data: pd.DataFrame, status: str | None, categoria: str | None) -> dict[str, Any]:
    revenue = calculate_revenue(data, status=status, categoria=categoria)
    return {name: format_currency(value) for name, value in revenue.items()}


def _orders(data: pd.DataFrame, status: str | None, categoria: str | None) -> dict[str, Any]:
    return {"pedidos_distintos": count_orders(data, status=status, categoria=categoria)}


def _ticket(data: pd.DataFrame, status: str | None, categoria: str | None) -> dict[str, Any]:
    ticket = calculate_average_ticket(data, status=status, categoria=categoria)
    return {"ticket_medio": format_currency(ticket)}


def _customers(data: pd.DataFrame, status: str | None, categoria: str | None) -> dict[str, Any]:
    return {"clientes_distintos": count_customers(data, status=status, categoria=categoria)}


def _monthly(data: pd.DataFrame, status: str | None, categoria: str | None) -> dict[str, Any]:
    monthly = monthly_revenue(data, status=status, categoria=categoria)
    return {
        "receita_total_por_mes": {
            str(month): format_currency(value)
            for month, value in zip(
                monthly["mes_compra"], monthly["receita_total"], strict=True
            )
        }
    }


def _cancellation(data: pd.DataFrame) -> dict[str, Any]:
    rate = format_percentage(calculate_cancellation_rate(data))
    return {"taxa_cancelamento": rate, "denominador": "todos os pedidos da base"}


def _by_status(data: pd.DataFrame) -> dict[str, Any]:
    return {"pedidos_por_status": orders_by_status(data)}


def _ranking(data: pd.DataFrame, arguments: Mapping[str, Any]) -> dict[str, Any]:
    """Valida o pedido e devolve as primeiras posições do ranking."""

    criterion = arguments.get("criterio")
    if criterion not in CATEGORY_RANKING_CRITERIA:
        raise ValueError(f"Informe um critério: {', '.join(CATEGORY_RANKING_CRITERIA)}.")
    size = arguments.get("limite")
    size = DEFAULT_RANKING_SIZE if size is None else size
    if isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= MAX_RANKING_SIZE:
        raise ValueError(f"O limite deve ser um inteiro de 1 a {MAX_RANKING_SIZE}.")

    is_rate = criterion == "taxa_cancelamento"
    status = None if is_rate else _resolve_status(arguments.get("status"))
    ranking = rank_categories(data, criterion, status=status)
    note = "Itens sem categoria informada ficam fora do ranking."
    if is_rate:
        note += (
            " A taxa considera todos os status e somente categorias com pelo menos "
            f"{MIN_ORDERS_FOR_RATE} pedidos."
        )

    positions = []
    for position, row in enumerate(ranking.head(size).to_dict("records"), start=1):
        value = row["valor"]
        if is_rate:
            shown: Any = format_percentage(value)
        elif criterion in ("receita_item", "preco_medio_item"):
            shown = format_currency(value)
        else:
            shown = int(value)
        entry = {"posicao": position, "categoria": row["categoria"], criterion: shown}
        if criterion != "pedidos":
            entry["pedidos"] = int(row["pedidos"])
        if is_rate:
            entry["cancelados"] = int(row["cancelados"])
        positions.append(entry)
    return {
        "recorte": {"status": status or ALL_STATUSES},
        "ranking": positions,
        "categorias_avaliadas": len(ranking),
        "observacao": note,
    }


# Ferramentas com recorte recebem status e categoria; as demais usam a base toda.
FILTERED_TOOLS: Final[dict[str, tuple[Callable[..., dict[str, Any]], str]]] = {
    "consultar_receita": (
        _revenue,
        "Receita dos itens, do frete e total (item + frete).",
    ),
    "consultar_pedidos": (_orders, "Quantidade de pedidos distintos."),
    "consultar_ticket_medio": (
        _ticket,
        "Ticket médio: receita total dividida por pedidos distintos.",
    ),
    "consultar_clientes": (_customers, "Quantidade de clientes distintos."),
    "consultar_receita_mensal": (_monthly, "Receita total de cada mês de compra."),
}
GLOBAL_TOOLS: Final[dict[str, tuple[Callable[..., dict[str, Any]], str]]] = {
    "consultar_taxa_cancelamento": (
        _cancellation,
        "Taxa de cancelamento sobre todos os pedidos da base. Não aceita filtros. "
        f"Para comparar categorias, use {RANKING_TOOL}.",
    ),
    "consultar_pedidos_por_status": (
        _by_status,
        "Pedidos distintos em cada status, na base toda. Não aceita filtros.",
    ),
}

FILTER_PROPERTIES: Final = {
    "status": {
        "type": "string",
        "enum": list(STATUS_CHOICES),
        "description": "Status do pedido. Se omitido, usa 'entregue' (venda concluída).",
    },
    "categoria": {
        "type": "string",
        "description": "Nome exato da categoria. Omita para todas as categorias.",
    },
}


RANKING_PROPERTIES: Final = {
    "criterio": {
        "type": "string",
        "enum": list(CATEGORY_RANKING_CRITERIA),
        "description": (
            "itens: mais produtos vendidos; receita_item: maior receita sem frete; "
            "preco_medio_item: maior preço médio por item, sem frete; pedidos: mais "
            "pedidos distintos; taxa_cancelamento: maior proporção de cancelados."
        ),
    },
    "status": FILTER_PROPERTIES["status"],
    "limite": {
        "type": "integer",
        "minimum": 1,
        "maximum": MAX_RANKING_SIZE,
        "description": f"Quantidade de posições. Se omitido, usa {DEFAULT_RANKING_SIZE}.",
    },
}


def _tool_schema(
    name: str,
    description: str,
    properties: dict[str, Any],
    required: Sequence[str] = (),
) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }


TOOLS: Final = [
    _tool_schema(name, description, FILTER_PROPERTIES)
    for name, (_, description) in FILTERED_TOOLS.items()
] + [
    _tool_schema(name, description, {})
    for name, (_, description) in GLOBAL_TOOLS.items()
] + [
    _tool_schema(
        RANKING_TOOL,
        "Ordena as categorias da maior para a menor segundo um critério. Use quando a "
        "pergunta pedir a categoria que mais ou que tem a maior.",
        RANKING_PROPERTIES,
        required=("criterio",),
    )
]


def execute_tool(
    data: pd.DataFrame, name: str, arguments: Mapping[str, Any]
) -> dict[str, Any]:
    """Executa uma ferramenta conhecida; entradas inválidas geram ``ValueError``."""

    if name in GLOBAL_TOOLS:
        if arguments:
            raise ValueError(f"A ferramenta {name} não aceita filtros.")
        return GLOBAL_TOOLS[name][0](data)
    if name not in FILTERED_TOOLS and name != RANKING_TOOL:
        raise ValueError(f"Ferramenta inexistente: {name}.")

    accepted = RANKING_PROPERTIES if name == RANKING_TOOL else FILTER_PROPERTIES
    unknown = set(arguments).difference(accepted)
    if unknown:
        raise ValueError(f"Argumentos não aceitos: {', '.join(sorted(unknown))}.")
    for argument, value in arguments.items():
        if argument != "limite" and value is not None and not isinstance(value, str):
            raise ValueError(f"O argumento {argument} deve ser texto.")
    if name == RANKING_TOOL:
        return _ranking(data, arguments)

    status = _resolve_status(arguments.get("status"))
    categoria = _resolve_category(data, arguments.get("categoria"))
    return {
        "recorte": {
            "status": status or ALL_STATUSES,
            "categoria": categoria or "todas",
        },
        **FILTERED_TOOLS[name][0](data, status, categoria),
    }


def build_system_prompt(data: pd.DataFrame) -> str:
    """Monta as regras da conversa com o período e as categorias da base."""

    dates = data["data_hora_compra"].dropna()
    period = f"{dates.min():%d/%m/%Y} a {dates.max():%d/%m/%Y}" if len(dates) else "sem datas"
    return (
        "Você é o assistente do Data Pilot e responde em português do Brasil sobre "
        "vendas da Olist.\n"
        "- Para qualquer número, consulte uma ferramenta nesta pergunta. Nunca invente, "
        "estime ou calcule valores, nem reaproveite números de respostas anteriores.\n"
        "- Reproduza os valores como foram retornados e informe o status e a categoria "
        "do recorte.\n"
        "- Sem status informado, o recorte é 'entregue'; só ele é venda concluída.\n"
        "- Se a pergunta tiver várias partes, faça uma consulta para cada uma.\n"
        "- Se um termo tiver mais de um sentido, como 'valor agregado', consulte os "
        "critérios possíveis e explique cada um.\n"
        "- Ao usar um ranking, informe a observação que o acompanha.\n"
        "- Se as ferramentas não respondem à pergunta, diga isso e cite o que pode ser "
        "consultado.\n"
        "- Recuse assuntos alheios a esses dados. Seja breve.\n"
        f"Período da base: {period}.\n"
        f"Categorias: {', '.join(available_categories(data))}."
    )


def create_client() -> tuple[Any, str]:
    """Cria o cliente do OpenRouter a partir das variáveis de ambiente."""

    load_dotenv(PROJECT_ROOT / ".env")
    api_key = (os.getenv("OPENROUTER_API_KEY") or "").strip()
    if not api_key:
        raise ChatError(
            "Chave do OpenRouter não configurada. Copie .env.example para .env, "
            "preencha OPENROUTER_API_KEY e reinicie a aplicação."
        )
    model = (os.getenv("OPENROUTER_MODEL") or "").strip() or DEFAULT_MODEL
    # Importação tardia: a biblioteca é pesada e só é necessária ao enviar.
    import openai

    client = openai.OpenAI(
        base_url=OPENROUTER_BASE_URL, api_key=api_key, timeout=60, max_retries=1
    )
    return client, model


def request_message(
    client: Any,
    model: str,
    messages: list[dict[str, Any]],
    tools: Sequence[dict[str, Any]] = (),
) -> Any:
    """Solicita uma mensagem ao modelo e traduz as falhas do serviço."""

    import openai

    options = {"tools": list(tools)} if tools else {}
    try:
        response = client.chat.completions.create(
            model=model, messages=messages, **options
        )
    except openai.AuthenticationError as error:
        raise ChatError("O OpenRouter recusou a chave. Confira OPENROUTER_API_KEY.") from error
    except openai.RateLimitError as error:
        raise ChatError(
            "Limite de uso do modelo atingido. Aguarde ou troque OPENROUTER_MODEL."
        ) from error
    except openai.APIConnectionError as error:
        raise ChatError("Não foi possível conectar ao OpenRouter. Tente novamente.") from error
    except openai.APIStatusError as error:
        if error.status_code in (402, 403):
            message = "A conta do OpenRouter não tem saldo ou permissão para este modelo."
        else:
            message = (
                f"O OpenRouter não atendeu ao pedido (código {error.status_code}). "
                "Tente novamente ou troque OPENROUTER_MODEL."
            )
        raise ChatError(message) from error
    except openai.OpenAIError as error:
        raise ChatError("Falha na comunicação com o OpenRouter. Tente novamente.") from error

    # O OpenRouter pode informar uma falha do provedor em uma resposta HTTP 200.
    choices = getattr(response, "choices", None)
    if not choices or choices[0].finish_reason == "error" or choices[0].message is None:
        raise ChatError("O modelo não concluiu a resposta. Tente novamente.")
    return choices[0].message


def _run_tool_call(data: pd.DataFrame, call: Any) -> ToolExecution:
    """Executa o pedido do modelo, devolvendo erros de entrada para correção."""

    arguments: dict[str, Any] = {}
    try:
        parsed = json.loads(call.function.arguments or "{}")
        if not isinstance(parsed, dict):
            raise ValueError("Os argumentos devem formar um objeto JSON.")
        arguments = parsed
        result = execute_tool(data, call.function.name, arguments)
    except json.JSONDecodeError:
        result = {"erro": "Argumentos em JSON inválido."}
    except ValueError as error:
        result = {"erro": str(error)}
    return ToolExecution(call.function.name, arguments, result)


def ask(
    question: str,
    data: pd.DataFrame,
    client: Any,
    model: str,
    history: Iterable[Mapping[str, str]] = (),
) -> ChatAnswer:
    """Responde à pergunta executando as ferramentas pedidas pelo modelo."""

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": build_system_prompt(data)},
        *({"role": item["role"], "content": item["content"]} for item in history),
        {"role": "user", "content": question},
    ]
    executions: list[ToolExecution] = []

    for _ in range(MAX_TOOL_ROUNDS + 1):
        message = request_message(client, model, messages, TOOLS)
        calls: Sequence[Any] = message.tool_calls or []
        if not calls:
            text = (message.content or "").strip()
            if not text:
                raise ChatError("O modelo retornou uma resposta vazia. Tente novamente.")
            return ChatAnswer(text, executions)

        messages.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in calls
                ],
            }
        )
        for call in calls:
            execution = _run_tool_call(data, call)
            executions.append(execution)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(execution.result, ensure_ascii=False),
                }
            )

    raise ChatError("O modelo não chegou a uma resposta. Reformule a pergunta.")
