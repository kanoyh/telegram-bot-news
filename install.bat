@echo off
echo Installing dependencies...
python -m pip install -r requirements.txt
echo.
echo Installation complete!
echo.
echo To run the bot:
echo 1. Copy .env.example to .env
echo 2. Fill in your BOT_TOKEN and CHANNEL_ID
echo 3. Run: python bot.py
pause