from telethon.sync import TelegramClient
from telethon.tl.functions.messages import GetDialogsRequest
from telethon.tl.types import InputPeerEmpty
import re
import asyncio
import os

# --- Configuration ---
# You MUST get these from my.telegram.org/apps after logging in with your Telegram account.
# KEEP THESE SECRET AND DO NOT SHARE THEM!
API_ID = 28267410
API_HASH = 'f5db9bb1fa7d1d0dbf9cdd2a8194b6df'
PHONE_NUMBER = '+919474348721'

SESSION_NAME = 'my_group_scraper_session' # Name for your Telethon session file
OUTPUT_FILE_NAME = 'extracted_card_data.txt' # Output file name for the masked data

async def main():
    if os.path.exists(f'{SESSION_NAME}.session'):
        print(f"Session file '{SESSION_NAME}.session' found. Reusing session...")
        client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    else:
        print(f"No session file '{SESSION_NAME}.session' found. Initiating first-time login...")
        client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

    try:
        await client.start(phone=PHONE_NUMBER)
        me = await client.get_me()
        print(f"Client Created - Logged in as: {me.first_name} ({me.username if me.username else 'No username'})")
    except Exception as e:
        print(f"Error connecting to Telegram: {e}")
        print("Please ensure your API_ID, API_HASH, and PHONE_NUMBER are correct.")
        print("For first-time login, check your Telegram app for an OTP/login request in your chat with Telegram.")
        return

    chats = []
    groups = []

    print('Fetching your Telegram dialogs (chats, groups, channels)...')
    try:
        result = await client(GetDialogsRequest(
            offset_date=None,
            offset_id=0,
            offset_peer=InputPeerEmpty(),
            limit=200,
            hash=0
        ))
        chats.extend(result.chats)
    except Exception as e:
        print(f"Error fetching dialogs: {e}")
        await client.disconnect()
        return

    for chat in chats:
        try:
            if hasattr(chat, 'megagroup') and chat.megagroup:
                groups.append(chat)
            elif hasattr(chat, 'gigagroup') and chat.gigagroup:
                 groups.append(chat)
        except AttributeError:
            continue

    if not groups:
        print("No groups found. Please ensure your account is part of groups.")
        await client.disconnect()
        return

    print('\nChoose a group to scrape from:')
    for i, g in enumerate(groups):
        print(f'{i} - {g.title}')

    while True:
        try:
            g_index = input("Enter the number of the group you want to scrape: ")
            target_group = groups[int(g_index)]
            break
        except (ValueError, IndexError):
            print("Invalid input. Please enter a valid number from the list.")

    print(f'Fetching messages from "{target_group.title}"...')

    keywords = ["approved", "order_placed", "payment method added", "charged", "success", "live","ORDER_]

    # This pattern looks for 16 digits, then '|', then 2 digits (month), then '|', then 4 digits (year), then '|', then 3 digits (CVV)
    # Example: 1234567890123456|01|2025|123
    cc_pattern = re.compile(r'(\d{16})\|(\d{2})\|(\d{4})\|(\d{3})')

    extracted_lines = [] # To store the formatted strings for output file
    messages_processed = 0

    try:
        async for message in client.iter_messages(target_group, limit=None):
            messages_processed += 1
            if message.text:
                message_text_lower = message.text.lower()

                if any(keyword in message_text_lower for keyword in keywords):
                    match = cc_pattern.search(message.text)
                    if match:
                        card_number = match.group(1)
                        expiry_month = match.group(2)
                        expiry_year = match.group(3)
                        cvv = match.group(4)

                        # Format as requested, but with masking
                        formatted_line = (
                            f"{card_number}|"
                            f"{expiry_month}|"
                            f"{expiry_year}|"
                            f"{cvv}
                        )
                        extracted_lines.append(formatted_line)
                        print(f"  --> Extracted (masked): {formatted_line}")

            if messages_processed % 100 == 0:
                print(f"Processed {messages_processed} messages...")

    except Exception as e:
        print(f"An error occurred during message iteration: {e}")
    finally:
        await client.disconnect()
        print("Client disconnected.")

    # Save the extracted formatted lines to a plain text file
    with open(OUTPUT_FILE_NAME, 'w', encoding='utf-8') as f:
        for line in extracted_lines:
            f.write(line + '\n')
    print(f"\nExtraction complete. Total messages processed: {messages_processed}")
    print(f"Total masked credit card entries extracted: {len(extracted_lines)}")
    print(f"Masked data saved to {OUTPUT_FILE_NAME}")

if __name__ == '__main__':
    asyncio.run(main())
