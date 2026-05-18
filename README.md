# Hot Wheels Monitor

Monitors Blinkit for Hot Wheels stock across multiple pincodes and sends Telegram alerts when watchlist items are found.

## Quick Start

```bash
git clone <your-repo-url>
cd hotwheels-monitor
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
# Edit .env with your credentials
python main.py
```

## Environment Variables

```bash
TELEGRAM_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
TARGET_SITES=blinkit
BLINKIT_URL=https://blinkit.com
BLINKIT_PINCODES=560034
WATCHLIST=Skyline,Supra,Porsche,STH,Treasure Hunt,X-Steam,Deora,Purple Passion,RD-06,Bounce,Bass,8 Crate,Mid Mill,Quick Chat,Instant Boost,Worldwide,Too'nd
PLAYWRIGHT_TIMEOUT=30000
SEEN_EXPIRY_DAYS=7
```

## Deployment Options

### Option 1: GitHub Actions (Recommended - Free)

Runs every 5 minutes automatically. No server needed.

**Steps:**

1. **Push code to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/hotwheels-monitor.git
   git push -u origin main
   ```

2. **Configure Repository Secrets**
   Go to `Settings > Secrets and variables > Actions > New repository secret`
   
   Add these secrets:
   - `TELEGRAM_TOKEN` - Your bot token from @BotFather
   - `TELEGRAM_CHAT_ID` - Your Telegram chat ID
   - `TARGET_SITES` - `blinkit`
   - `BLINKIT_URL` - `https://blinkit.com`
   - `BLINKIT_PINCODES` - `560034` (or comma-separated list)
   - `WATCHLIST` - `Skyline,Supra,Porsche,...`
   - `PLAYWRIGHT_TIMEOUT` - `30000`

3. **Enable Actions**
   Go to `Actions` tab and enable workflows if prompted.

4. **Verify**
   The workflow runs every 5 minutes. Check `Actions` tab for execution logs.

**Pros:** Free, reliable, no server maintenance
**Cons:** GitHub Actions has 2000 free minutes/month (plenty for 5-min intervals)

---

### Option 2: VPS / Cloud Server (24/7)

Deploy on any Linux VPS (DigitalOcean, AWS EC2, Linode, etc.)

**Steps:**

1. **Provision server** (Ubuntu 22.04 LTS recommended)

2. **SSH into server**
   ```bash
   ssh user@your-server-ip
   ```

3. **Install dependencies**
   ```bash
   sudo apt update
   sudo apt install -y python3-pip python3-venv git
   ```

4. **Clone and setup**
   ```bash
   git clone https://github.com/YOUR_USERNAME/hotwheels-monitor.git
   cd hotwheels-monitor
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   playwright install chromium
   ```

5. **Create .env file**
   ```bash
   nano .env
   # Paste your environment variables
   ```

6. **Test run**
   ```bash
   python main.py --dry-run
   ```

7. **Run with systemd (auto-restart)**
   ```bash
   sudo nano /etc/systemd/system/hotwheels-monitor.service
   ```
   
   Paste:
   ```ini
   [Unit]
   Description=Hot Wheels Monitor
   After=network.target
   
   [Service]
   Type=oneshot
   WorkingDirectory=/home/ubuntu/hotwheels-monitor
   Environment="PATH=/home/ubuntu/hotwheels-monitor/venv/bin"
   ExecStart=/home/ubuntu/hotwheels-monitor/venv/bin/python main.py
   User=ubuntu
   
   [Install]
   WantedBy=multi-user.target
   ```

8. **Setup cron job (run every 5 minutes)**
   ```bash
   crontab -e
   ```
   
   Add:
   ```
   */5 * * * * cd /home/ubuntu/hotwheels-monitor && /home/ubuntu/hotwheels-monitor/venv/bin/python main.py >> /home/ubuntu/hotwheels-monitor/monitor.log 2>&1
   ```

9. **Monitor logs**
   ```bash
   tail -f monitor.log
   ```

**Pros:** Full control, works offline, persistent storage
**Cons:** Costs $5-10/month, requires maintenance

---

### Option 3: Docker (Optional)

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    wget gnupg libglib2.0-0 libnss3 libatk-bridge2.0-0 \
    libdrm2 libxkbcommon0 libgbm1 libasound2 libxshmfence1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN playwright install chromium

COPY . .

CMD ["python", "main.py"]
```

Build and run:
```bash
docker build -t hotwheels-monitor .
docker run --env-file .env hotwheels-monitor
```

---

## Telegram Setup

1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Create new bot: `/newbot`
3. Copy the token (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
4. Message [@userinfobot](https://t.me/userinfobot) to get your Chat ID
5. Set both in your `.env` or GitHub Secrets

## Verifying Deployment

**GitHub Actions:**
- Check `Actions` tab in your repo
- Green checkmarks = success
- Click any run to see logs

**VPS:**
```bash
# Check if running
crontab -l

# View recent logs
tail -50 monitor.log

# Test manually
cd ~/hotwheels-monitor
source venv/bin/activate
python main.py --dry-run
```

## Troubleshooting

| Issue | Solution |
|---|---|
| No alerts sent | Check Telegram token and chat ID are correct |
| Playwright not found | Run `playwright install chromium` |
| Permission denied | Ensure `.env` is readable, not committed to git |
| Out of memory on VPS | Add swap: `sudo fallocate -l 1G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile` |
| seen.json not persisting (GitHub Actions) | Check artifact upload step in workflow |

## Features

- **Pincode-specific scraping**: Each pincode is scraped independently
- **Watchlist filtering**: Only alerts for products matching your keywords
- **Deduplication**: Tracks seen products per (URL, pincode) with automatic expiry (default 7 days)
- **Resilient**: Scraper failures are logged but don't crash the app
- **Structured logging**: Timestamped logs with filtering details

## Alert Format

```
🔥 HOT WHEELS FOUND

📍 Store: Blinkit (Pincode: 560034)
🏷️ Name: Hot Wheels Bounce'n Bass Die Cast Car
💰 Price: ₹179
📮 Pincode: 560034
🕐 Found: 2026-05-18 01:02:03

Link:
https://blinkit.com/s/?q=Hot%20Wheels%20Bounce'n%20Bass%20Die%20Cast%20Car
```

## Notes

- Blinkit is the sole supported store (Swiggy Instamart removed due to bot detection)
- Add more pincodes: `BLINKIT_PINCODES=560034,110001,400001`
- Adjust `SEEN_EXPIRY_DAYS` to control re-alert frequency
- Use `--dry-run` flag to test without sending alerts
