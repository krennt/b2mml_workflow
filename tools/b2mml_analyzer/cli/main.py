"""Main CLI interface using Click framework."""

import os
import sys
from pathlib import Path
from typing import Optional

try:
    import click
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich import print as rprint
    CLI_AVAILABLE = True
except ImportError:
    CLI_AVAILABLE = False
    click = None
    Console = None

from ..core.analyzer import RecipeAnalyzer
from ..core.models import AnalysisResult


class CLIError(Exception):
    """Custom CLI error for better error handling."""
    pass


class B2MMLAnalyzerCLI:
    """Professional CLI interface for B2MML Analyzer."""

    def __init__(self):
        self.console = Console() if Console else None
        self.analyzer = RecipeAnalyzer()

    def print_banner(self):
        """Print a professional CLI banner."""
        if not self.console:
            print("B2MML Analyzer - Manufacturing Recipe Analysis Tool")
            return

        banner_text = Text("B2MML Analyzer", style="bold blue")
        subtitle_text = Text("Manufacturing Recipe Analysis Tool", style="dim")

        self.console.print()
        self.console.print(Panel.fit(
            f"{banner_text}\n{subtitle_text}",
            border_style="blue",
            padding=(1, 2)
        ))
        self.console.print()

    def analyze_file(self, file_path: str, example_name: Optional[str] = None,
                    output_dir: Optional[str] = None, verbose: bool = False) -> AnalysisResult:
        """Analyze a B2MML file with progress indication."""

        # Validate input file
        if not Path(file_path).exists():
            raise CLIError(f"Input file not found: {file_path}")

        if verbose and self.console:
            self.console.print(f"[dim]Analyzing B2MML recipe:[/dim] [bold]{file_path}[/bold]")

        # Analysis with progress indicator
        if self.console:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                TimeElapsedColumn(),
                console=self.console,
                transient=True
            ) as progress:
                task = progress.add_task("Parsing XML and extracting data...", total=None)
                result = self.analyzer.analyze_file(file_path, example_name, output_dir)
                progress.update(task, description="✅ Analysis complete")
        else:
            result = self.analyzer.analyze_file(file_path, example_name, output_dir)

        return result

    def generate_outputs(self, result: AnalysisResult, verbose: bool = False) -> AnalysisResult:
        """Generate output files with progress indication."""

        if verbose and self.console:
            self.console.print(f"[dim]Generating outputs for:[/dim] [bold]{result.example_name}[/bold]")

        if self.console:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                TimeElapsedColumn(),
                console=self.console,
                transient=True
            ) as progress:
                task = progress.add_task("Generating CSV files and reports...", total=None)
                result = self.analyzer.generate_outputs(result)
                progress.update(task, description="✅ Output generation complete")
        else:
            result = self.analyzer.generate_outputs(result)

        return result

    def print_results_summary(self, result: AnalysisResult, verbose: bool = False):
        """Print a formatted summary of results."""

        if not self.console:
            # Fallback to simple print
            print(f"Generated example: {result.example_name}")
            print(f"Master Recipe ID: {result.master_recipe_id}")
            print(f"Output directory: {result.output_directory}")
            return

        # Rich formatted output
        self.console.print(f"[green]✅ Successfully processed:[/green] [bold]{result.example_name}[/bold]")
        self.console.print(f"[blue]📋 Recipe ID:[/blue] {result.master_recipe_id}")

        # Create results table
        table = Table(title="Generated Tables", show_header=True, header_style="bold blue")
        table.add_column("Table", style="cyan")
        table.add_column("Display Name", style="green")
        table.add_column("Rows", justify="right", style="yellow")
        table.add_column("Columns", justify="right", style="magenta")

        total_rows = 0
        for table_name, table_data in result.database_schema.active_tables.items():
            table.add_row(
                table_name,
                table_data.display_name,
                str(table_data.row_count),
                str(table_data.column_count)
            )
            total_rows += table_data.row_count

        # Add totals row
        table.add_section()
        table.add_row(
            "[bold]TOTAL[/bold]",
            f"[bold]{len(result.database_schema.active_tables)} tables[/bold]",
            f"[bold]{total_rows}[/bold]",
            "[bold]-[/bold]"
        )

        self.console.print(table)

        # Output location
        self.console.print(f"\n[blue]📁 Output Directory:[/blue] [link]{result.output_directory}[/link]")

        # Generated files
        if verbose:
            self.console.print("\n[blue]📄 Generated Files:[/blue]")
            output_path = Path(result.output_directory)
            for file_path in sorted(output_path.glob("*")):
                if file_path.is_file():
                    self.console.print(f"  • {file_path.name}")

        # Quick access commands
        html_report = Path(result.output_directory) / "recipe_analysis.html"
        if html_report.exists():
            self.console.print(f"\n[green]🌐 View HTML Report:[/green] [bold]open {html_report}[/bold]")


