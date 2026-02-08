#!/bin/bash

echo "Verificando saúde dos serviços..."

check_service() {
    service=$1
    url=$2
    code=$(curl -s -o /dev/null -w "%{http_code}" $url)
    if [ "$code" -ge 200 ] && [ "$code" -lt 405 ]; then
        echo "✅ $service está UP ($url)"
    else
        echo "❌ $service está DOWN ou retornou erro ($code) ($url)"
    fi
}

check_service "Kong Admin" "http://localhost:8001"
check_service "Kong Proxy" "http://localhost:8000"
check_service "OpenFGA" "http://localhost:8080/healthz"
check_service "Qdrant" "http://localhost:6333/readyz"
check_service "Prometheus" "http://localhost:9090/-/healthy"
check_service "Jaeger UI" "http://localhost:16686"
# check_service "OTel Collector (Prometheus Exporter)" "http://localhost:8889/metrics"

echo "Verificando Redis..."
if docker exec oraculo-redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis está UP (PONG)"
else
    echo "❌ Redis está DOWN"
fi
