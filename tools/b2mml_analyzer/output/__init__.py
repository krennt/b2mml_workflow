"""Output generation for reports and visualizations."""

from .html_generator import HTMLGenerator, HTMLReportGenerator
from .diagram_generator import DiagramGenerator, MermaidDiagramGenerator

try:
    from .template_engine import TemplateEngine, TemplateManager
    template_classes = ["TemplateEngine", "TemplateManager"]
except ImportError:
    template_classes = []

__all__ = ["HTMLGenerator", "HTMLReportGenerator", "DiagramGenerator", "MermaidDiagramGenerator"] + template_classes