def create_cli() -> click.Group:
    """Create the Click CLI application."""

    if not CLI_AVAILABLE:
        raise ImportError("Click and Rich are required for the enhanced CLI. Install with: pip install click>=8.0.0 rich>=13.0.0")

    cli_app = B2MMLAnalyzerCLI()

    @click.group(invoke_without_command=True)
    @click.pass_context
    def cli(ctx):
        """B2MML Analyzer - Manufacturing Recipe Analysis Tool

        Convert B2MML/BatchML recipes into normalized database tables and reports.
        """
        if ctx.invoked_subcommand is None:
            cli_app.print_banner()
            ctx.get_help()

    @cli.command()
    @click.option('--input', '--xml', 'input_file', required=True,
                  type=click.Path(exists=True, path_type=Path),
                  help='Path to B2MML/BatchML XML or JSON file')
    @click.option('--example-name',
                  help='Name for the generated example (default: filename)')
    @click.option('--output-dir', '--outdir',
                  type=click.Path(path_type=Path),
                  help='Output directory for generated files')
    @click.option('--verbose', '-v', is_flag=True,
                  help='Enable verbose output')
    @click.option('--quiet', '-q', is_flag=True,
                  help='Suppress non-essential output')
    def analyze(input_file: Path, example_name: Optional[str],
                output_dir: Optional[Path], verbose: bool, quiet: bool):
        """Analyze a B2MML recipe file and generate database tables."""

        if not quiet:
            cli_app.print_banner()

        try:
            # Run analysis
            result = cli_app.analyze_file(
                str(input_file),
                example_name,
                str(output_dir) if output_dir else None,
                verbose
            )

            # Generate outputs
            result = cli_app.generate_outputs(result, verbose)

            # Print results
            if not quiet:
                cli_app.print_results_summary(result, verbose)

        except CLIError as e:
            if cli_app.console:
                cli_app.console.print(f"[red]❌ Error:[/red] {e}")
            else:
                print(f"Error: {e}")
            sys.exit(1)
        except Exception as e:
            if cli_app.console:
                cli_app.console.print(f"[red]💥 Unexpected error:[/red] {e}")
                if verbose:
                    cli_app.console.print_exception()
            else:
                print(f"Unexpected error: {e}")
            sys.exit(1)

    @cli.command()
    def info():
        """Show system information and configuration."""
        cli_app.print_banner()

        if cli_app.console:
            # System info table
            info_table = Table(title="System Information", show_header=False, box=None)
            info_table.add_column("Property", style="blue")
            info_table.add_column("Value", style="green")

            info_table.add_row("Version", "B2MML Analyzer v2.0 (Modular)")
            info_table.add_row("Python", f"{sys.version.split()[0]}")
            info_table.add_row("Platform", sys.platform)

            # Check dependencies
            dependencies = []
            try:
                import yaml
                dependencies.append("✅ PyYAML")
            except ImportError:
                dependencies.append("❌ PyYAML")

            try:
                import jinja2
                dependencies.append("✅ Jinja2")
            except ImportError:
                dependencies.append("❌ Jinja2")

            dependencies.append("✅ Click")
            dependencies.append("✅ Rich")

            try:
                from ..core.pydantic_models import PYDANTIC_AVAILABLE
                if PYDANTIC_AVAILABLE:
                    dependencies.append("✅ Pydantic")
                else:
                    dependencies.append("❌ Pydantic")
            except ImportError:
                dependencies.append("❌ Pydantic")

            info_table.add_row("Dependencies", " | ".join(dependencies))

            # Model features
            try:
                from ..core.pydantic_models import PYDANTIC_AVAILABLE
                features = []
                if PYDANTIC_AVAILABLE:
                    features.extend(["Enhanced Models", "Data Validation", "JSON Serialization", "Type Safety"])
                else:
                    features.append("Basic Models")

                if features:
                    info_table.add_row("Model Features", " | ".join(features))
            except ImportError:
                info_table.add_row("Model Features", "Basic Models")

            cli_app.console.print(info_table)
        else:
            print("B2MML Analyzer v2.0 (Modular)")
            print(f"Python: {sys.version.split()[0]}")
            print(f"Platform: {sys.platform}")

    @cli.command()
    def examples():
        """Show usage examples."""
        cli_app.print_banner()

        if cli_app.console:
            examples_text = """
[bold blue]Basic Analysis:[/bold blue]
  b2mml-analyzer analyze --input recipe.xml

[bold blue]With Custom Name:[/bold blue]
  b2mml-analyzer analyze --input recipe.xml --example-name "My Recipe"

[bold blue]Specify Output Directory:[/bold blue]
  b2mml-analyzer analyze --input recipe.xml --output-dir ./outputs

[bold blue]Verbose Mode:[/bold blue]
  b2mml-analyzer analyze --input recipe.xml --verbose

[bold blue]Quiet Mode (minimal output):[/bold blue]
  b2mml-analyzer analyze --input recipe.xml --quiet
            """

            cli_app.console.print(Panel(
                examples_text.strip(),
                title="Usage Examples",
                border_style="green",
                padding=(1, 2)
            ))
        else:
            print("Usage Examples:")
            print("  b2mml-analyzer analyze --input recipe.xml")
            print("  b2mml-analyzer analyze --input recipe.xml --example-name 'My Recipe'")
            print("  b2mml-analyzer analyze --input recipe.xml --output-dir ./outputs")

    return cli


# Create the CLI instance
if CLI_AVAILABLE:
    cli = create_cli()
else:
    cli = None