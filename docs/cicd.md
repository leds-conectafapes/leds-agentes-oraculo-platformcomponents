# Fluxo de Desenvolvimento e CI/CD (Platform Components)

Este repositório contém componentes compartilhados e bibliotecas (libs). O `Makefile` na raiz padroniza as operações de desenvolvimento.

## Comandos Disponíveis

*   **`make setup`**: Instala dependências e ferramentas de teste no ambiente local (ou venv).
*   **`make test`**: Executa a suíte de testes unitários das bibliotecas (ex: `oraculo_events`).
*   **`make coverage`**: Executa os testes e verifica se a cobertura de código atinge o mínimo de 80%.
*   **`make test-e2e`**: Executa testes End-to-End (quando aplicável) validando integração completa.
*   **`make clean`**: Limpeza de caches e arquivos temporários.

## Estratégia de Testes

### Testes Unitários
As bibliotecas são testadas isoladamente para garantir estabilidade antes de serem integradas nos agentes ou frontend.
*   **Ferramentas:** `pytest`, `pytest-cov`.
*   **Escopo:** Testes unitários de schemas, validadores Pydantic e lógica de cliente Redis (mockada).

### Testes E2E

**Status:** ✅ Implementado

Testes End-to-End validam contratos de integração usando Redis real (Docker Compose local).

#### Infraestrutura

**Fixtures compartilhadas** (`tests/e2e/conftest.py`):
- `redis_client`: Conexão com Redis local (localhost:6379)
- `unique_stream_key`: Gerador de stream keys únicos para isolamento
- `cleanup_streams`: Limpeza automática de streams após testes
- `cleanup_consumer_groups`: Limpeza de consumer groups

#### Testes Implementados

**E2E-001: Event Publish and Consume** (`test_event_publish_consume.py`):
- ✅ `test_event_publish_and_consume`: Valida pub/sub de CloudEvents via Redis Streams
- ✅ `test_multiple_events_publish_order`: Valida ordenação de eventos

**Validações:**
- CloudEvents 1.0 schema (specversion, type, source, id, time, datacontenttype, data)
- InvokeData payload (action, params, context)
- Integridade e ordenação de mensagens

#### Execução

```bash
# Iniciar Redis
cd local && docker compose up -d redis

# Executar testes E2E
make test-e2e
```

**Resultado Esperado:** Todos os testes E2E passando.

> **Nota:** Testes E2E requerem Redis rodando localmente. Use fixtures de cleanup para evitar state compartilhado entre testes.
