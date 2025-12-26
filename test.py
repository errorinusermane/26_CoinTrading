import os
from dotenv import load_dotenv
load_dotenv()

openai_api_key = os.getenv("OPEN_API_KEY")
api_key = os.getenv("BINANCE_API_KEY")
secret = os.getenv("BINANCE_SECRET_KEY")

print(openai_api_key, api_key, secret)
