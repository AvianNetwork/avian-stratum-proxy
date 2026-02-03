#!/bin/bash
# Health check script for Avian node

# Determine RPC port based on network
if [ "${TESTNET}" = "true" ]; then
    RPC_PORT="${AVN_RPC_PORT:-18766}"
else
    RPC_PORT="${AVN_RPC_PORT:-7896}"
fi

# Check if aviand is running and responding
avian-cli -rpcport=${RPC_PORT} -rpcuser="${AVN_RPC_USER}" -rpcpassword="${AVN_RPC_PASS}" getblockchaininfo >/dev/null 2>&1

if [ $? -eq 0 ]; then
    exit 0
else
    exit 1
fi
