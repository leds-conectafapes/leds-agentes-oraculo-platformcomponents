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
Para componentes que fazem parte de fluxos funcionais completos, testes E2E podem ser implementados:
*   **Localização:** `tests/e2e/` (quando aplicável)
*   **Execução:** `make test-e2e` roda testes de integração completos
*   **Objetivo:** Validar que os componentes funcionam corretamente quando integrados ao sistema completo

> **Nota:** Bibliotecas compartilhadas focam em testes unitários, mas podem incluir testes E2E para validar casos de uso críticos.

