import sys
import argparse
from config.settings import settings


def run_agent(incident_description: str) -> None:
    """
    Placeholder function for running the incident response agent.

    Args:
        incident_description (str): The description of the production incident to investigate.
    """
    print(f"Investigating incident: {incident_description}")
    print("Agent not yet implemented")


def main() -> None:
    """
    Main entry point for the DevOps Incident Response Agent CLI.
    """
    # Create parser
    parser = argparse.ArgumentParser(
        description="DevOps Incident Response Agent"
    )
    parser.add_argument(
        "incident",
        type=str,
        nargs="?",
        help="Description of the production incident"
    )

    args = parser.parse_args()

    # Validate incident description
    if not args.incident:
        print("\033[91mError: No incident description provided.\033[0m")
        parser.print_help()
        sys.exit(1)

    # Print startup message
    print("=" * 50)
    print("🚀 DevOps Incident Response Agent")
    print("-" * 50)
    print(f"Model:      {settings.llm_model_name}")
    print(f"Max Steps:  {settings.max_agent_steps}")
    print("=" * 50)
    print()

    try:
        run_agent(args.incident)
    except Exception as e:
        print(f"Error during execution: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
