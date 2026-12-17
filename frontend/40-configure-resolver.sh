#!/bin/sh
set -eu

# Railway and Docker Compose provide different DNS servers. Use the resolver
# assigned to this container so Nginx can resolve the private API at request time.
resolver="$(awk '/^nameserver[[:space:]]/ { print $2; exit }' /etc/resolv.conf)"
if [ -z "$resolver" ]; then
  echo "No DNS resolver found in /etc/resolv.conf" >&2
  exit 1
fi
case "$resolver" in
  *:*) resolver="[$resolver]" ;;
esac
sed -i "s/__DNS_RESOLVER__/$resolver/" /etc/nginx/conf.d/default.conf
