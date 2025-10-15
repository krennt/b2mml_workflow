#!/usr/bin/env python3
"""
B2MML Analyzer - Enhanced CLI Entry Point

Modern command-line interface for B2MML/BatchML recipe analysis using Click framework.
"""

import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

def main():
    """Main entry point for the enhanced CLI."""
    try:
        from b2mml_analyzer.cli.main import cli, CLI_AVAILABLE

        if not CLI_AVAILABLE:
            print("Enhanced CLI not available. Install dependencies with:")
            print("  pip install click>=8.0.0 rich>=13.0.0")
            print("\nFalling back to legacy CLI...")

            # Fallback to legacy CLI
            import b2mml_analyzer_main
            b2mml_analyzer_main.main()
            return

        # Run the enhanced CLI
        cli()

    except ImportError as e:
        print(f"Import error: {e}")
        print("\nFalling back to legacy CLI...")

        # Fallback to legacy CLI
        try:
            import b2mml_analyzer_main
            b2mml_analyzer_main.main()
        except ImportError:
            print("Neither enhanced nor legacy CLI could be loaded.")
            sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()