# Avian Dual Algorithm Mining - Quick Reference

## Connection Info

### GPU Miners (X16RT)
```
Host: your_server_ip
Port: 54321
Username: YOUR_AVIAN_ADDRESS
Password: x (anything works)
```

### CPU Miners (MinotaurX)
```
Host: your_server_ip
Port: 54322
Username: YOUR_AVIAN_ADDRESS
Password: x (anything works)
```

### Dashboard
```
URL: http://your_server_ip:8080
```

## Miner Software Examples

### GPU Mining (X16RT)

#### ccminer (NVIDIA)
```bash
ccminer -a x16rt -o stratum+tcp://localhost:54321 -u YOUR_AVN_ADDRESS -p x
```

#### wildrig-multi (AMD/NVIDIA)
```bash
wildrig-multi -a x16rt -o stratum+tcp://localhost:54321 -u YOUR_AVN_ADDRESS -p x
```

### CPU Mining (MinotaurX)

#### cpuminer-opt
```bash
cpuminer-opt -a minotaurx -o stratum+tcp://localhost:54322 -u YOUR_AVN_ADDRESS -p x
```

#### SRBMiner-MULTI
```bash
SRBMiner-MULTI --algorithm minotaurx --pool localhost:54322 --wallet YOUR_AVN_ADDRESS
```

## Quick Commands

### Docker

```bash
# Start
docker compose up -d

# View logs
docker compose logs -f stratum-proxy

# Stop
docker compose down

# Rebuild after changes
docker compose build --no-cache
docker compose up -d

# Check Avian node sync status
docker exec avian-node-mainnet avian-cli getblockchaininfo
```

### Native Python

**Linux/macOS:**
```bash
# Install
pip install -r requirements.txt

# Run
python -m avn_proxy.run

# With debug logging
LOG_LEVEL=DEBUG python -m avn_proxy.run
```

**Windows (PowerShell):**
```powershell
# Install
pip install -r requirements.txt

# Run
python -m avn_proxy.run

# With debug logging
$env:LOG_LEVEL="DEBUG"; python -m avn_proxy.run
```

## Monitoring

### Check Connection Status

**Linux/macOS:**
```bash
# X16RT port
telnet localhost 54321

# MinotaurX port  
telnet localhost 54322

# Dashboard
curl http://localhost:8080/api/stats
```

**Windows (PowerShell):**
```powershell
# X16RT port
Test-NetConnection localhost -Port 54321

# MinotaurX port
Test-NetConnection localhost -Port 54322

# Dashboard
Invoke-RestMethod http://localhost:8080/api/stats
```

### View Submit History

**Linux/macOS:**
```bash
# All submissions
ls -lh submit_history/mainnet/

# GPU blocks (X16RT)
ls -lh submit_history/mainnet/AVN-X16RT_*

# CPU blocks (MinotaurX)
ls -lh submit_history/mainnet/AVN-MINOTAURX_*
```

**Windows (PowerShell):**
```powershell
# All submissions
Get-ChildItem submit_history\mainnet\

# GPU blocks (X16RT)
Get-ChildItem submit_history\mainnet\AVN-X16RT_*

# CPU blocks (MinotaurX)
Get-ChildItem submit_history\mainnet\AVN-MINOTAURX_*
```

### Database Queries

**Linux/macOS:**
```bash
# Connect to database
sqlite3 data/mainnet/mining.db
```

**Windows (PowerShell):**
```powershell
# Using Docker container (sqlite3 not on Windows by default)
docker compose exec stratum-proxy python -c "import sqlite3; conn = sqlite3.connect('/app/data/mining.db'); cur = conn.cursor(); cur.execute('SELECT * FROM blocks ORDER BY timestamp DESC LIMIT 5'); print(cur.fetchall())"
```

**SQL Queries (once connected):**
```sql
-- View blocks by algorithm
SELECT algo, COUNT(*) FROM blocks GROUP BY algo;

-- Recent blocks
SELECT * FROM blocks ORDER BY timestamp DESC LIMIT 10;

-- Hashrate by worker
SELECT worker, AVG(hashrate_hs) FROM hashrate_history GROUP BY worker;
```

## Difficulty Settings

### Static Difficulty (VarDiff Disabled)

**GPU (X16RT):**
- Low hashrate (< 10 MH/s): 0.1 - 1.0
- Medium (10-100 MH/s): 1.0 - 10.0
- High (> 100 MH/s): 10.0+

**CPU (MinotaurX):**
- Single CPU: 0.0001 - 0.001
- Multi-CPU: 0.001 - 0.01
- Server farm: 0.01+

### Variable Difficulty (Recommended)

