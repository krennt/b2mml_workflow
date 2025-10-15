"""
B2MML Analyzer Package

A modular tool for analyzing B2MML/BatchML recipe files and generating
database schema documentation with interactive visualizations.
"""

__version__ = "2.0.0"
__author__ = "B2MML Analysis Tool"

from .core.analyzer import RecipeAnalyzer
from .core.models import AnalysisResult

__all__ = ["RecipeAnalyzer", "AnalysisResult"]