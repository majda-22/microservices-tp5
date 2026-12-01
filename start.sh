#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/prepare.py
docker compose up -d
python3 scripts/iam.py
mkdir -p .runtime
for service in inventory-service order-service;do
 setsid java -XX:ActiveProcessorCount=2 -Xms64m -Xmx256m -jar "$service/target/$service-1.0.0.jar" >".runtime/$service.log" 2>&1 & echo $! >".runtime/$service.pid"
done
for port in 8587 8588;do
 healthy=false
 for i in $(seq 1 90);do if curl -fsS --max-time 5 "http://localhost:$port/actuator/health" >/dev/null 2>&1;then healthy=true;break;fi;sleep 2;done
 if [ "$healthy" != true ];then printf "Service indisponible sur le port %s\n" "$port" >&2;exit 1;fi
done
setsid node frontend/serve.cjs >.runtime/frontend.log 2>&1 & echo $! >.runtime/frontend.pid
printf 'Angular : http://localhost:4200 · Keycloak : http://localhost:9080\n'