Enable in `.env`:
```bash
ENABLE_VARDIFF=true
VARDIFF_TARGET_SHARE_TIME=15.0  # Target 15 seconds between shares
```

Difficulty auto-adjusts per miner to maintain consistent share submission rate.

## Troubleshooting

### No shares accepted
1. Check miner is connected: `docker compose logs -f stratum-proxy | grep "New connection"`
2. Verify algorithm matches port (X16RT → 54321, MinotaurX → 54322)
3. Check difficulty isn't too high for your hashrate

### Avian node not syncing

**Linux/macOS:**
```bash
# Check peers
docker exec avian-node-mainnet avian-cli getpeerinfo | grep addr

# Check sync status
docker exec avian-node-mainnet avian-cli getblockchaininfo | grep blocks

# Restart node
docker compose restart avian
```

**Windows (PowerShell):**
```powershell
# Check peers
docker exec avian-node-mainnet avian-cli getpeerinfo | Select-String "addr"

# Check sync status
docker exec avian-node-mainnet avian-cli getblockchaininfo | Select-String "blocks"

# Restart node
docker compose restart avian
```

### Port already in use

**Linux/macOS:**
```bash
# Find process using port
netstat -tulpn | grep 54321

# Kill process or change port in .env
```

**Windows (PowerShell):**
```powershell
# Find process using port
netstat -ano | Select-String "54321"

# Or use
Get-NetTCPConnection -LocalPort 54321

# Kill process or change port in .env
```

### Import errors (Python)
```bash
# Reinstall hash libraries
pip uninstall avian-x16rt-hash avian-minotaurx-hash
pip install avian-x16rt-hash avian-minotaurx-hash

# Check installation
python -c "from avian_x16rt_hash import getPoWHash; print('X16RT OK')"
python -c "from avian_minotaurx_hash import getPoWHash; print('MinotaurX OK')"
```

## Performance Tips

1. **Enable VarDiff**: Automatically optimizes difficulty for each miner
2. **Use ZMQ**: Instant block notifications (vs 10s polling)
3. **Enable Dashboard**: Monitor in real-time without log spam
4. **Database Stats**: Track long-term performance trends
5. **Separate Miners**: Don't mix GPU/CPU miners on same port

## Environment Variables Quick Reference

| Variable | GPU Value | CPU Value | Description |
|----------|-----------|-----------|-------------|
| `STRATUM_PORT_X16RT` | 54321 | - | GPU port |
| `STRATUM_PORT_MINOTAURX` | - | 54322 | CPU port |
| `STATIC_SHARE_DIFFICULTY_X16RT` | 1.0 | - | GPU difficulty |
| `STATIC_SHARE_DIFFICULTY_MINOTAURX` | - | 0.001 | CPU difficulty |
| `VARDIFF_MIN_DIFFICULTY` | 0.1 | - | GPU min |
| `VARDIFF_MAX_DIFFICULTY` | 1000000 | - | GPU max |
| `VARDIFF_MIN_DIFFICULTY_CPU` | - | 0.0001 | CPU min |
| `VARDIFF_MAX_DIFFICULTY_CPU` | - | 10.0 | CPU max |

## Block Rewards

Check current block reward:
```bash
docker exec avian-node-mainnet avian-cli getblockchaininfo
```

## Common Avian Addresses Format

```
# Mainnet addresses start with:
R... (P2PKH)

# Testnet addresses start with:
r... (P2PKH)
```

## Getting Help

1. Check logs: `docker compose logs -f`
2. Enable debug: `LOG_LEVEL=DEBUG`
3. Test with testnet first: `TESTNET=true`
4. Verify hash libraries installed correctly
5. Check Avian node is fully synced
6. Ensure correct address format for your network

## Useful API Endpoints

**Linux/macOS:**
```bash
# Pool stats
curl http://localhost:8080/api/stats

# Block history
curl http://localhost:8080/api/blocks

# Miner info
curl http://localhost:8080/api/miners

# Daemon status (includes difficulty)
curl http://localhost:8080/api/daemon-status
```

**Windows (PowerShell):**
```powershell
# Pool stats
Invoke-RestMethod http://localhost:8080/api/stats | ConvertTo-Json

# Block history
Invoke-RestMethod http://localhost:8080/api/blocks | ConvertTo-Json

# Miner info
Invoke-RestMethod http://localhost:8080/api/miners | ConvertTo-Json

# Daemon status (includes difficulty)
Invoke-RestMethod http://localhost:8080/api/daemon-status | ConvertTo-Json
```

---

**Pro Tip**: Run both GPU and CPU miners simultaneously! The proxy handles both algorithms on different ports with a unified dashboard.
