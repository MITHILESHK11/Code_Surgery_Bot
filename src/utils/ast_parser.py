"""AST Parser - Extract code structure from source files"""

import ast
import json
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class ASTParser:
    """Parse code using AST and tree-sitter"""

    @staticmethod
    def parse_python(source_code: str) -> Dict[str, Any]:
        """Parse Python code to extract structure"""
        try:
            tree = ast.parse(source_code)
            result = {
                "functions": [],
                "classes": [],
                "imports": [],
                "errors": [],
            }

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    result["functions"].append({
                        "name": node.name,
                        "line": node.lineno,
                        "col": node.col_offset,
                        "args": [arg.arg for arg in node.args.args],
                        "docstring": ast.get_docstring(node),
                        "is_async": False,
                    })
                elif isinstance(node, ast.AsyncFunctionDef):
                    result["functions"].append({
                        "name": node.name,
                        "line": node.lineno,
                        "col": node.col_offset,
                        "args": [arg.arg for arg in node.args.args],
                        "docstring": ast.get_docstring(node),
                        "is_async": True,
                    })
                elif isinstance(node, ast.ClassDef):
                    methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                    result["classes"].append({
                        "name": node.name,
                        "line": node.lineno,
                        "col": node.col_offset,
                        "docstring": ast.get_docstring(node),
                        "methods": methods,
                    })
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    if isinstance(node, ast.Import):
                        result["imports"].extend([alias.name for alias in node.names])
                    else:
                        result["imports"].append(node.module or "")

            return result

        except SyntaxError as e:
            return {
                "error": str(e),
                "line": e.lineno,
                "col": e.offset,
            }
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def extract_functions(source_code: str) -> List[Dict[str, Any]]:
        """Extract all function definitions from code"""
        try:
            tree = ast.parse(source_code)
            functions = []

            class FunctionVisitor(ast.NodeVisitor):
                def visit_FunctionDef(self, node):
                    functions.append({
                        "name": node.name,
                        "line": node.lineno,
                        "end_line": node.end_lineno,
                        "docstring": ast.get_docstring(node),
                        "returns": self.get_return_type(node),
                    })
                    self.generic_visit(node)

                def visit_AsyncFunctionDef(self, node):
                    functions.append({
                        "name": node.name,
                        "line": node.lineno,
                        "end_line": node.end_lineno,
                        "is_async": True,
                        "docstring": ast.get_docstring(node),
                    })
                    self.generic_visit(node)

                @staticmethod
                def get_return_type(node):
                    """Extract return type annotation if present"""
                    if node.returns:
                        return ast.unparse(node.returns)
                    return None

            visitor = FunctionVisitor()
            visitor.visit(tree)
            return functions

        except Exception as e:
            logger.warning(f"Could not extract functions: {e}")
            return []

    @staticmethod
    def detect_issues(source_code: str) -> List[Dict[str, Any]]:
        """Detect common code issues"""
        issues = []
        try:
            tree = ast.parse(source_code)
            lines = source_code.split("\n")

            class IssueDetector(ast.NodeVisitor):
                def visit_FunctionDef(self, node):
                    # Check for very long functions
                    func_length = (node.end_lineno or 0) - node.lineno
                    if func_length > 50:
                        issues.append({
                            "type": "long_function",
                            "line": node.lineno,
                            "message": f"Function '{node.name}' is {func_length} lines (>50)",
                            "severity": "medium",
                        })

                    # Check for missing docstring
                    if not ast.get_docstring(node):
                        issues.append({
                            "type": "missing_docstring",
                            "line": node.lineno,
                            "message": f"Function '{node.name}' missing docstring",
                            "severity": "low",
                        })

                    self.generic_visit(node)

                def visit_Name(self, node):
                    # Check for suspicious variable names
                    if node.id in ["x", "y", "z", "tmp", "temp", "foo", "bar"]:
                        issues.append({
                            "type": "poor_naming",
                            "line": node.lineno,
                            "message": f"Suspicious variable name: '{node.id}'",
                            "severity": "low",
                        })
                    self.generic_visit(node)

            detector = IssueDetector()
            detector.visit(tree)

        except Exception as e:
            logger.warning(f"Error detecting issues: {e}")

        return issues


def get_code_metrics(source_code: str) -> Dict[str, Any]:
    """Calculate code metrics"""
    lines = source_code.split("\n")
    
    return {
        "total_lines": len(lines),
        "non_empty_lines": len([l for l in lines if l.strip()]),
        "comment_lines": len([l for l in lines if l.strip().startswith("#")]),
        "average_line_length": sum(len(l) for l in lines) / len(lines) if lines else 0,
    }
