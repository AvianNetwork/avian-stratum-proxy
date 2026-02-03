#!/bin/bash

# Health check script for the Avian mining setup

set -e

echo "🔍 Checking Avian Stratum Proxy Health..."
echo "============================================"

# Function to check service status
check_service() {
    local service=$1
    local status=$(docker compose ps -q $service 2>/dev/null)
    
    if [ -z "$status" ]; then
        echo "❌ $service: Not running"
        return 1
    else
        local health=$(docker inspect --format='{{.State.Health.Status}}' $(docker compose ps -q $service) 2>/dev/null || echo "no-health-check")
        if [ "$health" = "healthy" ]; then
            echo "✅ $service: Running and healthy"
        elif [ "$health" = "unhealthy" ]; then
            echo "⚠️  $service: Running but unhealthy"
        else
            echo "🟡 $service: Running (no health check)"
        fi
    fi
}

# Check Docker Compose services
echo "📋 Service Status:"
check_service "avian"
check_service "stratum-proxy"

echo ""
echo "🔗 Network Connectivity:"

# Check if services can communicate
if docker compose exec -T stratum-proxy python -c "import socket; s=socket.socket(); s.settimeout(5); s.connect(('avian', 7896)); s.close(); print('✅ Proxy -> Avian RPC: OK')" 2>/dev/null; then
    :
else
    echo "❌ Proxy -> Avian RPC: Failed"
fi

echo ""
echo "⛓️  Blockchain Status:"

# Check Avian sync status
AVN_INFO=$(docker compose exec -T avian avian-cli getblockchaininfo 2>/dev/null || echo "error")
if [ "$AVN_INFO" != "error" ]; then
    AVN_BLOCKS=$(echo "$AVN_INFO" | grep -o '"blocks":[0-9]*' | cut -d: -f2)
    AVN_HEADERS=$(echo "$AVN_INFO" | grep -o '"headers":[0-9]*' | cut -d: -f2)
    if [ "$AVN_BLOCKS" = "$AVN_HEADERS" ]; then
        echo "✅ Avian: Synced ($AVN_BLOCKS blocks)"
    else
        echo "🔄 Avian: Syncing ($AVN_BLOCKS/$AVN_HEADERS blocks)"
    fi
else
    echo "❌ Avian: RPC Error"
fi

echo ""
echo "🎯 Stratum Proxy:"

# Check if stratum ports are accessible
if nc -z localhost 54321 2>/dev/null; then
    echo "✅ Stratum port 54321 (X16RT): Accessible"
else
    echo "❌ Stratum port 54321 (X16RT): Not accessible"
fi

if nc -z localhost 54322 2>/dev/null; then
    echo "✅ Stratum port 54322 (MinotaurX): Accessible"
else
    echo "❌ Stratum port 54322 (MinotaurX): Not accessible"
fi

echo ""
echo "📊 Recent Activity:"
echo "Last 5 proxy log entries:"
docker compose logs --tail=5 stratum-proxy 2>/dev/null || echo "No recent logs available"

echo ""
echo "💡 Troubleshooting:"
echo "  Full logs:        docker compose logs -f"
echo "  Avian logs:       docker compose logs -f avian"
echo "  Proxy logs:       docker compose logs -f stratum-proxy"
