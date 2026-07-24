#!/bin/sh
set -e

echo "Waiting for Garage S3 server to become ready..."
max_attempts=30
attempt=0
until /garage status > /dev/null 2>&1 || [ $attempt -eq $max_attempts ]; do
  attempt=$((attempt + 1))
  sleep 1
done

if [ $attempt -eq $max_attempts ]; then
  echo "Garage daemon failed to respond in time."
  exit 1
fi

echo "Garage daemon ready. Checking layout..."
NODE_ID=$(/garage status 2>/dev/null | awk '/^[a-f0-9]{16,}/ {print $1}' | head -n 1)

if [ -n "$NODE_ID" ]; then
  echo "Assigning node $NODE_ID to zone dc1..."
  /garage layout assign -z dc1 -c 10G "$NODE_ID" 2>/dev/null || true
  /garage layout apply --version 1 2>/dev/null || true
fi

echo "Ensuring pasto-key and pasto-images bucket exist..."
/garage key create pasto-key 2>/dev/null || true
/garage bucket create pasto-images 2>/dev/null || true
/garage bucket allow pasto-images --key pasto-key --read --write --owner 2>/dev/null || true

echo "Garage layout and bucket initialization complete!"
