import time

LINE = "=" * 60


def banner():

    print(LINE)
    print("🤖 SPOT AI v1.0")
    print("Your Intelligent Travel Companion")
    print(LINE)
    print("Type 'exit' anytime to quit.\n")


def thinking():

    print("\n🤖 SPOT is thinking", end="", flush=True)

    for _ in range(3):
        time.sleep(0.5)
        print(".", end="", flush=True)

    print("\n")