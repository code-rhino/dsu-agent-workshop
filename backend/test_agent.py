"""
Interactive test script for the AI agent.

Run with: python -m backend.test_agent

This script lets you test the agent directly from the command line
without needing to start the FastAPI server.
"""

import asyncio
from .database import SessionLocal
from .agent import run_agent


async def interactive_session():
    """Run an interactive session with the agent."""
    print("\n" + "="*60)
    print("🤖 Equipment Health Agent - Interactive Test")
    print("="*60)
    print("\nType your queries and press Enter.")
    print("Type 'quit' or 'exit' to stop.\n")
    
    print("Example queries:")
    print("  - What is the status of CNC Machine #1?")
    print("  - Show me the last 5 readings for the Hydraulic Press")
    print("  - Is CNC Machine #1 okay? If not, create a ticket.")
    print("  - Check all CNC machines and alert maintenance if any are critical.")
    print()
    
    db = SessionLocal()
    
    try:
        while True:
            try:
                query = input("You: ").strip()
                
                if not query:
                    continue
                    
                if query.lower() in ['quit', 'exit', 'q']:
                    print("\nGoodbye! 👋\n")
                    break
                
                print()
                response, iterations = await run_agent(query, db, verbose=True)
                print(f"\n{'='*60}\n")
                
            except KeyboardInterrupt:
                print("\n\nInterrupted. Goodbye! 👋\n")
                break
                
    finally:
        db.close()


def main():
    """Entry point for the test script."""
    asyncio.run(interactive_session())


if __name__ == "__main__":
    main()
