import asyncio
from automation import SeekingAlphaAutomation

async def main():
    print("Initializing automation...")
    auto = SeekingAlphaAutomation()
    try:
        print("Starting browser...")
        await auto.start_browser(headless=False)
        
        print("Logging in...")
        await auto.login_google()
        
        print("Copying portfolio...")
        await auto.copy_portfolio()
        
        print("Debug run complete.")
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
    finally:
        # Keep it open for a bit if needed, or close
        # await auto.close()
        print("Script finished.")

if __name__ == "__main__":
    asyncio.run(main())
