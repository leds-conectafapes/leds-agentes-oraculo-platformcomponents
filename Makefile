.PHONY: install start stop logs clean

install:
	@echo "Nada para instalar por enquanto."

start:
	@echo "Subindo plataforma (Local)..."
	docker compose -f local/docker-compose.yml up -d --remove-orphans

stop:
	@echo "Parando plataforma..."
	docker compose -f local/docker-compose.yml down

logs:
	docker compose -f local/docker-compose.yml logs -f

clean:
	@echo "Limpando volumes e containers..."
	docker compose -f local/docker-compose.yml down -v
