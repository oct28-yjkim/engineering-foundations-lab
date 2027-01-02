#!/usr/bin/env bash
# 사용: bash xds/make-lds.sh <version> '<route 내용>'
#   예: bash xds/make-lds.sh l2 'cluster: app_v2'
# 임시 파일에 쓴 뒤 mv로 바꿔치기해야 Envoy가 반쯤 쓴 파일을 읽지 않습니다.
set -euo pipefail
ver=$1; route=$2; dir=$(dirname "$0")
cat > "$dir/lds.yaml.tmp" <<YAML
version_info: "$ver"
resources:
- "@type": type.googleapis.com/envoy.config.listener.v3.Listener
  name: web
  address: { socket_address: { address: 127.0.0.1, port_value: 10000 } }
  filter_chains:
  - filters:
    - name: envoy.filters.network.http_connection_manager
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
        stat_prefix: web
        route_config:
          name: main
          virtual_hosts:
          - name: shop
            domains: ["*"]
            routes:
            - match: { prefix: "/" }
              route: { $route }
        http_filters:
        - name: envoy.filters.http.router
          typed_config: { "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router }
YAML
mv "$dir/lds.yaml.tmp" "$dir/lds.yaml"
echo "lds.yaml version=$ver route={ $route }"
