"""Minimal Sarvam AI chat-completion example.

This script makes one API request only when run with SARVAM_API_KEY set in .env.
"""

from dotenv import load_dotenv
import os
from sarvamai import SarvamAI


def main() -> None:
    load_dotenv()
    client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

    response = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "user", "content": "Hello! Please introduce yourself briefly."}
        ],
    )
    print(response)


if __name__ == "__main__":
    main()
